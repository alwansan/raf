"""Source/actual-export renderer admission for the 583 proven saved slots.

Read-only census inside the exact B46 replay. No original identifiers or
payload in safe output. No dummy shader restoration, fabricated renderer,
new provider acquisition, Unity or device verdict.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import android_material_binding as binding
from tools.white_mesh_batch import inline_array_meta_repair as repair
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_top_original_renderer import probe as graph
from tools.gt_original_light_hierarchy.audit import Graph,kind,local
from tools.gt_shader_fanout import audit as fanout
from scripts.b21_scene_lightmap_links import PIN,verify_source
from scripts import gt_verify_original_mesh_export as geo
from scripts import verify_exported_material_texture_links as reg

RECEIPT=Path("clients/WHITE_MESH/actual-47196678253.json")
PASS="OBSERVED_WM01_ORIGINAL_RENDERER_SOURCE_EXPORT_CENSUS"
SAFE=set(binding.SAFE)|{"actual_binding_receipt","renderer_instance","renderer_trace_scope",
    "material_census_drift","renderer_population","source_renderer_schema","source_material_identity"}
MAX_MESHES=16
MAX_MESH_BYTES=64*1024**2

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    binding.history()
    r=json.loads(RECEIPT.read_text());s=r["stage"];v=r["verify"];o=v["actual_saved_slot_observations"]
    need(r["run"]==47196678253 and r["job"]==144576612630
         and r["head"]=="6030e56161832bb252651864c5fd963e3834f717"
         and r["conclusion"]=="success" and r["cleanup_success"]
         and s["staged_material_objects"]==192 and s["staged_materials_with_source_proven_export_shader"]==178
         and s["staged_exact_material_slots"]==583
         and v["saved_material_source_binding_aba_verified"] is True
         and o["A"]["null_reference"]==o["A2"]["null_reference"]==583
         and o["B"]["exact_reference"]==o["B"]["uv_exact"]==583
         and o["B"]["api_exact"]==o["B"]["api_uv_exact"]==542
         and v["original_material_and_shader_bytes_unchanged"] is True
         and v["selected_textures_removed_after"] is True
         and v["original_game_runtime_verified"] is False,"actual_binding_receipt")

def export_key(ptr):
    f,g,t=ptr
    if not f or g==reg.ZERO or int(t) not in (2,3):raise ValueError("renderer_trace_scope")
    return g,f

def shader_reason(src,mrow,path,fid,shaders,targets):
    p=binding.shader_pointer(None,path,fid)
    if p is None:return "export_shader_pointer_unparsed"
    if not p[0]:return "export_shader_null"
    if p[1] in reg.BUILTIN:return "export_shader_builtin"
    if p[2] not in (2,3):return "export_shader_non_external"
    if p[1] not in targets:return "export_shader_target_missing"
    rs=shaders.get(p,[])
    if len(rs)!=1:return "export_shader_trace_not_unique"
    target,meta,folder=targets[p[1]]
    if folder or target.suffix.lower()!=".shader" or not rs[0]["exportable"]:
        return "export_shader_target_not_admitted"
    try:
        owner,pid=old.row_source(mrow);t=src.obj((owner,pid),"Material").read_typetree()
        k=src.resolve(owner,t["m_Shader"])
        if k is None:return "source_shader_null"
        if k!=old.row_source(rs[0]):return "source_shader_export_identity_mismatch"
        if reg.meta_identity(meta)!=(p[1],False):return "export_shader_meta_identity_mismatch"
    except Exception:return "source_shader_link_unproved"
    return "source_linked_export_shader"

def material_scope(a,out,src,w,tx,tex,candidates,ix):
    # Reuse only the proven original material/slot selection; discard private
    # staged copies at the end. No Unity run in this diagnostic.
    binding.stage_binding(a,out,src,w,tx,tex,candidates,ix)
    cfg=json.loads((a.private/"binding.json").read_text())
    _,_,_,matrows=large.indexes(a)
    _,targets,_,_=repair.scan(a.project)
    shaders=defaultdict(list)
    for tr in w["objects"]:
        if tr["class_id"]==48:shaders[old.row_pointer(tr)].append(tr)
    per=Counter(x["material_index"] for x in cfg["slots"])
    scope={};reason_mats=Counter();reason_slots=Counter()
    for m in cfg["materials"]:
        rows=matrows[(m["file_id"],m["guid"])]
        need(len(rows)==1,"source_material_identity")
        key=old.row_source(rows[0]);need(key not in scope,"source_material_identity")
        reason=shader_reason(src,rows[0],a.project/m["path"],m["file_id"],shaders,targets)
        need((reason=="source_linked_export_shader")==bool(m["shader_path"]),"material_census_drift")
        scope[key]=(m,per[m["index"]],reason)
        reason_mats[reason]+=1;reason_slots[reason]+=per[m["index"]]
    need(len(scope)==192 and sum(reason_slots.values())==583
         and reason_mats["source_linked_export_shader"]==178
         and reason_slots["source_linked_export_shader"]==542,"material_census_drift")
    out.update(shader_link_reason_material_counts=dict(reason_mats),shader_link_reason_slot_counts=dict(reason_slots),
               shader_link_unproved_materials=14,shader_link_unproved_slots=41)
    return scope,targets

def source_candidates(a,out,src,scope,trace):
    counts=Counter();states=Counter();used=set();active_mats=set();candidates=[];missing_types=Counter()
    for scene,pin in sorted(PIN.items()):
        verify_source(a.original/"Raft_Data"/scene,pin)
        f=src.file(scene);g=Graph(list(f.objects.values()))
        for rid,obj in g.table.items():
            if kind(obj)!=("MeshRenderer",23):continue
            counts["scanned_mesh_renderers"]+=1
            d=g.body(rid);ps=d.get("m_Materials")
            need(type(ps) is list,"source_renderer_schema")
            keys=[src.resolve(scene,p) for p in ps]
            hits=[m for m in keys if m in scope]
            if not hits:continue
            counts["matching_mesh_renderers"]+=1
            counts["matching_material_slots"]+=len(hits);used.update(hits)
            state,owner=active.context(g,rid);states[state]+=1
            if state!="active":continue
            active_mats.update(hits)
            counts["active_matching_material_slots"]+=len(hits)
            if len(keys)!=1:
                counts["active_multi_material_renderers"]+=1;continue
            m=hits[0]
            try:
                fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
                need(len(fs)==1,"source_renderer_schema")
                fd=g.body(fs[0])
                need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==owner,"source_renderer_schema")
                mesh=src.resolve(scene,fd["m_Mesh"])
                need(mesh is not None,"source_renderer_schema")
                ks=((23,scene,rid),(33,scene,fs[0]),(43,*mesh))
            except Exception:
                counts["source_mesh_graph_unproved"]+=1;continue
            counts["active_single_material_mesh_graphs"]+=1
            missing=[k[0] for k in ks if k not in trace]
            if missing:
                missing_types.update(map(str,missing));counts["missing_renderer_trace"]+=1;continue
            try:rk,fk,xk=[export_key(trace[k]) for k in ks]
            except ValueError:
                counts["unadmitted_renderer_trace"]+=1;continue
            me=scope[m][0];mk=(me["guid"],me["file_id"])
            candidates.append(dict(rk=rk,fk=fk,xk=xk,mk=mk,mesh=mesh,material=m,
                                   shader=(me["shader_guid"],me["shader_file_id"]) if me["shader_path"] else None,
                                   slots=scope[m][1],source_state=state))
    out.update(source_scene_count=len(PIN),source_renderer_counts=dict(counts),
               source_renderer_activity_counts=dict(states),source_materials_used_by_mesh_renderers=len(used),
               source_materials_used_by_active_mesh_renderers=len(active_mats),
               missing_trace_class_counts=dict(missing_types),source_trace_join_candidates=len(candidates))
    return candidates

def geometry(a,src,mesh,path,fid):
    if not (a.original/"Raft_Data"/mesh[0]).is_file():return "mesh_owner_unstaged"
    if path.stat().st_size>MAX_MESH_BYTES:return "mesh_export_file_over_budget"
    try:
        t=src.obj(mesh,"Mesh").read_typetree()
        name,offset,size=geo.source_stream_descriptor(t["m_StreamData"])
        if size>MAX_MESH_BYTES:return "mesh_source_extent_over_budget"
        if size and not (a.original/"Raft_Data"/name).is_file():return "mesh_stream_unstaged"
        expected=geo.source_geometry(t,a.original/"Raft_Data",src.records,set())
        actual=geo.export_geometry(path,fid)
        diff,zeros=geo.compare_geometry(expected,actual)
        if diff:return "mesh_geometry_mismatch"
        if expected["vertex_count"]<=0 or expected["vertex_buffer"][0]<=0 or expected["index_buffer"][0]<=0:
            return "mesh_geometry_empty"
        return "mesh_geometry_exact"
    except Exception:return "mesh_geometry_unproved"

def verify_graphs(a,out,src,candidates,targets):
    wanted=defaultdict(set)
    for c in candidates:
        for k in ("rk","fk","xk","mk"):wanted[c[k][0]].add(c[k][1])
    docs=graph.actual_docs(a.project,wanted) if wanted else {}
    counts=Counter();mesh_counts=Counter();cache={};eligible=set();matched_mats=set()
    for c in candidates:
        rk,fk,xk,mk=[c[k] for k in ("rk","fk","xk","mk")]
        try:
            need(all(k in docs and docs[k][0]==cls for k,cls in ((rk,23),(fk,33),(mk,21),(xk,43))),"renderer_population")
            r=docs[rk][1];f=docs[fk][1];m=docs[mk][1]
            need(rk[0]==fk[0] and len(r["m_Materials"])==1
                 and graph.actual_key(r["m_Materials"][0],rk[0])==mk
                 and graph.actual_key(r["m_GameObject"],rk[0])==graph.actual_key(f["m_GameObject"],fk[0])
                 and graph.actual_key(f["m_Mesh"],fk[0])==xk,"renderer_population")
        except Exception:
            counts["actual_renderer_graph_unproved"]+=1;continue
        counts["actual_renderer_graph_exact"]+=1;matched_mats.add(c["material"])
        if c["shader"] is None:
            counts["actual_graph_shader_unproved"]+=1;continue
        try:
            need(graph.actual_key(m["m_Shader"],mk[0])==c["shader"],"renderer_population")
            source=src.obj(c["material"],"Material").read_typetree()
            need(graph.keywords(source)==graph.keywords(m),"renderer_population")
        except Exception:
            counts["actual_shader_or_keyword_unproved"]+=1;continue
        counts["actual_graph_shader_keywords_exact"]+=1
        key=(c["mesh"],xk)
        if key not in cache:
            if len(cache)>=MAX_MESHES:
                counts["geometry_probe_budget_skipped"]+=1;continue
            if xk[0] not in targets or targets[xk[0]][2]:cache[key]="mesh_target_missing"
            else:cache[key]=geometry(a,src,c["mesh"],targets[xk[0]][0],xk[1])
            mesh_counts[cache[key]]+=1
        counts["renderer_"+cache[key]]+=1
        if cache[key]=="mesh_geometry_exact":eligible.add(c["material"])
    out.update(actual_renderer_graph_counts=dict(counts),actual_mesh_geometry_counts=dict(mesh_counts),
               actual_distinct_meshes_probed=len(cache),actual_materials_with_exact_renderer_graph=len(matched_mats),
               actual_materials_with_exact_graph_shader_keywords_geometry=len(eligible),
               candidate_original_scene_draw_graphs=counts["renderer_mesh_geometry_exact"])

def observe(a,out,src,w,tx,tex,candidates,ix):
    scope,targets=material_scope(a,out,src,w,tx,tex,candidates,ix)
    t=old.load(a.renderer_trace)
    need(t.get("schema_version")==1 and t.get("export_instance")==w["export_instance"]
         and type(t.get("objects")) is list and bool(t["objects"]),"renderer_instance")
    need(all(row["class_id"] in (23,33,43) for row in t["objects"]),"renderer_trace_scope")
    trace=graph.trace_map(t,{23,33,43})
    out["renderer_trace_same_export_instance"]=True
    out["renderer_trace_class_counts"]=dict(Counter(str(k[0]) for k in trace))
    rows=source_candidates(a,out,src,scope,trace)
    verify_graphs(a,out,src,rows,targets)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",unity_executed=False,android_device=False,
             original_game_runtime_verified=False,original_renderer_draw_verified=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,guard_relaxed=False)
    try:
        history()
        with (a.out.parent/"wm01-renderer-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            repair.verify(a,out,on_admitted=observe)
        need(out["full_b46_after_pass"] and out["source_bytes_reverified"] and out["exact_export_rollback"],"renderer_population")
        out.update(status=PASS,phase="complete",renderer_source_export_census_complete=True)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_RENDERER_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
