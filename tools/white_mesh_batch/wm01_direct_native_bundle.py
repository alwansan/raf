"""Source-derived native texture staging and post-build byte verification.
No material reconstruction, source/export identity or runtime admission.
"""
import hashlib,json
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def packet_gate(q,run,candidate_sha):
    direct.need(q["run_id"]==run and q["candidate_sha256"]==candidate_sha and len(q["items"])==12,"direct_native_packet")
    rows=q["items"]
    direct.need(sum(x["mips"] for x in rows)==134 and sum(x["raw_bytes"] for x in rows)==17476520
        and [x["raw_file"] for x in rows]==[f"native{i}.raw" for i in range(12)]
        and all(type(x["srgb"]) is bool and x["format"] in (10,12) and 0<x["raw_bytes"]<=32*1024**2 for x in rows),"direct_native_packet")

def stage_native(q,items,run,out):
    from tools.white_mesh_batch.d_android_native_bundle import INTEGRATED_MANIFEST
    p=Path("gt-rank2-bundle-project")
    packet=dict(run_id=run,candidate_sha256=sha(q.parent/"candidate.shader"),items=[items[i] for i in range(12)])
    packet_gate(packet,run,packet["candidate_sha256"])
    direct.need(all(sha(q/x["raw_file"])==x["raw_sha256"] for x in packet["items"]),"direct_native_packet")
    (q/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    # Only the direct-source project receives this private editor extension.
    path=p/"Assets/Editor/Rank2BundleShaderValidation.cs"
    s=path.read_text();old='AssetDatabase.SaveAssets();\n\n                const string bundleName'
    direct.need(s.count(old)==1,"direct_native_packet")
    s=s.replace(old,'var nativePaths=DirectNativeTextures.Stage(privateRoot,result.runId,result.candidateSha256);\n                AssetDatabase.SaveAssets();\n\n                const string bundleName')
    old='assetNames = new[] { shaderPath, collectionPath, materialPath }'
    direct.need(s.count(old)==1,"direct_native_packet")
    s=s.replace(old,'assetNames = new[] { shaderPath, collectionPath, materialPath }.Concat(nativePaths).ToArray(),\n                    addressableNames = new[] { "wm01_shader", "wm01_routes", "wm01_authored_material" }.Concat(Enumerable.Range(0,12).Select(i=>"wm01_native"+i)).ToArray()')
    path.write_text(s)
    (p/"Assets/Editor/DirectNativeTextures.cs").write_bytes(Path(__file__).with_name("Wm01DirectNativeTextures.cs").read_bytes())
    (p/"Packages/manifest.json").write_text(INTEGRATED_MANIFEST)
    out.update(source_native_stage_ready=True,source_native_stage_items=12,source_native_stage_bytes=17476520)

def verify_native(a,stage,out):
    import UnityPy
    from tools.white_mesh_batch import d_android_native_bundle as pack
    from tools.gt_top_engine_mip_import import audit as base
    q=a.bundle_private/"direct-native";packet=json.loads((q/"input.json").read_text())
    direct.need(stage["source_native_stage_ready"] is True and stage["source_native_stage_items"]==12 and stage["source_native_stage_bytes"]==17476520
        and stage["source_mips_decoded"]==134 and stage["stream_providers_rehashed"] is True,"direct_native_stage_gate")
    packet_gate(packet,a.run_id,sha(a.bundle_private/"candidate.shader"))
    pack.exact_module_manifest(a.bundle_project)
    data=(a.bundle_project/"ProbeResults/Private/gt-rank2-bundle").read_bytes()
    direct.need(0<len(data)<=512*1024**2,"direct_native_bundle_extent")
    env=UnityPy.load(data);owners=[x for x in env.objects if x.type.name=="AssetBundle"]
    direct.need(len(owners)==1,"direct_native_container")
    expected={"wm01_shader":"Shader","wm01_routes":"ShaderVariantCollection","wm01_authored_material":"Material"}|{f"wm01_native{i}":"Texture2D" for i in range(12)}
    if getattr(a,"material_bundle",False):expected.update({f"wm01_material{i}":"Material" for i in range(5)})
    if getattr(a,"mesh_bundle",False):expected.update({f"wm01_mesh{i}":"Mesh" for i in range(15)})
    if getattr(a,"binding_bundle",False):expected.update({f"wm01_binding{i}":"GameObject" for i in range(stage["source_binding_pair_count"])})
    assets=pack.serialized_container(owners[0],owners[0].read_typetree(),expected,out)
    rows=[];out["native_texture_observations"]=rows
    for i,x in enumerate(packet["items"]):
        obj=assets[f"wm01_native{i}"];t=obj.read_typetree(check_read=False)
        raw=bytes(obj.read().get_image_data());expected_raw=(q/x["raw_file"]).read_bytes()
        geom=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])==(x["width"],x["height"],x["mips"],x["format"],int(x["srgb"]))
        exact=len(raw)==len(expected_raw)==x["raw_bytes"] and hashlib.sha256(expected_raw).hexdigest()==x["raw_sha256"] and raw==expected_raw
        rows.append(dict(ordinal=i,geometry_exact=geom,sampler_exact=base.source_sampler(t)==x["source_sampler"],all_compressed_mips_exact=exact,mip_count=t["m_MipCount"],raw_bytes=len(raw)))
    direct.need(len(rows)==12 and all(x["geometry_exact"] and x["sampler_exact"] and x["all_compressed_mips_exact"] for x in rows)
        and sum(x["mip_count"] for x in rows)==134 and sum(x["raw_bytes"] for x in rows)==17476520,"direct_native_payload")
    out.update(source_native_texture_bundle_verified=True,native_texture_rows_exact=12,compressed_mip_levels_exact=134,native_raw_bytes_exact=17476520,
        original_material_bundle_verified=False,original_mesh_bundle_verified=False,android_runtime_draw_verified=False)

    if getattr(a,"material_bundle",False):
        from tools.white_mesh_batch.wm01_direct_material_bundle import verify_materials
        verify_materials(a,stage,out,assets)

    if getattr(a,"mesh_bundle",False):
        from tools.white_mesh_batch.wm01_direct_mesh_bundle import verify_meshes
        verify_meshes(a,stage,out,assets)

    if getattr(a,"binding_bundle",False):
        from tools.white_mesh_batch.wm01_direct_binding_bundle import verify_bindings
        verify_bindings(a,stage,out,assets)
