"""New bounded original renderer sample export with exact mesh and texture payload checks.

Only new single-slot second-shader graphs from the previously traced scene.
Select by authenticated source descriptors and provider budget, not names.
No shader/material changes or raster claim; private payload never published.
"""
import argparse,contextlib,gc,json,os,re,shutil,subprocess,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
import yaml
from tools.white_mesh_batch import wm01_restored_shader_bounded_scope as prior
from tools.white_mesh_batch import wm01_restored_shader_sample_payload as first_cohort
from tools.white_mesh_batch import wm01_sample_transform_discriminator as transform
from tools.white_mesh_batch import wm01_second_sample_cohort_payload as second_cohort
from tools.white_mesh_batch import wm01_scene_import_stage as imp
from tools.white_mesh_batch import wm01_scene_import_verify as iv
from tools.gt_distinct_rank_scene_draw import audit as draw
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS,meta_identity
from tools.white_mesh_batch import wm01_sample_scene_bundle as bundles
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import active_scene_native_mip as native
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hierarchy
from tools.white_mesh_batch import renderer_census as census
from tools.gt_top_resource_closure import probe as resources
from tools.gt_top_original_renderer import probe as graph
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_rank2_b46_provenance import audit as traces
from tools.gt_shader_fanout import audit as fanout
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,MAX_DEPTH
from scripts import gt_verify_original_mesh_export as geo,gt_zip2_payloads as zip2
from scripts.w1_probe_original_shader_links import resolve_pointer
need=tx.need
GIB=1024**3
MAX_PROVIDERS=6
MAX_PROVIDER_BYTES=4804912896
MAX_CASES=4

def history():
    second_cohort.history()
    a=tx.load(Path("clients/WHITE_MESH/actual-47551036997.json"));q=a["observation"]
    need(a["run_id"]==47551036997 and a["job_id"]==145770590619 and a["head_sha"]=="d74379318db2ca7f2a7ccebad608b455de60f1c7" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_DISJOINT_SECOND_COHORT_GRAPH_AND_PAYLOAD" and q["sample_payload_and_graph_exact"]==q["selected_new_graphs"]==4 and q["sample_texture_top_exact"]==q["selected_new_textures"]==12 and q["sample_texture_pixel_coordinates"]==9633792 and q["source_sample_hierarchy_depths"]=={"7":1,"9":3})
    need(q["second_material_overlap_with_first"]==q["second_mesh_overlap_with_first"]==q["second_texture_overlap_with_first"]==0 and q["transform_discriminator_complete_cases"]==4 and q["source_owners_rehashed"] is True and q["new_sample_input_rehashed"] is True)

def distinct_second(items,records):
    # Exact same immutable source and original deterministic chooser, before
    # choosing the new cohort. Exclude every previously selected material
    # and mesh (not merely the same renderer). Never publish source IDs.
    first,old_providers=first_cohort.choose(items,records)
    need(len(first)==4)
    old_mats={c["material"] for c in first};old_meshes={c["mesh"] for c in first}
    need(len(old_mats)==len(old_meshes)==4)
    remaining=[c for c in items if c["material"] not in old_mats and c["mesh"] not in old_meshes]
    second,providers=first_cohort.choose(remaining,records)
    need(len(second)==4 and not ({c["material"] for c in second}&old_mats) and not ({c["mesh"] for c in second}&old_meshes))
    return first,old_providers,second,providers,len(remaining)

def source_sample_chain(g,rid,fid):
    # The prior anchor-specific helper asserts exactly five ancestors.
    # New samples must preserve their own complete, reciprocally linked chain.
    go=local(g.body(rid)["m_GameObject"],g.table,{("GameObject",1)})
    need(local(g.body(fid)["m_GameObject"],g.table,{("GameObject",1)})==go and rid in g.ids(go) and fid in g.ids(go))
    need(flag(g.body(rid).get("m_Enabled"))[0] is True)
    chain=g.chain(g.transform_for(go),go)
    return sample_chain_values(chain,g.body(go)["m_Layer"])

def sample_chain_values(chain,layer):
    need(1<=len(chain)<=min(MAX_DEPTH,256) and all(a is True for a,_,_ in chain))
    need(type(layer) is int and 0<=layer<=31)
    return dict(layer=layer,chain=[hierarchy.local_trs(d) for _,_,d in chain])

def provider_admitted(names,records):
    if len(names)>MAX_PROVIDERS:return False
    sizes=[records.get("Raft_Data/"+n,(None,0))[1] for n in names]
    return all(0<n<=direct.MAX_STREAM_TOTAL for n in sizes) and sum(sizes)<=MAX_PROVIDER_BYTES

def choose(items,records):
    selected=[];names=set();mats=set();meshes=set();textures=set()
    while len(selected)<MAX_CASES:
        eligible=[r for r in items if r["material"] not in mats and r["mesh"] not in meshes and provider_admitted(names|r["providers"],records) and len(textures|r["textures"])<=24]
        if not eligible:break
        def score(r):
            more=r["providers"]-names
            return (sum(records["Raft_Data/"+n][1] for n in more),len(more),r["mesh_bytes"],r["row"]["scene"],r["row"]["renderer"])
        r=min(eligible,key=score);selected.append(r);names|=r["providers"];mats.add(r["material"]);meshes.add(r["mesh"]);textures|=r["textures"]
    return selected,names

def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    anchor=closure.select_multi(rows,materials);other=tx.shader_identity(paths,rows,materials,shader);key=(other["owner"],other["path_id"])
    keys=(shader,key)
    out["phase"]="source_nonanchor_sample_descriptors"
    mats,rs=prior.source_scope(paths,keys,materials,out)
    anchor_mats={tuple(x) for x in anchor["material_refs"] if x is not None};anchor_mesh=tuple(anchor["mesh"])
    pairs={}
    for r in rs:
        if r["scene"]!=anchor["scene"] or r["renderer"]==anchor["renderer"] or len(r["refs"])!=1 or r["refs"][0] not in mats:continue
        k=r["refs"][0]
        if mats[k]["shader"]!=1 or k in anchor_mats or r["mesh"]==anchor_mesh:continue
        pair=(k,r["mesh"])
        if pair not in pairs or r["renderer"]<pairs[pair]["renderer"]:pairs[pair]=r
    out["source_new_single_slot_pairs_in_anchor_scene"]=len(pairs)
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    def obj(k,typ):
        o=file(k[0]).objects.get(k[1]);need(o is not None and o.type.name==typ);return o
    # Bounded descriptor work; spread material identities before repeats.
    ordered=sorted(pairs)
    first=[];rest=[];seen=set()
    for p in ordered:
        (first if p[0] not in seen else rest).append(p);seen.add(p[0])
    examined=(first+rest)[:128]
    issues=Counter();items=[];texture_cache={};mesh_cache={}
    for mk,mesh in examined:
        r=pairs[(mk,mesh)]
        try:
            if mesh not in mesh_cache:
                mt=obj(mesh,"Mesh").read_typetree(check_read=False)
                q=direct.mesh_observation(mt,records)
                need(q["submeshes"]==1 and q["out_of_vertex_range_indices"]==0 and q["vertex_count"]<=direct.MAX_VERTICES and q["triangles"]<=direct.MAX_TRIANGLES)
                name,off,size=geo.source_stream_descriptor(mt["m_StreamData"])
                mesh_cache[mesh]=(name if size else None,q["vertex_extent"])
            name,mesh_bytes=mesh_cache[mesh]
        except Exception:issues["mesh_descriptor_unadmitted"]+=1;continue
        providers={name} if name else set();targets=mats[mk]["textures"]
        try:
            need(0<len(targets)<=8)
            for k in sorted(targets):
                if k not in texture_cache:
                    n,off,size,desc=native.descriptor(obj(k,"Texture2D").read_typetree(check_read=False))
                    need("Raft_Data/"+n in records and 0<=off and off+size<=records["Raft_Data/"+n][1])
                    texture_cache[k]=(n,size,desc)
                providers.add(texture_cache[k][0])
        except Exception:issues["texture_descriptor_unadmitted"]+=1;continue
        if not provider_admitted(providers,records):issues["provider_budget_unadmitted"]+=1;continue
        items.append(dict(row=r,material=mk,mesh=mesh,textures=targets,providers=providers,mesh_bytes=mesh_bytes))
    first,old_providers,chosen,providers,remaining=distinct_second(items,records)
    old_targets={k for c in first for k in c["textures"]}
    old_mips=sum(texture_cache[k][2]["mips"] for k in old_targets)
    old_bytes=sum(texture_cache[k][1] for k in old_targets)
    old_provider_bytes=sum(records["Raft_Data/"+n][1] for n in old_providers)
    # Historical aggregate commitments verify deterministic reproduction,
    # not independent original identity disclosure. Exact identities stay private.
    need(len(pairs)==571 and len(examined)==len(items)==128 and len(old_targets)==13 and old_mips==135 and old_bytes==10879256 and len(old_providers)==2 and old_provider_bytes==312860000)
    targets={k for c in chosen for k in c["textures"]}
    out.update(first_cohort_selection_reproduced=True,first_cohort_excluded_materials=4,first_cohort_excluded_meshes=4,remaining_descriptor_pairs=remaining,second_material_overlap_with_first=0,second_mesh_overlap_with_first=0,second_texture_overlap_with_first=len(targets&old_targets))
    out.update(source_descriptor_pairs_examined=len(examined),source_descriptor_pairs_admitted=len(items),source_descriptor_rejections=dict(issues),selected_new_graphs=len(chosen),selected_new_materials=len({c["material"] for c in chosen}),selected_new_meshes=len({c["mesh"] for c in chosen}),selected_new_textures=len(targets),selected_source_texture_mips=sum(texture_cache[k][2]["mips"] for k in targets),selected_source_texture_bytes=sum(texture_cache[k][1] for k in targets),selected_provider_count=len(providers),selected_provider_bytes=sum(records["Raft_Data/"+n][1] for n in providers))
    need(len(chosen)==4 and provider_admitted(providers,records) and out["selected_source_texture_bytes"]<=128*1024**2)
    out["phase"]="new_sample_source_hierarchy"
    g=Graph(list(file(anchor["scene"]).objects.values()))
    chains={};depths=Counter();failures=Counter()
    for c in chosen:
        r=c["row"]
        try:
            chain=source_sample_chain(g,r["renderer"],r["filter"])
            chains[r["renderer"]]=chain;depths[str(len(chain["chain"]))]+=1
        except Exception as e:
            failures[type(e).__name__]+=1
    out.update(source_sample_hierarchy_depths=dict(depths),source_sample_hierarchy_admitted=len(chains),source_sample_hierarchy_failure_types=dict(failures))
    need(len(chains)==len(chosen))
    del g;gc.collect()
    out["phase"]="bounded_authenticated_export_input"
    seeds={anchor["scene"],"globalgamemanagers.assets","resources.assets",key[0]}|{c["material"][0] for c in chosen}|{c["mesh"][0] for c in chosen}|{k[0] for k in targets}
    selected,missing=join.owner_closure(seeds,paths,records,lambda n:[x.path for x in file(n).externals])
    need(seeds<=selected and sum(records["Raft_Data/"+n][1] for n in selected)<=GIB and not (selected&providers))
    out.update(selected_serialized_owners=len(selected),selected_serialized_bytes=sum(records["Raft_Data/"+n][1] for n in selected),unavailable_external_owner_classes=dict(missing))
    need(shutil.disk_usage(root).free>=12*GIB)
    stage=root/"new-sample-input";folder=stage/"Raft_Data";folder.mkdir(parents=True,mode=0o700)
    for n in sorted(selected):
        need(zip2.fingerprint(paths[n])==tuple(records["Raft_Data/"+n][1:]))
        shutil.copyfile(paths[n],folder/n)
    # Global settings are pinned separately; exact stream providers acquired
    # one at a time to preserve the inherited per-provider and disk budgets.
    rel="Raft_Data/globalgamemanagers";need(rel in records and "globalgamemanagers" not in selected|providers)
    pattern="/Raft/"+rel+("/*" if records[rel][0]=="split" else "")
    try:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",pattern],capture_output=True,timeout=900);need(cp.returncode==0)
        got=zip2.stage(a.manifest.parent,root/"global-settings",[rel],byte_budget=64*1024**2)
        need(got["files_selected"]==1 and got["original_bytes_verified"]==records[rel][1] and got["file_sha256_and_size_verified"] and not got["git_lfs_used"])
    finally:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],capture_output=True,timeout=300);need(cp.returncode==0)
    shutil.move(root/"global-settings"/"Raft"/rel,folder/"globalgamemanagers")
    out["authenticated_sample_providers"]=0
    for n in sorted(providers):
        with tempfile.TemporaryDirectory(prefix="sample-provider-",dir=root) as d:
            progress={};p=direct.acquire_streams(a,Path(d),records,{n},progress)
            pin=tuple(records["Raft_Data/"+n][1:])
            need(progress["stream_provider_bytes_authenticated"]==pin[0] and zip2.fingerprint(p/n)==pin)
            shutil.move(p/n,folder/n);need(zip2.fingerprint(folder/n)==pin)
            out["authenticated_sample_providers"]+=1
    pins={n:tuple(records["Raft_Data/"+n][1:]) for n in selected|providers|{"globalgamemanagers"}}
    join.rehash_inventory(folder,pins,zip2.fingerprint)
    out["new_sample_input_verified"]=True
    files.clear();gc.collect()
    out["phase"]="fresh_private_sample_export"
    destination=root/"new-sample-output";w1=root/"sample-w1.json";b02=root/"sample-b02.json";rt=root/"sample-renderer.json"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w1),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b02),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(rt))
    with (root/"sample-export.log").open("wb") as log:
        child=subprocess.run(["dotnet",str(a.tool),str(stage),str(destination)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    out["new_export_child_exit"]=child.returncode;need(child.returncode==0)
    join.rehash_inventory(folder,pins,zip2.fingerprint)
    project=destination/"ExportedProject";w,b,t=(traces.load(p) for p in (w1,b02,rt))
    inst=w.get("export_instance")
    need(isinstance(inst,str) and re.fullmatch("[0-9a-f]{32}",inst) and all(q.get("schema_version")==1 and q.get("export_instance")==inst for q in (w,b,t)))
    out["new_same_instance_trace_exact"]=True
    out["phase"]="sample_physical_identity_and_saved_values"
    mkeys={(21,*c["material"]) for c in chosen};sk=(48,*key)
    mt=join.inspect_targets(w,mkeys|{sk});sp=mt[sk][1]
    need(sp is not None and mt[sk][0]["classification"]=="engine_redirect")
    rkeys={(cl,c["row"]["scene"],c["row"][n]) for c in chosen for cl,n in ((23,"renderer"),(33,"filter"))}|{(43,*c["mesh"]) for c in chosen}
    rt,stats=prior.trace_targets(t,rkeys)
    out["sample_renderer_mesh_trace_counts"]=stats
    tex=join.physical_texture_trace(w,{(28,*k) for k in targets})
    need(len(set(tex.values()))==len(tex))
    physical={k:census.export_key(v[1]) for k,v in mt.items() if v[0]["classification"]=="exportable_physical_candidate"}
    need(len(set(physical.values()))==len(physical))
    ix=resources.file_index(project,{x[0] for x in rt.values()}|{x[0] for x in physical.values()}|{p[1] for p in tex.values()})
    source=candidate.Frozen(SimpleNamespace(original=stage,manifest=a.manifest,out=a.out))
    out["sample_texture_targets_traced"]=len(tex);out["sample_texture_targets_physical"]=sum(p[1] in ix for p in tex.values())
    pixel=Counter();pixel_ok=set();coords=0
    for k in sorted(targets):
        p=tex.get((28,*k))
        if p is None or p[1] not in ix:pixel["missing_physical_texture"]+=1;continue
        try:
            fid,guid,kind=p;path,meta=ix[guid]
            q=resources.texture_check(source,k,path,meta,fid,int(kind),semantic_observation=True)
            status=q.get("source_declared_export_semantics",{}).get("status")
            pixel[status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH") else "semantic_unproved"]+=1
            coords+=q["pixel_coordinates_compared"]
            if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"):pixel_ok.add(k)
        except Exception:pixel["pixel_measurement_unproved"]+=1
    out.update(sample_texture_top_semantics=dict(pixel),sample_texture_pixel_coordinates=coords,sample_texture_top_exact=len(pixel_ok))
    results=[]
    for c in chosen:
        r=c["row"];mk=(21,*c["material"]);mm=physical.get(mk);rr=rt.get((23,r["scene"],r["renderer"]));ff=rt.get((33,r["scene"],r["filter"]));me=rt.get((43,*c["mesh"]))
        q=dict(graph_exact=False,material_exact=False,mesh_exact=False,texture_top_exact=c["textures"]<=pixel_ok,hierarchy_world_within_tolerance=False);results.append(q)
        try:
            need(None not in (mm,rr,ff,me) and rr[0]==ff[0] and all(x[0] in ix for x in (mm,rr,ff,me)))
            reader,_=join.safe_scene_reader(ix[rr[0]][0]);docs=graph.actual_docs(project,{rr[0]:{rr[1],ff[1]}},scene_snapshot=reader)
            rd,fd=docs[rr],docs[ff];need(rd[0]==23 and fd[0]==33 and join.cohort.scene_enabled(rd[1]["m_Enabled"]))
            go=graph.actual_key(rd[1]["m_GameObject"],rr[0])
            need(go==graph.actual_key(fd[1]["m_GameObject"],ff[0]) and graph.actual_key(fd[1]["m_Mesh"],ff[0])==me)
            ps=rd[1]["m_Materials"];need(len(ps)==1 and join.compare_pointer(ps[0],rr[0],mt[mk][1])=="exact_physical_reference")
            q["graph_exact"]=True
        except Exception:continue
        try:
            tr=mt[mk][2];need(tr is not None and graph.identity(tr["shader_source"])==key and graph.pointer(tr["shader_export"])==sp)
            body=resources.document(ix[mm[0]][0],mm[1],21);doc=yaml.load(body,Loader=fanout.UniqueLoader)["Material"]
            need(join.compare_pointer(doc["m_Shader"],mm[0],sp)=="exact_engine_reference")
            ok,measurement=prior.material_gate(mats[c["material"]],doc,candidate.typed_material(body),c["material"][0],mm[0],tex,ix)
            q["material_exact"]=ok;q["material_slot_counts"]=measurement["slot_counts"]
        except Exception:pass
        try:
            need(ix[me[0]][0].stat().st_size<=64*1024**2)
            mq=resources.mesh_check(source,c["mesh"],ix[me[0]][0],me[1])
            q["mesh_exact"]=mq["status"]=="MATCH";q["mesh_geometry_fields"]=mq["geometry_fields"];q["mesh_geometry_matched_fields"]=mq["matched_geometry_fields"]
        except Exception:pass
        try:
            h=hierarchy.observe(chains[r["renderer"]],reader(ix[rr[0]][0],join.LIMIT),go[1],rr[1],ff[1])
            q["hierarchy_world_within_tolerance"]=h["world_matrix_within_tolerance"] is True
            q["hierarchy_local_vectors_exact"]=h["local_trs_vectors_exact"];q["hierarchy_local_vectors_expected"]=h["local_trs_vectors_expected"]
        except Exception:pass
        try:
            d=transform.observe(chains[r["renderer"]],reader(ix[rr[0]][0],join.LIMIT),go[1],rr[1],ff[1])
            q["local_transform_discriminator"]=d
        except Exception as e:q["local_transform_discriminator"]={"aligned_comparison_complete":False,"failure_type":type(e).__name__}
    out["sample_observations"]=results
    out["transform_discriminator_complete_cases"]=sum(q.get("local_transform_discriminator",{}).get("aligned_comparison_complete") is True for q in results)
    out["sample_payload_and_graph_exact"]=sum(all(q[k] for k in ("graph_exact","material_exact","mesh_exact","texture_top_exact")) for q in results)
    source.cache.clear();gc.collect()
    join.rehash_inventory(folder,pins,zip2.fingerprint)
    out["new_sample_input_rehashed"]=True
    out["phase"]="sample_payload_gate"
    need(out["sample_payload_and_graph_exact"]==len(chosen)==4 and len(pixel_ok)==len(targets)==12)
    need(out["second_material_overlap_with_first"]==out["second_mesh_overlap_with_first"]==out["second_texture_overlap_with_first"]==0 and out["sample_texture_pixel_coordinates"]==9633792 and out["source_sample_hierarchy_depths"]=={"7":1,"9":3} and out["selected_source_texture_mips"]==126 and out["selected_source_texture_bytes"]==10704480 and out["selected_provider_count"]==1 and out["selected_provider_bytes"]==217498752 and out["transform_discriminator_complete_cases"]==4)
    need(all(q["hierarchy_world_within_tolerance"] is True for q in results))
    need([q["hierarchy_local_vectors_exact"] for q in results]==[20,23,23,23])
    out["phase"]="private_second_cohort_subset_stage"
    stage_batch(a,project,paths,rows,materials,shader,chosen,targets,mt,sp,physical,rt,tex,ix,source,out)


ROOT=Path("wm01-scene-import-private")
sha=tx.sha;load=tx.load

def reduce_sample(raw,go,rid,fid):
    d=hierarchy.SceneDocs(raw);observed=d.ancestry(go,rid,fid);need(1<=len(observed["chain"])<=min(MAX_DEPTH,256) and all(a for a,_ in observed["chain"]))
    t=d.transform(go);child=None;selected={rid,fid};updates={};pruned_components=0;pruned_children=0
    while t:
        b=d.body(t,{4,224});owner=hierarchy.local_id(b["m_GameObject"])
        body,ids=d.components(owner)
        kept=[i for i in ids if i==t or (owner==go and i in (rid,fid))]
        need(set(kept)==({t,rid,fid} if owner==go else {t}))
        c=[hierarchy.local_id(k) for k in b["m_Children"]];kids=[] if child is None else [child];need(all(k in c for k in kids))
        selected.update((owner,t));updates[owner]=("m_Component",["component: {fileID: "+str(i)+"}" for i in kept]);updates[t]=("m_Children",["{fileID: "+str(i)+"}" for i in kids])
        pruned_components+=len(ids)-len(kept);pruned_children+=len(c)-len(kids)
        child=t;t=hierarchy.local_id(b["m_Father"],True)
    need(len(selected)==2*len(observed["chain"])+2)
    pieces=["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"];external=set()
    for i in sorted(selected,key=lambda i:d.rows[i][2]):
        c,stripped,a,b=d.rows[i];need(not stripped)
        body=d.text[a:b]
        if i in updates:body=imp.replace_list(body,*updates[i])
        v=strict_mapping(body);need(len(v)==1)
        stack=[v]
        while stack:
            x=stack.pop()
            if isinstance(x,dict):
                if "fileID" in x:
                    need(set(x) in ({"fileID"},{"fileID","guid","type"}))
                    n=x["fileID"];g=x.get("guid","0"*32);k=x.get("type",0)
                    need(type(n) is int and type(k) is int and isinstance(g,str) and re.fullmatch("[0-9a-fA-F]{32}",g))
                    if g=="0"*32:need(k==0 and (n==0 or n in selected))
                    else:need(n!=0);external.add((g.lower(),n,k))
                else:stack.extend(x.values())
            elif isinstance(x,list):stack.extend(x)
        pieces.append(f"--- !u!{c} &{i}"+body)
        if not body.endswith("\n"):pieces.append("\n")
    result="".join(pieces).encode();need(len(result)<=4*1024**2)
    check=hierarchy.SceneDocs(result)
    need(check.ancestry(go,rid,fid)==observed and set(check.rows)==selected)
    for i in (rid,fid):
        x,y=check.rows[i],d.rows[i]
        need(check.text[x[2]:x[3]]==d.text[y[2]:y[3]])
    return result,observed,external,dict(scene_documents=len(selected),pruned_components=pruned_components,pruned_child_edges=pruned_children,renderer_filter_yaml_exact=True)


def stage_batch(a,project,paths,rows,materials,shader,chosen,targets,mt,sp,physical,rt,tex,ix,source,out):
    need(len(chosen)==4 and len(targets)==12 and not ROOT.exists())
    ident=tx.shader_identity(paths,rows,materials,shader)
    raw=tx.candidate_gate(a.candidate,a.verify,a.run_id,ident)
    guid=sha(("wm01-scene-candidate-v1:"+ident["raw_sha256"]+":"+sha(raw)).encode())[:32]
    need(guid not in RESERVED_META_GUIDS and not resources.file_index(project,{guid}))
    ROOT.mkdir(mode=0o700);folder=ROOT/"payload";folder.mkdir(mode=0o700)
    files={};cases=[];counts=[];scene_guids=set()
    def add(rel,data):
        dest=folder/rel;need(not dest.exists() and rel not in files)
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);files[rel]=sha(data)
    shpath="Assets/Wm01RecoveredSceneCandidate.shader"
    add(shpath,raw);add(shpath+".meta",tx.meta(guid))
    tex_packets={}
    for k in sorted(targets):
        fid,tg,kind=tex[(28,*k)];need(tg in ix)
        rel=imp.copy_asset(project,folder,ix[tg][0],tg,files)
        tex_packets[k]=dict(path=rel,guid=tg,file_id=fid)
    for i,c in enumerate(chosen):
        r=c["row"];rr=rt[(23,r["scene"],r["renderer"])];ff=rt[(33,r["scene"],r["filter"])];me=rt[(43,*c["mesh"])]
        mk=(21,*c["material"]);mg,fid=physical[mk]
        scene=ix[rr[0]][0];reader,_=join.safe_scene_reader(scene);original=reader(scene,join.LIMIT)
        docs=graph.actual_docs(project,{rr[0]:{rr[1],ff[1]}},scene_snapshot=reader)
        go=graph.actual_key(docs[rr][1]["m_GameObject"],rr[0]);need(go[0]==rr[0])
        subset,observed,external,count=reduce_sample(original,go[1],rr[1],ff[1])
        del original,docs
        known={(mg,fid,2),(mg,fid,3),(me[0],me[1],2),(me[0],me[1],3)}
        need(external<=known and {x[:2] for x in external}=={(mg,fid),me})
        sg=sha(("wm01-sample-subset-v1:"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg!=guid and sg not in RESERVED_META_GUIDS and sg not in scene_guids and not resources.file_index(project,{sg}));scene_guids.add(sg)
        scene_path=f"Assets/Wm01NewSample{i}.unity"
        add(scene_path,subset);add(scene_path+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
        mp=ix[mg][0];need(mp.suffix.lower()==".mat")
        matpath=imp.copy_asset(project,folder,mp,mg,files);meshpath=imp.copy_asset(project,folder,ix[me[0]][0],me[0],files)
        ab=mp.read_bytes();bb=tx.patch(ab,fid,sp,guid,mg);need(ab!=bb)
        (ROOT/f"case{i}-a0.mat").write_bytes(ab);(ROOT/f"case{i}-b0.mat").write_bytes(bb)
        doc=candidate.typed_material(resources.document(mp,fid,21));slots=imp.slot_packet(doc,mg)
        texp=[tex_packets[k] for k in sorted(c["textures"])]
        need({(x["guid"],x["file_id"]) for x in slots if x["file_id"]}=={(x["guid"],x["file_id"]) for x in texp})
        mesh=source.obj(c["mesh"],"Mesh").read_typetree(check_read=False)
        sub=mesh["m_SubMeshes"];need(len(sub)==1 and sub[0]["indexCount"]>0)
        chain=[dict(position=[d["m_LocalPosition"][k] for k in ("x","y","z")],rotation=[d["m_LocalRotation"][k] for k in ("x","y","z","w")],scale=[d["m_LocalScale"][k] for k in ("x","y","z")]) for _,d in observed["chain"]]
        world=draw.world([(True,"",d) for _,d in observed["chain"]])
        mat=dict(ordinal=0,path=matpath,guid=mg,file_id=fid,a_sha256=sha(ab),b_sha256=sha(bb),shader_a_guid=sp[1],shader_a_file_id=sp[0],keywords=sorted(graph.keywords(doc)),slots=slots)
        cases.append(dict(case_index=i,run_id=a.run_id,scene=scene_path,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],layer=observed["layer"],chain=chain,world=world,mesh=dict(path=meshpath,guid=me[0],file_id=me[1]),vertex_count=mesh["m_VertexData"]["m_VertexCount"],index_count=sub[0]["indexCount"],candidate=dict(path=shpath,guid=guid,file_id=4800000),materials=[mat],textures=texp))
        counts.append(count)
    need(len({q["materials"][0]["path"] for q in cases})==4 and len({q["mesh"]["path"] for q in cases})==4 and len(files)<=128)
    (ROOT/"input.json").write_text(json.dumps(dict(run_id=a.run_id,cases=cases,files=[dict(path=k,sha256=v) for k,v in sorted(files.items())]),sort_keys=True)+"\n")
    out.update(batch_staged=True,batch_cases=4,batch_texture_targets=12,cohort_index=2,batch_retained_scene_counts=counts,batch_payload_files=len(files),candidate_same_run_exact=True)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="entry",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        history();s=load(a.stage);need(s["status"]=="PREPARED_DISJOINT_SECOND_COHORT_SCENES" and s["batch_staged"] is True and s["cohort_index"]==2 and s["batch_texture_targets"]==12 and s["second_material_overlap_with_first"]==s["second_mesh_overlap_with_first"]==s["second_texture_overlap_with_first"]==0 and s["source_owners_rehashed"] is True and s["new_sample_input_rehashed"] is True)
        q=load(ROOT/"input.json");r=load(ROOT/"import.json");o["phase"]="actual_editor_receipt"
        cases=q["cases"];need(len(cases)==4 and [c["case_index"] for c in cases]==list(range(4)))
        code=int((ROOT/"editor-exit-code").read_text().strip())
        o.update(actual_editor_child_exit=code,rollback_bytes_exact=r.get("rollback_bytes_exact") is True,editor_arm_count=len(r.get("arms",[])))
        need(q["run_id"]==r["run_id"]==a.run_id==(ROOT/"editor-output-private").read_text().strip() and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True)
        for f in q["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
        for i,c in enumerate(cases):
            m=c["materials"][0]
            for arm in ("a","b"):need(sha((ROOT/f"case{i}-{arm}0.mat").read_bytes())==m[arm+"_sha256"])
        o["private_payload_unchanged"]=True
        o["arms"]=[]
        for x in r.get("arms",[])[:12]:
            safe=iv.safe_arm(x);safe["case_index"]=x.get("case_index");o["arms"].append(safe)
        need(r["private_stage_verified"] is True and r["complete"] is True and code==r["actual_child_code"]==0 and r["rollback_bytes_exact"] is True and len(r["arms"])==12)
        for i,c in enumerate(cases):
            arms=r["arms"][3*i:3*i+3]
            need([x["name"] for x in arms]==["A","B","A_rollback"] and all(x["case_index"]==i for x in arms))
            for x in arms:
                need(all(x.get(k) is True for k in iv.BOOLS) and x["hierarchy_depth"]==len(c["chain"]) and x["ordered_materials_exact"]==x["shader_references_exact"]==x["saved_keyword_rows_exact"]==1 and x["texture_slot_rows_exact"]==x["texture_slot_rows_expected"]==len(c["materials"][0]["slots"]) and x["physical_texture_targets_exact"]==len(c["textures"]) and x["shader_slot_exact"]==[True] and x["candidate_shader_error"] is False)
            need(arms[0]==dict(arms[2],name="A"))
        o.update(status="OBSERVED_FOUR_TRACED_SAMPLE_EDITOR_IMPORT_ABA",phase="complete",actual_material_shader_aba_verified=True,cohort_index=2,verified_cases=4,actual_editor_arms=12,full_original_scene_import_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_COHORT_IMPORT_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

def verify_bundle(a):
    history()
    s=load(a.stage);r=load(a.import_receipt)
    need(s["status"]=="PREPARED_DISJOINT_SECOND_COHORT_SCENES" and s["cohort_index"]==2 and s["batch_texture_targets"]==12 and r["status"]=="OBSERVED_FOUR_TRACED_SAMPLE_EDITOR_IMPORT_ABA" and r["cohort_index"]==2)
    q=load(ROOT/"input.json")
    need(q["run_id"]==a.run_id and [len(x["chain"]) for x in q["cases"]]==[7,9,9,9] and all(len(x["textures"])==3 for x in q["cases"]))
    rc=bundles.verify(a)
    o=load(a.out);o["cohort_index"]=2
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_SECOND_COHORT_BUNDLE_VERIFY "+json.dumps(o,sort_keys=True))
    return rc

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","verify","verify-bundle"))
    for n in ("manifest","tool","out","candidate","verify","stage","import-receipt","decoder"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    need(a.out is not None)
    if a.mode=="verify":return verify(a)
    if a.mode=="verify-bundle":return verify_bundle(a)
    need(all(getattr(a,n) is not None for n in ("manifest","tool","candidate","verify")))
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,XAPK=False,full_mip_runtime_parity=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id,tool=a.tool,candidate=a.candidate,verify=a.verify)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            tx.domain.direct.run(cfg,private,multi_geometry_hook=lambda *args:capture(*args[:-1],o))
            need(private["source_owners_rehashed"] is True and o["new_sample_input_rehashed"] is True and o["batch_staged"] is True)
        o.update(status="PREPARED_DISJOINT_SECOND_COHORT_SCENES",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_COHORT_IMPORT_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_DISJOINT_SECOND_COHORT_SCENES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_budget_and_diversity(self):
        records={"Raft_Data/a":("split",100),"Raft_Data/b":("split",200),"Raft_Data/c":("split",direct.MAX_STREAM_TOTAL+1)}
        def item(i,m,mesh,p):
            return dict(row=dict(scene="fixture",renderer=i),material=m,mesh=mesh,textures={i},providers={p},mesh_bytes=10)
        items=[item(1,1,1,"a"),item(2,1,2,"a"),item(3,2,2,"b"),item(4,3,3,"c")]
        got,names=choose(items,records)
        self.assertEqual([x["row"]["renderer"] for x in got],[1,3]);self.assertEqual(names,{"a","b"})
        self.assertFalse(provider_admitted({"c"},records))
    def test_variable_source_depth_and_activation(self):
        d=dict(m_LocalPosition=dict(x=0,y=0,z=0),m_LocalRotation=dict(x=0,y=0,z=0,w=1),m_LocalScale=dict(x=1,y=1,z=1))
        for depth in (1,3,5,8):
            self.assertEqual(len(sample_chain_values([(True,"bool",d)]*depth,2)["chain"]),depth)
        for chain in ([],[(False,"bool",d)],[(None,"unknown",d)]):
            with self.assertRaises(ValueError):sample_chain_values(chain,2)
        with self.assertRaises(ValueError):sample_chain_values([(True,"bool",d)],32)
    def test_variable_depth_reduced_scene(self):
        src,raw=hierarchy.Controls().fixture()
        result,obs,edges,counts=reduce_sample(raw,1,3,4)
        self.assertEqual(len(obs["chain"]),2);self.assertEqual(counts["scene_documents"],6);self.assertEqual(edges,set())
    def test_missing_provider_rejected(self):
        self.assertFalse(provider_admitted({"unknown"},{}))
if __name__=="__main__":raise SystemExit(main())
