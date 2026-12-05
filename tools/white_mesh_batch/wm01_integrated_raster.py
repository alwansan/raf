"""Authenticated same-run A/B/A diagnostic of fixed versus integrated source
shader. Two independently verified private bundles. No claim of engine variant
identity or original game scene parity.
"""
import argparse,json,shutil,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_multi_fixed_forward_raster as fixed
from tools.white_mesh_batch import wm01_integrated_original_routes as integrated
from tools.white_mesh_batch import d_android_native_runtime as native
from tools.white_mesh_batch import d_android_mesh_raster_contract as raster
need=fixed.need;load=fixed.load;digest=fixed.digest
SIZE=128;FRAME_BYTES=SIZE*SIZE*4
LABELS=("empty0","A","A_repeat","B","B_repeat","A_rollback","empty1")
CAPTURE_BYTES=4*2*len(LABELS)*FRAME_BYTES
def history():
    fixed.history();integrated.history()
    a=load(Path("clients/WHITE_MESH/actual-47485808480.json"));s=a["stage"];q=a["observation"]
    need(a["run"]==47485808480 and a["job"]==145567071126 and a["head"]=="a1af63331d62a3358d472a3a9694a150aa65d5a6" and a["conclusion"]=="success" and a["authored_controls"]==2 and a["artifact"]["id"]==15918588418)
    need(s["source_owners_rehashed"] is True and s["integrated_projected_pass_keys"]==524 and q["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and q["bundle_built"] is True and q["compiler_errors"]==0 and q["source_named_graph_exact_pairs"]==q["source_compatible_pairs"]==q["decoded_pairs"]==524 and q["source_exact_io_pairs"]==484)
    a=load(Path("clients/WHITE_MESH/actual-47476323423.json"));q=a["observation"]
    need(a["head"]=="53dcb3bd0d82fb5c0da94029c6b07657d839ee07" and a["conclusion"]=="success" and q["status"]=="OBSERVED_MULTI_FIXED_FORWARD_ANDROID_RASTER" and q["captures_compared"]==32 and q["isolated_visible_slots"]==q["isolated_chromatic_slots"]==3 and q["full_renderer_chromatic_views"]==2)
def inputs(a):
    history();sha,raw=fixed.inputs(a);data=json.loads(raw)
    p=a.integrated_private;s=load(a.integrated_stage);q=load(a.integrated_verify);editor=load(p/"build.json");packet=load(p/"input.json")
    need(s["status"]=="PREPARED_INTEGRATED_ORIGINAL_ROUTES" and s["source_owners_rehashed"] is True and s["integrated_projected_pass_keys"]==524)
    need(q["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" and q["bundle_built"] is True and q["compiler_errors"]==0 and q["source_named_graph_exact_pairs"]==q["source_compatible_pairs"]==q["decoded_pairs"]==q["exact_vertex_keys"]==q["exact_fragment_keys"]==524 and q["source_exact_io_pairs"]==484 and q["properties_exact"] and q["subshader_topology_exact"])
    ip=p/"bundle"/"wm01-integrated-original";need(ip.is_file() and 0<ip.stat().st_size<=128*1024**2)
    h=digest(ip.read_bytes())
    need(editor["run_id"]==packet["run_id"]==a.run_id and editor["built"] is True and editor["compiler_errors"]==0 and editor["bundle_sha256"]==h and editor["input_sha256"]==digest((p/"input.json").read_bytes()) and packet["sha256"]==digest((p/"candidate.shader").read_bytes()))
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor-exit-code").read_text().strip()=="0")
    data["integrated_sha256"]=h
    return sha,h,(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
def differences(a,b):
    return sum(a[i:i+4]!=b[i:i+4] for i in range(0,FRAME_BYTES,4))
def measure(rows,raw):
    need(type(raw) is bytes and len(raw)==CAPTURE_BYTES and [x["ordinal"] for x in rows]==[0,1,2,3])
    clear=bytes(raster.CLEAR)*(SIZE*SIZE);offset=0;result=[]
    for r in rows:
        need(all(r[k] is True for k in ("exact_mesh_ranges","exact_materials","repeat_binding","integrated_binding","rollback_binding")) and [v["view"] for v in r["views"]]==[0,1])
        views=[]
        for v in r["views"]:
            need([f["label"] for f in v["frames"]]==list(LABELS));frames=[]
            for f in v["frames"]:
                b=raw[offset:offset+FRAME_BYTES];offset+=FRAME_BYTES
                need(f["bytes"]==len(b)==FRAME_BYTES and f["sha256"]==digest(b));frames.append(b)
            need(frames[0]==frames[6]==clear and frames[1]==frames[2]==frames[5] and frames[3]==frames[4])
            views.append(dict(view=v["view"],baseline_repeat_rollback_exact=True,integrated_repeat_exact=True,empty_rollback_exact=True,baseline=raster.measure(clear,frames[1]),integrated=raster.measure(clear,frames[3]),changed_pixels=differences(frames[1],frames[3])))
        result.append(dict(ordinal=r["ordinal"],scope="isolated_slot" if r["ordinal"]<3 else "full_renderer",views=views,baseline_visible_views=sum(v["baseline"]["contribution"]>0 for v in views),baseline_chromatic_views=sum(v["baseline"]["chromatic"]>0 for v in views),integrated_visible_views=sum(v["integrated"]["contribution"]>0 for v in views),integrated_chromatic_views=sum(v["integrated"]["chromatic"]>0 for v in views)))
    need(offset==CAPTURE_BYTES)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("private","bundle","stage-receipt","pack-receipt","integrated-private","integrated-stage","integrated-verify","guest","build-receipt","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,physical_phone=False,XAPK=False,original_payload_exported=False,original_renderer_draw_verified=False,white_mesh_repair_verified=False,engine_routes_verified=False,original_scene_identity_verified=False,diagnostic_fixed_routes=True)
    try:
        sha,h,data=inputs(a);o["phase"]="pack"
        if a.mode=="stage":
            a.guest.mkdir(mode=0o700);shutil.copyfile(a.bundle,a.guest/"bundle");shutil.copyfile(a.integrated_private/"bundle"/"wm01-integrated-original",a.guest/"integrated-bundle");(a.guest/"input.json").write_bytes(data)
            need(digest((a.guest/"bundle").read_bytes())==sha and digest((a.guest/"integrated-bundle").read_bytes())==h)
            o.update(status="PREPARED_INTEGRATED_RASTER",phase="complete",slots=3,expected_capture_frames=56)
        else:
            g=load(a.guest/"guest-safe.json");b=load(a.build_receipt);boot=load(a.guest/"boot-diagnostic-safe.json");r=load(a.guest/"receipt.json")
            native.guest_gate(g,b,a.run_id,mode="actual")
            need(boot["observed_android_api"]==30 and boot["actual_runtime_receipt_pulled"] is True and boot["exit"]==0 and boot["apk_sha256"]==b["build"]["apk_sha256"] and g["integrated_guest_sha_exact"] is True and digest((a.guest/"bundle").read_bytes())==sha and digest((a.guest/"integrated-bundle").read_bytes())==h and (a.guest/"input.json").read_bytes()==data)
            o["phase"]="authenticated_guest_receipt"
            need(r["run_id"]==a.run_id and r["bundle_sha256"]==sha and r["integrated_sha256"]==h and r["input_sha256"]==digest(data))
            o["receipt_commitment_exact"]=True
            o["guest_phase"]=r["phase"] if r["phase"] in {"environment","input","bundle_load","native_texture","materials","mesh_readback","capture_setup","capture","complete"} else "unknown"
            o["guest_failure_category"]=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","ArgumentException","UnityException","NullReferenceException","IOException","IndexOutOfRangeException","NotSupportedException"} else None
            o.update(runtime_texture_rows=r["texture_rows_exact"],runtime_material_rows=r["material_rows_exact"],runtime_uv_rows=r["uv_rows_exact"],runtime_mesh_bytes_exact=r["mesh_bytes_exact"],runtime_ordered_prefab_exact=r["ordered_prefab_exact"],integrated_material_rows=r["integrated_material_rows"],integrated_active_subshader_pass_count=r["integrated_pass_count"])
            need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["android_player"] is True and r["linear"] is True and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["unity_version"]=="2021.3.45f2" and r["width"]==r["height"]==SIZE and not r.get("failure_category"))
            need(r["texture_rows_exact"]==10 and r["material_rows_exact"]==3 and r["uv_rows_exact"]==27 and r["integrated_material_rows"]==2 and r["integrated_pass_count"] in (3,4) and all(r[k] is True for k in ("mesh_bytes_exact","ordered_prefab_exact","restored","targets_released")))
            o["phase"]="capture_measurement";path=a.guest/"direct-raster-captures.rgba"
            need(g.get("direct_raster_private_capture_pulled") is True and path.is_file() and path.stat().st_size==CAPTURE_BYTES)
            rows=measure(r["rows"],path.read_bytes())
            o.update(rows=rows,captures_compared=56,slot0_unchanged=all(v["changed_pixels"]==0 for v in rows[0]["views"]),baseline_visible_slots=sum(x["baseline_visible_views"]>0 for x in rows[:3]),baseline_chromatic_slots=sum(x["baseline_chromatic_views"]>0 for x in rows[:3]),integrated_visible_slots=sum(x["integrated_visible_views"]>0 for x in rows[:3]),integrated_chromatic_slots=sum(x["integrated_chromatic_views"]>0 for x in rows[:3]),full_integrated_visible_views=rows[3]["integrated_visible_views"],full_integrated_chromatic_views=rows[3]["integrated_chromatic_views"])
            need(o["slot0_unchanged"] and o["baseline_visible_slots"]==o["baseline_chromatic_slots"]==3 and rows[3]["baseline_chromatic_views"]==2)
            o.update(status="OBSERVED_INTEGRATED_ANDROID_RASTER",phase="complete",android_api=30,device_family="lavapipe",measurement_only=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_native_contract" if str(e)=="multi_native_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_INTEGRATED_RASTER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==("PREPARED_INTEGRATED_RASTER" if a.mode=="stage" else "OBSERVED_INTEGRATED_ANDROID_RASTER") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        clear=bytes(raster.CLEAR)*(SIZE*SIZE);a=bytes((50,80,20,255))+clear[4:];b=bytes((60,30,90,255))+clear[4:]
        rows=[];raw=[]
        for i in range(4):
            v=[];frames=[clear,a,a,a if i==0 else b,a if i==0 else b,a,clear]
            for j in (0,1):
                v.append(dict(view=j,frames=[dict(label=k,bytes=len(f),sha256=digest(f)) for k,f in zip(LABELS,frames,strict=True)]));raw.extend(frames)
            rows.append(dict(ordinal=i,exact_mesh_ranges=True,exact_materials=True,repeat_binding=True,integrated_binding=True,rollback_binding=True,views=v))
        return rows,b"".join(raw)
    def test_measure(self):
        rows,raw=self.fixture();q=measure(rows,raw);self.assertEqual([r["integrated_chromatic_views"] for r in q],[2]*4);self.assertEqual([r["views"][0]["changed_pixels"] for r in q],[0,1,1,1])
    def test_hash_reject(self):
        rows,raw=self.fixture()
        with self.assertRaises(ValueError):measure(rows,raw[:-1]+b"\x00")
    def test_binding_reject(self):
        rows,raw=self.fixture();rows[1]["integrated_binding"]=False
        with self.assertRaises(ValueError):measure(rows,raw)
if __name__=="__main__":raise SystemExit(main())
