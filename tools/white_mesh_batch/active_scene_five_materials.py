"""Expand C to D with one genuine active original scene MeshRenderer per each
of the five exact source Shader48 materials. Select only manifest-pinned
serialized owners and referenced mesh/texture providers. Never infer that all
1772 consumers draw correctly. Same-run Android candidate proof remains
required. No production modification or private asset output.
"""
import argparse,contextlib,gc,hashlib,json,shutil,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_shader_batch as batch
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import active_scene_shader_draw as draw
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import renderer_census as census
from tools.white_mesh_batch import all_owner_census as owners
from tools.white_mesh_batch import android_texture_import as imp
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_shader_fanout import audit as fanout
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe,prestage
from tools.gt_distinct_rank_android_bundle import audit as bundle
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
from scripts import verify_exported_material_texture_links as reg
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_original_light_hierarchy.audit import Graph,kind,local

HISTORY=Path("clients/WHITE_MESH/actual-47218156076.json")
FAILED=Path("clients/WHITE_MESH/actual-47221653661.json")
FAILED_PROVIDER=Path("clients/WHITE_MESH/actual-47224802865.json")
FAILED_VERIFY=Path("clients/WHITE_MESH/actual-47227871251.json")
FAILED_SCENE_EXTENT=Path("clients/WHITE_MESH/actual-47230987563.json")
EXPECTED_SCENE_BYTES=142254040
MAX_EXTRA=2*1024**3
MAX_PROVIDER=1024**3
MAX_TOTAL=6*1024**3
STAGED="PREPARED_WM01_FIVE_MATERIAL_D_EXPORT"
CHECKED="OBSERVED_WM01_FIVE_MATERIAL_D_EXPORT"
PASS="OBSERVED_WM01_FIVE_MATERIAL_D_ANDROID_ADMITTED_ABA"
SAFE=set(batch.SAFE)|{"five_material_receipt","D_plan_identity","D_material_population","D_source_budget",
 "D_source_acquisition","D_scene_selection","D_export_instance","D_graph_identity","D_material_join",
 "D_mesh_geometry","D_candidate_commitment","D_source_inventory","D_rollback","D_source_descriptor",
 "D_previous_selection_failure","D_source_population_drift","D_no_exact_graph_for_material","D_ordered_material_edges","D_extra_material_owner","D_previous_provider_failure","D_large_mesh_provider_extent","D_large_mesh_scope","D_previous_export_verifier_failure","D_previous_scene_extent_failure","D_scene_extent_scope","D_scene_extent_drift","D_selected_trace_unique","D_selected_trace_target_alias","D_selected_trace_class",
    "bounded_regular_input","unstable_input","missing_or_excessive_yaml_documents","missing_candidate_meta","noncanonical_meta_suffix","duplicate_or_reserved_meta_guid","invalid_meta_target","shader_importer_meta_required","missing_shader_identity","non_yaml_material","malformed_yaml_document_header","duplicate_or_zero_yaml_anchor","typed_native_shader_root","typed_document_root","yaml_alias_unsupported","duplicate_or_invalid_yaml_key","missing_or_excessive_material_slots","missing_materials_or_renderer_population","fanout_accounting","pointer_shape","pointer_guid","ambiguous_null_pointer","invalid_local_pointer_type","unsafe_or_excessive_export","unreadable_export","trace_extent","trace_population","trace_row_shape","b02_exportable_28_drift","Malformed private source/export trace","Different exporter instances cannot be compared","Missing native Material21 same-instance lineage","W1 trace contains unexpected asset classes","Texture trace lacks real Texture2D28 lineage","duplicate_trace_source","Null or malformed trace export pointer","Invalid trace source identity","Invalid trace identity values","Invalid trace pointer types","Invalid trace pointer","nonlocal_or_missing_document_edge","invalid_actual_yaml_header","duplicate_actual_anchor","actual_typed_yaml_root","invalid_actual_mesh_document","ambiguous_actual_target_meta","invalid_or_duplicate_export_meta","stream_not_prepared","draw_material_values"}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    batch.history()
    h=old.load(HISTORY);s=h["stage"];v=h["verify"]
    need(h["run"]==47218156076 and h["job"]==144653006389 and h["head"]=="003b4fa0a04fdd2a9bd0f163719e49a71df663bd"
         and h["conclusion"]=="success" and h["cleanup_success"]
         and s["all_original_owner_material_census"]=={"exact_source_shader_materials":5,"other_source_shader_pointer":1551,"owners_scanned":82,"scanned_materials":1556}
         and s["C_source_material_join_counts"]=={"exact_original_and_C_shader_links":1,"not_in_C_or_ambiguous":4}
         and s["C_exact_shader_marker_delta"]["renderer_slots"]==14 and s["other_asset_files_protected"]==26211
         and s["scenes"]["counts"]["matching_renderers"]==1772
         and s["scenes"]["locally_active_matching_serialized_owners"]==23
         and s["scenes"]["distinct_locally_active_meshes"]==15
         and s["scenes"]["locally_active_shader_link_slot_counts"]=={"source_linked_export_shader":545,"source_shader_not_in_C":1227}
         and v["status"]==batch.PASS and v["fresh_distinct_candidate_android_bundle_and_exact_batch_ABA_verified"] is True
         and v["C_full_asset_and_fanout_rollback_exact"] is True and v["new_batch_renderer_draw_verified"] is False,"five_material_receipt")
    f=old.load(FAILED)
    need(f["run"]==47221653661 and f["job"]==144665168274 and f["head"]=="071aa8b1f00a02da3fe648f6d9cc9880b2316dbc"
         and f["conclusion"]=="failure" and f["cleanup_success"] and f["prepare"]["failure_reason"]=="D_scene_selection"
         and f["prepare"]["all_original_owner_material_census"]["exact_source_shader_materials"]==5
         and f["shader_stage"]["source_translation_counts"]["roundtrip_vulkan11_valid"]==58
         and f["android_verify_skipped_build_observation"]["failure_type"]=="FileNotFoundError","D_previous_selection_failure")
    f=old.load(FAILED_PROVIDER);p=f["prepare"]
    need(f["run"]==47224802865 and f["job"]==144676167448 and f["head"]=="aa3499032c2d5ae978ae510e3a33b49418abd8c2"
         and f["conclusion"]=="failure" and f["cleanup_success"] and f["android_build"]=="skipped"
         and p["failure_reason"]=="D_no_exact_graph_for_material" and p["phase"]=="D_choose_bounded_exact_graphs"
         and p["D_admitted_source_graphs_by_material_count"]==5 and p["D_anonymous_mesh_payload_eligible_graph_counts"]==[0,11,121,545,1094]
         and p["D_anonymous_per_material_candidate_populations"]==[[1,0,1,1],[11,11,0,11],[121,121,0,121],[545,545,0,545],[1094,1094,0,1094]]
         and p["distinct_mesh_descriptor_results"]=={"mesh_provider_over_budget":1,"source_mesh_descriptor_admitted":14}
         and p["distinct_source_texture_targets"]==12 and p["source_five_material_texture_dependencies"]=={"admitted_stream_targets":12,"class_28":12,"null_slots":16,"saved_slots":45},
         "D_previous_provider_failure")
    f=old.load(FAILED_VERIFY);p=f["prepare"]
    need(f["run"]==47227871251 and f["job"]==144686871346 and f["head"]=="fc797d80c91fcd85c8288b1880ca449d083420b0"
         and f["conclusion"]=="failure" and f["cleanup_success"] and f["D_export_step"]=="success" and f["android_build"]=="skipped"
         and p["status"]==STAGED and p["D_unique_large_mesh_full_provider_sha_verified"] is True
         and p["D_unique_large_mesh_provider_bytes"]==545736336 and p["D_unique_large_mesh_range_bytes"]==841920
         and p["D_added_source_bytes"]==880352772 and p["D_planned_total_source_bytes"]==3960639628
         and p["selected_source_scene_graphs"]==5 and p["D_selected_non_target_material_edges"]==2
         and f["D_verify"]["phase"]=="start" and f["D_verify"]["failure_reason"]=="private_failure",
         "D_previous_export_verifier_failure")
    f=old.load(FAILED_SCENE_EXTENT);v=f["D_verify"]
    need(f["run"]==47230987563 and f["job"]==144697703864 and f["head"]=="085d85da1ebfa47945a392acb246feaa2fbd9579"
         and f["conclusion"]=="failure" and f["cleanup_success"] and f["D_export_step"]=="success" and f["android_build"]=="skipped"
         and v["phase"]=="D_full_fanout_scan" and v["failure_reason"]=="bounded_regular_input"
         and v["D_selected_renderer_trace"]=={"ambiguous_selected_keys":0,"missing_selected_keys":0,"required_keys":15,"uniquely_traced_keys":15}
         and v["D_selected_material_shader_trace"]=={"ambiguous_selected_keys":0,"missing_selected_keys":0,"required_keys":8,"uniquely_traced_keys":8}
         and v["D_fanout_input_extent_census"][".unity"]=={"files":10,"max_bytes":EXPECTED_SCENE_BYTES,"over_existing_cap":1}
         and all(x["over_existing_cap"]==0 for k,x in v["D_fanout_input_extent_census"].items() if k!=".unity"),
         "D_previous_scene_extent_failure")

def collect_exact(paths,keys,out):
    """Separate source census, graph admission and complete ordered slot lists.
    Previous single-material count/coverage conjunction hid its rejecting term.
    All private keys stay in memory; only sorted aggregate populations escape.
    """
    import UnityPy
    rows=[];n=Counter();per={k:Counter() for k in keys};meshkeys=set();scenes=set()
    def publish():
        out["D_source_candidate_census"]=dict(n)
        out["D_anonymous_per_material_candidate_populations"]=sorted(
            [[v["active_slots"],v["single_slots"],v["multi_slots"],v["graph_admitted_slots"]] for v in per.values()])
        out["D_source_distinct_mesh_links"]=len(meshkeys);out["D_source_matching_scene_owners"]=len(scenes)
    for owner in owners.SCENES:
        env=UnityPy.load(str(paths[owner]));f=env.file;ext=[x.path for x in f.externals];g=None
        resolve=lambda p:resolve_pointer(owner,ext,p)
        for rid,obj in f.objects.items():
            if obj.type.name!="MeshRenderer":continue
            d=obj.read_typetree(check_read=False);ps=d.get("m_Materials")
            if type(ps) is not list:continue
            refs=[];unresolved=False
            for p in ps:
                try:refs.append(resolve(p))
                except Exception:refs.append(None);unresolved=True
            hits=[(i,k) for i,k in enumerate(refs) if k in keys]
            if not hits:continue
            n["matching_renderers"]+=1;n["matching_slots"]+=len(hits);scenes.add(owner)
            if g is None:g=Graph(list(f.objects.values()))
            state,go=active.context(g,rid);n["state_"+state]+=1
            if state!="active":continue
            multi=len(refs)!=1
            n["active_multi" if multi else "active_single"]+=1
            for _,k in hits:
                per[k]["active_slots"]+=1;per[k]["multi_slots" if multi else "single_slots"]+=1
            reason,mesh=owners.classify_mesh(g,go,"MeshRenderer",d,resolve,{},paths)
            if mesh:meshkeys.add(mesh)
            if reason!="mesh_link_resolved" or not mesh:
                n["mesh_link_unproved"]+=1;continue
            if unresolved or any(k is not None and k[0] not in paths for k in refs):
                n["ordered_slot_owner_unproved"]+=1;continue
            try:
                fs=[i for i in g.ids(go) if kind(g.table[i])==("MeshFilter",33)]
                need(len(fs)==1 and local(g.body(fs[0])["m_GameObject"],g.table,{("GameObject",1)})==go,"D_graph_identity")
                need(resolve(g.body(fs[0])["m_Mesh"])==mesh,"D_graph_identity")
                # Never use a null placeholder for an unresolved original PPtr.
                need(all(k is not None or p["m_PathID"]==0 for k,p in zip(refs,ps,strict=True)),"D_ordered_material_edges")
            except Exception:n["graph_admission_rejected"]+=1;continue
            for slot,k in hits:
                per[k]["graph_admitted_slots"]+=1
                rows.append(dict(scene=owner,renderer=rid,filter=fs[0],material=k,mesh=mesh,material_slot=slot,material_refs=refs))
        del g,f,env;gc.collect();publish()
    publish()
    need(n["matching_renderers"]==n["matching_slots"]==n["state_active"]==1772
         and n["active_single"]==1771 and n["active_multi"]==1 and len(meshkeys)==15 and len(scenes)==23,
         "D_source_population_drift")
    need({tuple(r["material"]) for r in rows}==keys,"D_no_exact_graph_for_material")
    out["D_admitted_source_graphs_by_material_count"]=len({tuple(r["material"]) for r in rows})
    return rows

def source_graph(src,q):
    """Reprove naturally active source graph and all ordered material edges."""
    f=src.file(q["scene"]);g=Graph(list(f.objects.values()));rid=q["renderer"]
    need(kind(g.table[rid])==("MeshRenderer",23),"D_graph_identity")
    state,go=active.context(g,rid);need(state=="active","D_graph_identity")
    d=g.body(rid);refs=[src.resolve(q["scene"],p) for p in d["m_Materials"]]
    expected=[None if k is None else tuple(k) for k in q["material_refs"]]
    need(refs==expected and refs[q["material_slot"]]==tuple(q["material"]),"D_ordered_material_edges")
    fs=[i for i in g.ids(go) if kind(g.table[i])==("MeshFilter",33)]
    need(fs==[q["filter"]],"D_graph_identity")
    fd=g.body(fs[0])
    need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==go
         and src.resolve(q["scene"],fd["m_Mesh"])==tuple(q["mesh"]),"D_graph_identity")
    for k in refs:
        if k is not None:src.obj(k,"Material")
    return refs

def scene_enabled(value):
    # BaseLoader yields a string. Accept only canonical enabled encodings.
    return value in ("1","true",True,1)

def ordered_edges(row,owner,expected):
    ps=row["m_Materials"]
    need(type(ps) is list and len(ps)==len(expected),"D_ordered_material_edges")
    for p,k in zip(ps,expected,strict=True):
        if k is None:need(fanout.pointer(p,owner)==("null",None),"D_ordered_material_edges")
        else:need(graph.actual_key(p,owner)==k,"D_ordered_material_edges")

def large_provider_extent(name,offset,size,records):
    # Scope only the one known over-limit mesh; keep the original 64 MiB
    # mesh range cap. The full provider must fit the unchanged D total
    # incremental budget; a range-only or sparse substitute is forbidden.
    rec=records.get("Raft_Data/"+name) if name else None
    need(rec is not None and type(offset) is int and type(size) is int
         and 0<size<=scene.MAX_MESH and offset>=0 and offset+size<=rec[1]
         and scene.MAX_STREAM<rec[1]<=MAX_EXTRA,"D_large_mesh_provider_extent")
    return rec[1]

def admit_large_mesh(a,paths,records,mesh,before,out):
    import UnityPy
    p=paths[mesh[0]]
    need(zip2.fingerprint(p)==tuple(records["Raft_Data/"+mesh[0]][1:]),"D_source_descriptor")
    f=UnityPy.load(str(p)).file;o=f.objects[mesh[1]]
    need(o.type.name=="Mesh","D_source_descriptor")
    t=o.read_typetree()
    name,offset,size=geo.source_stream_descriptor(t["m_StreamData"])
    need(t["m_VertexData"]["m_VertexCount"]>0 and bool(t["m_IndexBuffer"]) and name not in before,"D_source_descriptor")
    n=large_provider_extent(name,offset,size,records)
    out.update(D_unique_large_mesh_provider_bytes=n,D_unique_large_mesh_range_bytes=size,
               D_unique_large_mesh_source_descriptor_admitted=True,
               D_large_provider_full_sha_required=True,D_mesh_range_cap_unchanged=True)
    return dict(stream=name,range_bytes=size)

def choose(rows,materials,plans,required,before,records,out=None):
    """Greedy minimum incremental bytes within explicit source budget.
    No row can stand in for a different material. Stable private tie-break."""
    chosen=[];names=set(required)
    def cost(ns):
        return sum(records["Raft_Data/"+n][1] for n in ns if n not in before)
    for m in sorted(materials):
        options=[]
        for c in rows:
            if tuple(c["material"])!=m:continue
            mesh=tuple(c["mesh"]);p=plans.get(mesh)
            if p is None:continue
            refs=c.get("material_refs",[m])
            deps={c["scene"],mesh[0],*(k[0] for k in refs if k is not None)}
            if p["stream"]:deps.add(p["stream"])
            # Prefer single-material graphs when they exist; multi is allowed
            # only with complete original ordered edges, never a substituted slot.
            options.append((len(refs)!=1,cost(names|deps)-cost(names),records["Raft_Data/"+c["scene"]][1],c["scene"],c["renderer"],c,deps))
        need(bool(options),"D_no_exact_graph_for_material")
        q=min(options,key=lambda x:x[:5]);names.update(q[6]);chosen.append(q[5])
    if out is not None:out.update(D_planned_added_source_bytes=cost(names),D_planned_total_source_bytes=sum(x[0] for x in before.values())+cost(names),D_planned_added_source_files=len(names-set(before)))
    need(cost(names)<=MAX_EXTRA and sum(x[0] for x in before.values())+cost(names)<=MAX_TOTAL,"D_source_budget")
    return chosen,names

def material_dependencies(keys,paths,records,before,out):
    import UnityPy
    names={k[0] for k in keys};tex=set();counts=Counter();cache={}
    def file(n):
        need(n in paths,"D_source_descriptor")
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    for k in sorted(keys):
        f=file(k[0]);o=f.objects[k[1]];need(o.type.name=="Material","D_source_descriptor")
        orig=normalize_texenvs(o.read_typetree()["m_SavedProperties"]["m_TexEnvs"])
        for _,((fid,pid),uv) in orig.items():
            counts["saved_slots"]+=1
            if not pid:counts["null_slots"]+=1;continue
            target=resolve_pointer(k[0],[x.path for x in f.externals],{"m_FileID":fid,"m_PathID":pid})
            need(target is not None and target[0] in paths,"D_source_descriptor")
            names.add(target[0]);tex.add(target)
    for key in sorted(tex):
        o=file(key[0]).objects[key[1]];cls=o.type.value
        counts["class_"+str(cls)]+=1
        t=o.read_typetree(check_read=False);sd=t.get("m_StreamData")
        if sd is None:counts["no_stream_descriptor"]+=1;continue
        n=prestage.stream_name(sd.get("path"),sd.get("offset"),sd.get("size"))
        if n is None:counts["inline_or_empty_descriptor"]+=1;continue
        rec=records.get("Raft_Data/"+n)
        need(rec is not None and sd["offset"]+sd["size"]<=rec[1],"D_source_descriptor")
        if n not in before and rec[1]>MAX_PROVIDER:
            counts["provider_over_bound_targets"]+=1;continue
        names.add(n);counts["admitted_stream_targets"]+=1
    out.update(source_five_material_texture_dependencies=dict(counts),distinct_source_texture_targets=len(tex))
    cache.clear();gc.collect()
    return names,tex

def acquire(a,root,paths,records,before,names,out):
    wanted=sorted(set(names)-set(before))
    total=sum(records["Raft_Data/"+n][1] for n in wanted)
    need(total<=MAX_EXTRA and sum(x[0] for x in before.values())+total<=MAX_TOTAL
         and shutil.disk_usage(a.original).free>=2*total+3*1024**3,"D_source_budget")
    streams=[n for n in wanted if n not in paths]
    if streams:
        rels=["Raft_Data/"+n for n in streams]
        patterns=["/Raft/"+r+("/*" if records[r][0]=="split" else "") for r in rels]
        try:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
            need(cp.returncode==0,"D_source_acquisition")
            res=zip2.stage(a.manifest.parent,root/"streams",rels,byte_budget=MAX_EXTRA)
            need(res["files_selected"]==len(rels) and res["file_sha256_and_size_verified"] and not res["git_lfs_used"],"D_source_acquisition")
            for n in streams:paths[n]=root/"streams"/"Raft"/"Raft_Data"/n
        finally:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
            need(cp.returncode==0,"D_source_acquisition")
    adds={}
    for n in wanted:
        rec=records["Raft_Data/"+n];p=paths[n];dst=a.original/"Raft_Data"/n
        need(zip2.fingerprint(p)==tuple(rec[1:]) and not dst.exists() and not dst.is_symlink(),"D_source_acquisition")
        with p.open("rb") as i,dst.open("xb") as o:shutil.copyfileobj(i,o,1024**2)
        need(zip2.fingerprint(dst)==tuple(rec[1:]),"D_source_acquisition")
        adds[n]=list(rec[1:])
    out.update(D_added_source_files=len(adds),D_added_source_bytes=total,D_added_stream_providers=len(streams))
    return adds

def prepare(a,out):
    history();p=old.load(a.private/"c-plan.json");s=old.load(a.bundle_private/"source.json");c=old.load(a.bundle_private/"wm01-stage.json")
    st=old.load(a.stage_receipt);src=probe.Source(a);before=large.stage_inventory(a,src)
    shader=tuple(p["shader"]);w,_,_,_=large.indexes(a)
    need(p["run_id"]==c["run_id"]==a.run_id and shader==(s["owner"],s["path_id"])
         and st["status"]==distinct.STAGED and before==dict(p["before_source"],**p["additions"])
         and c["shader_sha"]==imp.digest(a.bundle_private/"candidate.shader"),"D_plan_identity")
    with tempfile.TemporaryDirectory(prefix="wm01-D-source-private-",dir=a.out.parent) as d:
        root=Path(d);paths,records=owners.acquire(a,src,root,out)
        keys=batch.collect_materials(paths,records,shader,out)
        need(len(keys)==5 and tuple(p["candidate"]["material"]) in keys,"D_material_population")
        out["phase"]="D_exact_candidate_census"
        rows=collect_exact(paths,keys,out)
        out["single_material_active_source_candidates"]=sum(len(x["material_refs"])==1 for x in rows)
        cache={};reasons=Counter();oversize=[]
        for m in sorted({tuple(x["mesh"]) for x in rows}):
            plan,reason=scene.mesh_plan(a,paths,records,m);cache[m]=plan;reasons[reason]+=1
            if reason=="mesh_provider_over_budget":oversize.append(m)
        out["distinct_mesh_descriptor_results"]=dict(reasons)
        need(len(oversize)==1 and reasons["source_mesh_descriptor_admitted"]==14,"D_large_mesh_scope")
        large_key=oversize[0];blocked=[q for q in rows if tuple(q["mesh"])==large_key]
        need(len(blocked)==1 and len(blocked[0]["material_refs"])>1
             and sum(tuple(q["material"])==tuple(blocked[0]["material"]) for q in rows)==1,"D_large_mesh_scope")
        out["phase"]="D_admit_unique_large_mesh_provider"
        cache[large_key]=admit_large_mesh(a,paths,records,large_key,before,out)
        out["D_anonymous_mesh_payload_eligible_graph_counts"]=sorted(sum(tuple(q["material"])==k and cache[tuple(q["mesh"])] is not None for q in rows) for k in keys)
        out["phase"]="D_material_texture_dependencies"
        required,tex=material_dependencies(keys,paths,records,before,out)
        out["phase"]="D_choose_bounded_exact_graphs"
        selected,names=choose(rows,keys,cache,required,before,records,out)
        need(cache[large_key]["stream"] in names,"D_large_mesh_scope")
        out["D_selected_multi_material_graphs"]=sum(len(x["material_refs"])!=1 for x in selected)
        out["D_selected_non_target_material_edges"]=sum(k is not None and tuple(k) not in keys for x in selected for k in x["material_refs"])
        # All referenced serialized Material owners are included; unrelated
        # material shader/texture closure is not a claim of this experiment.
        out["D_unrelated_material_dependency_closure_verified"]=False
        need(len(selected)==5 and len({tuple(x["material"]) for x in selected})==5,"D_scene_selection")
        out.update(selected_source_scene_graphs=5,selected_distinct_scene_owners=len({x["scene"] for x in selected}),
            selected_distinct_meshes=len({tuple(x["mesh"]) for x in selected}))
        adds=acquire(a,root,paths,records,before,names,out)
    src=probe.Source(a)
    need(large.stage_inventory(a,src)==dict(before,**adds),"D_source_inventory")
    plan=dict(schema=1,run_id=a.run_id,shader=list(shader),materials=sorted(keys),textures=sorted(tex),
        selected=selected,before=before,additions=adds,c_instance=w["export_instance"],candidate_sha=c["shader_sha"])
    (a.private/"d-plan.json").write_text(json.dumps(plan,sort_keys=True)+"\n")
    need(cache[large_key]["stream"] in adds and adds[cache[large_key]["stream"]][0]==out["D_unique_large_mesh_provider_bytes"],"D_large_mesh_scope")
    out.update(status=STAGED,phase="complete",D_exact_source_additions_verified=True,D_unique_large_mesh_full_provider_sha_verified=True)

def selected_trace(trace,keys,*,w1,out,label):
    """Exact selected source keys, one exportable target each, no alias.
    Non-selected rows cannot stand in for a selected source. Full W1/B02
    shape, counts and same-instance validation still runs independently.
    """
    rows=defaultdict(list);counts=Counter()
    for r in trace["objects"]:
        k=(r["class_id"],*graph.identity(r["source"]))
        if k not in keys:continue
        if w1 and not r["exportable"]:
            counts["selected_nonexportable_rows"]+=1;continue
        rows[k].append(r)
    counts["required_keys"]=len(keys)
    counts["uniquely_traced_keys"]=sum(len(rows[k])==1 for k in keys)
    counts["missing_selected_keys"]=sum(not rows[k] for k in keys)
    counts["ambiguous_selected_keys"]=sum(len(rows[k])>1 for k in keys)
    out[label]=dict(counts)
    need(counts["uniquely_traced_keys"]==len(keys),"D_selected_trace_unique")
    result={k:census.export_key(graph.pointer(rows[k][0]["export"])) for k in keys}
    need(len(set(result.values()))==len(result),"D_selected_trace_target_alias")
    return result

def fanout_preflight(a,out):
    paths,_=reg.physical_entries(a.project/"Assets")
    sizes=defaultdict(list);oversized=[]
    for p in paths:
        ext=p.suffix.lower()
        if ext not in fanout.SUFFIXES|{".shader",".meta"}:continue
        n=p.stat().st_size
        limit=4*1024**2 if ext==".meta" else 8*1024**2 if ext==".shader" else fanout.MAX_FILE
        sizes[ext].append((n,n>limit))
        if n>limit:oversized.append((p,n))
    out["D_fanout_input_extent_census"]={k:dict(files=len(v),max_bytes=max(n for n,_ in v),over_existing_cap=sum(x for _,x in v)) for k,v in sorted(sizes.items())}
    return oversized

def exact_large_scene_reader(path,expected_bytes):
    """One physical .unity path, exact observed byte extent and first-read SHA.
    The reader rejects change on every scan; all other paths retain old caps.
    No truncated or partial YAML, no skip, no persistent limit mutation.
    """
    path=Path(path).absolute()
    need(path.suffix.lower()==".unity" and expected_bytes==EXPECTED_SCENE_BYTES
         and fanout.MAX_FILE<expected_bytes<=160*1024**2,"D_scene_extent_scope")
    need(path.is_file() and not any(p.is_symlink() for p in (path,*path.parents))
         and path.stat().st_size==expected_bytes,"D_scene_extent_scope")
    digest=imp.digest(path)
    def snapshot(p,limit):
        p=Path(p).absolute()
        if p!=path:return fanout.snapshot(p,limit)
        raw=fanout.snapshot(p,expected_bytes)
        need(len(raw)==expected_bytes and hashlib.sha256(raw).hexdigest()==digest,"D_scene_extent_drift")
        return raw
    return snapshot

def admitted_scene_reader(a,out,rt,oversized):
    need(len(oversized)==1 and oversized[0][1]==EXPECTED_SCENE_BYTES
         and oversized[0][0].suffix.lower()==".unity","D_scene_extent_scope")
    p,n=oversized[0]
    # The oversized path must be an actual traced selected scene, not an
    # arbitrary oversized asset. Rebind by typed metadata and exact GUID.
    scene_guids={v[0] for k,v in rt.items() if k[0]==23}
    ix=probe.file_index(a.project,scene_guids)
    need(sum(v[0].absolute()==p.absolute() for v in ix.values())==1,"D_scene_extent_scope")
    read=exact_large_scene_reader(p,n)
    out.update(D_unique_large_scene_read_extent=n,D_large_scene_matches_selected_renderer_trace=True,
               D_large_scene_exact_bytes_commitment_required=True,D_other_file_caps_unchanged=True,
               D_full_scene_yaml_read_required=True)
    return read

def verify_export(a,out):
    out["phase"]="D_receipt_and_plan"
    history();p=old.load(a.private/"d-plan.json");src=candidate.Frozen(a)
    need(p["schema"]==1 and p["run_id"]==a.run_id and large.stage_inventory(a,src)==dict(p["before"],**p["additions"]),"D_source_inventory")
    shader=tuple(p["shader"]);keys={tuple(x) for x in p["materials"]};need(len(keys)==5,"D_material_population")
    c=old.load(a.bundle_private/"wm01-stage.json");raw=(a.bundle_private/"candidate.shader").read_bytes()
    need(c["run_id"]==a.run_id and bundle.digest(raw)==p["candidate_sha"]==c["shader_sha"],"D_candidate_commitment")
    out["phase"]="D_W1_B02_trace_index"
    out["D_private_trace_file_sizes"]={"w1":a.w1.stat().st_size,"b02":a.b02.stat().st_size,"renderer":a.renderer_trace.stat().st_size}
    w,ptr,guid,mats=large.indexes(a)
    out["phase"]="D_renderer_trace_schema"
    t=old.load(a.renderer_trace)
    need(t["schema_version"]==1 and t["export_instance"]==w["export_instance"]!=p["c_instance"]
        and all(r["class_id"] in (23,33,43) for r in t["objects"]),"D_export_instance")
    out["phase"]="D_selected_trace_identity"
    rkeys=set();mkeys={(48,*shader)}|{(21,*k) for k in keys}
    for q in p["selected"]:
        rkeys.update(((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(43,*q["mesh"])))
        mkeys.update((21,*k) for k in q["material_refs"] if k is not None)
    rt=selected_trace(t,rkeys,w1=False,out=out,label="D_selected_renderer_trace")
    mt=selected_trace(w,mkeys,w1=True,out=out,label="D_selected_material_shader_trace")
    sk=mt[(48,*shader)]
    out["phase"]="D_full_fanout_preflight"
    oversized=fanout_preflight(a,out)
    out["phase"]="D_unique_scene_extent_admission"
    scene_read=admitted_scene_reader(a,out,rt,oversized)
    out["phase"]="D_full_fanout_scan"
    pre,groups=fanout.scan(a.project,scene_snapshot=scene_read)
    out["D_full_fanout_scan_passed"]=True
    out["phase"]="D_exact_material_join"
    proved=batch.material_join(a,out,src,w,keys,sk,groups,shader,scene_snapshot=scene_read)
    need(set(proved.values())==keys and len(proved)==5,"D_material_join")
    by_source={v:k for k,v in proved.items()};need(len(p["selected"])==5,"D_scene_selection")
    wanted=defaultdict(set);joins=[]
    for q in p["selected"]:
        refs=source_graph(src,q)
        rk=rt[(23,q["scene"],q["renderer"])]
        fk=rt[(33,q["scene"],q["filter"])]
        xk=rt[(43,*q["mesh"])]
        mk=by_source[tuple(q["material"])]
        exp_refs=[None if k is None else mt[(21,*k)] for k in refs]
        need(exp_refs[q["material_slot"]]==mk,"D_ordered_material_edges")
        for g,f in (rk,fk,xk,mk):wanted[g].add(f)
        for k in exp_refs:
            if k is not None:wanted[k[0]].add(k[1])
        joins.append((q,rk,fk,xk,mk,exp_refs))
    out["phase"]="D_actual_document_read"
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=scene_read);ix=probe.file_index(a.project,set(wanted))
    counts=Counter();mesh_checked=set();values=Counter()
    out["phase"]="D_selected_source_geometry"
    for q,rk,fk,xk,mk,exp_refs in joins:
        need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(xk,43),(mk,21))),"D_graph_identity")
        need(all(k is None or k in docs and docs[k][0]==21 for k in exp_refs),"D_ordered_material_edges")
        rd,fd,md=docs[rk][1],docs[fk][1],docs[mk][1]
        ordered_edges(rd,rk[0],exp_refs)
        need(graph.actual_key(rd["m_GameObject"],rk[0])==graph.actual_key(fd["m_GameObject"],fk[0])
             and graph.actual_key(fd["m_Mesh"],fk[0])==xk and graph.actual_key(md["m_Shader"],mk[0])==sk,"D_graph_identity")
        orig=src.obj(tuple(q["material"]),"Material").read_typetree()
        need(scene_enabled(rd["m_Enabled"]) and sorted(graph.keywords(orig))==sorted(graph.keywords(md)),"D_graph_identity")
        mv=candidate.value_observations(orig,candidate.typed_material(probe.document(ix[mk[0]][0],mk[1],21)))
        values.update(v["status"] for v in mv.values());out["D_nontexture_material_value_results"]=dict(values)
        need(all(v["status"]=="MATCH" for v in mv.values()),"draw_material_values")
        if xk not in mesh_checked:
            result=census.geometry(a,src,tuple(q["mesh"]),ix[xk[0]][0],xk[1])
            out.setdefault("D_selected_mesh_geometry_results",{});out["D_selected_mesh_geometry_results"][result]=out["D_selected_mesh_geometry_results"].get(result,0)+1
            need(result=="mesh_geometry_exact","D_mesh_geometry")
            mesh_checked.add(xk)
        counts["source_export_active_graph_exact"]+=1;out["D_selected_graph_counts"]=dict(counts)
    out["D_distinct_selected_mesh_geometry_exact"]=len(mesh_checked)
    out["D_all_selected_ordered_renderer_material_edges_exact"]=True
    out["D_selected_multi_material_graphs"]=sum(len(q["material_refs"])!=1 for q,*_ in joins)
    out["D_unrelated_material_dependency_closure_verified"]=False
    out["phase"]="D_material_slot_census"
    batch.slot_census(a,out,src,proved,ptr,guid,mats)
    out["phase"]="D_texture_pixel_semantics"
    # Pixel semantics for all source-traced class28 targets. Other types or
    # missing/oversize streams remain explicit blockers, not implicit passes.
    tx=defaultdict(list)
    for row in w["objects"]:
        if row["class_id"]==28 and row["exportable"]:tx[old.row_source(row)].append(row)
    targets={tuple(x) for x in p["textures"]};target_rows={}
    for k in sorted(targets):
        if len(tx.get(k,[]))==1:target_rows[k]=tx[k][0]
    ti=probe.file_index(a.project,{old.row_pointer(x)[1] for x in target_rows.values()})
    pixels=Counter()
    for k in sorted(targets):
        if k not in target_rows:pixels["class28_trace_absent_or_other_class"]+=1;continue
        pp=old.row_pointer(target_rows[k])
        if pp[1] not in ti:pixels["physical_target_missing"]+=1;continue
        path,meta=ti[pp[1]]
        try:
            result=probe.texture_check(src,k,path,meta,pp[0],pp[2],semantic_observation=True)
            status=result["source_declared_export_semantics"]["status"]
            pixels[status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH") else "semantic_unproved"]+=1
        except Exception:pixels["source_pixel_unproved"]+=1
        out["D_source_top_pixel_observations"]=dict(pixels)
    out["D_source_top_pixel_observations"]=dict(pixels)
    out["D_all_texture_top_semantics_exact"]=pixels["RAW_MATCH"]+pixels["SOURCE_DECLARED_UNPACK_MATCH"]==len(targets)
    out["phase"]="D_shader_only_transaction"
    with tempfile.TemporaryDirectory(prefix="wm01-D-ABA-private-",dir=a.out.parent) as d:
        batch.transaction(a,out,sk,raw,pre,groups,Path(d),scene_snapshot=scene_read)
    # Distinguish reused helper field labels from the previous C export.
    for k in tuple(out):
        if k.startswith("C_"):out["D_"+k[2:]]=out.pop(k)
        elif k=="every_C_dummy_material_in_target_group_source_identity_exact":out["every_D_dummy_material_in_target_group_source_identity_exact"]=out.pop(k)
    need(large.stage_inventory(a,src)==dict(p["before"],**p["additions"]),"D_source_inventory")
    out.update(status=CHECKED,phase="complete",D_five_original_material_shader_links_exact=True,
        D_source_bytes_reverified=True,D_large_scene_bytes_exact_through_full_ABA=True,marker_delta_is_not_visual_equivalence=True)
    (a.bundle_private/"wm01-D-stage.json").write_bytes(bundle.packed(dict(run_id=a.run_id,shader_sha=c["shader_sha"],report_sha=bundle.digest(bundle.packed(out)))))

def verify(a,out):
    history();c=draw.bind_fresh(a,out);r=old.load(a.D_receipt);p=old.load(a.bundle_private/"wm01-D-stage.json")
    need(p==dict(run_id=a.run_id,shader_sha=c["shader_sha"],report_sha=bundle.digest(bundle.packed(r)))
        and r["status"]==CHECKED and r["D_five_original_material_shader_links_exact"] is True
        and r["D_selected_graph_counts"]=={"source_export_active_graph_exact":5}
        and r["D_all_selected_ordered_renderer_material_edges_exact"] is True
        and r["D_full_asset_and_fanout_rollback_exact"] is True and r["D_source_bytes_reverified"] is True
        and r["D_large_scene_bytes_exact_through_full_ABA"] is True,"D_candidate_commitment")
    out.update(status=PASS,phase="complete",D_five_original_material_shader_links_exact=True,
        D_selected_graph_counts=r["D_selected_graph_counts"],D_exact_shader_marker_delta=r["D_exact_shader_marker_delta"],
        D_all_selected_ordered_renderer_material_edges_exact=True,D_selected_multi_material_graphs=r["D_selected_multi_material_graphs"],
        D_same_shader_material_slot_closure_counts=r["D_same_shader_material_slot_closure_counts"],
        D_source_top_pixel_observations=r["D_source_top_pixel_observations"],
        D_all_texture_top_semantics_exact=r["D_all_texture_top_semantics_exact"],
        D_full_asset_and_fanout_rollback_exact=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","export","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","private","stage-receipt","bundle-private","bundle-receipt","D-receipt","out"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",android_device=False,original_game_runtime_verified=False,
        original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
        new_batch_renderer_draw_verified=False,original_shader_installed_in_production=False,guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-D-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"prepare":prepare,"export":verify_export,"verify":verify}[a.mode](a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure";out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_FIVE_MATERIAL_D_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=={"prepare":STAGED,"export":CHECKED,"verify":PASS}[a.mode] else 2
if __name__=="__main__":raise SystemExit(main())
