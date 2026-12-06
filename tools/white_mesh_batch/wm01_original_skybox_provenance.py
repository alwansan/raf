"""Source-only provenance of the actual default skybox reflection edge.
Reproduce the exact admitted scene, identify named serialized roles, owner
versions and bounded cube/2D dimensionality population. Inspect the typed
skybox shader and material rather than guessing a replacement. No stream
acquisition, original pixels, names, shader code or runtime claim.
"""
import argparse,contextlib,json,math,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from tools.white_mesh_batch import wm01_original_cubemap_payload as prior
from tools.white_mesh_batch import wm01_cubemap_native_candidates as native
from tools.gt_top_original_renderer.probe import keywords
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
base=prior.base;ambient=prior.ambient;closure=prior.closure;need=prior.need
ROLES={"m_GeneratedSkyboxReflection","m_DefaultReflection","m_DefaultReflectionTexture","m_CustomReflection","m_SkyboxMaterial"}
def version(f):
    v=getattr(f,"unity_version",None)
    h=getattr(getattr(f,"header",None),"version",None)
    return dict(unity_version=v if type(v) is str and re.fullmatch(r"[0-9]{1,4}\.[0-9]{1,3}\.[0-9]{1,4}[abfp][0-9]{1,4}",v) else "unproved",
        serialized_file_format=h if type(h) is int and 1<=h<=100 else None)
def pointer(v):return type(v) is dict and set(v)=={"m_FileID","m_PathID"}
def role(field):return field if field in ROLES else "other_direct_field"
def exact_descriptors(cube,legacy,expanded):
    # Reproduce both historical contracts without changing either baseline.
    desc,*_=prior.descriptor(cube)
    need(desc==legacy and desc["format"]==24 and desc["six_face_chain_extent_state"]=="unsupported_format")
    saved=prior.BLOCK_BYTES.copy()
    try:
        prior.BLOCK_BYTES[24]=16
        desc,_,_,_,_,levels=prior.descriptor(cube)
    finally:
        prior.BLOCK_BYTES.clear();prior.BLOCK_BYTES.update(saved)
    need(desc==expanded and levels==native.bc.extent(128,8) and desc["payload_bytes"]==6*sum(levels)==131232)
    return True
def propmap(rows):
    need(type(rows) is list and len(rows)<=4096)
    result={}
    for item in rows:
        need(type(item) in (list,tuple) and len(item)==2 and type(item[0]) is str and item[0] not in result)
        result[item[0]]=item[1]
    return result
def material(mat,parsed):
    p=mat["m_SavedProperties"];props=parsed["m_PropInfo"]["m_Props"]
    need(type(props) is list and len(props)<=256)
    names={r["m_Name"]:r["m_Type"] for r in props}
    need(len(names)==len(props) and all(type(n) is str and type(v) is int and 0<=v<=32 for n,v in names.items()))
    result={}
    for k in ("m_TexEnvs","m_Floats","m_Colors","m_Ints"):
        if k not in p:result[k]={"state":"absent"};continue
        try:m=propmap(p[k])
        except ValueError:
            result[k]=dict(state="unproved_pair_schema",entries=len(p[k]) if isinstance(p[k],list) else None);continue
        finite=lambda x:type(x) in (int,float) and math.isfinite(x)
        good=lambda x:all(finite(x.get(c)) for c in ("r","g","b","a")) if k=="m_Colors" and isinstance(x,dict) else finite(x) if k in ("m_Floats","m_Ints") else False
        result[k]=dict(state="observed",entries=len(m),declared_name_matches=sum(n in names for n in m),
            undeclared_names=sum(n not in names for n in m),declared_type_counts=dict(Counter(str(names[n]) for n in m if n in names)),
            finite_numeric_or_color_entries=sum(good(x) for x in m.values()))
    saved=keywords(mat);kn=parsed.get("m_KeywordNames",[])
    need(type(kn) is list and len(kn)==len(set(kn))<=256)
    return dict(shader_properties=len(names),shader_property_type_counts=dict(Counter(str(t) for t in names.values())),
        saved_property_groups=result,saved_keyword_count=len(saved),saved_keywords_in_shader=sum(n in kn for n in saved),shader_keyword_count=len(kn))
def route_census(tree):
    parsed=tree["m_ParsedForm"];subs=parsed["m_SubShaders"];need(type(subs) is list and 0<len(subs)<=16)
    passes=[p for s in subs for p in s["m_Passes"]];need(0<len(passes)<=32)
    platforms=tree["platforms"];need(type(platforms) is list and len(platforms)<=16 and all(type(p) is int and 0<=p<=255 for p in platforms))
    lengths=tree["decompressedLengths"]
    sizes=[n for group in lengths for n in (group if isinstance(group,list) else [group])]
    need(all(type(n) is int and 0<n<=128*1024**2 for n in sizes) and sum(sizes)<=128*1024**2)
    tables=[records(s) for p,s in decoded_platforms(tree) if p==4]
    need(len(tables)<=1)
    rows=[];distinct=set();total=0
    import hashlib
    for i,p in enumerate(passes):
        r=dict(pass_ordinal=i,pass_type=p["m_Type"],vertex_variants=0,fragment_variants=0,exact_pairs=0,linked_pairs=0,link_unproved_pairs=0)
        if p["m_Type"]!=0 or not tables:rows.append(r);continue
        maps=[]
        for stage,field in ((1,"progVertex"),(0,"progFragment")):
            m={}
            for bucket,ordinal,v in stage_variants(p[field]):
                k=(bucket,variant_key(v));need(k not in m);m[k]=v
            need(len(m)<=128);maps.append(m)
        v,f=maps;common=set(v)&set(f);total+=len(common);need(total<=256)
        r.update(vertex_variants=len(v),fragment_variants=len(f),exact_pairs=len(common),orphan_vertex=len(v)-len(common),orphan_fragment=len(f)-len(common))
        for k in common:
            try:
                a,_=linked_program(v[k],tables[0],1);b,_=linked_program(f[k],tables[0],0)
                need(0<len(a)<=1024**2 and 0<len(b)<=1024**2)
            except Exception:r["link_unproved_pairs"]+=1;continue
            r["linked_pairs"]+=1
            distinct.update((stage,hashlib.sha256(code).digest()) for stage,code in ((1,a),(0,b)))
        rows.append(r)
    return dict(platform_codes=platforms,subshader_count=len(subs),pass_count=len(passes),pass_rows=rows,
        exact_source_pairs=total,linked_source_pairs=sum(r["linked_pairs"] for r in rows),distinct_linked_stage_programs=len(distinct),translation_verified=False)
def dimensions(f,selected):
    counts={};pop={}
    for typ,limit in (("Cubemap",64),("Texture2D",32)):
        objs=[x for x in f.objects.values() if x.type.name==typ]
        objs.sort(key=lambda x:x.path_id)
        if typ=="Cubemap":
            objs.sort(key=lambda x:x.path_id!=selected)
        sample=objs[:limit];c=Counter();admitted=0
        for x in sample:
            d,state=closure.safe_read(x)
            if d is None:c[state]+=1;continue
            im,dim=d.get("m_ImageCount"),d.get("m_TextureDimension")
            if type(im) is int and 0<im<=4096 and type(dim) is int and 0<=dim<=16:
                c["image_"+str(im)+"_dimension_"+str(dim)]+=1;admitted+=1
            else:c["schema_unproved"]+=1
        pop[typ]=dict(headers=len(objs),sampled=len(sample),admitted=admitted,dimension_counts=dict(c),whole_population_sampled=len(objs)==len(sample))
    return pop
def run(a,o):
    old,sp,previous,c=prior.history();h=native.history();legacy=native.bc.history()["descriptor"]
    need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
    cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    original=base.illumination
    def hook(*args):
        records_=args[3]
        def observe(g,chosen,chains,owner,paths,file):
            q=original(g,chosen,chains,owner,paths,file)
            need(q==old and ambient.spatial.spatial(g,chosen,chains,owner,paths,file)==sp and closure.audit(g,chosen,chains,owner,paths,file,records_,previous)==c)
            o["phase"]="exact_source_roles"
            ids=[i for i,x in g.table.items() if x.type.name=="RenderSettings"];need(len(ids)==1)
            d=g.body(ids[0]);need(d["m_DefaultReflectionMode"]==0)
            def resolve(n,p):
                k=resolve_pointer(n,[x.path for x in file(n).externals],p)
                if k is None or k[0] not in paths:return k,None
                return k,file(k[0]).objects.get(k[1])
            cubes=[]
            for name,p in d.items():
                if not pointer(p):continue
                k,obj=resolve(owner,p)
                if obj is not None and obj.type.name=="Cubemap":cubes.append((name,k,obj))
            need(len(cubes)==1)
            o["phase"]="exact_cube_descriptor"
            name,k,obj=cubes[0];cube,state=closure.safe_read(obj);need(state=="decoded")
            need(exact_descriptors(cube,legacy,h["source_descriptor"]))
            o.update(same_cubemap_descriptor=True,legacy_and_bc6h_descriptor_contracts_exact=True,exact_cubemap_edge_role=role(name))
            o["phase"]="exact_skybox_material_pointer"
            m,mo=resolve(owner,d["m_SkyboxMaterial"]);need(mo is not None and mo.type.name=="Material")
            o["phase"]="skybox_material_body"
            mat,state=closure.safe_read(mo);need(state=="decoded")
            o["phase"]="skybox_shader_pointer"
            sk,so=resolve(m[0],mat["m_Shader"]);need(so is not None and so.type.name=="Shader")
            o["phase"]="skybox_shader_body"
            tree,state=closure.safe_read(so);need(state=="decoded")
            o["phase"]="owner_version_contract"
            o.update(source_default_reflection_mode=0,exact_cubemap_edge_role=role(name),custom_reflection_pointer_null=resolve(owner,d["m_CustomReflection"])[0] is None,
                same_cubemap_descriptor=True,owner_versions={label:version(file(n)) for label,n in (("render_settings",owner),("cubemap",k[0]),("skybox_material",m[0]),("skybox_shader",sk[0]))})
            o["phase"]="cube_dimension_population";o["cube_owner_dimension_population"]=dimensions(file(k[0]),k[1])
            o["phase"]="skybox_material_contract";o["skybox_material"]=material(mat,tree["m_ParsedForm"])
            o["phase"]="skybox_route_contract";o["skybox_routes"]=route_census(tree)
            return q
        base.illumination=observe
        try:base.capture(*args[:-1],{})
        finally:base.illumination=original
    stage={};base.direct.run(cfg,stage,multi_geometry_hook=hook)
    need(stage["source_owners_rehashed"] is True and o["same_cubemap_descriptor"] is True)
    o.update(status="OBSERVED_ORIGINAL_SKYBOX_REFLECTION_PROVENANCE",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,original_skybox_render_verified=False,original_face_order_verified=False,original_dimension_semantics_verified=False,original_signedness_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ORIGINAL_SKYBOX_PROVENANCE "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):prior.history();native.history()
    def test_version(self):
        q=version(SimpleNamespace(unity_version="2021.3.45f2",header=SimpleNamespace(version=22)))
        self.assertEqual(q,dict(unity_version="2021.3.45f2",serialized_file_format=22))
        self.assertEqual(version(SimpleNamespace(unity_version="private"))["unity_version"],"unproved")
    def test_exact_descriptor_classifier(self):
        old=native.bc.history()["descriptor"];expanded=native.history()["source_descriptor"]
        cube=dict(m_Width=128,m_Height=128,m_MipCount=8,m_TextureFormat=24,m_ImageCount=6,m_TextureDimension=2,m_CompleteImageSize=21872,m_ColorSpace=0,m_StreamData=dict(path="x.resS",offset=0,size=131232))
        self.assertTrue(exact_descriptors(cube,old,expanded))
        self.assertNotIn(24,prior.BLOCK_BYTES)
        cube["m_Width"]=64
        with self.assertRaises(ValueError):exact_descriptors(cube,old,expanded)
        self.assertNotIn(24,prior.BLOCK_BYTES)
    def test_role_and_map(self):
        self.assertEqual(role("m_GeneratedSkyboxReflection"),"m_GeneratedSkyboxReflection")
        self.assertEqual(role("private_name"),"other_direct_field")
        self.assertEqual(propmap([("a",1)]),{"a":1})
        with self.assertRaises(ValueError):propmap([("a",1),("a",2)])
if __name__=="__main__":raise SystemExit(main())
