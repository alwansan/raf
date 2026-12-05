"""Private source-data assembly for deferred three-slot renderer.
Two property-layout-only diagnostic shaders deliberately do not represent
original shader programs. Inactive authored prefab tests exact local PPtrs,
not the original scene, runtime material upload or renderer color.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_direct_multi_native_bundle as native
from tools.white_mesh_batch import wm01_direct_multi_geometry_bundle as geo
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_material_bundle as mat
from tools.white_mesh_batch import wm01_shadow_default_routers as shadow
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,signed_pptr,uv_bits,exact_local
P=native.P;need=native.need
def history():
    native.history();shadow.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47473608100.json").read_text());q=a["observation"]
    need(a["run"]==47473608100 and a["job"]==145527763543 and a["head"]=="ea5078d16437b4f84d9a2f5f3cba9eb37b137288" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15913201165)
    need(q["router_bundles_built"]==2 and q["registered_pairs"]==q["decoded_pairs"]==q["named_graph_exact_pairs"]==48 and q["exact_io_pairs"]==8 and q["strict_original_shader_admitted"] is False)
    b=json.loads(Path("clients/WHITE_MESH/actual-47464809425.json").read_text());q=b["observation"];s=b["stage"]
    need(b["run"]==47464809425 and b["head"]=="87ad0c194576258a490ebc1ae191b3e2ec460bb8" and b["conclusion"]=="success" and q["texture_rows_exact"]==10 and q["mips_exact"]==113 and q["raw_bytes_exact"]==16777416 and q["private_material_packet_verified"] is True and s["source_owners_rehashed"] is True)
def make_shader(parsed,index,keywords):
    props=parsed["m_PropInfo"]["m_Props"]
    need(len(props)==[16,27][index] and len({p["m_Name"] for p in props})==len(props))
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];need(len(names)==len(flags) and len(names)==len(set(names)))
    km=dict(zip(names,flags));need(set(keywords)<=set(km) and all(km[n] in (0,1) and re.fullmatch(r"[A-Za-z_]\w*",n) for n in keywords))
    decl=["#pragma "+("multi_compile_local" if km[n] else "multi_compile")+" __ "+n for n in sorted(keywords)]
    program=layout.PROGRAM.replace("#pragma only_renderers vulkan","\n".join(decl+["#pragma only_renderers vulkan"]))
    name=f"Hidden/WM01/MaterialLayoutOnly{index}"
    raw=("\n".join(["// AUTHORED INACTIVE MATERIAL DATA DIAGNOSTIC ONLY",f'Shader "{name}" {{',"Properties {",*[repair.serialize_row(parsed,x) for x in props],"}","SubShader { Pass {",program,"} }","}"])+"\n").encode()
    return raw,dict(ordinal=index,name=name,sha256=layout.digest(raw),properties=props,declared_keywords=[dict(name=n,flag=km[n]) for n in sorted(keywords)])
def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from tools.white_mesh_batch import wm01_direct_multi_closure as closure
    native.capture(a,root,paths,records,rows,materials,shader,out)
    geo.capture(a,root,paths,records,rows,materials,shader,out)
    q=P/"direct-native";packet=json.loads((q/"materials.json").read_text());native.material_gate(packet["materials"])
    refs=[tuple(x) for x in closure.select_multi(rows,materials)["material_refs"]]
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    keys=[]
    for k in refs:
        t=file(k[0]).objects[k[1]].read_typetree()
        sh=resolve_pointer(k[0],[x.path for x in file(k[0]).externals],t["m_Shader"]);need(sh is not None);keys.append(sh)
    need(keys[0]==shader and keys[1]==keys[2]!=keys[0])
    desc=[]
    for i,k in enumerate(keys[:2]):
        o=file(k[0]).objects[k[1]];need(o.type.name=="Shader")
        parsed=o.read_typetree()["m_ParsedForm"]
        kw=sorted({n for x in packet["materials"] if x["shader_ordinal"]==i for n in x["keywords"]})
        raw,row=make_shader(parsed,i,kw);desc.append(row);(P/f"layout{i}.shader").write_bytes(raw)
    (P/"assembly.json").write_text(json.dumps(dict(run_id=a.run_id,shaders=desc,material_sha256=layout.digest((q/"materials.json").read_bytes()),mesh_sha256=layout.digest((P/"direct-mesh"/"input.json").read_bytes())),sort_keys=True)+"\n")
    out.update(multi_assembly_packet_ready=True,multi_assembly_authored_layout_only=True,multi_assembly_property_counts=[len(x["properties"]) for x in desc],multi_assembly_saved_keyword_counts=[len(x["declared_keywords"]) for x in desc])
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not P.exists() and not geo.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,run_id=run,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_shader_programs_installed=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            native.direct.run(a,o,multi_geometry_hook=capture)
            need(o["source_owners_rehashed"] is True and o["multi_assembly_packet_ready"] is True and o["multi_native_providers_rehashed"]==o["multi_native_provider_count"] and o["multi_geometry_provider_rehashed"] is True)
            o["status"]="PREPARED_MULTI_MATERIAL_ASSEMBLY"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in ("multi_native_contract","multi_geometry_contract","multi_layout_repair_schema") else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_ASSEMBLY_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_MULTI_MATERIAL_ASSEMBLY" else 2
def observe_material(i,obj,x,assets):
    from tools.gt_top_original_renderer import probe
    t=obj.read_typetree();saved=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);expected={s["name"]:s for s in x["slots"]}
    shader=exact_local(obj,signed_pptr(t["m_Shader"]),assets[f"wm01_layout{x['shader_ordinal']}"])
    nonnull=null=uv=0
    for name in saved.keys()&expected.keys():
        ptr,transform=saved[name];slot=expected[name];uv+=uv_bits(transform)==slot["uv_bits"]
        if slot["texture"]==-1:null+=ptr==(0,0)
        else:nonnull+=exact_local(obj,ptr,assets[f"wm01_multi_native{slot['texture']}"])
    nums=mat.numeric(t);st=mat.state(t);kw=sorted(probe.keywords(t))==x["keywords"]
    q=dict(ordinal=i,shader_layout_pointer_exact=shader,slot_keys_exact=set(saved)==set(expected),nonnull_exact=nonnull,null_exact=null,uv_exact=uv,numeric_exact=all(nums[k]==x[k] for k in nums),scalar_state_exact=all(st[k]==x[k] for k in st),keywords_exact=kw)
    q["accepted"]=all(q[k] for k in ("shader_layout_pointer_exact","slot_keys_exact","numeric_exact","scalar_state_exact","keywords_exact")) and uv==nonnull+null==len(expected)==len(saved)
    return q
def observe_prefab(assets):
    go=assets["wm01_multi_prefab"];t=go.read_typetree();components=[]
    for row in t["m_Component"]:
        ptr=row.get("component") if isinstance(row,dict) else row[1]
        fid,pid=signed_pptr(ptr);need(fid==0 and pid!=0 and pid in go.assets_file.objects)
        comp=go.assets_file.objects[pid];ct=comp.read_typetree()
        need(exact_local(comp,signed_pptr(ct["m_GameObject"]),go));components.append((comp,ct))
    mesh=[(o,t) for o,t in components if o.type.name=="MeshFilter"];render=[(o,t) for o,t in components if o.type.name=="MeshRenderer"]
    need(len(mesh)==len(render)==1)
    f,ft=mesh[0];r,rt=render[0];ptrs=rt["m_Materials"];need(len(ptrs)==3)
    return dict(inactive=t["m_IsActive"] in (False,0),mesh_pointer_exact=exact_local(f,signed_pptr(ft["m_Mesh"]),assets["wm01_multi_geometry"]),ordered_material_pointers_exact=[exact_local(r,signed_pptr(x),assets[f"wm01_multi_material{i}"]) for i,x in enumerate(ptrs)])
def verify(stage_path,out,run):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_shader_programs_installed=False,original_material_binding_verified=False,original_renderer_draw_verified=False,full_original_mesh_serialization_exact=False,original_scene_identity_verified=False)
    try:
        import UnityPy
        from UnityPy.helpers.ResourceReader import get_resource_data
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from tools.gt_top_engine_mip_import import audit as tex
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_MULTI_MATERIAL_ASSEMBLY" and s["source_owners_rehashed"] is True and s["multi_assembly_packet_ready"] is True)
        q=P/"direct-native";m=json.loads((q/"materials.json").read_text());items=native.packet_gate(json.loads((q/"input.json").read_text()),m,run,q)
        g=P/"direct-mesh";x=geo.packet_bytes(json.loads((g/"input.json").read_text()),run,g)
        packet=json.loads((P/"assembly.json").read_text());need(packet["run_id"]==run and packet["material_sha256"]==layout.digest((q/"materials.json").read_bytes()) and packet["mesh_sha256"]==layout.digest((g/"input.json").read_bytes()))
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["status"]=="BUILT" and r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["packet_sha256"]==layout.digest((P/"assembly.json").read_bytes()))
        data=(P/"bundle"/"wm01-multi-assembly").read_bytes();need(0<len(data)<=128*1024**2 and layout.digest(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        expected={f"wm01_layout{i}":"Shader" for i in range(2)}|{f"wm01_multi_native{i}":"Texture2D" for i in range(10)}|{f"wm01_multi_material{i}":"Material" for i in range(3)}|{"wm01_multi_geometry":"Mesh","wm01_multi_prefab":"GameObject"}
        assets=serialized_container(owners[0],owners[0].read_typetree(),expected,o)
        o["bundle_bytes"]=len(data);o["phase"]="shader_layout"
        shader_rows=[]
        for i,p in enumerate(packet["shaders"]):
            t=assets[f"wm01_layout{i}"].read_typetree();z=t["m_ParsedForm"];need(z["m_Name"]==p["name"] and list(t["platforms"])==[18] and layout.digest((P/f"layout{i}.shader").read_bytes())==p["sha256"])
            shader_rows.append(dict(ordinal=i,properties_exact=z["m_PropInfo"]["m_Props"]==p["properties"],property_rows=len(z["m_PropInfo"]["m_Props"])))
        o["shader_layout_rows"]=shader_rows
        o["phase"]="texture_and_material"
        rows=[]
        for i,item in enumerate(items):
            obj=assets[f"wm01_multi_native{i}"];t=obj.read_typetree(check_read=False);raw=bytes(obj.read().get_image_data())
            rows.append(dict(ordinal=i,geometry_exact=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])==(item["width"],item["height"],item["mips"],item["format"],int(item["srgb"])),sampler_exact=tex.source_sampler(t)==item["source_sampler"],compressed_bytes_exact=raw==(q/item["raw_file"]).read_bytes(),mips=item["mips"],raw_bytes=len(raw)))
        o["texture_rows"]=rows
        mats=[observe_material(i,assets[f"wm01_multi_material{i}"],v,assets) for i,v in enumerate(m["materials"])]
        o["material_rows"]=mats
        o["phase"]="geometry_prefab"
        mesh=assets["wm01_multi_geometry"];t=mesh.read_typetree();geom=geo.compare(x,t,lambda n,off,size:bytes(get_resource_data(n,mesh.assets_file,off,size)))
        o["geometry"]=geom|dict(readable_diagnostic=t.get("m_IsReadable") is True,ordered_triangles=[z["indexCount"]//3 for z in t["m_SubMeshes"]])
        o["prefab"]=observe_prefab(assets)
        o.update(material_rows_exact=sum(z["accepted"] for z in mats),nonnull_edges_exact=sum(z["nonnull_exact"] for z in mats),null_edges_exact=sum(z["null_exact"] for z in mats),uv_slots_exact=sum(z["uv_exact"] for z in mats),texture_rows_exact=sum(z["geometry_exact"] and z["sampler_exact"] and z["compressed_bytes_exact"] for z in rows))
        need(all(z["properties_exact"] for z in shader_rows) and o["texture_rows_exact"]==10 and o["material_rows_exact"]==3 and o["nonnull_edges_exact"]==10 and o["null_edges_exact"]==17 and o["uv_slots_exact"]==27 and geom["normalized_geometry_exact"] and o["geometry"]["ordered_triangles"]==[2078,32160,1344] and o["prefab"]["inactive"] and o["prefab"]["mesh_pointer_exact"] and all(o["prefab"]["ordered_material_pointers_exact"]))
        o.update(status="OBSERVED_MULTI_MATERIAL_ASSEMBLY",phase="complete",inactive_authored_prefab_binding_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in ("multi_native_contract","multi_geometry_contract") else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_ASSEMBLY_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_MULTI_MATERIAL_ASSEMBLY" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_ordered_pointer(self):
        from types import SimpleNamespace as S
        f=S(objects={});a=S(path_id=1,assets_file=f);b=S(path_id=2,assets_file=f);f.objects={1:a,2:b}
        self.assertTrue(exact_local(a,(0,2),b));self.assertFalse(exact_local(a,(0,1),b));self.assertFalse(exact_local(a,(1,2),b))
    def test_signed_pointer(self):
        self.assertEqual(signed_pptr(dict(m_FileID=0,m_PathID=-1)),(0,-1))
    def test_uv(self):
        self.assertEqual(uv_bits([1.,1.,0.,0.]),[1065353216,1065353216,0,0])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id)
if __name__=="__main__":raise SystemExit(main())
