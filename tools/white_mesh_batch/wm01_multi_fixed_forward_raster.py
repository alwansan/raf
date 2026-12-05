"""Same-run Android Vulkan raster measurement for the exact fixed ForwardBase
bundle. Explicit diagnostic lighting and fixed source route selection only.
No original game scene or white-mesh repair admission. Aggregate output only.
"""
import argparse,hashlib,json,shutil,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_multi_fixed_forward_bundle as pack
from tools.white_mesh_batch import wm01_multi_fixed_forward as fixed
from tools.white_mesh_batch import d_android_native_runtime as native
from tools.white_mesh_batch import d_android_mesh_raster_contract as raster
P=pack.P;need=pack.need
SIZE=128;FRAME_BYTES=SIZE*SIZE*4;CAPTURE_BYTES=4*2*4*FRAME_BYTES
def load(p):return json.loads(p.read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def history():
    fixed.history()
    a=load(Path("clients/WHITE_MESH/actual-47475427864.json"));s=a["stage"];q=a["observation"]
    need(a["run"]==47475427864 and a["job"]==145533619492 and a["head"]=="b6b46f85389f66eff5bd321c747c610fd8822c88" and a["conclusion"]=="success" and a["authored_controls"]==3 and a["artifact"]["id"]==15913791912)
    need(s["source_owners_rehashed"] is True and s["fixed_forward_offline_exact"]==3 and [r["selected_ordinal"] for r in s["fixed_forward_route_selection"]]==[7,67,71])
    need(q["status"]=="OBSERVED_MULTI_FIXED_FORWARD" and q["fixed_forward_bundle_verified"] is True and q["fixed_forward_exact_io_rows"]==q["fixed_forward_named_graph_rows"]==3 and q["material_rows_exact"]==3 and q["texture_rows_exact"]==10 and q["uv_slots_exact"]==27 and q["geometry"]["normalized_geometry_exact"] is True and q["prefab"]["ordered_material_pointers_exact"]==[True]*3)
def inputs(a):
    history()
    s=load(a.stage_receipt);q=load(a.pack_receipt)
    need(s["status"]=="PREPARED_MULTI_FIXED_FORWARD" and s["source_owners_rehashed"] is True and s["fixed_forward_offline_exact"]==3 and [x["selected_ordinal"] for x in s["fixed_forward_route_selection"]]==[7,67,71])
    need(q["status"]=="OBSERVED_MULTI_FIXED_FORWARD" and q["fixed_forward_bundle_verified"] is True and q["fixed_forward_exact_io_rows"]==q["fixed_forward_named_graph_rows"]==3 and q["material_rows_exact"]==3 and q["texture_rows_exact"]==10 and q["uv_slots_exact"]==27 and q["geometry"]["normalized_geometry_exact"] is True and q["prefab"]["ordered_material_pointers_exact"]==[True]*3 and q["container_exact_address_matches"]==20)
    p=a.private/"direct-native";m=load(p/"materials.json");items=pack.native.packet_gate(load(p/"input.json"),m,a.run_id,p)
    g=a.private/"direct-mesh";x=pack.geo.packet_bytes(load(g/"input.json"),a.run_id,g)
    raw=a.bundle.read_bytes();sha=digest(raw);editor=load(a.private/"build.json")
    need(0<len(raw)<=128*1024**2 and editor["status"]=="BUILT" and editor["run_id"]==a.run_id and editor["bundle_sha256"]==sha and editor["packet_sha256"]==digest((a.private/"assembly.json").read_bytes()))
    need((a.private/"editor-output-private").read_text().strip()==a.run_id and (a.private/"editor-exit-code").read_text().strip()=="0")
    data=dict(run_id=a.run_id,bundle_sha256=sha,vertex_sha256=x["vertex_sha256"],index_sha256=x["index_sha256"],direct_source_raster=True,transport_control=False,mesh_probe=False,items=[{k:y[k] for k in ("raw_sha256","raw_bytes","width","height","mips","format")} for y in items],materials=[{k:y[k] for k in ("ordinal","keywords","slots")} for y in m["materials"]])
    return sha,(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
def measure(rows,raw):
    need(type(raw) is bytes and len(raw)==CAPTURE_BYTES and len(rows)==4 and [x["ordinal"] for x in rows]==[0,1,2,3])
    clear=bytes(raster.CLEAR)*(SIZE*SIZE);offset=0;result=[]
    for r in rows:
        need(all(r[k] is True for k in ("exact_mesh_ranges","exact_materials","repeat_binding")) and [v["view"] for v in r["views"]]==[0,1])
        views=[]
        for v in r["views"]:
            need([f["label"] for f in v["frames"]]==list(raster.FRAMES));frames=[]
            for f in v["frames"]:
                b=raw[offset:offset+FRAME_BYTES];offset+=FRAME_BYTES
                need(f["bytes"]==len(b)==FRAME_BYTES and f["sha256"]==digest(b));frames.append(b)
            need(frames[0]==frames[3]==clear and frames[1]==frames[2])
            views.append(dict(view=v["view"],repeat_exact=True,empty_rollback_exact=True,**raster.measure(clear,frames[1])))
        result.append(dict(ordinal=r["ordinal"],scope="isolated_slot" if r["ordinal"]<3 else "full_renderer",visible_views=sum(v["contribution"]>0 for v in views),chromatic_views=sum(v["chromatic"]>0 for v in views),views=views))
    need(offset==CAPTURE_BYTES)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("private","bundle","stage-receipt","pack-receipt","guest","build-receipt","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,physical_phone=False,XAPK=False,original_payload_exported=False,original_renderer_draw_verified=False,white_mesh_repair_verified=False,engine_routes_verified=False,original_scene_identity_verified=False,diagnostic_fixed_routes=True)
    try:
        sha,data=inputs(a);o["phase"]="pack"
        if a.mode=="stage":
            a.guest.mkdir(mode=0o700);shutil.copyfile(a.bundle,a.guest/"bundle");(a.guest/"input.json").write_bytes(data)
            need(digest((a.guest/"bundle").read_bytes())==sha)
            o.update(status="PREPARED_MULTI_FIXED_FORWARD_RASTER",phase="complete",slots=3,expected_capture_frames=32)
        else:
            g=load(a.guest/"guest-safe.json");b=load(a.build_receipt);boot=load(a.guest/"boot-diagnostic-safe.json");r=load(a.guest/"receipt.json")
            native.guest_gate(g,b,a.run_id,mode="actual")
            need(boot["observed_android_api"]==30 and boot["actual_runtime_receipt_pulled"] is True and boot["exit"]==0 and boot["apk_sha256"]==b["build"]["apk_sha256"] and digest((a.guest/"bundle").read_bytes())==sha and (a.guest/"input.json").read_bytes()==data)
            o["phase"]="authenticated_guest_receipt"
            need(r["run_id"]==a.run_id and r["bundle_sha256"]==sha and r["input_sha256"]==digest(data))
            o["receipt_commitment_exact"]=True
            o["guest_phase"]=r["phase"] if r["phase"] in {"environment","input","bundle_load","native_texture","materials","mesh_readback","capture_setup","capture","complete"} else "unknown"
            o["guest_failure_category"]=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","ArgumentException","UnityException","NullReferenceException","IOException","IndexOutOfRangeException","NotSupportedException"} else None
            o.update(runtime_texture_rows=r["texture_rows_exact"],runtime_material_rows=r["material_rows_exact"],runtime_uv_rows=r["uv_rows_exact"],runtime_mesh_bytes_exact=r["mesh_bytes_exact"],runtime_ordered_prefab_exact=r["ordered_prefab_exact"])
            need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["android_player"] is True and r["linear"] is True and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["unity_version"]=="2021.3.45f2" and r["width"]==r["height"]==SIZE and not r.get("failure_category"))
            need(r["texture_rows_exact"]==10 and r["material_rows_exact"]==3 and r["uv_rows_exact"]==27 and all(r[k] is True for k in ("mesh_bytes_exact","ordered_prefab_exact","restored","targets_released")))
            o["phase"]="capture_measurement";path=a.guest/"direct-raster-captures.rgba"
            need(g.get("direct_raster_private_capture_pulled") is True and path.is_file() and path.stat().st_size==CAPTURE_BYTES)
            rows=measure(r["rows"],path.read_bytes())
            o.update(status="OBSERVED_MULTI_FIXED_FORWARD_ANDROID_RASTER",phase="complete",android_api=30,device_family="lavapipe",captures_compared=32,rows=rows,isolated_visible_slots=sum(x["visible_views"]>0 for x in rows[:3]),isolated_chromatic_slots=sum(x["chromatic_views"]>0 for x in rows[:3]),full_renderer_visible_views=rows[3]["visible_views"],full_renderer_chromatic_views=rows[3]["chromatic_views"],measurement_only=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_native_contract" if str(e)=="multi_native_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_MULTI_FIXED_RASTER "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==("PREPARED_MULTI_FIXED_FORWARD_RASTER" if a.mode=="stage" else "OBSERVED_MULTI_FIXED_FORWARD_ANDROID_RASTER") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        clear=bytes(raster.CLEAR)*(SIZE*SIZE);draw=bytes((50,80,20,255))+clear[4:];frames=[clear,draw,draw,clear]
        views=[dict(view=i,frames=[dict(label=k,bytes=len(b),sha256=digest(b)) for k,b in zip(raster.FRAMES,frames,strict=True)]) for i in (0,1)]
        rows=[dict(ordinal=i,exact_mesh_ranges=True,exact_materials=True,repeat_binding=True,views=views) for i in range(4)]
        return rows,b"".join(frames)*8
    def test_measure(self):
        rows,raw=self.fixture();q=measure(rows,raw);self.assertEqual([r["chromatic_views"] for r in q],[2]*4)
    def test_hash_reject(self):
        rows,raw=self.fixture()
        with self.assertRaises(ValueError):measure(rows,raw[:-1]+b"\x00")
    def test_binding_reject(self):
        rows,raw=self.fixture();rows[0]["exact_materials"]=False
        with self.assertRaises(ValueError):measure(rows,raw)
if __name__=="__main__":raise SystemExit(main())
