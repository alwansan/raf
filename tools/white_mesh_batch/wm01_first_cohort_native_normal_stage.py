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
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b44_verify_material_colors import normalize_colors
from tools.white_mesh_batch import wm01_restored_shader_sample_payload as prior_cohort
from tools.white_mesh_batch import wm01_coverage_missing_case as prior_coverage
from PIL import Image,ImageChops
from tools.white_mesh_batch import wm01_native_normal_chain as native_chain
import math
need=tx.need
GIB=1024**3
MAX_PROVIDERS=6
MAX_PROVIDER_BYTES=4804912896
MAX_CASES=4

def history():
    prior_cohort.history();prior_coverage.history();native_chain.history()
    a=tx.load(Path("clients/WHITE_MESH/actual-47542271058.json"));q=a["observation"]
    need(a["run_id"]==47542271058 and a["job_id"]==145743003012 and a["head_sha"]=="397a48cd78a1a138b5fd5c05167ba2e452b47c9d" and a["conclusion"]=="success")
    need(q["selected_new_graphs"]==q["selected_new_materials"]==q["selected_new_meshes"]==4 and q["sample_payload_and_graph_exact"]==4 and q["selected_new_textures"]==q["sample_texture_top_exact"]==13 and q["selected_source_texture_mips"]==135 and q["selected_source_texture_bytes"]==10879256 and q["selected_provider_count"]==2 and q["selected_provider_bytes"]==312860000)

# Names are conventional hints only. No arbitrary original names or values
# escape the runner, and no claim about selected shader sampling follows.
ROLE_HINTS={
    "_MainTex":"main_color_hint","_BaseMap":"base_color_hint",
    "_BaseColorMap":"base_color_hint","_Albedo":"base_color_hint",
    "_AlbedoMap":"base_color_hint","_DetailAlbedoMap":"detail_color_hint",
    "_EmissionMap":"emission_hint","_EmissionTex":"emission_hint",
    "_BumpMap":"normal_hint","_NormalMap":"normal_hint",
    "_DetailNormalMap":"normal_hint","_MetallicGlossMap":"metallic_smoothness_hint",
    "_SpecGlossMap":"specular_hint","_OcclusionMap":"occlusion_hint",
    "_MaskMap":"mask_hint","_ParallaxMap":"height_hint"
}
TINT_HINTS={"_Color":"main_tint_hint","_BaseColor":"base_tint_hint","_EmissionColor":"emission_tint_hint","_TintColor":"tint_hint","_SpecColor":"specular_tint_hint"}
def rgba_census(image):
    im=image.convert("RGBA");n=im.width*im.height;need(0<n<=pixels.MAX_PIXELS)
    r,g,b,a=im.split();hi=ImageChops.lighter(ImageChops.lighter(r,g),b);lo=ImageChops.darker(ImageChops.darker(r,g),b)
    spread=ImageChops.subtract(hi,lo);hist=spread.histogram();ah=a.histogram()
    mask=a.point([0]+[255]*255);visible=spread.histogram(mask=mask)
    opaque=a.point([0]*255+[255]);opaque_hist=spread.histogram(mask=opaque)
    need(sum(hist)==sum(ah)==n and sum(visible)==n-ah[0] and sum(opaque_hist)==ah[255])
    return dict(decoded_top_pixels=n,alpha_zero=ah[0],alpha_opaque=ah[255],alpha_partial=n-ah[0]-ah[255],rgb_exact_neutral=hist[0],rgb_spread_ge12=sum(hist[12:]),nonzero_alpha_rgb_spread_ge12=sum(visible[12:]),opaque_rgb_spread_ge12=sum(opaque_hist[12:]),rgb_exact_black=hi.histogram()[0],rgb_exact_white=lo.histogram()[255])

def tint_class(rgba):
    need(len(rgba)==4 and all(type(x) in (int,float) and math.isfinite(x) for x in rgba))
    x=rgba[:3]
    return dict(rgb_exact_neutral=max(x)==min(x),rgb_spread_ge_12_over_255=max(x)-min(x)>=12/255,rgb_all_zero=all(v==0 for v in x),rgb_all_one=all(v==1 for v in x),alpha_zero=rgba[3]==0,alpha_one=rgba[3]==1,rgb_outside_unit_interval=any(v<0 or v>1 for v in x))

def source_texture(source,k):
    obj=source.obj(k,"Texture2D");tex=obj.read();st=getattr(tex,"m_StreamData",None);folder=source.a.original/"Raft_Data"
    if st is not None and st.size:folder=source.stream(Path(st.path.replace(chr(92),"/")).name)
    payload,_=pixels.exact_payload(tex,folder,source.a.manifest)
    im=pixels.decode_payload(tex,payload);tree=obj.read_typetree(check_read=False)
    q=rgba_census(im)
    for src,dst,allowed in (("m_TextureFormat","source_format",range(1,256)),("m_ColorSpace","source_color_space",(0,1)),("m_LightmapFormat","source_usage",range(12))):
        v=tree.get(src);q[dst]=v if type(v) is int and v in allowed else None
    # Use the same authoritative source-declared enum constants as the prior parity gate.
    from tools.gt_top_resource_closure import texture_observation as semantics
    q["normal_dxt5nm_declared"]=(q["source_format"],q["source_color_space"],q["source_usage"])==(semantics.normal.DXT5,0,semantics.normal.NORMALMAP_DXT5NM)
    q["raw_source_payload_authenticated"]=True
    return q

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
    chosen,providers=prior_cohort.choose(items,records)
    targets={k for c in chosen for k in c["textures"]}
    need(len(pairs)==571 and len(examined)==len(items)==128 and len(chosen)==4 and len(targets)==13 and sum(texture_cache[k][2]["mips"] for k in targets)==135 and sum(texture_cache[k][1] for k in targets)==10879256 and len(providers)==2 and sum(records["Raft_Data/"+n][1] for n in providers)==312860000)
    out["historical_first_cohort_selection_reproduced"]=True
    out.update(source_descriptor_pairs_examined=len(examined),source_descriptor_pairs_admitted=len(items),source_descriptor_rejections=dict(issues),selected_new_graphs=len(chosen),selected_new_materials=len({c["material"] for c in chosen}),selected_new_meshes=len({c["mesh"] for c in chosen}),selected_new_textures=len(targets),selected_source_texture_mips=sum(texture_cache[k][2]["mips"] for k in targets),selected_source_texture_bytes=sum(texture_cache[k][1] for k in targets),selected_provider_count=len(providers),selected_provider_bytes=sum(records["Raft_Data/"+n][1] for n in providers))
    need(len(chosen)>=2 and provider_admitted(providers,records) and out["selected_source_texture_bytes"]<=128*1024**2)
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
    out["phase"]="authenticated_source_color_census"
    source=candidate.Frozen(SimpleNamespace(original=stage,manifest=a.manifest,out=a.out))
    observed={k:source_texture(source,k) for k in sorted(targets)}
    out["texture_unique_source_censuses"]=len(observed)
    out["decoded_source_pixel_coordinates"]=sum(q["decoded_top_pixels"] for q in observed.values())
    need(len(observed)==13 and out["decoded_source_pixel_coordinates"]==11468800)
    results=[]
    for i,c in enumerate(chosen):
        m=mats[c["material"]];slots=[]
        for name,((fid,pid),uv) in sorted(m["slots"].items()):
            hint=ROLE_HINTS.get(name,"other_slot")
            if pid:
                key=resolve_pointer(c["material"][0],m["externals"],dict(m_FileID=fid,m_PathID=pid))
                need(key in observed and key in c["textures"])
                slots.append(dict(role_hint=hint,nonnull=True,texture=observed[key]))
            else:
                need(fid==0);slots.append(dict(role_hint=hint,nonnull=False))
        need(len(slots)==9 and sum(x["nonnull"] for x in slots)==[4,3,3,3][i])
        colors=normalize_colors(m["tree"]["m_SavedProperties"]["m_Colors"])
        tint=[dict(role_hint=TINT_HINTS.get(name,"other_color_slot"),**tint_class(v)) for name,v in sorted(colors.items())]
        results.append(dict(case_index=i,source_texture_slots=slots,serialized_color_slot_classes=tint,source_depth=len(chains[c["row"]["renderer"]]["chain"]),all_source_texture_roles_proven=False))
    out["cases"]=results
    need([q["source_depth"] for q in results]==[7,9,10,10])
    out["achromatic_runtime_case_index"]=3
    out["source_color_census_cases"]=len(results)
    out.update(native_chain.stage_source(a,source,chosen))
    source.cache.clear();gc.collect()
    join.rehash_inventory(folder,pins,zip2.fingerprint)
    out["new_sample_input_rehashed"]=True
    out["phase"]="complete_source_color_census"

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
        o.update(status="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NATIVE_NORMAL_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN" else 2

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
    def test_color_alpha_partitions(self):
        im=Image.new("RGBA",(4,1));im.putdata([(255,255,255,255),(0,0,0,255),(200,10,10,0),(20,30,45,100)])
        q=rgba_census(im)
        self.assertEqual(q["decoded_top_pixels"],4);self.assertEqual(q["alpha_zero"],1);self.assertEqual(q["alpha_partial"],1);self.assertEqual(q["alpha_opaque"],2)
        self.assertEqual(q["rgb_spread_ge12"],2);self.assertEqual(q["nonzero_alpha_rgb_spread_ge12"],1);self.assertEqual(q["opaque_rgb_spread_ge12"],0)
        self.assertEqual(q["rgb_exact_white"],1);self.assertEqual(q["rgb_exact_black"],1)
    def test_tint_class(self):
        self.assertTrue(tint_class((1.,1.,1.,1.))["rgb_all_one"])
        self.assertTrue(tint_class((.9,.2,.2,.5))["rgb_spread_ge_12_over_255"])
        self.assertFalse(tint_class((.2,.2,.2,1.))["rgb_spread_ge_12_over_255"])
    def test_missing_provider_rejected(self):
        self.assertFalse(provider_admitted({"unknown"},{}))
if __name__=="__main__":raise SystemExit(main())
