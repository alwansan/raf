"""Exact source-to-export join for the one admitted three-slot scene renderer.
Private bounded export. Measure identity and geometry separately; missing
unacquired texture streams remain explicit, not substituted. No shader edits.
"""
import argparse,contextlib,gc,json,os,re,shutil,subprocess,tempfile,unittest
from pathlib import Path,PurePosixPath
from collections import Counter,defaultdict
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_original_scene_context as prior
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import active_scene_five_materials as cohort
from tools.white_mesh_batch import renderer_census as census
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hierarchy

LIMIT=160*1024**2
BUILTIN={"unity default resources","unity_builtin_extra","unity editor resources"}
def need(x):
    if not x:raise ValueError("scene_export_join_contract")
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47517363179.json").read_text());q=a["observation"]
    need(a["run_id"]==47517363179 and a["head_sha"]=="5a8a3150965e1391e6105d02f800986b8d67a201" and a["job_id"]==145665798829 and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_ORIGINAL_SOURCE_SCENE_CONTEXT" and q["original_source_scene_anchor_exact"] is True and q["ordered_material_edges_exact"]==3 and q["source_world"]["chain_depth"]==5 and q["source_world"]["nondegenerate"] is True and q["source_scene_settings_pointer_census"]["RenderSettings"][0]["pointers"]["counts"]["owner_unavailable"]==1)
def redirect_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47519066390.json").read_text());q=a["observation"]
    need(a["run_id"]==47519066390 and a["job_id"]==145671098624 and a["head_sha"]=="e1fae4354a71278fcc844f4dbc9b3c75d823fbef" and a["conclusion"]=="failure")
    need(q["status"]=="PARTIAL_SOURCE_EXPORT_IDENTITY_JOIN" and q["mesh_geometry_exact"] is True and q["ordered_material_edges_exact"]==3 and q["texture_targets_traced"]==10 and q["texture_targets_physical"]==3 and q["full_physical_identity_gate"] is False)
    need([r["classification"] for r in q["shader_trace_classifications"]]==["exportable_physical_candidate","engine_redirect"] and [r["actual_shader_reference"] for r in q["material_shader_reference_results"]]==["exact_physical_reference","exact_engine_reference","exact_engine_reference"])

def closure_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47520040462.json").read_text());q=a["observation"]
    need(a["run_id"]==47520040462 and a["job_id"]==145674083728 and a["head_sha"]=="73f148023cbd2ade7f592c16c10ba0f31fc4edbb" and a["conclusion"]=="failure")
    need(q["status"]=="INCONCLUSIVE" and q["failure_type"]=="AttributeError" and q["export_input_rehashed"] is True and q["texture_export_closure_verified"] is True and q["mesh_geometry_exact"] is True and q["texture_targets_physical"]==10 and q["texture_top_pixel_coordinates"]==19922944)
    need(q["texture_top_pixel_semantics"]=={"RAW_MATCH":6,"SOURCE_DECLARED_UNPACK_MATCH":4} and q["material_slot_totals"]=={"extra_slots":0,"missing_slots":0,"nonnull_pointer_uv_physical_exact":10,"null_exact":17,"uv_exact":27} and q["full_physical_identity_gate"] is False)
def rehash_inventory(folder,pins,fingerprint):
    need(type(pins) is dict and bool(pins) and all(type(k) is str and basename(k)==k and isinstance(v,tuple) and len(v)==2 for k,v in pins.items()))
    need(set(p.name for p in folder.iterdir())==set(pins))
    need(all(fingerprint(folder/n)==pin for n,pin in pins.items()))

def basename(s):
    need(isinstance(s,str) and s and "\0" not in s)
    n=PurePosixPath(s.replace("\\","/")).name
    need(n not in ("",".",".."));return n
def owner_class(n,paths,records):
    if n in paths:return "authenticated_serialized_owner"
    if "Raft_Data/"+n in records:return "manifest_present_unstaged"
    if n.casefold() in BUILTIN:return "engine_builtin_owner_name"
    return "not_in_manifest_owner_map"
def owner_closure(seeds,paths,records,externals):
    seen=set();missing=set();todo=list(seeds)
    while todo:
        n=todo.pop()
        if n in seen:continue
        if n not in paths:missing.add(n);continue
        seen.add(n);need(len(seen)<=82)
        todo.extend(basename(x) for x in externals(n))
    return seen,Counter(owner_class(n,paths,records) for n in missing)
def safe_scene_reader(target):
    from tools.gt_shader_fanout import audit as fanout
    from scripts.gt_zip2_payloads import fingerprint
    target=target.absolute()
    need(target.suffix==".unity" and not any(p.is_symlink() for p in (target,*target.parents)) and 0<target.stat().st_size<=LIMIT)
    pin=fingerprint(target)
    def read(p,limit):
        p=p.absolute()
        if p!=target:return fanout.snapshot(p,limit)
        data=fanout.snapshot(p,LIMIT)
        import hashlib
        need((len(data),hashlib.sha256(data).hexdigest())==pin)
        return data
    return read,pin[0]
def classify_target(rows):
    from tools.gt_top_original_renderer import probe as graph
    from scripts.verify_exported_material_texture_links import BUILTIN
    q={"row_count":len(rows),"exportable_rows":sum(r.get("exportable") is True for r in rows)}
    if len(rows)!=1:
        q["classification"]="absent" if not rows else "ambiguous";return q,None,None
    r=rows[0]
    if type(r.get("exportable")) is not bool:
        q["classification"]="invalid_exportable_flag";return q,None,r
    try:ptr=graph.pointer(r["export"])
    except Exception:
        q["classification"]="invalid_trace_pointer";return q,None,r
    fid,guid,kind=ptr
    q["pointer_kind"]=int(kind)
    q["collection_class"]={"EngineAssetExportCollection":"engine_asset","RedirectExportCollection":"redirect","EmptyExportCollection":"empty","DummyShaderExportCollection":"dummy_shader","AssetExportCollection":"asset","FontAssetExportCollection":"font"}.get(str(r.get("collection_type","")).rsplit(".",1)[-1],"other")
    if guid in BUILTIN and kind=="0" and fid>0:
        q["classification"]="engine_redirect" if not r["exportable"] else "exportable_engine_pointer"
    elif not r["exportable"]:
        q["classification"]="nonexportable_nonengine"
    else:
        try:census.export_key(ptr);q["classification"]="exportable_physical_candidate"
        except Exception:q["classification"]="unsupported_export_pointer"
    return q,ptr,r

def compare_pointer(p,owner,expected):
    from tools.gt_shader_fanout import audit as fanout
    try:
        cls,key=fanout.pointer(p,owner)
        if cls=="builtin":
            actual=(fanout.integer(p["fileID"]),p["guid"].lower(),str(fanout.integer(p["type"])))
            return "exact_engine_reference" if expected==actual else "engine_reference_mismatch"
        if cls in ("local","native","importer") and expected is not None:
            try:target=census.export_key(expected)
            except Exception:return "nonphysical_trace_reference"
            return "exact_physical_reference" if key==target else "physical_reference_mismatch"
        return "unproved_reference"
    except Exception:return "invalid_actual_reference"

def inspect_targets(w,keys):
    from tools.gt_top_original_renderer import probe as graph
    matches=defaultdict(list)
    for r in w["objects"]:
        if r.get("class_id") in (21,48):
            key=(r["class_id"],*graph.identity(r["source"]))
            if key in keys:matches[key].append(r)
    return {k:classify_target(matches[k]) for k in keys}

def physical_texture_trace(w,keys):
    from tools.gt_top_original_renderer import probe as graph
    rows=defaultdict(list)
    for r in w["objects"]:
        if r.get("class_id")==28 and r.get("exportable") is True:
            key=(28,*graph.identity(r["source"]))
            if key in keys:rows[key].append(r)
    result={}
    for k,items in rows.items():
        if len(items)!=1:continue
        try:
            ptr=graph.pointer(items[0]["export"]);census.export_key(ptr)
        except Exception:continue
        result[k]=ptr
    return result
def material_measure(src,exp,typed_exp,owner,guid,resolve,trace,physical):
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from tools.gt_top_resource_closure import probe as resources
    from tools.gt_distinct_rank_candidate import audit as candidate
    from tools.gt_top_original_renderer import probe as graph
    a=normalize_texenvs(src["m_SavedProperties"]["m_TexEnvs"]);b=normalize_texenvs(typed_exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
    counts=Counter(missing_slots=len(a.keys()-b.keys()),extra_slots=len(b.keys()-a.keys()))
    for n in a.keys()&b.keys():
        if resources.uv_equal(a[n][1],b[n][1]):counts["uv_exact"]+=1
        try:
            t=resources.check_texture_slot(a[n],b[n],owner,guid,resolve,trace)
            if t is None:counts["null_exact"]+=1
            elif t[1][0] in physical:counts["nonnull_pointer_uv_physical_exact"]+=1
            else:counts["nonnull_pointer_uv_target_missing"]+=1
        except ValueError as e:
            code=str(e)
            counts[code if code in {"texture_UV_transform_drift","null_texture_pointer_drift","texture_source_trace_unavailable","local_texture_pointer_drift","texture_pointer_drift"} else "slot_unproved"]+=1
    return dict(slot_counts=dict(counts),saved_keywords_exact=sorted(graph.keywords(src))==sorted(graph.keywords(exp)),numeric_container_status={k:v["status"] for k,v in candidate.value_observations(src,typed_exp).items()})
def capture(a,root,paths,records,rows,materials,shader,out,*,transaction_hook=None):
    import UnityPy
    from scripts import gt_zip2_payloads as zip2
    from scripts import gt_verify_original_mesh_export as geo
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_resource_closure import probe as resources
    from tools.gt_rank2_b46_provenance import audit as traces
    from tools.gt_original_light_hierarchy.audit import Graph
    from tools.white_mesh_batch import active_scene_native_mip as native
    row=closure.select_multi(rows,materials);owner=row["scene"];mesh=tuple(row["mesh"])
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def obj(k,typ):
        o=file(k[0]).objects[k[1]];need(o.type.name==typ);return o
    src=SimpleNamespace(file=file,resolve=resolve,obj=obj)
    refs=cohort.source_graph(src,row);need(len(refs)==len(set(refs))==3 and None not in refs)
    mats=[obj(k,"Material").read_typetree() for k in refs]
    shaders=[resolve(k[0],t["m_Shader"]) for k,t in zip(refs,mats,strict=True)]
    need(shaders[0]==shader and shaders[1]==shaders[2]!=shader)
    textures=set()
    for k,t in zip(refs,mats,strict=True):
        for (fid,pid),uv in normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]).values():
            if pid:textures.add(resolve(k[0],dict(m_FileID=fid,m_PathID=pid)))
    need(None not in textures and len(textures)==10)
    for k in textures:obj(k,"Texture2D")
    # First classify the precise external settings gap without reading new bytes.
    g=Graph(list(file(owner).objects.values()));unknown=[]
    source_hierarchy=hierarchy.source_chain(g,row["renderer"],row["filter"])
    for i,o in g.table.items():
        if o.type.name!="RenderSettings":continue
        for p in prior.pointers(g.body(i)):
            k=resolve(owner,p)
            if k is not None and k[0] not in paths:unknown.append(k[0])
    need(len(unknown)==1)
    out["settings_unavailable_owner_class"]=owner_class(unknown[0],paths,records)
    out["phase"]="bounded_export_source_plan"
    from tools.white_mesh_batch import wm01_direct_multi_native_bundle as native_prior
    texture_providers=set();texture_bytes=0;texture_mips=0
    for k in sorted(textures):
        n,offset,extent,desc=native.descriptor(obj(k,"Texture2D").read_typetree(check_read=False))
        need("Raft_Data/"+n in records and 0<=offset and offset+extent<=records["Raft_Data/"+n][1])
        texture_providers.add(n);texture_bytes+=extent;texture_mips+=desc["mips"]
    native_prior.provider_gate([records["Raft_Data/"+n][1] for n in sorted(texture_providers)])
    need(texture_bytes==16777416 and texture_mips==113)
    out.update(texture_source_targets=10,texture_source_mips=texture_mips,texture_source_raw_bytes=texture_bytes,texture_source_providers=len(texture_providers),texture_source_provider_bytes=sum(records["Raft_Data/"+n][1] for n in texture_providers))
    seeds={owner,"globalgamemanagers.assets","resources.assets",mesh[0]}|{k[0] for k in refs+shaders}|{k[0] for k in textures}
    selected,missing=owner_closure(seeds,paths,records,lambda n:[x.path for x in file(n).externals])
    need(seeds<=selected and owner in selected)
    nbytes=sum(records["Raft_Data/"+n][1] for n in selected)
    need(0<nbytes<=1024**3)
    mtree=obj(mesh,"Mesh").read_typetree();name,off,size=geo.source_stream_descriptor(mtree["m_StreamData"])
    need(size==841920 and records["Raft_Data/"+name][1]==545736336 and off>=0 and off+size<=records["Raft_Data/"+name][1])
    out.update(planned_serialized_owners=len(selected),planned_serialized_bytes=nbytes,unavailable_external_owner_classes=dict(missing),planned_mesh_stream_bytes=545736336,texture_streams_intentionally_not_acquired=False)
    need(shutil.disk_usage(root).free>=12*1024**3)
    stage=root/"export-input";folder=stage/"Raft_Data";folder.mkdir(parents=True,mode=0o700)
    for n in selected:
        need(zip2.fingerprint(paths[n])==tuple(records["Raft_Data/"+n][1:]))
        shutil.copyfile(paths[n],folder/n)
    # Unity global settings and the single previously authenticated mesh provider.
    rels=["Raft_Data/globalgamemanagers","Raft_Data/"+name];need(all(r in records for r in rels))
    total=sum(records[r][1] for r in rels);need(0<total<=600*1024**2)
    patterns=["/Raft/"+r+("/*" if records[r][0]=="split" else "") for r in rels]
    try:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],capture_output=True,timeout=900);need(cp.returncode==0)
        got=zip2.stage(a.manifest.parent,root/"extras",rels,byte_budget=600*1024**2)
        need(got["files_selected"]==2 and got["original_bytes_verified"]==total and got["file_sha256_and_size_verified"] and not got["git_lfs_used"])
    finally:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],capture_output=True,timeout=300);need(cp.returncode==0)
    for r in rels:shutil.move(root/"extras"/"Raft"/r,folder/Path(r).name)
    out["phase"]="authenticate_exact_texture_providers"
    additional=texture_providers-{name}
    out.update(additional_texture_providers_planned=len(additional),additional_texture_providers_authenticated=0,additional_texture_provider_bytes_authenticated=0)
    for n in sorted(additional):
        need(not (folder/n).exists())
        with tempfile.TemporaryDirectory(prefix="scene-texture-provider-",dir=root) as d:
            progress={};provider=direct.acquire_streams(a,Path(d),records,{n},progress)
            pin=tuple(records["Raft_Data/"+n][1:])
            need(progress["stream_provider_bytes_authenticated"]==pin[0] and zip2.fingerprint(provider/n)==pin)
            shutil.move(provider/n,folder/n)
            need(zip2.fingerprint(folder/n)==pin)
            out["additional_texture_providers_authenticated"]+=1
            out["additional_texture_provider_bytes_authenticated"]+=pin[0]
    input_pins={n:tuple(records["Raft_Data/"+n][1:]) for n in selected|{name,"globalgamemanagers"}|texture_providers}
    rehash_inventory(folder,input_pins,zip2.fingerprint)
    out["export_input_exact"]=True
    expected_geometry=geo.source_geometry(mtree,folder,records,set())
    files.clear();del g;gc.collect()
    out["phase"]="private_export"
    destination=root/"export-output";w1=root/"w1.json";b02=root/"b02.json";rt=root/"renderer.json"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w1),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b02),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(rt))
    with (root/"export-private.log").open("wb") as log:
        child=subprocess.run(["dotnet",str(a.tool),str(stage),str(destination)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    out["export_child_exit"]=child.returncode;need(child.returncode==0)
    rehash_inventory(folder,input_pins,zip2.fingerprint)
    out["export_input_rehashed"]=True
    project=destination/"ExportedProject"
    out["phase"]="same_instance_trace_join"
    w,b,t=(traces.load(p) for p in (w1,b02,rt))
    instance=w.get("export_instance")
    need(isinstance(instance,str) and re.fullmatch("[0-9a-f]{32}",instance) and all(q.get("schema_version")==1 and q.get("export_instance")==instance for q in (w,b,t)))
    need(all(r["class_id"] in (23,33,43) for r in t["objects"]))
    rkeys={(23,owner,row["renderer"]),(33,owner,row["filter"]),(43,*mesh)}
    mkeys={(21,*k) for k in refs}|{(48,*k) for k in shaders}
    rr=cohort.selected_trace(t,rkeys,w1=False,out=out,label="renderer_mesh_trace")
    target=inspect_targets(w,mkeys)
    def traced(k):return target[k][1]
    def admitted(k):return target[k][0]["classification"]=="exportable_physical_candidate"
    def physical(k):return census.export_key(traced(k)) if admitted(k) else None
    mkkeys=[(21,*k) for k in refs];skkeys=[(48,*k) for k in dict.fromkeys(shaders)]
    out["material_trace_classifications"]=[dict(slot=i,**target[k][0]) for i,k in enumerate(mkkeys)]
    out["shader_trace_classifications"]=[dict(shader_ordinal=i,**target[k][0]) for i,k in enumerate(skkeys)]
    out["nonphysical_material_shader_targets"]=sum(not admitted(k) for k in mkeys)
    rk=rr[(23,owner,row["renderer"])];fk=rr[(33,owner,row["filter"])];mk=rr[(43,*mesh)]
    materials_export=[physical(k) for k in mkkeys];shaders_export=[physical((48,*k)) for k in shaders]
    need(rk[0]==fk[0])
    export_targets=[k for k in materials_export+shaders_export if k is not None]
    tx=physical_texture_trace(w,{(28,*k) for k in textures})
    ix=resources.file_index(project,{k[0] for k in [rk,fk,mk,*export_targets]}|{v[1] for v in tx.values()})
    need(all(k[0] in ix for k in (rk,fk,mk)))
    for k,q in zip(mkkeys,out["material_trace_classifications"],strict=True):
        v=physical(k);q["physical_target_exists"]=v is not None and v[0] in ix
    for k,q in zip(skkeys,out["shader_trace_classifications"],strict=True):
        v=physical(k);q["physical_shader_file_exact"]=v is not None and v[0] in ix and v[1]==4800000 and ix[v[0]][0].suffix==".shader"
    out["phase"]="physical_renderer_join"
    reader,n=safe_scene_reader(ix[rk[0]][0]);out["selected_scene_export_bytes"]=n
    wanted=defaultdict(set)
    for g,fid in [rk,fk,mk,*[k for k in materials_export if k is not None and k[0] in ix]]:wanted[g].add(fid)
    docs=graph.actual_docs(project,wanted,scene_snapshot=reader)
    need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(mk,43))))
    rd,fd=docs[rk][1],docs[fk][1]
    need(cohort.scene_enabled(rd["m_Enabled"]) and graph.actual_key(rd["m_GameObject"],rk[0])==graph.actual_key(fd["m_GameObject"],fk[0]) and graph.actual_key(fd["m_Mesh"],fk[0])==mk)
    ps=rd["m_Materials"];need(type(ps) is list and len(ps)==3)
    renderer_edges=[compare_pointer(p,rk[0],traced(k)) for p,k in zip(ps,mkkeys,strict=True)]
    out.update(same_instance_trace_exact=True,source_export_renderer_filter_owner_exact=True,source_export_renderer_enabled=True,source_export_mesh_edge_exact=True,
        renderer_material_reference_results=renderer_edges,ordered_material_edges_exact=renderer_edges.count("exact_physical_reference"),ordered_engine_material_edges_exact=renderer_edges.count("exact_engine_reference"))
    shader_results=[]
    for i,(k,skey,exp) in enumerate(zip(mkkeys,shaders,materials_export,strict=True)):
        t=target[k][2];expected_shader_pointer=traced((48,*skey));q={"slot":i,"source_shader_trace_exact":False,"material_shader_trace_pointer_exact":False,"actual_shader_reference":"material_document_unavailable"}
        if t is not None:
            try:
                q["source_shader_trace_exact"]=graph.identity(t["shader_source"])==skey
                q["material_shader_trace_pointer_exact"]=expected_shader_pointer is not None and graph.pointer(t["shader_export"])==expected_shader_pointer
            except Exception:pass
        if exp is not None and exp in docs and docs[exp][0]==21:
            q["actual_shader_reference"]=compare_pointer(docs[exp][1]["m_Shader"],exp[0],expected_shader_pointer)
        shader_results.append(q)
    out["material_shader_reference_results"]=shader_results
    out["material_shader_edges_exact"]=sum(q["source_shader_trace_exact"] and q["material_shader_trace_pointer_exact"] and q["actual_shader_reference"]=="exact_physical_reference" for q in shader_results)
    out["distinct_shader_targets"]=sum(q["physical_shader_file_exact"] for q in out["shader_trace_classifications"])
    out["full_physical_identity_gate"]=out["nonphysical_material_shader_targets"]==0 and len(set(materials_export))==3 and len(set(shaders_export))==2 and all(q["physical_target_exists"] for q in out["material_trace_classifications"]) and out["ordered_material_edges_exact"]==3 and out["material_shader_edges_exact"]==3 and out["distinct_shader_targets"]==2
    out["phase"]="exported_mesh_geometry"
    p=ix[mk[0]][0];need(p.stat().st_size<=64*1024**2)
    try:
        actual=geo.export_geometry(p,mk[1]);diff,zeros=geo.compare_geometry(expected_geometry,actual)
        out.update(mesh_geometry_measured=True,mesh_geometry_exact=not diff,mesh_geometry_fields=len(expected_geometry),mesh_geometry_matched_fields=len(expected_geometry)-len(diff),mesh_bind_pose_signed_zero_only=bool(zeros))
    except Exception:out.update(mesh_geometry_measured=False,mesh_geometry_exact=False)
    out["phase"]="exported_material_values"
    # No source texture pixel claim: only trace, physical presence, UV and saved scalar identity.
    out["texture_targets_traced"]=len(tx)
    out["texture_targets_physical"]=sum(v[1] in ix for v in tx.values())
    from tools.gt_distinct_rank_candidate import audit as candidate
    out["material_rows"]=[]
    for i,(t,k,source) in enumerate(zip(mats,materials_export,refs,strict=True)):
        q={"slot":i,"material_document_measured":False}
        if k is not None and k in docs and docs[k][0]==21:
            try:q.update(material_measure(t,docs[k][1],candidate.typed_material(resources.document(ix[k[0]][0],k[1],21)),source[0],k[0],resolve,tx,ix),material_document_measured=True)
            except Exception as e:q["measurement_failure_type"]=type(e).__name__
        out["material_rows"].append(q)
    out["phase"]="exact_export_texture_semantics"
    source=candidate.Frozen(SimpleNamespace(original=stage,manifest=a.manifest,out=a.out))
    pixel_counts=Counter();pixel_coordinates=0
    for k in sorted(textures):
        ptr=tx.get((28,*k))
        if ptr is None:pixel_counts["trace_missing"]+=1;continue
        fid,guid,kind=ptr
        if guid not in ix:pixel_counts["physical_missing"]+=1;continue
        p,meta=ix[guid]
        try:
            q=resources.texture_check(source,k,p,meta,fid,int(kind),semantic_observation=True)
            status=q.get("source_declared_export_semantics",{}).get("status")
            pixel_counts[status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH") else "semantic_unproved"]+=1
            pixel_coordinates+=q["pixel_coordinates_compared"]
        except Exception:pixel_counts["pixel_measurement_unproved"]+=1
    out.update(texture_top_pixel_semantics=dict(pixel_counts),texture_top_pixel_coordinates=pixel_coordinates,texture_top_semantics_exact=pixel_counts["RAW_MATCH"]+pixel_counts["SOURCE_DECLARED_UNPACK_MATCH"]==10)
    all_rows=all(q["material_document_measured"] for q in out["material_rows"])
    slot_totals=Counter()
    if all_rows:
        for q in out["material_rows"]:slot_totals.update(q["slot_counts"])
    numeric_exact=all(q.get("material_document_measured") and all(v=="MATCH" for v in q["numeric_container_status"].values()) for q in out["material_rows"])
    keywords_exact=all(q.get("saved_keywords_exact") is True for q in out["material_rows"])
    out.update(material_slot_totals=dict(slot_totals),material_numeric_containers_exact=numeric_exact,material_keywords_exact=keywords_exact,
        texture_export_closure_verified=out["texture_targets_traced"]==out["texture_targets_physical"]==10 and out["texture_top_semantics_exact"] and all_rows and slot_totals==Counter(missing_slots=0,extra_slots=0,uv_exact=27,null_exact=17,nonnull_pointer_uv_physical_exact=10) and numeric_exact and keywords_exact)
    out["phase"]="actual_export_hierarchy"
    try:
        go=graph.actual_key(rd["m_GameObject"],rk[0]);need(go[0]==rk[0])
        q=hierarchy.observe(source_hierarchy,reader(ix[rk[0]][0],LIMIT),go[1],rk[1],fk[1])
        out["exported_hierarchy_observation"]=q
        out["exported_world_transform_verified"]=q["exported_world_transform_verified"]
    except Exception as e:
        out.update(exported_hierarchy_observation={"status":"UNPROVED","failure_type":type(e).__name__},exported_world_transform_verified=False)
    if transaction_hook is not None:
        out["phase"]="private_scene_shader_pointer_transaction"
        transaction_hook(project,root,paths,rows,materials,shader,materials_export,ix,traced,shaders,out)
    out["phase"]="final_export_input_rehash"
    rehash_inventory(folder,input_pins,zip2.fingerprint)
    out.update(final_export_input_rehashed=True,final_export_input_files=len(input_pins),
        source_export_identity_join_complete=out["full_physical_identity_gate"],independent_partial_measurements_complete=True,
        full_texture_payload_verified=False,full_scene_dependency_closure_verified=False)
def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","out","tool"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,original_scene_identity_verified=False,production_modified=False,XAPK=False)
    try:
        history();redirect_history();closure_history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) and a.tool.is_file())
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,tool=a.tool,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            private={}
            def hook(*args):capture(*args[:-1],o)
            direct.run(cfg,private,multi_geometry_hook=hook)
            need(private["source_owners_rehashed"] is True and o["independent_partial_measurements_complete"] is True)
        o.update(status="OBSERVED_SOURCE_EXPORT_IDENTITY_JOIN" if o["source_export_identity_join_complete"] else "PARTIAL_SOURCE_EXPORT_IDENTITY_JOIN",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="scene_export_join_contract" if str(e)=="scene_export_join_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_SCENE_EXPORT_JOIN "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SOURCE_EXPORT_IDENTITY_JOIN" else 2
class Controls(unittest.TestCase):
    def test_owner_class(self):
        self.assertEqual(owner_class("unity default resources",{},{}),"engine_builtin_owner_name")
        self.assertEqual(owner_class("data",{},{"Raft_Data/data":1}),"manifest_present_unstaged")
        self.assertEqual(owner_class("data",{"data":1},{}),"authenticated_serialized_owner")
    def test_closure(self):
        paths={"a":1,"b":2};edges={"a":["dir/b","unity default resources"],"b":["a","missing"]}
        s,m=owner_closure({"a"},paths,{},lambda n:edges[n])
        self.assertEqual(s,{"a","b"});self.assertEqual(m,{"engine_builtin_owner_name":1,"not_in_manifest_owner_map":1})
    def test_path(self):
        with self.assertRaises(ValueError):basename("..")
    def test_nonexportable_engine(self):
        from scripts.verify_exported_material_texture_links import BUILTIN
        g=sorted(BUILTIN)[0];r=dict(exportable=False,export=dict(file_id=48,guid=g,type=0),collection_type="RedirectExportCollection")
        q,p,_=classify_target([r]);self.assertEqual(q["classification"],"engine_redirect")
        self.assertEqual(compare_pointer(dict(fileID="48",guid=g,type="0"),"owner",p),"exact_engine_reference")
        self.assertEqual(compare_pointer(dict(fileID="49",guid=g,type="0"),"owner",p),"engine_reference_mismatch")
    def test_duplicate_trace(self):
        self.assertEqual(classify_target([{},{}])[0]["classification"],"ambiguous")
    def test_nonexportable_custom(self):
        r=dict(exportable=False,export=dict(file_id=4800000,guid="1"*32,type=3))
        self.assertEqual(classify_target([r])[0]["classification"],"nonexportable_nonengine")
    def test_typed_texture_env(self):
        from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
        from tools.gt_distinct_rank_candidate import audit as candidate
        body="""Material:
  m_SavedProperties:
    m_TexEnvs:
      - _Fixture:
          m_Texture: {fileID: 2800000, guid: 12345678901234567890123456789012, type: 3}
          m_Scale: {x: 1, y: 1}
          m_Offset: {x: 0, y: 0}
"""
        t=candidate.typed_material(body)
        self.assertEqual(normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"],exported=True)["_Fixture"],((2800000,"12345678901234567890123456789012",3),(1.,1.,0.,0.)))
    def test_rehash_inventory(self):
        from scripts.gt_zip2_payloads import fingerprint
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);p=folder/"fixture";p.write_bytes(b"input")
            pins={"fixture":fingerprint(p)}
            rehash_inventory(folder,pins,fingerprint)
            with self.assertRaises(ValueError):rehash_inventory(folder,("shader",1),fingerprint)
            p.write_bytes(b"changed")
            with self.assertRaises(ValueError):rehash_inventory(folder,pins,fingerprint)
            p.write_bytes(b"input");(folder/"extra").touch()
            with self.assertRaises(ValueError):rehash_inventory(folder,pins,fingerprint)
    def test_history(self):history();redirect_history();closure_history()
    def test_hierarchy_controls(self):
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(hierarchy.Controls)
        result=unittest.TestResult();suite.run(result)
        self.assertEqual(result.testsRun,5);self.assertTrue(result.wasSuccessful())
if __name__=="__main__":raise SystemExit(main())
