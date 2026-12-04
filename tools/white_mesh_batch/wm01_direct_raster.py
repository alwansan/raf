"""Actual Android source-derived isolated raster measurement, separate from
same-export and strict original unreadable GPU buffer admission.
"""
import argparse,contextlib,hashlib,json,shutil,tempfile
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_binding_bundle as binding
from tools.white_mesh_batch import wm01_direct_native_bundle as packed
from tools.white_mesh_batch import d_android_native_runtime as native
from tools.white_mesh_batch import d_android_mesh_raster_contract as raster
from tools.gt_top_engine_mip_import import audit as base
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
PASS="OBSERVED_WM01_DIRECT_SOURCE_ANDROID_RASTER_MEASUREMENT"
PRE="PREPARED_WM01_DIRECT_SOURCE_ANDROID_RASTER"
CAPTURE_BYTES=17*2*4*128*128*4
def load(p):return json.loads(p.read_text())
def request_gate(q):
    direct.need(type(q) is dict and set(q)=={"direct_source_raster","direct_bindings"} and q["direct_source_raster"] is True
        and len(q["direct_bindings"])==17,"direct_raster_request")
    rows=q["direct_bindings"];binding.packet_gate(dict(run_id="shape",candidate_sha256="shape",bindings=rows),"shape","shape")
    direct.need(len({x["mesh"] for x in rows})==14 and all(set(x)=={"mesh","material","source_instances"} for x in rows),"direct_raster_request")
def inputs(a):
    binding.binding_history()
    q=load(a.private/"direct-native/input.json");m=load(a.private/"direct-native/materials.json");b=load(a.private/"direct-mesh/bindings.json")
    pin=packed.sha(a.private/"candidate.shader")
    packed.packet_gate(q,a.run_id,pin);binding.packet_gate(b,a.run_id,pin)
    from tools.white_mesh_batch.wm01_direct_material_bundle import packet_gate
    packet_gate(m,a.run_id,pin)
    s=load(a.stage_receipt);v=load(a.pack_receipt)
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    stage_gate(s,a.run_id)
    direct.need(v["status"]=="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_BINDING_BUNDLE" and v["source_derived_single_slot_binding_bundle_verified"] is True
        and v["source_binding_pairs_exact"]==17 and v["source_binding_instances_covered"]==1771 and v["source_mesh_normalized_geometry_exact"]==15
        and v["source_material_rows_exact"]==5 and v["native_texture_rows_exact"]==12 and v["editor_byte_commitments_verified"] is True,"direct_raster_pack")
    # Recheck exact same-run built bundle against the actual private editor receipt.
    editor=load(a.bundle.parent.parent/"gt-rank2-bundle-unity-safe.json")
    sha=packed.sha(a.bundle)
    direct.need(editor["runId"]==a.run_id and editor["bundleSha256"]==sha and editor["candidateSha256"]==pin and editor["privateBundleCompiled"] is True,"direct_raster_pack")
    items=[]
    for i,x in enumerate(q["items"]):
        raw=(a.private/"direct-native"/x["raw_file"]).read_bytes()
        direct.need(hashlib.sha256(raw).hexdigest()==x["raw_sha256"],"direct_raster_pack")
        items.append(x|dict(label=f"source{i}",levels=base.reference(raw,x["width"],x["height"],x["mips"],x["format"])))
    mats=[dict(saved_keywords=x["keywords"],slots=[dict(name=z["name"],is_null=z["texture"]==-1,label="" if z["texture"]==-1 else f"source{z['texture']}",uv_bits=z["uv_bits"]) for z in x["slots"]]) for x in m["materials"]]
    cfg=dict(run_id=a.run_id,native_items=items,materials=mats)
    request=dict(direct_source_raster=True,direct_bindings=b["bindings"]);request_gate(request)
    data=native.exact_runtime_input(cfg,a.run_id,sha,direct_request=request)
    return cfg,sha,request,data
def measure_receipt(run,sha,input_sha,receipt,captures,request):
    request_gate(request)
    direct.need(receipt["run_id"]==run and receipt["material_bundle_sha256"]==receipt["mesh_bundle_sha256"]==sha and receipt["input_sha256"]==input_sha
        and receipt["status"]=="OBSERVED_DIRECT_SOURCE_ISOLATED_DRAW_ATTEMPTS" and receipt["phase"]=="complete"
        and receipt["android_player"] is True and receipt["backend"]=="Vulkan" and receipt["device_family"]=="lavapipe"
        and receipt["unity_version"]=="2021.3.45f2" and receipt["guest_api"]==30 and receipt["width"]==receipt["height"]==128 and receipt["format"]=="RGBA8_LINEAR"
        and all(receipt[k] is True for k in ("isolated_layer","diagnostic_lighting_restored","targets_released")) and not receipt.get("failure_category"),"direct_raster_environment")
    rows=receipt["rows"];direct.need(len(rows)==17 and [x["material_ordinal"] for x in rows]==list(range(17))
        and type(captures) is bytes and len(captures)==CAPTURE_BYTES,"direct_raster_extent")
    clear=bytes(raster.CLEAR)*(128*128);size=len(clear);pos=0;result=[]
    for i,row in enumerate(rows):
        direct.need(all(row[k] is True for k in ("canonical_mesh","canonical_material","canonical_shader","single_ordered_slot","readable","binding_unchanged","renderer_restored","forward_path"))
            and [x["view"] for x in row["views"]]==[0,1],"direct_raster_binding")
        safe=[]
        for view in row["views"]:
            frames=view["frames"];direct.need([x["label"] for x in frames]==list(raster.FRAMES),"direct_raster_extent")
            raw=[]
            for f in frames:
                block=captures[pos:pos+size];pos+=size
                direct.need(f["bytes"]==size and f["sha256"]==raster.sha(block),"direct_raster_capture");raw.append(block)
            direct.need(raw[0]==raw[3]==clear and raw[1]==raw[2],"direct_raster_repeat")
            safe.append(dict(view=view["view"],**raster.measure(raw[0],raw[1]),repeat_exact=True,empty_rollback_exact=True))
        result.append(dict(ordinal=i,source_instances=request["direct_bindings"][i]["source_instances"],visible_views=sum(v["contribution"]>0 for v in safe),chromatic_views=sum(v["chromatic"]>0 for v in safe),views=safe))
    direct.need(pos==CAPTURE_BYTES,"direct_raster_extent")
    return dict(captures_compared=136,binding_pairs_runtime_exact=17,visible_pairs=sum(x["visible_views"]>0 for x in result),chromatic_pairs=sum(x["chromatic_views"]>0 for x in result),
        source_instances_represented=1771,rows=result,measurement_only=True,original_game_runtime_verified=False,white_mesh_repair_verified=False,original_renderer_draw_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("private","bundle","stage-receipt","pack-receipt","guest","build-receipt","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_payload_exported=False,game_runtime=False,physical_phone=False,XAPK=False,same_export_identity_verified=False,strict_original_gpu_mesh_readback_verified=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.private) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            cfg,sha,request,data=inputs(a)
            if a.mode=="stage":
                a.guest.mkdir(mode=0o700);shutil.copyfile(a.bundle,a.guest/"bundle");(a.guest/"input.json").write_bytes(data)
                direct.need(packed.sha(a.guest/"bundle")==sha,"direct_raster_pack")
                out.update(status=PRE,phase="complete",source_bindings=17,source_mips=134,source_oracle_points=6524)
            else:
                out["phase"]="runtime_transport"
                g=load(a.guest/"guest-safe.json");b=load(a.build_receipt);r=load(a.guest/"receipt.json");boot=load(a.guest/"boot-diagnostic-safe.json")
                native.guest_gate(g,b,a.run_id,mode="actual")
                direct.need(boot["observed_android_api"]==30 and boot["actual_runtime_receipt_pulled"] is True and boot["exit"]==0
                    and boot["apk_sha256"]==b["build"]["apk_sha256"]
                    and packed.sha(a.guest/"bundle")==sha and (a.guest/"input.json").read_bytes()==data,"direct_raster_transport")
                out["native_partial"]=native.partial_observation(cfg,a.run_id,sha,data,r,direct_request=request)
                out["phase"]="native_runtime_oracle"
                out["native"]=native.validate(cfg,a.run_id,sha,data,r,direct_request=request)
                out["phase"]="direct_raster_measurement"
                path=a.guest/"direct-raster-captures.rgba"
                direct.need(g.get("direct_raster_private_capture_pulled") is True and path.is_file() and path.stat().st_size==CAPTURE_BYTES,"direct_raster_extent")
                out["raster"]=measure_receipt(a.run_id,sha,hashlib.sha256(data).hexdigest(),json.loads(r["direct_raster_receipt_json"]),path.read_bytes(),request)
                out.update(status=PASS,phase="complete",android_api=30,device_family=r["device_family"],measurement_only=True)
    except Exception as e:
        safe={"direct_raster_history","direct_raster_request","direct_raster_pack","direct_raster_transport","direct_raster_environment","direct_raster_extent","direct_raster_binding","direct_raster_capture","direct_raster_repeat"}|native.SAFE_RUNTIME
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_DIRECT_RASTER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())

def raster_history():
    binding.binding_history()
    a=load(Path("clients/WHITE_MESH/actual-47396796945.json"));o=a["observation"];n=o["native"];q=o["raster"]
    direct.need(a["run"]==47396796945 and a["job"]==145264362722 and a["head"]=="c80f2e3399de1c79615d4df57bd9b55d51d0b614" and a["conclusion"]=="success" and a["authored_controls"]==26 and a["artifact"]["id"]==15873379002
        and o["status"]==PASS and o["android_api"]==30 and o["device_family"]=="lavapipe" and o["measurement_only"] is True
        and n["device_runtime_verified"] is True and n["native_textures"]==12 and n["mips"]==134 and n["gpu_points"]==6524 and n["calibration_points"]==170
        and n["gpu_mismatch_channels"]==n["calibration_mismatch_channels"]==0 and n["runtime_texture_uv_edges"]==29 and n["original_materials"]==5
        and q["binding_pairs_runtime_exact"]==q["visible_pairs"]==q["chromatic_pairs"]==17 and q["captures_compared"]==136 and q["source_instances_represented"]==1771
        and all(x["visible_views"]==x["chromatic_views"]==2 and len(x["views"])==2 and all(v["repeat_exact"] is True and v["empty_rollback_exact"] is True for v in x["views"]) for x in q["rows"])
        and [x["ordinal"] for x in q["rows"]]==list(range(17)) and sum(x["source_instances"] for x in q["rows"])==1771
        and all(o[k] is False for k in ("same_export_identity_verified","strict_original_gpu_mesh_readback_verified","game_runtime","physical_phone","XAPK"))
        and all(q[k] is False for k in ("original_game_runtime_verified","white_mesh_repair_verified","original_renderer_draw_verified")),"direct_raster_actual_history")
    counts={k:sum(v[k] for x in q["rows"] for v in x["views"]) for k in ("contribution","chromatic","near_white","exact_white","magenta_like","neutral_dark","neutral_mid","neutral_bright","alpha_only")}
    direct.need(counts==a["totals"] and counts["contribution"]==76998 and counts["chromatic"]==58084 and counts["near_white"]==22 and counts["exact_white"]==12 and counts["magenta_like"]==0
        and counts["neutral_dark"]==18892 and counts["neutral_mid"]==counts["neutral_bright"]==0,"direct_raster_actual_history")
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    stage_gate(a["stage"],"47396796945-1")
    direct.need(a["pack"]["source_binding_pairs_exact"]==17 and a["pack"]["source_binding_instances_covered"]==1771 and a["pack"]["editor_byte_commitments_verified"] is True
        and a["build"]["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and a["build"]["child_exit"]==0
        and a["guest"]["apk_sha256"]==a["build"]["build"]["apk_sha256"] and a["guest"]["observed_android_api"]==30 and a["guest"]["actual_runtime_receipt_pulled"] is True and a["guest"]["exit"]==0,"direct_raster_actual_history")
