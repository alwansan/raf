"""Private stage and verifier for exact four original Android Mesh assets.
Invoke only in a future same-run D job; no original identifiers or bytes in logs.
"""
import argparse,contextlib,json,hashlib
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_contract import staged_mesh_rows
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_android_mesh_bundle_contract import exact,compare_serialized,layout_history,original_runtime_history,previous_mesh_stage_failure_gate,latest_mesh_history,authored_flag_history
from tools.white_mesh_batch.d_draw_slot_contract import need
from tools.white_mesh_batch import d_android_mesh_gpu_contract as gpu
MANIFEST=b'{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n'
PRE="PREPARED_WM01_ANDROID_MESH_BUNDLE"
PASS="OBSERVED_WM01_ANDROID_MESH_BUNDLE"
SAFE={"mesh_loaded_gpu_history","mesh_gpu_commitment","mesh_gpu_plan","mesh_gpu_readability","mesh_observed_transform_scope","mesh_authored_flag_history","mesh_actual_drift_history","mesh_authored_runtime_history","mesh_bundle_descriptor_schema","mesh_previous_stage_failure","mesh_serialized_channel_shape","mesh_stage_population","mesh_original_runtime_history","mesh_bundle_layout_history","mesh_bundle_stage","mesh_bundle_manifest","mesh_bundle_build","mesh_bundle_container","mesh_bundle_geometry_drift","mesh_bundle_not_readable","mesh_bundle_byte_extent","mesh_bundle_byte_type","mesh_bundle_stream_extent","mesh_bundle_stream_drift","mesh_bundle_source_files","mesh_runtime_population"}
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(p):return json.loads(p.read_text())
def stage_input(a):
    layout_history();original_runtime_history();previous_mesh_stage_failure_gate();latest_mesh_history();authored_flag_history()
    p=load(a.private/"meshes.json");spec=staged_mesh_rows(p)
    need(p["run_id"]==a.run_id,"mesh_bundle_stage")
    for r in p["rows"]:
        b=r["mesh"];label=f'mesh{r["material_ordinal"]}'
        need(b["asset_path"]==f"Assets/WM01Mesh/{label}.asset" and b["blob"]==label+".bytes" and b["meta_blob"]==label+".meta.bytes","mesh_bundle_stage")
        for n,k,cap in (("blob","sha256",64*1024**2),("meta_blob","meta_sha256",256*1024)):
            f=a.private/b[n]
            need(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=cap and sha(f)==b[k],"mesh_bundle_source_files")
    return p,spec
def stage(a,out):
    p,spec=stage_input(a)
    need(not a.project.exists(),"mesh_bundle_stage")
    ed=a.project/"Assets/Editor";ed.mkdir(parents=True)
    (ed/"Wm01AndroidMeshBundleBuild.cs").write_bytes(Path(__file__).with_name("Wm01AndroidMeshBundleBuild.cs").read_bytes())
    for rel,data in (("Packages/manifest.json",MANIFEST),("ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")):
        f=a.project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    out.update(status=PRE,phase="complete",mesh_targets=len(spec))
def verify(a,out):
    p,spec=stage_input(a)
    need((a.project/"Packages/manifest.json").read_bytes()==MANIFEST,"mesh_bundle_manifest")
    out["phase"]="mesh_bundle_build"
    report=load(a.project/"ProbeResults/build-safe.json")
    out["editor_build"]={k:report[k] for k in ("status","phase","imported_meshes","addresses","manifest_bundles","external_bundle_dependencies","android_vulkan","original_mesh_files_exact") if k in report}
    f=a.project/"ProbeResults/Private/wm01-meshes"
    need((a.private/"editor-output-private").read_text().strip()==a.run_id and (a.private/"editor-exit-code").read_text().strip()=="0" and report["run_id"]==a.run_id and report["status"]=="OBSERVED_ANDROID_MESH_BUNDLE_BUILD" and report["phase"]=="complete" and report["unity_version"]=="2021.3.45f2" and report["input_sha256"]==sha(a.private/"meshes.json") and report["imported_meshes"]==report["addresses"]==4 and report["manifest_bundles"]==1 and report["external_bundle_dependencies"]==0 and report["android_vulkan"] is True and report["original_mesh_files_exact"] is True and f.is_file() and 0<f.stat().st_size==report["bundle_bytes"]<=512*1024**2 and sha(f)==report["bundle_sha256"],"mesh_bundle_build")
    for r in p["rows"]:
        b=r["mesh"];file=a.project/b["asset_path"]
        need(sha(file)==b["sha256"] and sha(Path(str(file)+".meta"))==b["meta_sha256"],"mesh_bundle_source_files")
    out["phase"]="mesh_bundle_container"
    import UnityPy
    from UnityPy.helpers.ResourceReader import get_resource_data
    from tools.white_mesh_batch.d_android_native_bundle import serialized_container
    env=UnityPy.load(f.read_bytes());owners=[x for x in env.objects if x.type.name=="AssetBundle"]
    need(len(owners)==1,"mesh_bundle_container")
    expected={f'wm01_mesh{x["material_ordinal"]}':"Mesh" for x in spec}
    assets=serialized_container(owners[0],owners[0].read_typetree(),expected,out)
    need(out["container_entries"]==out["container_exact_address_matches"]==4 and out["container_external_or_null"]==0 and out["container_local_classes"]=={"Mesh":4},"mesh_bundle_container")
    out["phase"]="mesh_bundle_geometry";rows=[];out["mesh_observations"]=rows
    observed=[]
    imports=report.get("import_observations",[])
    need(type(imports) is list and len(imports)==4 and [v["material_ordinal"] for v in imports]==[x["material_ordinal"] for x in spec],"mesh_bundle_build")
    for x,imp in zip(spec,imports,strict=True):
        row=dict(material_ordinal=x["material_ordinal"],geometry_exact=False,runtime_single_stream_eligible=False,phase="typetree",source_readable=x["source_readable"],export_readable=x["export_readable"],editor_import_readable=imp["readable"],editor_import_streams=imp["vertex_streams"])
        rows.append(row)
        obj=assets[f'wm01_mesh{x["material_ordinal"]}']
        # UnityPy resolves only the stream associated with this exact serialized file.
        tree=obj.read_typetree(check_read=False)
        read=lambda name,offset,size:get_resource_data(name,obj.assets_file,offset,size)
        row.update(phase="serialized_geometry",mesh_readable=tree.get("m_IsReadable") is True,streamed=bool(tree["m_StreamData"]["size"]))
        g,comparison=compare_serialized(x["serialized_descriptor"],tree,read)
        row.update(comparison,geometry_exact=comparison["all_fields_exact"])
        if a.gpu_candidate:
            need(imp["readable"] is False and type(imp["vertex_streams"]) is int and imp["vertex_streams"]==1,"mesh_gpu_readability")
            observed.append(dict(material_ordinal=x["material_ordinal"],serialized_descriptor=g,bundle_readable=row["mesh_readable"],streamed=row["streamed"]))
        if not row["geometry_exact"]:
            row.update(phase="serialized_drift",runtime_layout_limit=x["runtime_layout_limit"]);continue
        # Strict runtime readiness is additional, never inferred from serialization.
        row["phase"]="runtime_eligibility"
        ready=x["descriptor"] is not None and row["mesh_readable"]
        if ready:exact(x["descriptor"],tree,read)
        row.update(phase="complete",vertex_bytes=g["vertex_bytes"],index_bytes=g["index_bytes"],runtime_single_stream_eligible=ready,runtime_layout_limit=x["runtime_layout_limit"])
    out.update(mesh_rows_compared=len(rows),mesh_rows_exact=sum(x["geometry_exact"] for x in rows),mesh_rows_readable=sum(x.get("mesh_readable") is True for x in rows),low_nibble_only_hypothesis_rows=sum(x.get("low_nibble_only_hypothesis") is True for x in rows))
    if a.gpu_candidate:
        gpu.loaded_gpu_history()
        candidate=gpu.make_plan(p,observed,a.run_id,report["input_sha256"],report["bundle_sha256"])
        planfile=a.private/"gpu-plan.json"
        with planfile.open("x") as fp:fp.write(json.dumps(candidate,sort_keys=True,separators=(",",":"))+"\n")
        out.update(status=gpu.PACK,phase="complete",run_id=a.run_id,bundle_sha256=report["bundle_sha256"],stage_sha256=report["input_sha256"],gpu_plan_sha256=sha(planfile),device_runtime_verified=False,all_four_raw_serialization_exact=False,semantic_gpu_candidate_rows=4)
        return
    need(len(rows)==4 and all(x["geometry_exact"] is True for x in rows),"mesh_bundle_geometry_drift")
    out.update(status=PASS,phase="complete",run_id=a.run_id,bundle_sha256=report["bundle_sha256"],stage_sha256=report["input_sha256"],material_ordinals=[x["material_ordinal"] for x in rows],mesh_rows_exact=len(rows),runtime_single_stream_eligible=sum(x["runtime_single_stream_eligible"] for x in rows),all_four_runtime_single_stream_eligible=all(x["runtime_single_stream_eligible"] for x in rows),vertex_bytes_exact=sum(x["vertex_bytes"] for x in rows),index_bytes_exact=sum(x["index_bytes"] for x in rows),device_runtime_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--run-id",required=True)
    for k in ("private","project","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--gpu-candidate",action="store_true");a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="entry",original_payload_exported=False,original_game_runtime_verified=False,original_renderer_draw_verified=False,XAPK=False)
    try:
        with (a.out.parent/("wm01-mesh-bundle-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_ANDROID_MESH_BUNDLE_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else gpu.PACK if a.gpu_candidate else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
