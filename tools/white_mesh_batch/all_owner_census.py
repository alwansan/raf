"""WM01 exact 40 original scenes + 42 serialized resource-owner census.

The previous six scenes had 677 matched MeshRenderers, all inactive/disabled.
Locate existing enabled renderers in the remaining original scenes and in
resource-owner templates without enabling anything or acquiring any new stream.
Template activity is NOT runtime activity. Do not export names or identities.
"""
import argparse,contextlib,gc,json,shutil,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import renderer_census as prior
from tools.white_mesh_batch import inline_array_meta_repair as repair
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_original_renderer import probe as graph
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_original_light_hierarchy.audit import Graph,kind,local
from scripts import gt_zip2_payloads as zip2
from scripts.b21_scene_lightmap_links import PIN
from scripts.w1_probe_original_shader_links import resolve_pointer

RECEIPT=Path("clients/WHITE_MESH/actual-47200226319.json")
PASS="OBSERVED_WM01_ALL_SCENE_AND_RESOURCE_RENDERER_CENSUS"
SAFE=set(prior.SAFE)|{"prior_renderer_receipt","original_owner_population","original_owner_budget",
    "original_owner_sparse_stage","original_owner_fingerprint","six_scene_replay_drift",
    "original_owner_coverage","source_renderer_schema","source_graph_scope"}
SCENES=tuple("level"+str(i) for i in range(40))
RESOURCES=tuple("sharedassets"+str(i)+".assets" for i in range(40))+("resources.assets","globalgamemanagers.assets")
MAX_BYTES=1024**3
MAX_SINGLE=128*1024**2
RENDERERS={"MeshRenderer":23,"SkinnedMeshRenderer":137,"ParticleSystemRenderer":199,
           "TrailRenderer":96,"LineRenderer":120,"SpriteRenderer":212,"BillboardRenderer":227}
STATES={"active","renderer_disabled","hierarchy_inactive","unknown"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    prior.history()
    r=json.loads(RECEIPT.read_text());v=r["verify"]
    need(r["run"]==47200226319 and r["job"]==144589496600
         and r["head"]=="8f0fe879661a346fae678e40bbdb3db93c43d4eb"
         and r["conclusion"]=="success" and r["cleanup_success"]
         and v["renderer_source_export_census_complete"] is True and v["source_scene_count"]==6
         and v["source_renderer_counts"]["scanned_mesh_renderers"]==1356
         and v["source_renderer_counts"]["matching_mesh_renderers"]==677
         and v["source_renderer_activity_counts"]=={"hierarchy_inactive":672,"renderer_disabled":5}
         and v["source_materials_used_by_mesh_renderers"]==15
         and v["candidate_original_scene_draw_graphs"]==0
         and v["shader_link_reason_material_counts"]=={"export_shader_builtin":14,"source_linked_export_shader":178}
         and v["shader_link_reason_slot_counts"]=={"export_shader_builtin":41,"source_linked_export_shader":542}
         and v["full_b46_after_pass"] is True and v["exact_export_rollback"] is True,
         "prior_renderer_receipt")

def owner_plan(records):
    names=SCENES+RESOURCES
    need(len(names)==len(set(names))==82,"original_owner_population")
    wanted=["Raft_Data/"+n for n in names]
    need(all(k in records for k in wanted),"original_owner_population")
    sizes=[records[k][1] for k in wanted]
    need(all(type(n) is int and 0<n<=MAX_SINGLE for n in sizes) and sum(sizes)<=MAX_BYTES,"original_owner_budget")
    return wanted,sum(sizes)

def acquire(a,src,root,out):
    records=zip2.manifest(a.manifest.parent)
    wanted,total=owner_plan(records)
    missing=[];paths={};existing=0
    for rel in wanted:
        p=a.original/rel;name=Path(rel).name
        if p.is_file():
            need(not p.is_symlink() and zip2.fingerprint(p)==tuple(records[rel][1:]),"original_owner_fingerprint")
            paths[name]=p;existing+=1
        else:missing.append(rel)
    size=sum(records[k][1] for k in missing)
    out.update(planned_scene_owners=40,planned_resource_owners=42,planned_serialized_bytes=total,
               reused_original_owners=existing,additional_serialized_owners=len(missing),
               additional_serialized_bytes=size)
    need(shutil.disk_usage(root).free>=2*size+3*1024**3,"original_owner_budget")
    if missing:
        # Exact immutable-manifest filenames only. No texture/mesh streams.
        patterns=["/Raft/"+rel+("/*" if records[rel][0]=="split" else "") for rel in missing]
        try:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--",
                "/RAFT_FILE_MANIFEST.tsv",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
            need(cp.returncode==0,"original_owner_sparse_stage")
            result=zip2.stage(a.manifest.parent,root,missing,byte_budget=MAX_BYTES)
            need(result["files_selected"]==len(missing) and result["original_bytes_verified"]==size
                 and result["file_sha256_and_size_verified"] and not result["git_lfs_used"],"original_owner_fingerprint")
        finally:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--",
                "/RAFT_FILE_MANIFEST.tsv"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
            need(cp.returncode==0,"original_owner_sparse_stage")
        for rel in missing:paths[Path(rel).name]=root/"Raft"/rel
    need(len(paths)==82,"original_owner_population")
    out["all_selected_serialized_owners_authenticated"]=True
    return paths,records

def classify_mesh(g,owner,renderer_type,body,resolve,trace,source_owner_set):
    try:
        if renderer_type=="MeshRenderer":
            fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
            if len(fs)!=1:return "filter_missing_or_ambiguous",None
            fd=g.body(fs[0])
            if local(fd["m_GameObject"],g.table,{("GameObject",1)})!=owner:
                return "filter_owner_mismatch",None
            m=resolve(fd["m_Mesh"])
            return ("mesh_link_resolved" if m else "mesh_null"),m
        if renderer_type=="SkinnedMeshRenderer":
            m=resolve(body["m_Mesh"])
            return ("mesh_link_resolved" if m else "mesh_null"),m
        return "not_mesh_renderer_type",None
    except Exception:return "mesh_graph_unproved",None

def new_group():
    return dict(counts=Counter(),classes=Counter(),match_classes=Counter(),states=Counter(),
                active_classes=Counter(),source_shader_counts=Counter(),mesh_counts=Counter(),
                trace_counts=Counter(),used=set(),active=set(),active_meshes=set(),active_mesh_materials=set(),
                active_linked_shader_materials=set(),matched_owners=0,active_owners=0)

def scan_owner(name,path,records,scope,trace,group,paths,baseline):
    import UnityPy
    need(zip2.fingerprint(path)==tuple(records["Raft_Data/"+name][1:]),"original_owner_fingerprint")
    env=UnityPy.load(str(path));f=env.file
    objects=f.objects
    ext=[x.path for x in f.externals]
    resolve=lambda p:resolve_pointer(name,ext,p)
    g=None;graph_failed=False;matched=0;enabled=0
    for rid,obj in objects.items():
        c=obj.type.name
        if c not in RENDERERS:continue
        group["counts"]["scanned_renderers"]+=1
        group["classes"][c]+=1
        if name in PIN and c=="MeshRenderer":baseline["scanned"]+=1
        try:
            d=obj.read_typetree(check_read=False)
            ps=d["m_Materials"]
            need(type(ps) is list,"source_renderer_schema")
            keys=[]
            for p in ps:
                try:keys.append(resolve(p))
                except Exception:group["counts"]["unresolved_material_pointers"]+=1;keys.append(None)
            hits=[k for k in keys if k in scope]
        except Exception:
            group["counts"]["renderer_material_schema_unproved"]+=1
            continue
        if not hits:continue
        matched+=1
        group["counts"]["matching_renderers"]+=1
        group["counts"]["matching_material_slots"]+=len(hits)
        group["match_classes"][c]+=1;group["used"].update(hits)
        if name in PIN and c=="MeshRenderer":
            baseline["matching"]+=1
            baseline["used"].update(hits)
        if g is None and not graph_failed:
            try:g=Graph(list(objects.values()))
            except Exception:graph_failed=True
        state,owner=active.context(g,rid) if g is not None else ("unknown",None)
        need(state in STATES,"source_graph_scope")
        group["states"][state]+=1
        if name in PIN and c=="MeshRenderer":baseline["states"][state]+=1
        if state!="active":continue
        enabled+=1
        group["active_classes"][c]+=1;group["active"].update(hits)
        group["counts"]["active_matching_material_slots"]+=len(hits)
        for k in hits:
            reason=scope[k][2]
            group["source_shader_counts"][reason]+=1
            if reason=="source_linked_export_shader":group["active_linked_shader_materials"].add(k)
        if len(keys)!=1:
            group["counts"]["active_multi_material_renderers"]+=1
        result,mesh=classify_mesh(g,owner,c,d,resolve,trace,paths)
        group["mesh_counts"][result]+=1
        if mesh:
            group["active_meshes"].add(mesh);group["active_mesh_materials"].update(hits)
            if mesh[0] in paths:group["mesh_counts"]["mesh_serialized_owner_authenticated"]+=1
            else:group["mesh_counts"]["mesh_serialized_owner_outside_selection"]+=1
        if c=="MeshRenderer":
            # Trace belongs only to the bounded previous export. Absence of a
            # row from newly scanned original owners is not an export failure.
            group["trace_counts"]["active_mesh_renderer_in_bounded_trace" if (23,name,rid) in trace else
                                  "active_mesh_renderer_outside_bounded_trace"]+=1
            if mesh and len(keys)==1 and scope[hits[0]][2]=="source_linked_export_shader":
                group["counts"]["single_material_mesh_with_source_linked_shader"]+=1
    group["counts"]["serialized_owners_scanned"]+=1
    group["matched_owners"]+=bool(matched);group["active_owners"]+=bool(enabled)
    if graph_failed:group["counts"]["owners_hierarchy_graph_unavailable"]+=1
    del g,objects,f,env
    gc.collect()

def safe_group(group):
    return dict(counts=dict(group["counts"]),renderer_classes=dict(group["classes"]),
        matching_renderer_classes=dict(group["match_classes"]),matching_activity=dict(group["states"]),
        locally_active_matching_renderer_classes=dict(group["active_classes"]),
        locally_active_shader_link_slot_counts=dict(group["source_shader_counts"]),
        locally_active_mesh_link_counts=dict(group["mesh_counts"]),bounded_trace_counts=dict(group["trace_counts"]),
        distinct_matching_materials=len(group["used"]),distinct_locally_active_materials=len(group["active"]),
        distinct_locally_active_meshes=len(group["active_meshes"]),
        distinct_locally_active_mesh_materials=len(group["active_mesh_materials"]),
        distinct_locally_active_source_shader_linked_materials=len(group["active_linked_shader_materials"]),
        matching_serialized_owners=group["matched_owners"],locally_active_matching_serialized_owners=group["active_owners"])

def observe(a,out,src,w,tx,tex,candidates,ix):
    scope,_=prior.material_scope(a,out,src,w,tx,tex,candidates,ix)
    t=old.load(a.renderer_trace)
    need(t.get("schema_version")==1 and t.get("export_instance")==w["export_instance"]
         and all(row["class_id"] in (23,33,43) for row in t["objects"]),"renderer_instance")
    trace=graph.trace_map(t,{23,33,43})
    groups={"scenes":new_group(),"resource_templates":new_group()}
    baseline=dict(scanned=0,matching=0,used=set(),states=Counter())
    with tempfile.TemporaryDirectory(prefix="wm01-all-owners-private-",dir=a.out.parent) as p:
        paths,records=acquire(a,src,Path(p),out)
        for names,key in ((SCENES,"scenes"),(RESOURCES,"resource_templates")):
            for name in names:
                scan_owner(name,paths[name],records,scope,trace,groups[key],paths,baseline)
                out[key]=safe_group(groups[key])
        need(baseline["scanned"]==1356 and baseline["matching"]==677 and len(baseline["used"])==15
             and baseline["states"]=={"hierarchy_inactive":672,"renderer_disabled":5},"six_scene_replay_drift")
        need(groups["scenes"]["counts"]["serialized_owners_scanned"]==40
             and groups["resource_templates"]["counts"]["serialized_owners_scanned"]==42,"original_owner_coverage")
        out["six_scene_prior_replay_exact"]=True
        out["distinct_materials_in_any_selected_renderer"]=len(groups["scenes"]["used"]|groups["resource_templates"]["used"])
        out["distinct_locally_active_scene_or_template_materials"]=len(groups["scenes"]["active"]|groups["resource_templates"]["active"])
        out["resource_template_activity_is_not_runtime_activity"]=True

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",unity_executed=False,android_device=False,
             original_game_runtime_verified=False,original_renderer_draw_verified=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
             guard_relaxed=False,scene_or_template_activation_performed=False,new_stream_acquisition=False)
    try:
        history()
        with (a.out.parent/"wm01-all-owner-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            repair.verify(a,out,on_admitted=observe)
        need(out["full_b46_after_pass"] and out["source_bytes_reverified"] and out["exact_export_rollback"],"original_owner_coverage")
        out.update(status=PASS,phase="complete",all_selected_serialized_owner_census_complete=True)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ALL_OWNER_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
