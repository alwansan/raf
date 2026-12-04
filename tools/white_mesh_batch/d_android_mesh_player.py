"""Future dual-bundle Android player boundary. No original bytes exported.
Only enable after actual four-mesh serialized bundle PASS.
"""
import argparse,json,shutil
from pathlib import Path
from tools.white_mesh_batch import d_android_native_runtime as native
from tools.white_mesh_batch import d_android_mesh_runtime as mesh
from tools.white_mesh_batch import d_android_mesh_gpu_contract as gpu
from tools.white_mesh_batch import d_android_mesh_raster_contract as raster
from tools.white_mesh_batch.d_android_mesh_bundle_contract import layout_history,original_runtime_history
from tools.white_mesh_batch.d_draw_slot_contract import need
PRE="PREPARED_WM01_ANDROID_DUAL_BUNDLE_READBACK"
PASS="OBSERVED_WM01_ANDROID_DUAL_BUNDLE_READBACK"
def mesh_request(stage,stage_sha,pack,run,sha,material_sha):
    need(pack.get("all_four_runtime_single_stream_eligible") is True and type(pack.get("runtime_single_stream_eligible")) is int and pack["runtime_single_stream_eligible"]==4,"mesh_dual_bundle_commitment")
    rows=mesh.spec_rows(stage);ids=[x["material_ordinal"] for x in rows]
    need(stage["run_id"]==run and sha!=material_sha and pack["status"]=="OBSERVED_WM01_ANDROID_MESH_BUNDLE" and pack["phase"]=="complete"
         and pack["run_id"]==run and pack["bundle_sha256"]==sha and pack["stage_sha256"]==stage_sha and mesh.strict_equal(pack["material_ordinals"],ids)
         and type(pack["mesh_rows_exact"]) is int and pack["mesh_rows_exact"]==4 and pack["container_entries"]==pack["container_exact_address_matches"]==4 and pack["container_external_or_null"]==0
         and pack["container_local_classes"]=={"Mesh":4} and pack["device_runtime_verified"] is False
         and pack["vertex_bytes_exact"]==sum(x["geometry"]["vertex_bytes"] for x in rows)
         and pack["index_bytes_exact"]==sum(x["geometry"]["index_bytes"] for x in rows),"mesh_dual_bundle_commitment")
    return dict(mesh_probe=True,mesh_bundle_sha256=sha,mesh_ordinals=ids)
def verify_receipts(cfg,stage,run,material_sha,mesh_sha,request,data,receipt,guest,build):
    native.guest_gate(guest,build,run,mode="mesh")
    n=native.validate(cfg,run,material_sha,data,receipt,mesh_request=request)
    need(n["observed_device_family"]=="lavapipe","runtime_environment")
    q=json.loads(receipt["mesh_receipt_json"])
    m=(gpu.verify if request.get("mesh_gpu_probe") is True else mesh.verify)(stage,run,material_sha,mesh_sha,native.bundle.digest(data),q)
    return dict(status=PASS,native=n,mesh=m,game_runtime=False,renderer_draw_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)
def load(p):return json.loads(p.read_text())
def inputs(a):
    native.history();native.transport_history();layout_history();original_runtime_history()
    cfg=load(a.config);stage=load(a.mesh_stage)
    need(cfg["D_report_sha"]==stage["D_report_sha"] and cfg["shader"]["sha256"]==stage["candidate_sha"] and cfg["run_id"]==stage["run_id"]==a.run_id,"mesh_dual_bundle_commitment")
    for f in (a.bundle,a.mesh_bundle):
        need(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=512*1024**2,"mesh_dual_bundle_commitment")
    mat_sha=native.sha_file(a.bundle);mesh_sha=native.sha_file(a.mesh_bundle)
    native.pack_gate(load(a.pack_receipt),a.run_id,mat_sha)
    if a.gpu_plan is not None:
        need(a.gpu_plan.is_file() and not a.gpu_plan.is_symlink(),"mesh_gpu_commitment")
        plan=load(a.gpu_plan)
        request=gpu.gpu_request(stage,native.sha_file(a.mesh_stage),load(a.mesh_pack_receipt),plan,native.sha_file(a.gpu_plan),a.run_id,mesh_sha,mat_sha)
        stage=plan
    else:request=mesh_request(stage,native.sha_file(a.mesh_stage),load(a.mesh_pack_receipt),a.run_id,mesh_sha,mat_sha)
    need(not (getattr(a,"raster_probe",False) and getattr(a,"raster_measurement",False)),"mesh_raster_joint_gate")
    if getattr(a,"raster_measurement",False):
        need(request.get("mesh_gpu_probe") is True,"mesh_raster_measurement_gate")
        raster.measurement_history()
        request["mesh_raster_measurement"]=True
    if getattr(a,"raster_probe",False):
        need(request.get("mesh_gpu_probe") is True,"mesh_raster_joint_gate")
        raster.raster_history()
        request["mesh_raster_probe"]=True
    return cfg,stage,mat_sha,mesh_sha,request,native.exact_runtime_input(cfg,a.run_id,mat_sha,request)
def stage_files(a):
    cfg,stage,ms,xs,request,data=inputs(a)
    need(0<len(data)<=2*1024**2,"runtime_input_population")
    a.private.mkdir(mode=0o700)
    for f,name,sha in ((a.bundle,"bundle",ms),(a.mesh_bundle,"mesh-bundle",xs)):
        shutil.copyfile(f,a.private/name);need(native.sha_file(a.private/name)==sha,"mesh_dual_bundle_commitment")
    (a.private/"input.json").write_bytes(data)
    return dict(status=PRE,mesh_rows=4,calibration_points=170,original_points=6524,original_payload_exported=False,renderer_draw_verified=False,game_runtime=False,XAPK=False)
def verify_files(a):
    cfg,stage,ms,xs,request,data=inputs(a)
    need(native.sha_file(a.private/"bundle")==ms and native.sha_file(a.private/"mesh-bundle")==xs and (a.private/"input.json").read_bytes()==data,"mesh_dual_bundle_commitment")
    guest=load(a.private/"guest-safe.json");build=load(a.build_receipt);r=load(a.private/"receipt.json")
    native.guest_gate(guest,build,a.run_id,mode="mesh")
    a.partial=native.partial_observation(cfg,a.run_id,ms,data,r,mesh_request=request)
    if request.get("mesh_gpu_probe") is True and a.partial.get("receipt_commitment_exact") is True:
        try:q=json.loads(r.get("mesh_receipt_json") or "{}")
        except (TypeError,ValueError):q={}
        a.mesh_partial=gpu.partial_observation(stage,a.run_id,ms,xs,native.bundle.digest(data),q)
    if request.get("mesh_raster_measurement") is True:
        n=native.validate(cfg,a.run_id,ms,data,r,mesh_request=request)
        need(type(r.get("raster_receipt_json")) is str and bool(r["raster_receipt_json"]),"mesh_raster_receipt")
        need(guest.get("raster_private_capture_pulled") is True,"mesh_raster_capture_file")
        observed=raster.verify_measurement(n,a.mesh_partial,q,a.run_id,ms,xs,native.bundle.digest(data),json.loads(r["raster_receipt_json"]),a.private/"raster-captures.rgba")
        return dict(status="OBSERVED_WM01_ORIGINAL_RASTER_MEASUREMENT",native=n,raster=observed,measurement_only=True,joint_readback_admitted=False,original_gpu_mesh_readback_verified=False,game_runtime=False,renderer_draw_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)
    joint=verify_receipts(cfg,stage,a.run_id,ms,xs,request,data,r,guest,build)
    if request.get("mesh_raster_probe") is True:
        a.joint=joint
        need(type(r.get("raster_receipt_json")) is str and bool(r["raster_receipt_json"]),"mesh_raster_receipt")
        need(guest.get("raster_private_capture_pulled") is True,"mesh_raster_capture_file")
        q=json.loads(r["raster_receipt_json"])
        observed=raster.verify_capture_file(joint,a.run_id,ms,xs,native.bundle.digest(data),q,a.private/"raster-captures.rgba")
        return dict(status="OBSERVED_WM01_ANDROID_JOINT_ISOLATED_RASTER",joint=joint,raster=observed,game_runtime=False,renderer_draw_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)
    need(not r.get("raster_receipt_json"),"mesh_raster_receipt")
    return joint
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--run-id",required=True)
    for k in ("config","bundle","mesh-bundle","mesh-stage","pack-receipt","mesh-pack-receipt","private","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--build-receipt",type=Path);p.add_argument("--gpu-plan",type=Path);p.add_argument("--raster-probe",action="store_true");p.add_argument("--raster-measurement",action="store_true");a=p.parse_args()
    safe=native.SAFE_RUNTIME|{"mesh_raster_measurement_gate","mesh_raster_measurement_history","mesh_authored_raster_history","mesh_raster_binary_history","mesh_raster_joint_gate","mesh_raster_commitment","mesh_raster_environment","mesh_raster_population","mesh_raster_binding","mesh_raster_capture","mesh_raster_capture_file","mesh_raster_receipt","mesh_raster_repeat_rollback","mesh_raster_no_contribution","mesh_gpu_commitment","mesh_gpu_plan","mesh_gpu_readback","mesh_gpu_geometry_drift","mesh_gpu_environment","mesh_gpu_population","mesh_gpu_incomplete","mesh_loaded_gpu_history","mesh_dual_bundle_commitment","mesh_runtime_population","mesh_runtime_commitment","mesh_runtime_environment","mesh_runtime_identity","mesh_runtime_descriptor_drift","mesh_runtime_incomplete"}
    try:r=(stage_files if a.mode=="stage" else verify_files)(a)
    except Exception as e:r=dict(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure",original_payload_exported=False,renderer_draw_verified=False,game_runtime=False,XAPK=False)
    if hasattr(a,"partial"):r["partial_native_observation"]=a.partial
    if hasattr(a,"mesh_partial"):r["partial_mesh_observation"]=a.mesh_partial
    if hasattr(a,"joint") and r["status"]=="INCONCLUSIVE":r["verified_joint_readback"]=a.joint
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n")
    print("WM01_ANDROID_DUAL_BUNDLE_"+a.mode.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in {PRE,PASS,"OBSERVED_WM01_ANDROID_JOINT_ISOLATED_RASTER","OBSERVED_WM01_ORIGINAL_RASTER_MEASUREMENT"} else 2
if __name__=="__main__":raise SystemExit(main())
