"""Admit a genuine active original scene renderer using a third, expanded export.

B proves the previous 583 bindings. Select one original active single-material
renderer using immutable source identity, not names or forced activation.
Stage exactly its scene and any required serialized Mesh owner/stream after
B rollback. C re-exports and rebinds by its own trace. No shader replacement,
synthetic renderer, actual draw, full C B46 claim or device claim.
"""
import argparse,contextlib,gc,json,os,shutil,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import all_owner_census as allowners
from tools.white_mesh_batch import renderer_census as prior
from tools.white_mesh_batch import android_material_binding as binding
from tools.white_mesh_batch import android_texture_import as imp
from tools.white_mesh_batch import inline_array_meta_repair as repair
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_original_renderer import probe as graph
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_original_light_hierarchy.audit import Graph,kind,local
from tools.gt_top_resource_closure import probe,sparse_checkout
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
from scripts import verify_exported_material_texture_links as reg
from scripts import t3_audit_exported_material_programs as programs
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_probe_original_shader_links import resolve_pointer

RECEIPT=Path("clients/WHITE_MESH/actual-47202227860.json")
PASS="OBSERVED_WM01_EXACT_ACTIVE_ORIGINAL_SCENE_EXPORT_GRAPH"
STAGED="OBSERVED_WM01_ACTIVE_ORIGINAL_SCENE_INPUT_STAGE"
SAFE=set(allowners.SAFE)|{"all_owner_actual_receipt","active_scene_population","no_admitted_source_mesh",
    "source_addition_budget","source_addition_identity","source_addition_rollback","scene_plan_identity",
    "active_scene_source_graph","scene_export_trace","scene_export_graph","scene_export_geometry",
    "scene_export_shader_link","scene_export_recovered_slots"}
MAX_EXTRA=384*1024**2
MAX_STREAM=256*1024**2
MAX_MESH=64*1024**2

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    allowners.history()
    r=json.loads(RECEIPT.read_text());v=r["verify"];s=v["scenes"]
    need(r["run"]==47202227860 and r["job"]==144596689028
         and r["head"]=="d6f017c1e0558bb21ba368105b640322e8282b5f" and r["conclusion"]=="success"
         and r["cleanup_success"] and v["six_scene_prior_replay_exact"] is True
         and v["all_selected_serialized_owner_census_complete"] is True
         and s["counts"]["serialized_owners_scanned"]==40
         and v["resource_templates"]["counts"]["serialized_owners_scanned"]==42
         and s["locally_active_matching_renderer_classes"]=={"MeshRenderer":723,"ParticleSystemRenderer":391}
         and s["counts"]["single_material_mesh_with_source_linked_shader"]==549
         and s["distinct_locally_active_meshes"]==14
         and v["resource_templates"]["counts"]["single_material_mesh_with_source_linked_shader"]==194
         and v["original_renderer_draw_verified"] is False and v["full_b46_after_pass"] is True,
         "all_owner_actual_receipt")

def collect(paths,scope):
    import UnityPy
    candidates=[];counts=Counter()
    for scene in allowners.SCENES:
        env=UnityPy.load(str(paths[scene]));f=env.file
        ext=[x.path for x in f.externals];resolve=lambda p:resolve_pointer(scene,ext,p)
        g=None
        for rid,o in f.objects.items():
            if o.type.name!="MeshRenderer":continue
            d=o.read_typetree(check_read=False);p=d.get("m_Materials")
            if type(p) is not list or len(p)!=1:continue
            try:m=resolve(p[0])
            except ValueError:continue
            if m not in scope or scope[m][2]!="source_linked_export_shader":continue
            if g is None:g=Graph(list(f.objects.values()))
            state,owner=active.context(g,rid)
            if state!="active":continue
            try:
                fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
                need(len(fs)==1,"active_scene_source_graph")
                fd=g.body(fs[0])
                need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==owner,"active_scene_source_graph")
                mesh=resolve(fd["m_Mesh"])
                need(mesh is not None,"active_scene_source_graph")
            except Exception:
                counts["mesh_graph_unproved"]+=1;continue
            candidates.append(dict(scene=scene,renderer=rid,filter=fs[0],material=m,mesh=mesh))
        del g,f,env
        gc.collect()
    return candidates,counts

def rank(rows):
    # Prefer the fewest new original bytes, then smallest real scene, then
    # source identity. No private names or IDs exported in safe reports.
    return sorted(rows,key=lambda x:(x["extra_bytes"],x["scene_bytes"],x["scene"],x["renderer"]))

def mesh_plan(a,paths,records,mesh):
    import UnityPy
    if mesh[0] not in paths:return None,"mesh_owner_outside_selection"
    try:
        f=UnityPy.load(str(paths[mesh[0]])).file
        obj=f.objects.get(mesh[1])
        if obj is None or obj.type.name!="Mesh":return None,"mesh_class_unproved"
        t=obj.read_typetree()
        name,offset,size=geo.source_stream_descriptor(t["m_StreamData"])
        if t["m_VertexData"]["m_VertexCount"]<=0 or not t["m_IndexBuffer"]:
            return None,"mesh_empty"
        if size>MAX_MESH:return None,"mesh_range_over_budget"
        if size:
            rec=records.get("Raft_Data/"+name)
            if rec is None or offset+size>rec[1]:return None,"mesh_range_unproved"
            if not (a.original/"Raft_Data"/name).is_file() and rec[1]>MAX_STREAM:
                return None,"mesh_provider_over_budget"
        return dict(stream=name if size else None,range_bytes=size),"source_mesh_descriptor_admitted"
    except Exception:return None,"mesh_descriptor_unproved"

def source_additions(a,c,paths,records,private):
    needed=[c["scene"],c["mesh"][0]]
    if c["stream"]:needed.append(c["stream"])
    needed=sorted(set(needed))
    wanted=[n for n in needed if not (a.original/"Raft_Data"/n).is_file()]
    total=sum(records["Raft_Data/"+n][1] for n in wanted)
    need(0<total<=MAX_EXTRA and c["scene"] in wanted,"source_addition_budget")
    need(shutil.disk_usage(private).free>=2*total+3*1024**3,"source_addition_budget")
    extra=private/"c-extra";extra.mkdir()
    for n in wanted:
        rel="Raft_Data/"+n;rec=records[rel]
        if n in paths:
            source=paths[n]
        else:
            # Exactly one selected stream when necessary, no broad fetch.
            with tempfile.TemporaryDirectory(prefix="wm01-c-stream-private-",dir=a.out.parent) as d:
                root=Path(d)
                try:
                    sparse_checkout.select_provider(a.manifest.parent,rel,rec[0])
                    result=zip2.stage(a.manifest.parent,root,[rel],byte_budget=MAX_STREAM)
                    need(result["original_bytes_verified"]==rec[1],"source_addition_identity")
                    shutil.copyfile(root/"Raft"/rel,extra/n)
                finally:
                    cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--",
                        "/RAFT_FILE_MANIFEST.tsv"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
                    need(cp.returncode==0,"source_addition_identity")
            source=None
        if source is not None:shutil.copyfile(source,extra/n)
        need(zip2.fingerprint(extra/n)==tuple(rec[1:]),"source_addition_identity")
    return {n:list(records["Raft_Data/"+n][1:]) for n in wanted}

def select(a,out,src,w,tx,tex,candidates,ix):
    scope,_=prior.material_scope(a,out,src,w,tx,tex,candidates,ix)
    cfg=json.loads((a.private/"binding.json").read_text())
    textures=json.loads((a.private/"expected.json").read_text())["entries"]
    with tempfile.TemporaryDirectory(prefix="wm01-c-owner-private-",dir=a.out.parent) as d:
        paths,records=allowners.acquire(a,src,Path(d),out)
        rows,counts=collect(paths,scope)
        out["active_source_single_material_mesh_candidates"]=len(rows)
        out["source_candidate_rejections"]=dict(counts)
        need(len(rows)==549,"active_scene_population")
        cache={};eligible=[];reasons=Counter()
        for c in rows:
            key=c["mesh"]
            if key not in cache:cache[key]=mesh_plan(a,paths,records,key)
            plan,reason=cache[key]
            reasons[reason]+=1
            if plan is None:continue
            names={c["scene"],key[0]}
            if plan["stream"]:names.add(plan["stream"])
            n=sum(records["Raft_Data/"+name][1] for name in names if not (a.original/"Raft_Data"/name).is_file())
            if not 0<n<=MAX_EXTRA:
                reasons["addition_over_budget"]+=1;continue
            eligible.append(dict(c,**plan,extra_bytes=n,scene_bytes=records["Raft_Data/"+c["scene"]][1]))
        out.update(source_mesh_descriptor_counts=dict(reasons),distinct_source_mesh_descriptors=len(cache),
                   source_candidates_with_bounded_payload_plan=len(eligible))
        need(bool(eligible),"no_admitted_source_mesh")
        c=rank(eligible)[0];m=c["material"];material=scope[m][0]
        slots=[x for x in cfg["slots"] if x["material_index"]==material["index"]]
        original=src.obj(m,"Material").read_typetree()
        oslots=normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
        expected=[]
        for s in slots:
            e=textures[s["texture_index"]];(f,p),uv=oslots[s["name"]]
            key=src.resolve(m[0],dict(m_FileID=f,m_PathID=p))
            need(key is not None and uv is not None,"scene_plan_identity")
            expected.append(dict(name=s["name"],key=list(key),class_id=e["class_id"],
                                 uv=list(uv),png_sha=e["png_sha"]))
        need(bool(expected),"scene_plan_identity")
        shader=src.resolve(m[0],original["m_Shader"])
        need(shader is not None,"scene_plan_identity")
        additions=source_additions(a,c,paths,records,a.private)
        plan=dict(schema=1,run_id=a.run_id,b_export_instance=w["export_instance"],
                  candidate=c,shader=list(shader),recovered_slots=expected,additions=additions,
                  before_source=large.stage_inventory(a,src))
        (a.private/"c-plan.json").write_text(json.dumps(plan,sort_keys=True)+"\n")
        out.update(selected_source_active_scene_renderers=1,selected_source_recovered_slots=len(expected),
                   selected_source_mesh_stream_range_bytes=c["range_bytes"],
                   selected_additional_source_files=len(additions),
                   selected_additional_source_bytes=sum(x[0] for x in additions.values()))

def stage(a,out):
    history()
    repair.verify(a,out,on_admitted=select)
    need(out["full_b46_after_pass"] and out["source_bytes_reverified"] and out["exact_export_rollback"],
         "source_addition_rollback")
    p=json.loads((a.private/"c-plan.json").read_text());src=probe.Source(a)
    need(p["run_id"]==a.run_id and large.stage_inventory(a,src)==p["before_source"],"source_addition_identity")
    # Deliberately extend only after B's exact rollback and input inventory.
    for n,pin in p["additions"].items():
        source=a.private/"c-extra"/n;dst=a.original/"Raft_Data"/n
        need(not dst.exists() and not dst.is_symlink() and zip2.fingerprint(source)==tuple(pin),"source_addition_identity")
        with source.open("rb") as i,dst.open("xb") as o:shutil.copyfileobj(i,o,1024**2)
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=STAGED,phase="complete",exact_original_C_input_additions_verified=True)

def one(rows,key):
    need(key in rows and len(rows[key])==1,"scene_export_trace")
    return rows[key][0]

def source_graph(src,c):
    f=src.file(c["scene"]);g=Graph(list(f.objects.values()));rid=c["renderer"]
    need(rid in g.table and kind(g.table[rid])==("MeshRenderer",23),"active_scene_source_graph")
    state,owner=active.context(g,rid)
    need(state=="active","active_scene_source_graph")
    d=g.body(rid)
    need(len(d["m_Materials"])==1 and src.resolve(c["scene"],d["m_Materials"][0])==tuple(c["material"]),
         "active_scene_source_graph")
    fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
    need(fs==[c["filter"]],"active_scene_source_graph")
    fd=g.body(fs[0])
    need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==owner
         and src.resolve(c["scene"],fd["m_Mesh"])==tuple(c["mesh"]),"active_scene_source_graph")

def verify(a,out):
    history();p=json.loads((a.private/"c-plan.json").read_text());src=probe.Source(a)
    need(p["schema"]==1 and p["run_id"]==a.run_id,"scene_plan_identity")
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    c=p["candidate"];source_graph(src,c);out["original_active_source_graph_reverified"]=True
    w,ptr,guid,mats=large.indexes(a)
    t=old.load(a.renderer_trace)
    need(t["schema_version"]==1 and t["export_instance"]==w["export_instance"]
         and w["export_instance"]!=p["b_export_instance"]
         and all(r["class_id"] in (23,33,43) for r in t["objects"]),"scene_export_trace")
    rt=graph.trace_map(t,{23,33,43})
    ws=defaultdict(list)
    for row in w["objects"]:
        if row["exportable"]:ws[(row["class_id"],*old.row_source(row))].append(row)
    keys=[(23,c["scene"],c["renderer"]),(33,c["scene"],c["filter"]),(43,*c["mesh"])]
    need(all(k in rt for k in keys),"scene_export_trace")
    rk,fk,xk=[prior.export_key(rt[k]) for k in keys]
    mr=one(ws,(21,*c["material"]));sr=one(ws,(48,*p["shader"]))
    mk=prior.export_key(old.row_pointer(mr));sk=prior.export_key(old.row_pointer(sr))
    wanted=defaultdict(set)
    for g,f in (rk,fk,xk,mk):wanted[g].add(f)
    docs=graph.actual_docs(a.project,wanted)
    need(all(k in docs and docs[k][0]==cls for k,cls in ((rk,23),(fk,33),(mk,21),(xk,43))),"scene_export_graph")
    r=docs[rk][1];f=docs[fk][1];m=docs[mk][1]
    need(rk[0]==fk[0],"scene_export_graph")
    graph.check_links(r,f,m,rk[0],fk[0],mk,sk,xk)
    index=probe.file_index(a.project,{k[0] for k in (rk,fk,mk,xk,sk)})
    need(index[rk[0]][0].suffix.lower()==".unity","scene_export_graph")
    original=src.obj(tuple(c["material"]),"Material").read_typetree()
    need(src.resolve(c["material"][0],original["m_Shader"])==tuple(p["shader"])
         and graph.keywords(original)==graph.keywords(m),"scene_export_shader_link")
    out.update(actual_original_scene_yaml_graph_exact=True,actual_source_shader_and_keywords_exact=True,
               exported_renderer_enabled=r.get("m_Enabled") in (True,1),c_export_trace_same_instance=True)
    path=index[xk[0]][0]
    out["geometry_result"]=prior.geometry(a,src,tuple(c["mesh"]),path,xk[1])
    need(out["geometry_result"]=="mesh_geometry_exact","scene_export_geometry")
    out["actual_original_mesh_geometry_exact"]=True
    # The real ShaderLab may still be Dummy. Identify, never substitute.
    shader=index[sk[0]][0]
    need(shader.suffix.lower()==".shader","scene_export_shader_link")
    profile=programs._shader_profiles([shader])[sk[0]]
    out["shader_program_observation"]={k:profile[k] for k in
        ("dummy","no_subprograms","unknown_exporter","unbalanced","pass_count","programmed","partial_subshader_coverage")}
    # All saved slots: independent source and export key/UV comparison.
    matpath=index[mk[0]][0]
    ds=[d for d in old.material_slots(a.project,matpath.relative_to(a.project)) if d[:2]==(mk[1],mk[0])]
    need(len(ds)==1,"scene_export_graph");doc=ds[0]
    source=normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
    exp={n:(i,pp,uv) for i,(n,(pp,uv)) in enumerate(doc[2])}
    counts=Counter();byname={};status_by_name={}
    for n,((sf,sp),uv) in source.items():
        if n not in exp:counts["missing_slot"]+=1;continue
        i,pp,eu=exp[n]
        if uv is None or eu is None or any(abs(a-b)>1e-6 for a,b in zip(uv,eu,strict=True)):
            counts["uv_mismatch"]+=1;continue
        if sp==0:
            counts["null_slot_exact" if pp[0]==0 else "null_slot_drift"]+=1;continue
        label,tr=old.category(pp,ptr,guid)
        if tr is None or not tr["exportable"] or not old.prove_slot(src,mats,doc,i,tr,pp):
            counts["source_pointer_unproved"]+=1;continue
        byname[n]=(pp,tr)
        counts["source_pointer_uv_exact"]+=1
    counts["extra_export_slot"]=len(set(exp)-set(source))
    texindex=probe.file_index(a.project,{pp[1] for pp,tr in byname.values()})
    for n,(pp,tr) in byname.items():
        if pp[1] not in texindex:status_by_name[n]="target_missing"
        else:
            path,meta=texindex[pp[1]]
            try:status_by_name[n]="target_typed" if reg.is_texture(path,meta,pp[0]) else "target_type_rejected"
            except reg.GuardError:status_by_name[n]="target_guard_rejected"
        counts[status_by_name[n]]+=1
    out["all_selected_material_slot_census"]=dict(counts)
    recovered=Counter()
    for e in p["recovered_slots"]:
        n=e["name"]
        if n not in byname:recovered["source_pointer_unproved"]+=1;continue
        pp,tr=byname[n]
        if tr["class_id"]!=e["class_id"] or old.row_source(tr)!=tuple(e["key"]):
            recovered["source_target_drift"]+=1;continue
        if pp[1] not in texindex:recovered["target_missing"]+=1;continue
        path,meta=texindex[pp[1]]
        if path.suffix.lower()!=".png" or imp.digest(path)!=e["png_sha"]:
            recovered["png_bytes_differ_from_proven_B"]+=1;continue
        recovered["source_linked_png_bytes_exact"]+=1
        recovered[status_by_name[n]]+=1
    out.update(recovered_slot_observations=dict(recovered),selected_recovered_slots=len(p["recovered_slots"]),
               all_selected_material_source_slots=len(source),all_selected_material_export_slots=len(exp))
    need(recovered["source_linked_png_bytes_exact"]==len(p["recovered_slots"]),"scene_export_recovered_slots")
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=PASS,phase="complete",original_C_source_bytes_reverified=True,
               original_scene_graph_geometry_and_recovered_png_verified=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",unity_executed=False,android_device=False,
             original_game_runtime_verified=False,original_renderer_draw_verified=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
             guard_relaxed=False,scene_or_template_activation_performed=False,
             full_C_B46_verified=False,original_shader_program_authenticity_verified=False)
    try:
        with (a.out.parent/("wm01-scene-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ACTIVE_SCENE_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(STAGED if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
