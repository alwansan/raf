"""Private WM01 D multi-material dependency admission census.

No new providers are acquired here, no shader is installed, no Unity draw.
Report only anonymous counters; distinguish exact saved bindings, source
payload availability, typed export targets, shader identity, and actual
content evidence. The unrelated two materials must not be replaced by dummy
or dropped to isolate the recovered material.
"""
import argparse,contextlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_five_materials as d
from tools.white_mesh_batch import active_scene_native_mip as native
from tools.white_mesh_batch import d_draw_slot_contract as contract

old,probe,graph,bundle=d.old,d.probe,d.graph,d.bundle
need=d.need
HISTORY=Path("clients/WHITE_MESH/actual-47242984990.json")
STATUS="OBSERVED_WM01_D_MULTI_DEPENDENCY_CENSUS"
SAFE=set(d.SAFE)|{"multi_native_history","multi_population","multi_plan","multi_graph","multi_material_document","multi_inventory","multi_slot_accounting","multi_source_material"}
def history():
    native.history()
    h=old.load(HISTORY);n=h["native_verify"];s=h["native_stage"]
    need(h["run"]==47242984990 and h["job"]==144738085692 and h["head"]=="18fb652410b7f390c920a005181b94c09af7707c"
         and h["conclusion"]=="success" and n["status"]==native.PASS and n["native_saved_assets_exact"]==12
         and n["native_gpu_levels"]==134 and n["native_gpu_sample_points"]==6524 and n["native_gpu_mismatch_channels"]==0
         and n["calibration_mismatch_channels"]==0 and n["native_cleanup_exact_count"]==12
         and n["native_assets_removed"] and n["material_native_rebinding_verified"] is False
         and s["source_raw_bytes"]==17476520 and h["D_verify"]["same_run_distinct_android_bundle_admission_verified"],"multi_native_history")
def partition(rows,targets):
    q=[x for x in rows if len(x["material_refs"])!=1]
    need(len(rows)==5 and len(q)==1,"multi_population")
    q=q[0];refs=[None if x is None else tuple(x) for x in q["material_refs"]]
    slot=q["material_slot"]
    need(type(slot) is int and len(refs)==3 and 0<=slot<3 and None not in refs and len(set(refs))==3
         and refs[slot]==tuple(q["material"]) and refs[slot] in targets and
         sum(x in targets for x in refs)==1,"multi_population")
    return q,refs,slot

def slot_status(source,export):
    """Source null is not interchangeable with unresolved export pointers."""
    (f,p),uv=source;ep,eu=export
    if uv is None or eu is None or len(uv)!=4 or len(eu)!=4 or not all(math.isfinite(x) for x in (*uv,*eu)) or any(abs(x-y)>1e-6 for x,y in zip(uv,eu)):
        return "uv_drift"
    if p==0:
        return "null_exact" if f==0 and ep==(0,d.reg.ZERO,0) else "null_drift"
    return "nonnull_candidate" if ep[0]!=0 else "nonnull_export_missing"

def source_shader(src,owner,original,actual,mk,w,a):
    try:
        key=src.resolve(owner,original["m_Shader"])
        if key is None:return "source_shader_null"
        rows=[r for r in w["objects"] if r["class_id"]==48 and r["exportable"] and old.row_source(r)==key]
        if len(rows)!=1:return "source_shader_trace_missing_or_ambiguous"
        ek=d.census.export_key(old.row_pointer(rows[0]))
        if graph.actual_key(actual["m_Shader"],mk[0])!=ek:return "source_shader_pointer_drift"
        ix=probe.file_index(a.project,{ek[0]})
        if ek[0] not in ix:return "shader_physical_target_missing"
        path,meta=ix[ek[0]]
        if path.suffix.lower()!=".shader":return "shader_storage_unadmitted"
        src.obj(key,"Shader")
        if "DummyShaderTextExporter" in path.read_text():return "source_linked_dummy_shader"
        return "source_linked_non_dummy_shader_content_unproved"
    except Exception:return "shader_identity_unproved"

def texture_stage(src,key):
    rel="Raft_Data/"+key[0]
    if rel not in src.records:return "source_owner_not_manifested",None
    if not (src.a.original/rel).is_file():return "source_owner_not_staged",rel
    try:
        obj=src.file(key[0]).objects[key[1]]
        if obj.type.value!=28:return "source_texture_class_"+str(int(obj.type.value)),None
        t=obj.read_typetree(check_read=False);sd=t.get("m_StreamData")
        if not sd or not sd.get("size"):return "source_inline_texture",None
        n=d.prestage.stream_name(sd.get("path"),sd.get("offset"),sd.get("size"))
        if n is None:return "source_stream_descriptor_unproved",None
        rel="Raft_Data/"+n;rec=src.records.get(rel)
        if rec is None or sd["offset"]+sd["size"]>rec[1]:return "source_stream_descriptor_unproved",None
        if not (src.a.original/rel).is_file():return "source_stream_not_staged",rel
        return "source_stream_staged",None
    except Exception:return "source_texture_descriptor_unproved",None

def run(a,out):
    history();p=old.load(a.private/"d-plan.json");c=old.load(a.bundle_private/"wm01-stage.json")
    src=d.candidate.Frozen(a);before=d.large.stage_inventory(a,src);assets=d.batch.inventory.inventory(a.project)
    need(p["run_id"]==c["run_id"]==a.run_id and p["candidate_sha"]==c["shader_sha"]==d.imp.digest(a.bundle_private/"candidate.shader") and before==dict(p["before"],**p["additions"]),"multi_plan")
    targets={tuple(k) for k in p["materials"]};q,refs,slot=partition(p["selected"],targets)
    need(d.source_graph(src,q)==refs,"multi_graph")
    w,ptr,guid,mats=d.large.indexes(a);t=old.load(a.renderer_trace)
    need(t["schema_version"]==1 and t["export_instance"]==w["export_instance"]!=p["c_instance"],"multi_plan")
    rkeys={(23,x["scene"],x["renderer"]) for x in p["selected"]}
    rkeys.update(((33,q["scene"],q["filter"]),(43,*q["mesh"])))
    rt=d.selected_trace(t,rkeys,w1=False,out=out,label="multi_renderer_trace")
    mt=d.selected_trace(w,{(21,*k) for k in refs}|{(48,*p["shader"])},w1=True,out=out,label="multi_material_trace")
    read=d.admitted_scene_reader(a,out,rt,d.fanout_preflight(a,out))
    rk=rt[(23,q["scene"],q["renderer"])];fk=rt[(33,q["scene"],q["filter"])];xk=rt[(43,*q["mesh"])]
    exprefs=[mt[(21,*k)] for k in refs];wanted=defaultdict(set)
    for g,f in [rk,fk,xk,*exprefs]:wanted[g].add(f)
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=read);ix=probe.file_index(a.project,set(wanted))
    rd,fd=docs[rk][1],docs[fk][1];d.ordered_edges(rd,rk[0],exprefs)
    need(d.scene_enabled(rd["m_Enabled"]) and graph.actual_key(rd["m_GameObject"],rk[0])==graph.actual_key(fd["m_GameObject"],fk[0]) and graph.actual_key(fd["m_Mesh"],fk[0])==xk,"multi_graph")
    geo=d.geo.source_geometry(src.obj(tuple(q["mesh"]),"Mesh").read_typetree(),a.original/"Raft_Data",src.records,set())
    exp=d.geo.export_geometry(ix[xk[0]][0],xk[1]);diff,_=d.geo.compare_geometry(geo,exp)
    need(not diff,"D_mesh_geometry")
    try:
        contract.plan(refs,refs,slot,geo["submesh_ranges"],exp["submesh_ranges"],geo["index_format"],geo["index_buffer"][0],geo["vertex_count"])
        out["ordered_slot_submesh_contract"]="ADMITTED"
    except ValueError as e:
        out["ordered_slot_submesh_contract"]="BLOCKED";out["submesh_contract_failure"]=str(e) if str(e) in {"draw_slot_submesh_count","draw_submesh_extent","draw_overlapping_index_ranges","draw_mesh_descriptor","draw_index_extent","draw_submesh_descriptor_drift"} else "private_failure"
    out.update(exact_original_ordered_material_edges=3,unrelated_materials=2,selected_multi_graph_geometry_exact=True,source_submesh_count=len(geo["submesh_ranges"]))
    counters=Counter();rows=[];needed=set();out["unrelated_material_observations"]=rows
    for i,(k,mk) in enumerate(zip(refs,exprefs,strict=True)):
        if i==slot:continue
        path=ix[mk[0]][0];need(path.suffix==".mat" and docs[mk][0]==21,"multi_material_document")
        original=src.obj(k,"Material").read_typetree();actual=docs[mk][1]
        values=d.candidate.value_observations(original,d.candidate.typed_material(probe.document(path,mk[1],21)))
        ds=[z for z in old.material_slots(a.project,path.relative_to(a.project)) if z[:2]==(mk[1],mk[0])]
        need(len(ds)==1,"multi_material_document");doc=ds[0]
        orig=d.normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"]);export={n:(j,v) for j,(n,v) in enumerate(doc[2])}
        need(len(export)==len(doc[2]),"multi_material_document")
        obs=Counter();physical=Counter();sources=Counter()
        obs["extra_export_slot"]=len(export.keys()-orig.keys());obs["missing_export_slot"]=len(orig.keys()-export.keys())
        ti=probe.file_index(a.project,{v[0][1] for j,v in export.values() if v[0][0]})
        for name in sorted(orig.keys()&export.keys()):
            j,v=export[name];status=slot_status(orig[name],v);ep,uv=v
            if status!="nonnull_candidate":
                obs[status]+=1
                if status=="null_exact":continue
            f,pid=orig[name][0]
            if not pid:continue
            target=src.resolve(k[0],{"m_FileID":f,"m_PathID":pid})
            if target is None:sources["source_pointer_unresolved"]+=1;continue
            s,rel=texture_stage(src,target);sources[s]+=1
            if rel:needed.add(rel)
            if status!="nonnull_candidate":continue
            try:
                _,tr=old.category(ep,ptr,guid)
                exact=tr is not None and tr["exportable"] and old.row_source(tr)==target and old.prove_slot(src,mats,doc,j,tr,ep)
                obs["exact_source_pointer_uv" if exact else "source_pointer_unproved"]+=1
                if not exact:continue
                if ep[1] not in ti:physical["physical_target_missing"]+=1;continue
                tp,meta=ti[ep[1]]
                if not d.reg.is_texture(tp,meta,ep[0]):physical["typed_target_rejected"]+=1;continue
                if tr["class_id"]!=28:physical["typed_non28_content_unproved"]+=1;continue
                try:
                    p=probe.texture_check(src,target,tp,meta,ep[0],ep[2],semantic_observation=True)
                    code=p["source_declared_export_semantics"]["status"]
                    physical[code if code in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH") else "typed_content_unproved"]+=1
                except Exception:physical["typed_content_unproved"]+=1
            except Exception:obs["slot_trace_or_target_unproved"]+=1
        rows.append(dict(saved_slots=len(orig),exported_slots=len(export),slot_observations=dict(obs),source_availability=dict(sources),typed_content=dict(physical),
                         shader_observation=source_shader(src,k[0],original,actual,mk,w,a),
                         saved_keywords_exact=sorted(graph.keywords(original))==sorted(graph.keywords(actual)),numeric_values_exact=all(v["status"]=="MATCH" for v in values.values())))
        counters.update(sources)
    out.update(missing_dependency_files=len(needed),missing_dependency_bytes=sum(src.records[n][1] for n in needed),
               missing_dependency_individual_max_bytes=max((src.records[n][1] for n in needed),default=0),
               source_dependency_census=dict(counters),unrelated_shader_executable_verified=False,
               unrelated_dependency_closure_verified=False,new_provider_acquisition=False)
    need(d.batch.inventory.inventory(a.project)==assets and d.large.stage_inventory(a,src)==before,"multi_inventory")
    out.update(status=STATUS,phase="complete",original_source_export_inventory_exact=True)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","private","bundle-private","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/"wm01-D-multi-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_MULTI_DEPENDENCY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
