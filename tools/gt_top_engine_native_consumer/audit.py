"""Bounded consumer experiment: selected original mesh/material, four native
dependencies and a 33-pair original-derived shader. Private Unity only."""
import argparse
import copy
from collections import Counter
import json
from pathlib import Path
import shutil
import numpy as np
from tools.gt_top_engine_native_cohort import audit as native

STATUS="OBSERVED_SELECTED_NATIVE_ORIGINAL_DERIVED_CONSUMER"
need=native.need
digest=native.digest
dump=native.dump
HERE=Path(__file__).parent
SESSION=Path("clients/GT/sessions/20261129-top-material-engine-context")
SIZE=128
EPS=1e-5

def history():
    old=json.loads((SESSION/"actual-46378364282.json").read_text())
    need(old["run"]==46378364282 and old["head"]=="0fe932f8c269a5c85871746a0f712b855c4870f7"
         and old["status"]==native.STATUS and old["original_readability_policy_restored"] is True
         and old["all_125_native_assets_verified"] is True and old["verified_metrics"]["final_nonreadable_gpu_samples"]==66988
         and old["material_link_context"]=="same_export_dummy_only" and old["original_shader_verified"] is False,
         "previous_native_actual")
    prior=json.loads((SESSION/"actual-46383967542.json").read_text())
    need(prior["run"]==46383967542 and prior["head"]=="9705adc718e1b21086b3e29556be354c8a6584ce"
         and prior["status"]==STATUS and prior["texture2d_consumer_effect_slots"]==3
         and prior["array_consumer_effect_slots"]==0 and prior["editor_captures"]==36
         and prior["editor_old_order_alive"]==0 and prior["editor_new_order_alive"]==4
         and prior["original_game_runtime_verified"] is False,"prior_selected_consumer_actual")
    source=json.loads((SESSION/"actual-46217695954.json").read_text())
    need(source["run"]==46217695954 and source["head"]=="b3f26ccd91ffcaf6b647abc06ed64778a990dcab"
         and source["conclusion"]=="success" and source["report"]["status"]=="OBSERVED_ISOLATED_FULL_FOUR_PASS_CANDIDATE"
         and source["report"]["original_game_runtime_verified"] is False and source["stage"]["source_pairs"]==33,
         "previous_paired_shader_actual")

def select(cfg,key):
    ms=[m for m in cfg["materials"] if (m["guid"],m["file_id"])==key]
    need(len(ms)==1 and ms[0]["graph_count"]==118,"selected_material_identity")
    m=ms[0]
    need(len(m["slots"])==6 and Counter(s["cls"] for s in m["slots"])=={0:2,28:3,187:1},"selected_texenv_population")
    keys={(s["guid"],s["file_id"],s["target_path"]) for s in m["slots"] if s["cls"]==28}
    items=[x for x in cfg["items"] if (x["guid"],x["file_id"],x["asset_path"]) in keys]
    need(len(keys)==len(items)==3 and all(x["source_readable"] is False for x in items),"selected_native_dependencies")
    arr=cfg["array"];s=next(s for s in m["slots"] if s["cls"]==187)
    need((s["guid"],s["file_id"],s["target_path"])==(arr["guid"],arr["file_id"],arr["asset_path"])
         and arr["source_readable"] is True,"selected_array_dependency")
    return m,items

def eligible_materials(cfg,previous_material):
    # Choose a new non-array material; no replay of the zero-array color observation.
    rows=[]
    for m in cfg["materials"]:
        key=(m["guid"],m["file_id"])
        kinds=Counter(s["cls"] for s in m["slots"])
        if key!=previous_material and len(m["slots"])==6 and set(kinds)<={0,28} and 2<=kinds[28]<=6:
            rows.append(m)
    return sorted(rows,key=lambda m:(-m["graph_count"],m["guid"],m["file_id"]))

def ranked_graphs(cfg,graphs,previous_material,previous_mesh):
    order={(m["guid"],m["file_id"]):i for i,m in enumerate(eligible_materials(cfg,previous_material))}
    rows=[]
    for rk,(source_material,keys) in graphs.items():
        _,_,mk,xk=keys
        if mk in order and xk!=previous_mesh:rows.append((order[mk],rk,source_material,mk,xk))
    return sorted(rows)

def choose_distinct(a,cfg,shader,mt,rt,previous_material,previous_mesh,out):
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_engine_export_transaction import audit as tx
    from tools.gt_top_engine_cohort_payload.audit import FrozenSource
    from tools.gt_top_resource_closure import probe as resources
    from scripts import gt_verify_original_mesh_export as geo
    candidates,_=graph.source_candidates(a.original,shader,mt,rt)
    graphs,materials,_=tx.exact_graphs(a.project,candidates,cfg["shader"]["guid"])
    ranks=ranked_graphs(cfg,graphs,previous_material,previous_mesh)
    need(ranks,"distinct_graph_unavailable")
    ms={(m["guid"],m["file_id"]):m for m in cfg["materials"]}
    rev={};wanted={x[4] for x in ranks}
    for key,ptr in rt.items():
        if key[0]!=43 or (ptr[1],ptr[0]) not in wanted:continue
        dest=graph.native_key(ptr)
        need(dest not in rev,"distinct_mesh_trace_alias")
        rev[dest]=key[1:]
    need(set(rev)==wanted,"distinct_mesh_trace_alias")
    idx=resources.file_index(a.project,{x[0] for x in wanted})
    source=FrozenSource(a);seen=set();reject=Counter()
    out.update(distinct_eligible_materials=len(eligible_materials(cfg,previous_material)),distinct_eligible_renderer_graphs=len(ranks))
    # A maximum of 32 distinct physical mesh checks; only providers already staged.
    # Rejections are aggregate and never silently treated as source parity.
    for _,rk,matkey,mk,xk in ranks:
        if xk in seen:continue
        if len(seen)>=32:break
        seen.add(xk)
        try:
            path=idx[xk[0]][0]
            need(path.suffix==".asset" and 0<path.stat().st_size<=64*1024*1024,"distinct_mesh_file_extent")
            tree=source.obj(rev[xk],"Mesh").read_typetree()
            name,_,size=geo.source_stream_descriptor(tree["m_StreamData"])
            if size and not (a.original/"Raft_Data"/name).is_file():
                reject["stream_not_prepared"]+=1;continue
            src=geo.source_geometry(tree,a.original/"Raft_Data",source.records,set())
            exp=geo.export_geometry(path,xk[1]);diff,_=geo.compare_geometry(src,exp)
            if diff:reject["geometry_drift"]+=1;continue
            n=src["vertex_count"];vb,vs=src["vertex_buffer"];ib,ix=src["index_buffer"]
            active_streams={c[0] for c in src["vertex_channels"] if c[3]}
            if not (n>0 and vb>0 and vb%n==0 and ib>0 and len(src["submesh_ranges"])==1
                    and src["submesh_ranges"][0][2]==0 and active_streams=={0} and src["index_format"] in (0,1)):
                reject["draw_descriptor_unsupported"]+=1;continue
            m=ms[mk];need(materials[matkey]==mk and mk!=previous_material and xk!=previous_mesh,"distinct_identity")
            keys={(s["guid"],s["file_id"],s["target_path"]) for s in m["slots"] if s["cls"]==28}
            items=[x for x in cfg["items"] if (x["guid"],x["file_id"],x["asset_path"]) in keys]
            need(len(items)==len(keys)==sum(s["cls"]==28 for s in m["slots"])
                 and all(x["source_readable"] is False for x in items),"distinct_native_dependencies")
            meta=path.with_name(path.name+".meta").read_bytes();raw=path.read_bytes()
            need(0<len(meta)<=256*1024,"distinct_mesh_file_extent")
            blob=dict(asset_path="Assets/GTLink/Mesh/Distinct.asset",blob="consumer-mesh.bytes",
                      meta_blob="consumer-mesh.meta.bytes",sha256=digest(raw),meta_sha256=digest(meta),
                      guid=xk[0],file_id=xk[1])
            info=dict(vertex_count=n,vertex_bytes=vb,vertex_sha=vs,index_bytes=ib,index_sha=ix,
                      index_format=src["index_format"],mesh_stride=vb//n)
            (a.private/blob["blob"]).write_bytes(raw);(a.private/blob["meta_blob"]).write_bytes(meta)
            out.update(distinct_mesh_checks=len(seen),distinct_mesh_rejections=dict(reject),
                       distinct_material_from_prior=True,distinct_mesh_from_prior=True,
                       distinct_original_mesh_source_geometry_exact=True)
            return m,items,blob,info
        except Exception:
            reject["source_or_export_mesh_unavailable"]+=1
    out.update(distinct_mesh_checks=len(seen),distinct_mesh_rejections=dict(reject))
    need(False,"distinct_mesh_parity_unavailable")

def stage(a,out):
    from tools.gt_top_engine_full_candidate import audit as shader
    from tools.gt_top_engine_export_transaction import audit as tx
    from tools.gt_top_original_renderer import probe as graph
    history()
    need(a.private.name=="gt-mip-import-private" and a.unity_project.name=="gt-mip-import-project"
         and a.private.resolve().parent==a.unity_project.resolve().parent,"disposable_scope")
    out["phase"]="rehydrate_same_export_plan"
    # Reuse the established identity plan, not the previous full-cohort editor test.
    native.stage(a,{})
    cfg=json.loads((a.private/"input.json").read_text())
    plan=json.loads(a.plan.read_text())
    w,r=[json.loads(p.read_text()) for p in (a.w1,a.renderer_trace)]
    mt=graph.trace_map(w,{21,48});rt=graph.trace_map(r,{23,33,43})
    material_key=graph.native_key(mt[(21,*plan["material"])])
    mesh_key=graph.native_key(rt[(43,*plan["mesh"])])
    # Authenticate the previous rank-one identities without drawing them again.
    select(cfg,material_key)
    out["phase"]="select_distinct_same_export_graph"
    material,items,mesh,info=choose_distinct(a,cfg,tuple(plan["shader"]),mt,rt,material_key,mesh_key,out)
    out["phase"]="assemble_paired_source_candidate"
    b=copy.copy(a);b.draw_private=a.private/"paired-source-private";b.unity_project=a.private/"paired-source-project"
    derived={};shader.stage(b,derived)
    need(derived["status"]=="PREPARED_ONLY" and derived["compiled_original_route_entries"]==66
         and derived["source_pairs"]==33 and derived["private_selector_free"] is True,"paired_candidate_stage")
    ex=json.loads((b.draw_private/"expected.json").read_text())
    fc=json.loads((b.draw_private/"full-candidate-config.json").read_text())
    need(fc["run_id"]==ex["run_id"]==cfg["run_id"]==a.run_id and fc["route_counts"]==[8,13,8,4]
         and ex["shader_guid"]==cfg["shader"]["guid"]==material["shader_guid"]
         and (ex["mesh_guid"],ex["mesh_id"])==mesh_key,"same_export_consumer_identity")
    need((material["guid"],material["file_id"])!=material_key and (mesh["guid"],mesh["file_id"])!=mesh_key
         and all(x["cls"] in (0,28) for x in material["slots"]),"distinct_identity")
    raw=(b.draw_private/fc["shader_blob"]).read_bytes()
    old=(a.private/cfg["shader"]["blob"]).read_bytes()
    need(digest(raw)==fc["sha"] and digest(old)==cfg["shader"]["sha256"],"shader_byte_identity")
    tx.checked_candidate(old,raw)
    candidate=dict(cfg["shader"],blob="consumer-shader.bytes",sha256=digest(raw))
    (a.private/candidate["blob"]).write_bytes(raw)
    shutil.copyfile(b.unity_project/"Assets/GTDrawControl.shader",a.unity_project/"Assets/GTDrawControl.shader")
    shutil.copyfile(HERE/"NativeConsumerValidation.cs",a.unity_project/"Assets/Editor/NativeConsumerValidation.cs")
    slot_count=len(items);capture_count=3*(4+2*slot_count)
    spec=dict(run_id=a.run_id,candidate=candidate,mesh=mesh,texture2d_count=slot_count,array_count=0,
              capture_count=capture_count,distinct_source_geometry_exact=True,**info)
    # Install only four selected dependencies. Remove unused private source inputs.
    keep={x["label"] for x in items}
    for x in cfg["items"]:
        if x["label"] not in keep:(a.private/x["raw_file"]).unlink()
    for x in cfg["materials"]:
        if x["label"]!=material["label"]:
            for k in ("blob","meta_blob","original_blob"):(a.private/x[k]).unlink()
    cfg["items"]=items;cfg["materials"]=[material]
    (a.private/cfg["array"]["raw_file"]).unlink()
    cfg.pop("array")
    dump(a.private/"input.json",cfg);dump(a.private/"consumer.json",spec)
    shutil.rmtree(b.draw_private);shutil.rmtree(b.unity_project)
    out.update(status="PREPARED_ONLY",phase="complete",source_paired_routes=33,source_stage_entries=66,
               source_vertex_only_routes_unresolved=8,selected_materials=1,selected_meshes=1,
               selected_material_graph_exposure=material["graph_count"],selected_texture2d=slot_count,selected_array=0,
               selected_nonnull_links=slot_count,planned_camera_views=3,planned_captures=capture_count,
               same_export_source_join=True,private_selector_free=True,previous_rank_one_replayed=False)

def read(path):
    need(path.is_file() and path.stat().st_size==SIZE*SIZE*16,"capture_extent")
    x=np.fromfile(path,dtype="<f4").reshape(SIZE,SIZE,4)
    need(np.isfinite(x).all(),"capture_nonfinite")
    return x

def changed(a,b,channels=slice(None)):
    return np.max(np.abs(a[:,:,channels]-b[:,:,channels]),axis=2)>EPS

def measure(clear,control,source,repeat,low,high):
    need(all(x.shape==clear.shape and np.isfinite(x).all() for x in (clear,control,source,repeat,low,high)),"capture_shape_or_finite")
    need(np.array_equal(source,repeat),"source_repeat_mismatch")
    need(np.array_equal(clear,np.broadcast_to(clear[0,0],clear.shape)),"clear_not_uniform")
    vis=changed(source,clear);a=changed(low,clear);b=changed(high,clear);shared=vis&a&b
    rgb=slice(0,3);contrast=changed(low,high,rgb)&shared
    influence=contrast&(changed(source,low,rgb)|changed(source,high,rgb))
    return dict(control_visible=int(changed(control,clear).sum()),source_visible=int(vis.sum()),
                common_visible=int(shared.sum()),contrast_color=int(contrast.sum()),
                source_color_influence=int(influence.sum()),coverage_difference=int(((vis!=a)|(vis!=b)).sum()))

PHASES=set("start environment guard scene_lifecycle selected_dependencies stage_original_consumer mesh_identity material_identity render complete".split())
CHECKPOINTS=set("""none lifecycle_old_create lifecycle_scene_switch lifecycle_new_create render_entry clone_source_reference
clone_alternative clone_material clone_verify render_control render_scene_setup render_mesh_camera render_light render_view_setup
capture_clear capture_control capture_source capture_low capture_high capture_repeat render_forward_path render_final_identity complete""".split())
FAILURE_TYPES=set("InvalidOperationException ArgumentException IOException UnityException NullReferenceException MissingReferenceException FileNotFoundException".split())

def editor_progress(c):
    result=dict(editor_phase=c.get("phase") if c.get("phase") in PHASES else "unobserved",
                editor_checkpoint=c.get("checkpoint") if c.get("checkpoint") in CHECKPOINTS else "unobserved")
    if c.get("failure_category") in FAILURE_TYPES:result["editor_failure_category"]=c["failure_category"]
    for key,lo,hi in (("mutations",0,12),("captures",0,48),("forward_views",0,3),
                      ("shader_passes",0,4),("shader_errors",0,1000),
                      ("old_order_alive",-1,4),("new_order_alive",-1,4)):
        val=c.get(key)
        if type(val) is int and lo<=val<=hi:result["editor_"+key]=val
    for key in ("scene_before_source_load","shader_identity","shader_supported","mesh_identity","mesh_bytes_exact",
                "material_identity","material_unchanged","keywords_unchanged","exact_clone_slots"):
        if type(c.get(key)) is bool:result["editor_"+key]=c[key]
    return result

def inspect_prerequisites(a,cfg,spec,r,c,out):
    # Record independent, bounded evidence even when the draw fails. Never
    # let a secondary verification error erase the editor phase/cause.
    passed=Counter();failed=Counter()
    def check(label,fn):
        try:fn();passed[label]+=1
        except Exception:failed[label]+=1
    items=cfg["items"];textures=r.get("textures",[])
    n=spec["texture2d_count"]
    need(type(n) is int and 2<=n<=6 and len(items)==n and spec["array_count"]==0 and "array" not in cfg
         and spec["distinct_source_geometry_exact"] is True and len(cfg["materials"])==1
         and len(textures)<=n and len(r.get("materials",[]))<=1,"selected_prerequisite_population")
    for item,t in zip(items,textures):
        check("native_texture2d",lambda: native.verify_texture(a.unity_project,a.private,item,t))
    material=cfg["materials"][0]
    def matcheck():
        counts=native.verify_material(a.unity_project,a.private,material,r["materials"][0])
        expected=Counter(native=n,runtime_expected=n)
        if n<6:expected["null"]=6-n
        need(counts==expected,
             "actual_shader_material_links")
    if r.get("materials"):check("material_links",matcheck)
    def diskcheck(row):
        p=a.unity_project/row["asset_path"]
        need(digest(p.read_bytes())==row["sha256"]==digest((a.private/row["blob"]).read_bytes())
             and digest(p.with_name(p.name+".meta").read_bytes())==row["meta_sha256"]
             ==digest((a.private/row["meta_blob"]).read_bytes()),"consumer_disk_identity")
    if c.get("shader_identity") is True:check("candidate_disk",lambda: diskcheck(spec["candidate"]))
    if c.get("mesh_identity") is True:check("mesh_disk",lambda: diskcheck(spec["mesh"]))
    out.update(prerequisite_checks_passed=dict(passed),prerequisite_checks_failed=dict(failed),
               selected_native_prerequisites_verified=passed["native_texture2d"]+passed["native_array"],
               actual_shader_native_links_verified=n if passed["material_links"]==1 else 0,
               selected_original_mesh_bytes_verified=passed["mesh_disk"]==1 and c.get("mesh_bytes_exact") is True,
               actual_candidate_passes=4 if passed["candidate_disk"]==1 and c.get("shader_passes")==4
               and c.get("shader_supported") is True and c.get("shader_errors")==0 else 0)
    return passed,failed

def verify(a,out):
    out["phase"]="verify_guard"
    state=native.base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation",state["receipt_readiness"])
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"consumer.json").read_text())
    r=json.loads((a.private/"receipt.json").read_text())
    need((a.private/"consumer-receipt.json").is_file(),"consumer_receipt_missing")
    c=json.loads((a.private/"consumer-receipt.json").read_text())
    need(cfg["run_id"]==spec["run_id"]==r["run_id"]==c["run_id"]==a.run_id and r["private_guard"] is True
         and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear","editor_run_identity")
    out.update(editor_progress(c))
    out["phase"]="selected_prerequisite_identity"
    passed,failed=inspect_prerequisites(a,cfg,spec,r,c,out)
    # Do not weaken the original completion or color-causality acceptance.
    need(a.exit_code==0 and c["phase"]=="complete" and r["phase"]=="complete" and r["status"]=="OBSERVED","editor_receipt")
    n=spec["texture2d_count"];capture_count=3*(4+2*n)
    need(passed=={"native_texture2d":n,"material_links":1,"candidate_disk":1,"mesh_disk":1}
         and not failed,"consumer_prerequisites")
    need(c.get("scene_before_source_load") is True and type(c.get("old_order_alive")) is int
         and 0<=c["old_order_alive"]<=4 and c.get("new_order_alive")==4 and c.get("checkpoint")=="complete","scene_lifecycle")
    material=cfg["materials"][0]
    need(all(c.get(k) is True for k in ("shader_identity","shader_supported","mesh_identity","mesh_bytes_exact",
         "material_identity","material_unchanged","keywords_unchanged","exact_clone_slots"))
         and c["shader_passes"]==4 and c["shader_errors"]==0 and c["mutations"]==2*n
         and c["captures"]==capture_count==spec["capture_count"] and c["forward_views"]==3,"consumer_editor_gates")
    out["phase"]="private_pixel_causality";results=[]
    for i,slot in enumerate(s for s in material["slots"] if s["cls"] in (28,187)):
        views=[]
        for v in range(3):
            stem="view-%d-"%v
            views.append(measure(*(read(a.private/(stem+k+".f32")) for k in ("clear","control","source","repeat",
                          "slot-%d-low"%i,"slot-%d-high"%i))))
        row={k:sum(z[k] for z in views) for k in views[0]}
        row.update(texture_class=slot["cls"],visible_views=sum(z["source_visible"]>0 for z in views),
                   control_visible_views=sum(z["control_visible"]>0 for z in views),
                   affected_views=sum(z["source_color_influence"]>0 for z in views))
        results.append(row)
    out["observations"]=results
    out.update(distinct_material_from_prior=True,distinct_mesh_from_prior=True,distinct_original_mesh_source_geometry_exact=True,
               selected_material_graph_exposure=material["graph_count"],selected_texture2d_count=spec["texture2d_count"],previous_rank_one_replayed=False)
    need(len(results)==spec["texture2d_count"] and all(x["visible_views"]==x["control_visible_views"]==3 for x in results),"source_draw_not_visible")
    n=sum(x["texture_class"]==28 and x["source_color_influence"]>0 for x in results)
    arr=sum(x["texture_class"]==187 and x["source_color_influence"]>0 for x in results)
    out.update(texture2d_consumer_effect_slots=n,array_consumer_effect_slots=arr,source_repeat_exact_views=3,
               selected_original_mesh_drawn=True,original_shader_full_equivalence_verified=False)
    need(n>0,"no_native_texture2d_color_influence")
    out.update(status=STATUS,phase="complete",selected_native_texture_shader_consumption_observed=True,
               source_paired_routes=33,source_vertex_only_routes_unresolved=8,
               engine_runtime_route_identity_verified=False,normal_vector_equivalence_verified=False)

SAFE=set("""previous_native_actual previous_paired_shader_actual prior_selected_consumer_actual distinct_graph_unavailable distinct_mesh_parity_unavailable distinct_identity distinct_native_dependencies distinct_mesh_trace_alias disposable_scope selected_material_identity
selected_texenv_population selected_native_dependencies selected_array_dependency paired_candidate_stage
same_export_consumer_identity same_export_slot_identity shader_byte_identity selected_mesh_blob
selected_mesh_byte_identity capture_extent capture_nonfinite capture_shape_or_finite source_repeat_mismatch
clear_not_uniform editor_receipt editor_run_identity consumer_receipt_missing consumer_prerequisites scene_lifecycle selected_prerequisite_population actual_shader_material_links consumer_disk_identity
consumer_editor_gates source_draw_not_visible no_native_texture2d_color_influence""".split())
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","resource-plan","unity-project","private","out"):
        p.add_argument("--"+name,type=Path,required=name in ("unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
             white_mesh_repair_verified=False,original_game_runtime_verified=False,
             original_identifiers_exported=False,original_pixels_or_payloads_exported=False,
             full_cohort_storage_replay=False,production_admission_blocked=True)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        reason=str(exc);out.update(status="INCONCLUSIVE",failure_reason=reason if reason in SAFE else native.reason(exc))
    dump(a.out,out);print("GT_NATIVE_CONSUMER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
