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
FACTOR_STATUS="OBSERVED_DISTINCT_NATIVE_SLOT_COLOR_ALPHA_FACTOR"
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
    distinct=json.loads((SESSION/"actual-46385497142.json").read_text())
    need(distinct["run"]==46385497142 and distinct["head"]=="0ce03dfa9e9e1f79a165c738933ef8f82a11e988"
         and distinct["status"]==STATUS and distinct["selected_material_graph_exposure"]==24
         and distinct["texture2d_consumer_effect_slots"]==2 and distinct["editor_captures"]==30
         and distinct["observations"][0]["coverage_difference"]==9610
         and distinct["observations"][0]["source_color_influence"]==0
         and distinct["original_game_runtime_verified"] is False,"prior_distinct_consumer_actual")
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
    # Reapply the exact previous selection rule and aggregate constraints. Do
    # not claim a cross-export identity hash: none was published previously.
    need(material["graph_count"]==24 and len(items)==3 and out["distinct_eligible_materials"]==27
         and out["distinct_eligible_renderer_graphs"]==224 and out["distinct_mesh_checks"]==1,
         "prior_distinct_selection_shape")
    target=[s for s in material["slots"] if s["cls"]==28][0]
    item=next(i for i in items if (i["guid"],i["file_id"])==(target["guid"],target["file_id"]))
    need(item["format"] in (10,12),"factor_native_format")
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
    slot_count=len(items);capture_count=48
    spec=dict(run_id=a.run_id,candidate=candidate,mesh=mesh,texture2d_count=slot_count,array_count=0,
              capture_count=capture_count,distinct_source_geometry_exact=True,factor_slot=0,factor_format=item["format"],**info)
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
               same_export_source_join=True,private_selector_free=True,previous_rank_one_replayed=False,
               selected_coverage_slot_index=0,factor_native_format=item["format"],planned_factor_cells=4,
               planned_backgrounds=2,prior_selection_rule_shape_matched=True,cross_export_identity_hash_verified=False)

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

def factor_calibration(item,rows):
    fmt=item["format"]
    need(fmt in (10,12) and len(rows)==4,"factor_calibration_population")
    expected=([(1,0,0,32/255),(1,0,0,224/255),(0,1,0,32/255),(0,1,0,224/255)]
              if fmt==12 else [(1,0,0,1),(0,1,0,1),(0,0,0,1),(0,0,0,0)])
    count=0;bc1_last=[]
    for j,(row,ref) in enumerate(zip(rows,expected,strict=True)):
        need(row["cell"]==j and len(row["levels"])==len(item["levels"]),"factor_calibration_population")
        for l,obs in zip(item["levels"],row["levels"],strict=True):
            need(all(obs[k]==l[k] for k in ("level","width","height")),"factor_calibration_level")
            x=np.asarray(obs["native"],dtype=np.float64)
            need(x.shape==(4*len(l["points"]),) and np.isfinite(x).all(),"factor_calibration_sample")
            x=x.reshape(-1,4)
            need(np.max(np.abs(x[:,:3]-np.asarray(ref[:3])))<=1e-5,"factor_calibration_rgb")
            if fmt==10 and j==3:bc1_last.extend(x[:,3].tolist())
            else:need(np.max(np.abs(x[:,3]-ref[3]))<=1/255+1e-5,"factor_calibration_alpha")
            count+=len(x)
    alpha=True
    if fmt==10:
        a=np.asarray(bc1_last)
        need(a.size>0 and (np.max(np.abs(a))<=1e-5 or np.max(np.abs(a-1))<=1e-5),"factor_bc1_alpha_not_uniform")
        alpha=bool(np.max(np.abs(a))<=1e-5)
    return dict(factor_gpu_samples=count,factor_calibrated_cells=4,
                factor_independent_alpha_available=alpha,factor_full_rgb_alpha_factorial=fmt==12)

def factor_view(backgrounds,fmt,alpha_available):
    need(len(backgrounds)==2 and fmt in (10,12),"factor_background_population")
    for bg in backgrounds:
        need(set(bg)=={"clear","control","source","repeat","cells"} and len(bg["cells"])==4,"factor_background_population")
        measure(bg["clear"],bg["control"],bg["source"],bg["repeat"],bg["cells"][0],bg["cells"][3 if fmt==12 else 1])
        need(changed(bg["control"],bg["clear"]).any() and changed(bg["source"],bg["clear"]).any(),"source_draw_not_visible")
    need(changed(backgrounds[0]["clear"],backgrounds[1]["clear"]).all(),"factor_backgrounds_not_distinct")
    primary=backgrounds[0]
    diag=measure(primary["clear"],primary["control"],primary["source"],primary["repeat"],
                 primary["cells"][0],primary["cells"][3 if fmt==12 else 1])
    def presence(j):
        return changed(backgrounds[0]["cells"][j],backgrounds[0]["clear"]) | changed(backgrounds[1]["cells"][j],backgrounds[1]["clear"])
    src=changed(backgrounds[0]["source"],backgrounds[0]["clear"]) | changed(backgrounds[1]["source"],backgrounds[1]["clear"])
    ctrl=changed(backgrounds[0]["control"],backgrounds[0]["clear"]) | changed(backgrounds[1]["control"],backgrounds[1]["clear"])
    mask=[presence(j) for j in range(4)]
    def edge(i,j):
        shared=mask[i]&mask[j]&src
        rgb=changed(backgrounds[0]["cells"][i],backgrounds[0]["cells"][j],slice(0,3)) | changed(backgrounds[1]["cells"][i],backgrounds[1]["cells"][j],slice(0,3))
        return dict(contribution_difference=int((mask[i]^mask[j]).sum()),common_visible_rgb_difference=int((shared&rgb).sum()))
    edges={"rgb_at_low_alpha":edge(0,2),"rgb_at_high_alpha":edge(1,3),"alpha_at_red":edge(0,1),"alpha_at_green":edge(2,3)} if fmt==12 else {"rgb_opaque":edge(0,1)}
    if fmt==10 and alpha_available:edges["alpha_at_black"]=edge(2,3)
    return dict(diagonal=diag,edges=edges,cell_contribution=[int(x.sum()) for x in mask],
                source_contribution=int(src.sum()),control_contribution=int(ctrl.sum()))

PHASES=set("start environment guard scene_lifecycle selected_dependencies stage_original_consumer mesh_identity material_identity render complete".split())
CHECKPOINTS=set("""none lifecycle_old_create lifecycle_scene_switch lifecycle_new_create render_entry clone_source_reference
clone_alternative clone_material clone_verify render_control render_scene_setup render_mesh_camera render_light render_view_setup
capture_clear capture_control capture_source capture_low capture_high capture_factor capture_repeat factor_calibration render_forward_path render_final_identity complete""".split())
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
    n=spec["texture2d_count"];capture_count=48
    need(n==3 and spec["factor_slot"]==0 and spec["factor_format"] in (10,12),"factor_native_format")
    need(passed=={"native_texture2d":n,"material_links":1,"candidate_disk":1,"mesh_disk":1}
         and not failed,"consumer_prerequisites")
    need(c.get("scene_before_source_load") is True and type(c.get("old_order_alive")) is int
         and 0<=c["old_order_alive"]<=4 and c.get("new_order_alive")==4 and c.get("checkpoint")=="complete","scene_lifecycle")
    material=cfg["materials"][0]
    need(all(c.get(k) is True for k in ("shader_identity","shader_supported","mesh_identity","mesh_bytes_exact",
         "material_identity","material_unchanged","keywords_unchanged","exact_clone_slots"))
         and c["shader_passes"]==4 and c["shader_errors"]==0 and c["mutations"]==4
         and c["captures"]==capture_count==spec["capture_count"] and c["forward_views"]==3,"consumer_editor_gates")
    out["phase"]="factor_gpu_calibration"
    target=[s for s in material["slots"] if s["cls"]==28][spec["factor_slot"]]
    item=next(x for x in cfg["items"] if (x["guid"],x["file_id"])==(target["guid"],target["file_id"]))
    fmt=item["format"];need(fmt==spec["factor_format"]==c["factor_format"],"factor_native_format")
    cal=factor_calibration(item,c["factor_samples"]);out.update(cal,factor_native_format=fmt)
    out["phase"]="private_color_alpha_factor";views=[]
    for v in range(3):
        bgs=[]
        for bg in range(2):
            stem="view-%d-bg-%d-"%(v,bg)
            x={k:read(a.private/(stem+k+".f32")) for k in ("clear","control","source","repeat")}
            x["cells"]=[read(a.private/(stem+"factor-%d.f32"%j)) for j in range(4)]
            bgs.append(x)
        views.append(factor_view(bgs,fmt,cal["factor_independent_alpha_available"]))
    diagonal={k:sum(v["diagonal"][k] for v in views) for k in views[0]["diagonal"]}
    edges={k:{metric:sum(v["edges"][k][metric] for v in views) for metric in vals}
           for k,vals in views[0]["edges"].items()}
    alpha=sum(v["contribution_difference"] for k,v in edges.items() if k.startswith("alpha_"))
    rgb=sum(v["contribution_difference"] for k,v in edges.items() if k.startswith("rgb_"))
    classification=("both_rgb_and_alpha" if rgb and alpha else "alpha_only" if alpha else "rgb_only" if rgb else "neither")
    if not cal["factor_independent_alpha_available"]:classification="rgb_observed_alpha_unavailable" if rgb else "alpha_unavailable_no_rgb_contribution_difference"
    reproduced=(diagonal["coverage_difference"]==diagonal["source_visible"]==diagonal["control_visible"]==9610
                and diagonal["common_visible"]==diagonal["source_color_influence"]==0)
    out.update(prior_diagonal_observation=diagonal,prior_aggregate_shape_reproduced=reproduced,
               factor_edges=edges,factor_contribution_classification=classification,
               factor_cell_contribution=[sum(v["cell_contribution"][i] for v in views) for i in range(4)],
               factor_alpha_edge_contribution_differences=alpha,factor_rgb_edge_contribution_differences=rgb,
               factor_source_repeat_exact_views=6,factor_backgrounds=2,selected_material_graph_exposure=material["graph_count"],
               prior_selection_rule_shape_matched=True,cross_export_identity_hash_verified=False,
               distinct_original_mesh_source_geometry_exact=True,selected_original_mesh_drawn=True,
               color_target_contribution_only=True,fragment_discard_verified=False,depth_write_verified=False,
               original_shader_full_equivalence_verified=False,engine_runtime_route_identity_verified=False,
               normal_vector_equivalence_verified=False,source_paired_routes=33,source_vertex_only_routes_unresolved=8)
    need(reproduced,"prior_coverage_observation_not_reproduced")
    need(alpha+rgb>0,"factor_no_contribution_difference")
    out.update(status=FACTOR_STATUS,phase="complete",selected_native_slot_factor_observed=True)

SAFE=set("""previous_native_actual previous_paired_shader_actual prior_selected_consumer_actual prior_distinct_consumer_actual prior_distinct_selection_shape factor_native_format factor_calibration_population factor_calibration_level factor_calibration_sample factor_calibration_rgb factor_calibration_alpha factor_bc1_alpha_not_uniform factor_background_population factor_backgrounds_not_distinct prior_coverage_observation_not_reproduced factor_no_contribution_difference distinct_graph_unavailable distinct_mesh_parity_unavailable distinct_identity distinct_native_dependencies distinct_mesh_trace_alias disposable_scope selected_material_identity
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
    return 0 if out["status"] in ("PREPARED_ONLY",FACTOR_STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
