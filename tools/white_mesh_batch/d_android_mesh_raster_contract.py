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
    # Counts are diagnostic only, on linear RGB8, not display sRGB.
    # Bright/neutral is not evidence of a missing material without a reference.
    contribution=chromatic=magenta_like=0
    neutral_dark=neutral_mid=neutral_bright=near_white=exact_white=alpha_only=0
    for i in range(0,len(draw),4):
        p=draw[i:i+4];base=clear[i:i+4]
        if p==base:continue
        if p[:3]==base[:3]:
            alpha_only+=1
            continue
        contribution+=1
        r,g,b=p[:3];lo=min(r,g,b);hi=max(r,g,b)
        if hi-lo>=12:
            chromatic+=1
        elif lo>=240:
            near_white+=1
            if lo==255:exact_white+=1
        elif lo>=192:neutral_bright+=1
        elif hi<=63:neutral_dark+=1
        else:neutral_mid+=1
        if r>=240 and b>=240 and g<=16:magenta_like+=1
    need(contribution==chromatic+neutral_dark+neutral_mid+neutral_bright+near_white,"mesh_raster_extent")
    return dict(contribution=contribution,chromatic=chromatic,magenta_like=magenta_like,
        neutral_dark=neutral_dark,neutral_mid=neutral_mid,neutral_bright=neutral_bright,
        near_white=near_white,exact_white=exact_white,alpha_only=alpha_only,
        rgb_unchanged=SIZE*SIZE-contribution,
        near_white_per_mille=None if not contribution else (1000*near_white)//contribution)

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
    result=measure_receipt(run,material_sha,mesh_sha,input_sha,receipt,captures)
    need(result["mesh_cases_visible"]==4,"mesh_raster_no_contribution")
    return dict(result,status="OBSERVED_WM01_ANDROID_ISOLATED_ORIGINAL_ASSET_DRAW",isolated_original_asset_draw_verified=True)

def measure_receipt(run,material_sha,mesh_sha,input_sha,receipt,captures):
    commitment(run,material_sha,mesh_sha,input_sha)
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
        # Zero contribution is a valid diagnostic measurement, not an admission.
        result.append(dict(ordinal=i,visible_views=sum(v["contribution"]>0 for v in safe),chromatic_views=sum(v["chromatic"]>0 for v in safe),views=safe))
    return dict(status="OBSERVED_WM01_ORIGINAL_RASTER_MEASUREMENT",captures_compared=32,mesh_cases_visible=sum(x["visible_views"]>0 for x in result),rows=result,
        isolated_original_asset_draw_verified=False,original_scene_renderer_verified=False,white_mesh_repair_verified=False,original_game_runtime_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)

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

def original_helper_history_gate(a):
    """Pin the actual source-free execution of the same 32-frame helper."""
    o,b,g=a["observation"],a["build"],a["guest"]
    expected=[dict(ordinal=i,view=v,color_pixels=5744,color_exact=True,center_exact=True,corners_exact=True,coverage_bounded=True) for i in ORDINALS for v in (0,1)]
    need(a["run"]==47369276012 and a["job"]==145167460905 and a["head"]=="f2ea096ec027fa05f1cdc21b2a357aa2fba3c3fd" and a["conclusion"]=="success" and a["authored_controls"]==24
         and a["artifact"]["id"]==15857169782 and o["authored_original_helper_exact"] is True and strict_equal(o["authored_original_helper_frames"],32)
         and strict_equal(o["authored_original_helper_rows"],expected) and o["authored_original_helper_failure"] is None
         and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
         and all(o[k] is False for k in ("original_assets_loaded","original_renderer_draw_verified","game_runtime","physical_phone","XAPK"))
         and b["child_exit"]==0 and b["build"]["apk_sha256"]==g["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0,
         "mesh_raster_measurement_history")

def authored_texture_route_history_gate(a):
    """Require native BC1/BC3 material-to-raster proof, not constant-color only."""
    o,b,g=a["observation"],a["build"],a["guest"]
    expected=[dict(ordinal=i,view=v,color_pixels=5744,color_exact=True,center_exact=True,corners_exact=True,coverage_bounded=True) for i in ORDINALS for v in (0,1)]
    need(a["run"]==47372981783 and a["job"]==145180521630 and a["head"]=="55e1baf8e964ff206f6b95f3cd9c6cedf80b7b8f" and a["conclusion"]=="success" and a["authored_controls"]==25
         and a["artifact"]["id"]==15860847251 and o["authored_original_texture_route_exact"] is True
         and o["authored_original_helper_exact"] is True and strict_equal(o["authored_original_helper_frames"],32)
         and strict_equal(o["authored_original_helper_rows"],expected) and o["authored_original_helper_failure"] is None
         and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
         and all(o[k] is False for k in ("original_assets_loaded","original_renderer_draw_verified","game_runtime","physical_phone","XAPK"))
         and b["child_exit"]==0 and b["build"]["apk_sha256"]==g["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0,
         "mesh_raster_measurement_history")

def measurement_history():
    """Require demonstrated drawing despite readback failure and exact helper control."""
    raster_history()
    original_helper_history_gate(json.loads(Path("clients/WHITE_MESH/actual-47369276012.json").read_text()))
    authored_texture_route_history_gate(json.loads(Path("clients/WHITE_MESH/actual-47372981783.json").read_text()))
    a=json.loads(Path("clients/WHITE_MESH/actual-47351002288.json").read_text())
    b=json.loads(Path("clients/WHITE_MESH/actual-47339471601.json").read_text())
    o=a["observation"];g=a["guest"]
    need(a["run"]==47351002288 and a["head"]=="4c09f5bc30ef9aa22e90375a16a9a0acffa92a85" and a["conclusion"]=="success" and a["artifact"]["id"]==15849813379
         and o["authored_large_streamed"] is True and o["authored_large_warmup_capture_exact"] is True and o["authored_large_warmup_empty_exact"] is True
         and o["authored_large_warmup_repeat_exact"] is True and o["authored_large_warmup_visible"] is True
         and strict_equal(o["authored_large_warmup_nonblack_pixels"],[0,2452,2452,0]) and o["authored_large_gpu_serialized_exact"] is False
         and o["authored_large_range_measurement_complete"] is True and o["authored_large_post_range_measurement_complete"] is True
         and o["original_assets_loaded"] is False and o["game_runtime"] is False and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0,"mesh_raster_measurement_history")
    for key in ("authored_large_range_rows","authored_large_post_range_rows"):
        rows=o[key]
        need([x["label"] for x in rows]==["vertex","index","raw_control"] and all(len(x["trials"])==4 and x["released"] is True and x["extent_exact"] is True for x in rows)
             and all(t["done"] is True and t["has_error"] is True and t["bytes_exact"] is False for x in rows[:2] for t in x["trials"])
             and all(t["bytes_exact"] is True and t["has_error"] is False for t in rows[2]["trials"]),"mesh_raster_measurement_history")
    q=b["observation"]["partial_mesh_observation"]
    need(b["run"]==47339471601 and b["head"]=="809aedd473de71db6f5d375cd4884fccac6b6f08" and b["conclusion"]=="failure"
         and q["receipt_commitment_exact"] is True and q["environment_exact"] is True and q["rows_metadata_exact"]==4 and q["rows_identity_exact"]==4 and q["rows_complete_exact"]==2
         and [x["ordinal"] for x in q["rows"] if not x["complete_exact"]]==[2,4]
         and all(x["vertex_read_stage"]==x["index_read_stage"]=="readback_status" for x in q["rows"] if not x["complete_exact"]),"mesh_raster_measurement_history")

def measurement_gate(n,partial,raw):
    """Diagnostic-only admission for the measurement, never joint GPU admission."""
    need(n["status"]=="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME" and n["gpu_points"]==6524 and n["gpu_mismatch_channels"]==0
         and n["calibration_points"]==170 and n["calibration_mismatch_channels"]==0 and n["observed_device_family"]=="lavapipe","mesh_raster_measurement_gate")
    need(raw.get("status")=="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS" and all(raw.get(k) is True for k in ("distinct_mesh_objects","distinct_material_objects","bundle_unloaded"))
         and partial.get("phase")=="complete" and not partial.get("failure_category") and all(partial.get(k) is True for k in ("receipt_commitment_exact","environment_exact","bundle_unloaded"))
         and partial.get("observations_are_admission") is False and all(strict_equal(partial.get(k),4) for k in ("rows_observed","rows_identity_exact","rows_metadata_exact"))
         and strict_equal([x.get("ordinal") for x in partial["rows"]],ORDINALS),"mesh_raster_measurement_gate")
    for row in partial["rows"]:
        need(all(row.get(k) is True for k in ("identity_exact","metadata_exact","vertex_released","index_released")),"mesh_raster_measurement_gate")
        for p in ("vertex","index"):
            # Completed reads must match the independent oracle; a hash mismatch
            # or any unknown failure is not the specific status-only diagnosis.
            need((row.get(p+"_exact") is True and row.get(p+"_read_stage")=="complete" and not row.get(p+"_failure_category"))
                 or (row.get(p+"_exact") is False and row.get(p+"_read_stage")=="readback_status" and row.get(p+"_failure_category")=="InvalidOperationException"),"mesh_raster_measurement_gate")

def verify_measurement(n,partial,raw,run,material_sha,mesh_sha,input_sha,receipt,path):
    measurement_history()
    measurement_gate(n,partial,raw)
    o=measure_receipt(run,material_sha,mesh_sha,input_sha,receipt,read_capture_file(path))
    return dict(o,measurement_only=True,original_gpu_mesh_readback_verified=False,joint_readback_admitted=False,renderer_draw_verified=False)
