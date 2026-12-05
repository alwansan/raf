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
    first_cohort.history()
    a=tx.load(Path("clients/WHITE_MESH/actual-47546219935.json"));q=a["observation"];s=a["stage"]
    need(a["run_id"]==47546219935 and a["job_id"]==145755327506 and a["head_sha"]=="5a11f4259b1d838616b293530f532ea16006790d" and a["conclusion"]=="success")
    need(q["verified_binary_cases"]==4 and q["editor_scene_bundles_built"]==12 and q["total_exact_candidate_pairs_across_cases"]==2096)
    need(s["selected_new_graphs"]==s["selected_new_materials"]==s["selected_new_meshes"]==4 and s["selected_new_textures"]==13 and s["selected_source_texture_mips"]==135 and s["selected_source_texture_bytes"]==10879256 and s["selected_provider_count"]==2 and s["selected_provider_bytes"]==312860000)
    c=tx.load(Path("clients/WHITE_MESH/actual-47550056890.json"))
    need(c["run_id"]==47550056890 and c["job_id"]==145767441468 and c["head_sha"]=="389b141827100d62ad0ae8c68420eaccc79b8f56" and c["conclusion"]=="success" and c["authored_controls"]==7)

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
    need(out["sample_payload_and_graph_exact"]==len(chosen) and len(pixel_ok)==len(targets))

def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","tool","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,XAPK=False,full_mip_runtime_parity=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id,tool=a.tool)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            tx.domain.direct.run(cfg,private,multi_geometry_hook=lambda *args:capture(*args[:-1],o))
            need(private["source_owners_rehashed"] is True and o["new_sample_input_rehashed"] is True)
        o.update(status="OBSERVED_DISJOINT_SECOND_COHORT_GRAPH_AND_PAYLOAD",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_SAMPLE_COHORT_PAYLOAD "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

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
    def test_disjoint_second_selection(self):
        records={"Raft_Data/a":("split",100)}
        def item(i,m,mesh):return dict(row=dict(scene="fixture",renderer=i),material=m,mesh=mesh,textures={i},providers={"a"},mesh_bytes=i)
        rows=[item(i,i,i) for i in range(1,9)]+[item(9,1,9),item(10,10,2)]
        first,_,second,_,remaining=distinct_second(rows,records)
        self.assertEqual([x["material"] for x in first],[1,2,3,4])
        self.assertEqual([x["material"] for x in second],[5,6,7,8])
        self.assertEqual(remaining,4)
        with self.assertRaises(ValueError):distinct_second(rows[:7],records)
    def test_missing_provider_rejected(self):
        self.assertFalse(provider_admitted({"unknown"},{}))
if __name__=="__main__":raise SystemExit(main())
