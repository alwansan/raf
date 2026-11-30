"""First actual original MeshRenderer consumer in its imported original scene.
Select one stable non-array representative; keep all raw inputs/IDs private.
Not full scene dependency closure, not game runtime, no production changes."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import shutil
import numpy as np
from tools.gt_top_engine_native_batch import audit as batch
from tools.gt_top_engine_native_cohort import audit as native
from tools.gt_top_engine_native_consumer import audit as consumer
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_engine_export_transaction import audit as tx
from tools.gt_top_resource_closure import probe as resources
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,vec,qnorm
need=native.need
digest=native.digest
dump=native.dump
HERE=Path(__file__).parent
STATUS="OBSERVED_ORIGINAL_SCENE_RENDERER_NATIVE_CONSUMER"
STABLE_ORDINALS=(6,7,9,11)
LABELS=("clear","source","repeat","control","restored")
VIEWS=2

def history():
    light=json.loads(Path("clients/GT/sessions/20261128-original-light-hierarchy/actual-46405847107.json").read_text())
    need(light["run"]==46405847107 and light["head"]=="dadf36ee6d8773e8b6f4c29331c25d2ea4802e41"
         and light["status"]=="OBSERVED_SOURCE_LIGHT_SHADOW_RECEIVER_EFFECT" and light["source_shadow_effect_views"]==2
         and light["captures"]==20 and light["original_scene_meta_unchanged"] is True,"prior_original_light_draw")
    q=json.loads((consumer.SESSION/"actual-46394814608.json").read_text())
    need(q["status"]==batch.STATUS and q["actual_draw_cases_verified"]==7
         and all(q["cases"][i]["completed"] is True and q["cases"][i]["array_linked"] is False for i in STABLE_ORDINALS),"prior_stable_batch")
    return q

def matrix(d):
    p=np.array(vec(d["m_LocalPosition"],("x","y","z")),dtype=np.float64)
    scale=np.array(vec(d["m_LocalScale"],("x","y","z")),dtype=np.float64)
    x,y,z,w=qnorm(vec(d["m_LocalRotation"],("x","y","z","w")))
    m=np.eye(4,dtype=np.float64)
    m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                      [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                      [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*scale
    m[:3,3]=p
    need(np.isfinite(m).all(),"world_matrix_nonfinite")
    return m

def world(chain):
    need(1<=len(chain)<=256 and all(row[0] is True for row in chain),"source_hierarchy_inactive")
    m=np.eye(4)
    for _,_,d in reversed(chain):m=m@matrix(d)
    need(np.isfinite(m).all() and abs(np.linalg.det(m[:3,:3]))>1e-12,"source_world_degenerate")
    return m.reshape(-1).tolist()

def source_context(g,rid):
    d=g.body(rid)
    enabled,_=flag(d.get("m_Enabled"));need(enabled is True,"source_renderer_disabled")
    owner=local(d["m_GameObject"],g.table,{("GameObject",1)})
    need(rid in g.ids(owner),"renderer_owner_reciprocity")
    t=g.transform_for(owner);chain=g.chain(t,owner)
    layer=g.body(owner).get("m_Layer")
    need(type(layer) is int and 0<=layer<=31,"source_layer_schema")
    return dict(layer=layer,world=world(chain),chain_depth=len(chain),source_active=True)

SOURCE_REJECTIONS={"scene_identity_split","source_renderer_disabled","renderer_owner_reciprocity",
                   "source_layer_schema","source_hierarchy_inactive","source_world_degenerate"}
CANDIDATE_REJECTIONS={"scene_extent","scene_owner_identity","mesh_extent","stream_not_prepared",
                      "mesh_descriptor","geometry_drift","mesh_trace_alias"}
ACTIVE_CHECK_BUDGET=64

def active_population(good,scope,context):
    """Census exact joined graphs for stable materials BEFORE the expensive mesh budget.
    scope maps material key to (prior ordinal, expected graph count, prior mesh key).
    All keys and contexts remain private. Only bounded aggregate counts leave stage.
    """
    need(0<len(good)<=855 and 0<len(scope)<=len(STABLE_ORDINALS),"active_population_budget")
    counts=Counter();rejected=Counter();rows=[];prior_pairs=0
    for rkey,(_,keys) in sorted(good.items()):
        rk,fk,mk,xk=keys
        if mk not in scope:continue
        ordinal,_,old_mesh=scope[mk]
        counts[mk]+=1
        prior_pairs+=int(xk==old_mesh)
        try:
            need(rk[0]==fk[0],"scene_identity_split")
            ctx=context(rkey)
            need(ctx["source_active"] is True,"source_hierarchy_inactive")
        except Exception as e:
            code=str(e)
            rejected[code if code in SOURCE_REJECTIONS else "source_or_scene_unavailable"]+=1
            continue
        rows.append((ordinal,rkey,keys,ctx))
    expected={mk:row[1] for mk,row in scope.items()}
    need(counts==expected and sum(counts.values())==len(rows)+sum(rejected.values()),
         "active_population_coverage")
    rows.sort(key=lambda row:(row[0],row[1]))
    return rows,dict(selection_exact_graph_population=len(good),
                     selection_stable_materials=len(scope),
                     selection_stable_material_graphs=sum(counts.values()),
                     selection_prior_mesh_pair_graphs=prior_pairs,
                     selection_hierarchy_scanned=sum(counts.values()),
                     selection_source_active=len(rows),
                     selection_source_rejections=dict(rejected),
                     selection_coverage_complete=True)

def pick(a,cfg,spec,prior,out):
    import UnityPy
    from tools.gt_top_engine_cohort_payload.audit import FrozenSource
    plan=json.loads(a.plan.read_text());sk=tuple(plan["shader"])
    w,r=[json.loads(p.read_text()) for p in (a.w1,a.renderer_trace)]
    mt=graph.trace_map(w,{21,48});rt=graph.trace_map(r,{23,33,43})
    candidates,_=graph.source_candidates(a.original,sk,mt,rt)
    good,_,_=tx.exact_graphs(a.project,candidates,cfg["shader"]["guid"])
    scope={};cache={}
    for ordinal in STABLE_ORDINALS:
        c=spec["cases"][ordinal];m=cfg["materials"][ordinal];p=prior["cases"][ordinal]
        need(c["case_index"]==ordinal and c["graph_count"]==p["graph_exposure"]
             and m["graph_count"]==c["graph_count"] and not c["array_linked"],"prior_case_shape")
        mk=batch.key(m);need(mk not in scope,"prior_case_shape")
        scope[mk]=(ordinal,p["graph_exposure"],batch.key(c["mesh"]))
    need(sum(x[1] for x in scope.values())==72,"active_population_coverage")
    def context(rkey):
        scene_name,rid=rkey
        if scene_name not in cache:
            f=UnityPy.load(str(a.original/"Raft_Data"/scene_name)).file
            cache[scene_name]=Graph(list(f.objects.values()))
        return source_context(cache[scene_name],rid)
    out.update(selection_coverage_complete=False,selection_active_check_budget=ACTIVE_CHECK_BUDGET,
               selection_attempts=0,selection_rejections={},selection_budget_exhausted=False)
    active,counts=active_population(good,scope,context);out.update(counts)
    cache.clear()
    if not active:return None
    wanted={row[2][3] for row in active[:ACTIVE_CHECK_BUDGET]}
    rev={}
    for k,p in rt.items():
        if k[0]!=43 or (p[1],p[0]) not in wanted:continue
        dest=graph.native_key(p);need(dest not in rev,"mesh_trace_alias");rev[dest]=k[1:]
    need(set(rev)==wanted,"mesh_trace_alias")
    source=FrozenSource(a)
    rejects=Counter()
    for ordinal,_,keys,ctx in active[:ACTIVE_CHECK_BUDGET]:
        rk,fk,mk,xk=keys
        c=spec["cases"][ordinal];m=cfg["materials"][ordinal]
        out["selection_attempts"]+=1
        try:
            idx=resources.file_index(a.project,{rk[0],xk[0]});path=idx[rk[0]][0]
            meta=path.with_name(path.name+".meta")
            need(path.suffix==".unity" and 0<path.stat().st_size<=128*1024*1024
                 and 0<meta.stat().st_size<=256*1024,"scene_extent")
            actual=graph.actual_docs(a.project,{rk[0]:{rk[1],fk[1]}})
            rd=actual[rk][1];fd=actual[fk][1]
            owner=graph.actual_key(rd["m_GameObject"],rk[0])
            need(owner==graph.actual_key(fd["m_GameObject"],fk[0]) and owner[0]==rk[0],"scene_owner_identity")
            # Fresh geometry proof even when the earlier representative mesh matches.
            # Use a new private blob name, never overwrite any of the 12 old cases.
            row=batch.mesh_blob(a,source,idx,rev,xk,len(spec["cases"]))
            out["selection_previous_mesh_reused"]=xk==batch.key(c["mesh"])
            out["selection_rejections"]=dict(rejects)
            return (ordinal,dict(c,**row),m,path,meta,rk,fk,owner,ctx)
        except Exception as e:
            code=str(e);rejects[code if code in CANDIDATE_REJECTIONS else "source_or_export_mesh_unavailable"]+=1
    out.update(selection_rejections=dict(rejects),
               selection_budget_exhausted=len(active)>ACTIVE_CHECK_BUDGET)
    return None

def stage(a,out):
    prior=history()
    out["phase"]="same_export_rejoin"
    st={};batch.stage(a,st)
    need(st["status"]=="PREPARED_ONLY" and st["selected_materials"]==12 and st["selected_texture2d"]==36
         and st["mapped_graph_exposure"]==535,"prior_batch_shape")
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"batch.json").read_text())
    out["phase"]="select_original_active_renderer"
    selected=pick(a,cfg,spec,prior,out)
    need(selected is not None,"active_candidate_budget_exhausted" if out["selection_budget_exhausted"]
         else "active_original_renderer_unavailable")
    ordinal,c,m,path,meta,rk,fk,owner,ctx=selected
    raw=path.read_bytes();mr=meta.read_bytes()
    scene=dict(asset_path="Assets/GTOriginalScene.unity",blob="original-scene.bytes",meta_blob="original-scene.meta.bytes",
               guid=rk[0],file_id=0,sha256=digest(raw),meta_sha256=digest(mr))
    (a.private/scene["blob"]).write_bytes(raw);(a.private/scene["meta_blob"]).write_bytes(mr)
    deps={(s["guid"],s["file_id"],s["target_path"]) for s in m["slots"] if s["cls"]==28}
    items=[x for x in cfg["items"] if (x["guid"],x["file_id"],x["asset_path"]) in deps]
    need(1<=len(items)==len(deps)<=6 and all(s["cls"] in (0,28) for s in m["slots"]),"native_dependencies")
    keep={x["label"] for x in items}
    for x in cfg["items"]:
        if x["label"] not in keep:(a.private/x["raw_file"]).unlink()
    for x in cfg["materials"]:
        if x["label"]!=m["label"]:
            for k in ("blob","meta_blob","original_blob"):(a.private/x[k]).unlink()
    for x in spec["cases"]:
        for k in ("blob","meta_blob"):(a.private/x["mesh"][k]).unlink()
    (a.private/cfg["array"]["raw_file"]).unlink()
    cfg["items"]=items;cfg["materials"]=[m];cfg["array"]=None
    c=dict(c,case_index=0)
    spec.update(cases=[c],texture_count=len(items),planned_captures=VIEWS*len(LABELS),
                original_scene=scene,renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),
                source_layer=ctx["layer"],source_world=ctx["world"],source_saved_keywords=c["source_saved_keywords"])
    dump(a.private/"input.json",cfg);dump(a.private/"batch.json",spec)
    p=a.unity_project/"Assets/Editor/BatchConsumerValidation.cs";need(p.is_file(),"editor_source")
    p.unlink();shutil.copyfile(HERE/"OriginalSceneDraw.cs",a.unity_project/"Assets/Editor/OriginalSceneDraw.cs")
    out.update(status="PREPARED_ONLY",phase="complete",selected_previous_case_ordinal=ordinal,
               selected_materials=1,selected_meshes=1,selected_original_renderers=1,selected_texture2d=len(items),
               source_chain_depth=ctx["chain_depth"],selected_material_graph_exposure=c["graph_count"],
               source_world_matrix_prepared=True,source_paired_routes=33,source_vertex_only_routes_unresolved=8,
               prior_stable_selection_shape_matched=True,full_scene_provider_closure_proven=False,
               planned_captures=spec["planned_captures"],original_game_runtime_verified=False)

def frame_metrics(frames):
    need(set(frames)==set(LABELS),"frame_labels")
    q=batch.pixels(*(frames[k] for k in ("clear","control","source","repeat")))
    need(np.array_equal(frames["source"],frames["restored"]),"restored_pixel_drift")
    need(q["source_contribution"]>0 and q["overlap"]>0,"source_invisible")
    return q

def verify(a,out):
    out["phase"]="receipt"
    state=native.base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","receipt_readiness")
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"batch.json").read_text())
    r=json.loads((a.private/"receipt.json").read_text());c=json.loads((a.private/"original-scene-receipt.json").read_text())
    need(cfg["run_id"]==spec["run_id"]==r["run_id"]==c["run_id"]==a.run_id and r["private_guard"] is True
         and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear","run_identity")
    phases={"start","environment","guard","native_dependencies","stage","scene_open","identity","isolate","draw","restore","complete"}
    out["editor_phase"]=c["phase"] if c["phase"] in phases else "unobserved"
    if c.get("failure_category") in consumer.FAILURE_TYPES:out["editor_failure_category"]=c["failure_category"]
    for k in ("captures","forward_views","isolated_renderers","isolated_lights","isolated_other"):
        need(type(c[k]) is int and 0<=c[k]<=500000,"receipt_count");out[k]=c[k]
    flags=("scene_identity","renderer_identity","filter_identity","owner_identity","world_exact","layer_exact",
           "source_active","mesh_identity","mesh_bytes_exact","material_identity","initial_keywords_exact",
           "source_links_unassigned","runtime_keywords_unchanged","source_scene_disk_exact","component_restored",
           "isolation_restored","shader_identity","shader_supported","control_supported")
    out.update({k:c.get(k) is True for k in flags})
    passed=Counter();failed=Counter()
    def check(label,fn):
        try:fn();passed[label]+=1
        except Exception:failed[label]+=1
    out["phase"]="native_prerequisites"
    for item,tr in zip(cfg["items"],r["textures"]):check("native_texture2d",lambda: native.verify_texture(a.unity_project,a.private,item,tr))
    for row in (spec["candidate"],spec["cases"][0]["mesh"],spec["original_scene"]):check("disk_identity",lambda: batch.diskcheck(a,row))
    m=cfg["materials"][0];n=len(cfg["items"])
    def matcheck():
        exp=Counter(native=n,runtime_expected=n)
        if n<6:exp["null"]=6-n
        need(native.verify_material(a.unity_project,a.private,m,r["materials"][0])==exp,"material_runtime_links")
    check("material_links",matcheck)
    out.update(prerequisite_checks_passed=dict(passed),prerequisite_checks_failed=dict(failed))
    out["phase"]="pixels";views=[]
    for v in range(VIEWS):
        paths={k:a.private/("original-view-%d-%s.f32"%(v,k)) for k in LABELS}
        if all(p.is_file() for p in paths.values()):
            try:views.append(dict(view=v,**frame_metrics({k:consumer.read(p) for k,p in paths.items()})))
            except Exception:pass
    out.update(views=views,actual_pixel_observation_views=len(views),actual_original_renderer_draws=c["forward_views"] if c["source_links_unassigned"] and c["renderer_identity"] else 0,
               strict_original_renderer_accepted=False,full_scene_provider_closure_proven=False,
               original_shader_full_equivalence_verified=False,engine_runtime_route_identity_verified=False,
               original_game_runtime_verified=False,white_mesh_repair_verified=False)
    need(a.exit_code==0 and r["status"]=="OBSERVED" and c["phase"]=="complete" and all(out[k] for k in flags)
         and c["shader_passes"]==4 and c["shader_errors"]==0 and c["captures"]==10 and c["forward_views"]==2,"editor_completion")
    need(not failed and passed=={"native_texture2d":n,"disk_identity":3,"material_links":1},"native_prerequisite_gate")
    need(len(views)==VIEWS and sum(v["chromatic"] for v in views)>0,"original_renderer_color_observation")
    out.update(status=STATUS,phase="complete",strict_original_renderer_accepted=True,actual_original_renderer_components=1,
               source_paired_routes=33,source_vertex_only_routes_unresolved=8,synthetic_camera_and_light=True,
               original_material_binding_not_reassigned_for_baseline=True,source_scene_and_meta_unchanged=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","resource-plan","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k in ("unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,white_mesh_repair_verified=False,production_admission_blocked=True,
             original_identifiers_exported=False,original_pixels_or_payloads_exported=False)
    safe={"prior_original_light_draw","prior_stable_batch","prior_batch_shape","prior_case_shape","active_population_budget","active_population_coverage","mesh_trace_alias","active_candidate_budget_exhausted","active_original_renderer_unavailable","native_dependencies","editor_source","receipt_readiness","run_identity","receipt_count","editor_completion","native_prerequisite_gate","original_renderer_color_observation"}
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else native.reason(e))
    dump(a.out,out);print("GT_ORIGINAL_SCENE_DRAW "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
