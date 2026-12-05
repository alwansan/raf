"""Joint source-data bundle with three exact fixed ForwardBase bodies, not a runtime result."""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_multi_material_assembly as assembly
from tools.white_mesh_batch import wm01_multi_fixed_forward as fixed
from tools.white_mesh_batch import wm01_shadow_default_routers as router
from tools.white_mesh_batch import wm01_shadow_adapter_groups as audit
P=assembly.P;need=assembly.need;native=assembly.native;geo=assembly.geo;layout=assembly.layout
history=fixed.history;capture=fixed.capture;observe_prefab=assembly.observe_prefab
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not P.exists() and not geo.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,run_id=run,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_shader_programs_installed=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            native.direct.run(a,o,multi_geometry_hook=capture)
            need(o["source_owners_rehashed"] is True and o["multi_assembly_packet_ready"] is True and o["fixed_forward_offline_exact"]==3 and o["multi_native_providers_rehashed"]==o["multi_native_provider_count"] and o["multi_geometry_provider_rehashed"] is True)
            o["status"]="PREPARED_MULTI_FIXED_FORWARD"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in ("multi_native_contract","multi_geometry_contract","multi_layout_repair_schema") else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIXED_FORWARD_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_MULTI_FIXED_FORWARD" else 2
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,original_shader_programs_installed=False,original_material_binding_verified=False,original_renderer_draw_verified=False,full_original_mesh_serialization_exact=False,original_scene_identity_verified=False)
    try:
        import UnityPy
        from UnityPy.helpers.ResourceReader import get_resource_data
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from tools.gt_top_engine_mip_import import audit as tex
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_MULTI_FIXED_FORWARD" and s["source_owners_rehashed"] is True and s["multi_assembly_packet_ready"] is True and s["fixed_forward_offline_exact"]==3)
        q=P/"direct-native";m=json.loads((q/"materials.json").read_text());items=native.packet_gate(json.loads((q/"input.json").read_text()),m,run,q)
        g=P/"direct-mesh";x=geo.packet_bytes(json.loads((g/"input.json").read_text()),run,g)
        packet=json.loads((P/"assembly.json").read_text());need(packet["run_id"]==run and packet["material_sha256"]==layout.digest((q/"materials.json").read_bytes()) and packet["mesh_sha256"]==layout.digest((g/"input.json").read_bytes()))
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["status"]=="BUILT" and r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["packet_sha256"]==layout.digest((P/"assembly.json").read_bytes()))
        data=(P/"bundle"/"wm01-multi-fixed-forward").read_bytes();need(0<len(data)<=128*1024**2 and layout.digest(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        expected={f"wm01_layout{i}":"Shader" for i in range(5)}|{f"wm01_multi_native{i}":"Texture2D" for i in range(10)}|{f"wm01_multi_material{i}":"Material" for i in range(3)}|{"wm01_multi_geometry":"Mesh","wm01_multi_prefab":"GameObject"}
        assets=serialized_container(owners[0],owners[0].read_typetree(),expected,o)
        o["bundle_bytes"]=len(data);o["phase"]="shader_layout"
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        need(packet["fixed_forward_diagnostic_only"] is True and len(packet["shaders"])==5)
        shader_rows=[];o["shader_layout_rows"]=shader_rows;controls={}
        def load_shader(i):
            p=packet["shaders"][i];t=assets[f"wm01_layout{i}"].read_typetree();z=t["m_ParsedForm"]
            need(p["ordinal"]==i and z["m_Name"]==p["name"] and list(t["platforms"])==[18] and layout.digest((P/f"layout{i}.shader").read_bytes())==p["sha256"])
            passes=[x for sub in z["m_SubShaders"] for x in sub["m_Passes"]];need(len(passes)==1)
            (platform,segments),=list(decoded_platforms(t));need(platform==18)
            return z,passes[0],records(segments)
        for i in (3,4):
            z,p,entries=load_shader(i);tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700)
            a=router.base.sample.pass_modules(p,entries,decoder,tmp,binding_audit=True)
            tables=audit.cal.metadata_tables(p,entries)
            controls[i]=(audit.cal.calibrate(tables,a["4"]) if i==3 else audit.shared.calibrate_control(tables,a["4"]))|dict(measurement_complete=True)
        o["same_run_dxc_controls"]={str(k):v for k,v in controls.items()}
        need(controls[3]["image_candidates"]==controls[3]["sampler_candidates"]==["tag08_set0_low8"] and controls[4]["shared_sentinel_calibrated"] is True and controls[4]["shared_sentinel"]==-1)
        for i in range(3):
            expected=packet["shaders"][i];z,p,entries=load_shader(i);names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True));key=frozenset(expected["saved_keywords"])
            row=dict(ordinal=i,properties_exact=z["m_PropInfo"]["m_Props"]==expected["properties"],property_rows=len(z["m_PropInfo"]["m_Props"]),lod_pass_type_exact=z["m_SubShaders"][0]["m_LOD"]==expected["expected_lod"] and p["m_Type"]==expected["expected_pass_type"],saved_keyword_flags_exact=all(flags.get(n)==f for n,f in expected["declared_keyword_flags"].items()));shader_rows.append(row)
            v=router.base.lookup(stage_variants(p["progVertex"]),names,entries);f=router.base.lookup(stage_variants(p["progFragment"]),names,entries)
            if not f:f=v
            tables=router.tables_by_key(p,names,entries);row["saved_key_present"]=key in v and key in f and key in tables
            if not row["saved_key_present"]:continue
            tmp=P/f"decode-{i}";tmp.mkdir(mode=0o700)
            actual=router.decode(v[key]|f[key],entries,decoder,tmp,{})
            if not actual["0"] or not actual["4"]:continue
            c=router.base.sample.compare_modules(expected["modules"],actual);row["interfaces"]=c
            row["exact_io"]=all(c[k] for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible"))
            checks=[audit.shared.check_table(t,a,expected["modules"]["4"],controls[4]) for t in tables[key] for a in actual["4"]]
            row["named_graph_exact"]=bool(checks) and all(q["extended_metadata_map_exact"] and q["original_named_edges_exact"] for q in checks)
            row["metadata_comparisons"]=len(checks)
        o["fixed_forward_exact_io_rows"]=sum(r.get("exact_io") is True for r in shader_rows)
        o["fixed_forward_named_graph_rows"]=sum(r.get("named_graph_exact") is True for r in shader_rows)
        o["phase"]="texture_and_material"
        rows=[]
        for i,item in enumerate(items):
            obj=assets[f"wm01_multi_native{i}"];t=obj.read_typetree(check_read=False);raw=bytes(obj.read().get_image_data())
            rows.append(dict(ordinal=i,geometry_exact=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])==(item["width"],item["height"],item["mips"],item["format"],int(item["srgb"])),sampler_exact=tex.source_sampler(t)==item["source_sampler"],compressed_bytes_exact=raw==(q/item["raw_file"]).read_bytes(),mips=item["mips"],raw_bytes=len(raw)))
        o["texture_rows"]=rows
        mats=[assembly.observe_material(i,assets[f"wm01_multi_material{i}"],v|dict(shader_ordinal=i),assets) for i,v in enumerate(m["materials"])]
        o["material_rows"]=mats
        o["phase"]="geometry_prefab"
        mesh=assets["wm01_multi_geometry"];t=mesh.read_typetree();geom=geo.compare(x,t,lambda n,off,size:bytes(get_resource_data(n,mesh.assets_file,off,size)))
        o["geometry"]=geom|dict(readable_diagnostic=t.get("m_IsReadable") is True,ordered_triangles=[z["indexCount"]//3 for z in t["m_SubMeshes"]])
        o["prefab"]=observe_prefab(assets)
        o.update(material_rows_exact=sum(z["accepted"] for z in mats),nonnull_edges_exact=sum(z["nonnull_exact"] for z in mats),null_edges_exact=sum(z["null_exact"] for z in mats),uv_slots_exact=sum(z["uv_exact"] for z in mats),texture_rows_exact=sum(z["geometry_exact"] and z["sampler_exact"] and z["compressed_bytes_exact"] for z in rows))
        need(all(z["properties_exact"] and z["lod_pass_type_exact"] and z["saved_keyword_flags_exact"] and z.get("exact_io") is True and z.get("named_graph_exact") is True for z in shader_rows) and o["texture_rows_exact"]==10 and o["material_rows_exact"]==3 and o["nonnull_edges_exact"]==10 and o["null_edges_exact"]==17 and o["uv_slots_exact"]==27 and geom["normalized_geometry_exact"] and o["geometry"]["ordered_triangles"]==[2078,32160,1344] and o["prefab"]["inactive"] and o["prefab"]["mesh_pointer_exact"] and all(o["prefab"]["ordered_material_pointers_exact"]))
        o.update(status="OBSERVED_MULTI_FIXED_FORWARD",phase="complete",inactive_authored_prefab_binding_verified=True,fixed_forward_bundle_verified=True,engine_routes_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in ("multi_native_contract","multi_geometry_contract") else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIXED_FORWARD_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_MULTI_FIXED_FORWARD" else 2
class Controls(fixed.Controls):
    pass

def main():
    p=argparse.ArgumentParser();p.add_argument("--decoder",type=Path);p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
