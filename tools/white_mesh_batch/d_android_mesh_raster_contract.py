"""Future isolated original-asset raster gate, not a game or color repair proof.

Private same-run RGBA8 captures are compared independently on the runner.
No raw pixels, geometry, source names or private hashes are published.
The caller must first verify the exact joint native/mesh runtime receipt.
"""
import hashlib,json
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_gpu_contract import commitment,ORDINALS,loaded_gpu_history
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_draw_slot_contract import need

SIZE=128
FRAMES=("empty0","draw","repeat","empty1")
# Exact binary endpoints in linear RGBA8, distinct from the prior black control.
CLEAR=(0,0,0,255)
def authored_raster_gate(r):
    o,b,g=r["observation"],r["build"],r["guest"]
    need(r["run"]==47328961442 and r["job"]==145027342173 and r["head"]=="0fcc8ddf6347c5a48041c7e69bda503b7723878d"
        and r["conclusion"]=="success" and r["artifact"]["id"]==15839821452 and r["authored_controls"]==16
        and o["status"]=="OBSERVED_AUTHORED_INTERNAL_TRANSPORT" and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
        and all(o[k] is True for k in ("authored_loaded_draw_exact","authored_draw_receipt_complete","authored_loaded_bundle_gpu_mesh_exact","authored_loaded_bundle_sha_exact","gpu_mesh_control_complete"))
        and o["authored_draw_failure_category"] is None and all(o[k] is False for k in ("original_assets_loaded","original_bundle_gpu_mesh_verified","original_renderer_draw_verified","game_runtime","physical_phone","XAPK"))
        and b["child_exit"]==0 and b["build"]["apk_sha256"]==g["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0 and "authored_loaded_mesh_draw_receipt" in g["markers"]
        and strict_equal(o["authored_draw_rows"],[dict(label=k,all_exact=True,coverage_exact=True,pixels_exact=True,samples_exact=True) for k in ("empty0","A","B","A2","empty1")]),"mesh_authored_raster_history")
def raster_history():
    loaded_gpu_history()
    authored_raster_gate(json.loads(Path("clients/WHITE_MESH/actual-47328961442.json").read_text()))
    binary_raster_gate(json.loads(Path("clients/WHITE_MESH/actual-47334801340.json").read_text()))
def binary_raster_gate(r):
    o,b,g=r["observation"],r["build"],r["guest"]
    need(r["run"]==47334801340 and r["job"]==145047344500 and r["head"]=="d0a873d4e26637de366b092d995846929667e19d" and r["conclusion"]=="success" and r["artifact"]["id"]==15840118324 and r["authored_controls"]==17
        and all(o[k] is True for k in ("authored_raster_private_bytes_exact","authored_loaded_draw_exact","authored_draw_receipt_complete","authored_loaded_bundle_gpu_mesh_exact","authored_loaded_bundle_sha_exact","gpu_mesh_control_complete"))
        and strict_equal(o["authored_raster_frames_exact"],5) and o["authored_raster_payload_exported"] is False and o["original_assets_loaded"] is False and o["original_renderer_draw_verified"] is False and o["game_runtime"] is False and o["XAPK"] is False
        and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
        and b["child_exit"]==0 and b["build"]["apk_sha256"]==g["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0,"mesh_raster_binary_history")

def sha(b):return hashlib.sha256(b).hexdigest()
def measure(clear,draw):
    need(type(clear) is bytes and type(draw) is bytes and len(clear)==len(draw)==4*SIZE*SIZE,"mesh_raster_extent")
    contribution=chromatic=magenta_like=0
    for i in range(0,len(draw),4):
        p=draw[i:i+4]
        if p==clear[i:i+4]:continue
        # Color contribution ignores alpha-only changes.
        if p[:3]==clear[i:i+3]:continue
        contribution+=1
        r,g,b=p[:3]
        if max(r,g,b)-min(r,g,b)>=12:chromatic+=1
        if r>=240 and b>=240 and g<=16:magenta_like+=1
    return dict(contribution=contribution,chromatic=chromatic,magenta_like=magenta_like)

def verify(joint,run,material_sha,mesh_sha,input_sha,receipt,captures):
    """Require complete original readback first; no raster-driven admission.
    captures maps (ordinal, view, label) to actual bytes from authenticated
    private guest transport. Never send expected original pixels to guest.
    """
    raster_history()
    commitment(run,material_sha,mesh_sha,input_sha)
    n,m=joint["native"],joint["mesh"]
    need(joint["status"]=="OBSERVED_WM01_ANDROID_DUAL_BUNDLE_READBACK" and n["status"]=="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME" and n["gpu_points"]==6524 and n["gpu_mismatch_channels"]==0 and n["calibration_points"]==170 and n["calibration_mismatch_channels"]==0
        and m["status"]=="OBSERVED_WM01_ORIGINAL_GPU_MESH_READBACK" and m["mesh_rows_exact"]==4 and m["original_gpu_mesh_readback_verified"] is True and m["all_four_raw_serialization_exact"] is False
        and joint["renderer_draw_verified"] is False and joint["game_runtime"] is False,"mesh_raster_joint_gate")
    need(material_sha!=mesh_sha and receipt["run_id"]==run and receipt["material_bundle_sha256"]==material_sha and receipt["mesh_bundle_sha256"]==mesh_sha and receipt["input_sha256"]==input_sha,"mesh_raster_commitment")
    need(receipt["status"]=="OBSERVED_ORIGINAL_ISOLATED_DRAW_ATTEMPTS" and receipt["phase"]=="complete" and receipt["android_player"] is True and receipt["backend"]=="Vulkan" and receipt["device_family"]=="lavapipe" and receipt["unity_version"]=="2021.3.45f2" and strict_equal(receipt["guest_api"],30)
        and strict_equal([receipt["width"],receipt["height"]],[SIZE,SIZE]) and receipt["format"]=="RGBA8_LINEAR" and all(receipt[k] is True for k in ("isolated_layer","diagnostic_lighting_restored","targets_released")) and not receipt.get("failure_category"),"mesh_raster_environment")
    rows=receipt["rows"];need(type(rows) is list and len(rows)==4 and strict_equal([x["material_ordinal"] for x in rows],ORDINALS),"mesh_raster_population")
    expected_keys={(i,v,k) for i in ORDINALS for v in (0,1) for k in FRAMES}
    need(type(captures) is dict and set(captures)==expected_keys,"mesh_raster_population")
    expected_clear=bytes(CLEAR)*(SIZE*SIZE)
    result=[]
    for i,row in zip(ORDINALS,rows,strict=True):
        need(all(row[k] is True for k in ("canonical_mesh","canonical_material","canonical_shader","single_ordered_slot","unreadable","binding_unchanged","renderer_restored","forward_path")),"mesh_raster_binding")
        views=row["views"];need(type(views) is list and len(views)==2 and strict_equal([v["view"] for v in views],[0,1]),"mesh_raster_population")
        safe=[]
        for v,q in enumerate(views):
            observed=q["frames"];need(type(observed) is list and len(observed)==4 and strict_equal([x["label"] for x in observed],list(FRAMES)),"mesh_raster_population")
            raw={}
            for k,x in zip(FRAMES,observed,strict=True):
                b=captures[i,v,k]
                need(type(b) is bytes and len(b)==4*SIZE*SIZE and strict_equal(x["bytes"],len(b)) and x["sha256"]==sha(b),"mesh_raster_capture")
                raw[k]=b
            need(raw["empty0"]==raw["empty1"]==expected_clear and raw["draw"]==raw["repeat"],"mesh_raster_repeat_rollback")
            safe.append(dict(view=v,**measure(raw["empty0"],raw["draw"]),repeat_exact=True,empty_rollback_exact=True))
        # No assumption that every genuine material is colorful.
        need(any(v["contribution"]>0 for v in safe),"mesh_raster_no_contribution")
        result.append(dict(ordinal=i,visible_views=sum(v["contribution"]>0 for v in safe),chromatic_views=sum(v["chromatic"]>0 for v in safe),views=safe))
    return dict(status="OBSERVED_WM01_ANDROID_ISOLATED_ORIGINAL_ASSET_DRAW",captures_compared=32,mesh_cases_visible=4,rows=result,
        isolated_original_asset_draw_verified=True,original_scene_renderer_verified=False,white_mesh_repair_verified=False,original_game_runtime_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)

CAPTURE_BYTES=32*SIZE*SIZE*4
def read_capture_file(path):
    """Fixed ordinal/view/frame order, private only; never interpret guest paths."""
    need(isinstance(path,Path) and path.is_file() and not path.is_symlink() and path.name=="raster-captures.rgba" and path.stat().st_size==CAPTURE_BYTES,"mesh_raster_capture_file")
    keys=[(i,v,k) for i in ORDINALS for v in (0,1) for k in FRAMES]
    with path.open("rb") as fp:
        data={k:fp.read(SIZE*SIZE*4) for k in keys}
        need(all(len(b)==SIZE*SIZE*4 for b in data.values()) and not fp.read(1),"mesh_raster_capture_file")
    return data

def verify_capture_file(joint,run,material_sha,mesh_sha,input_sha,receipt,path):
    return verify(joint,run,material_sha,mesh_sha,input_sha,receipt,read_capture_file(path))
