"""Synthetic raster frame comparisons only; no original pixels."""
import copy,unittest,tempfile
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_raster_contract import SIZE,FRAMES,CLEAR,ORDINALS,sha,verify,raster_history,read_capture_file,verify_capture_file,CAPTURE_BYTES

def fixture():
    run="123-1";ms="a"*64;xs="b"*64;ins="c"*64
    joint=dict(status="OBSERVED_WM01_ANDROID_DUAL_BUNDLE_READBACK",native=dict(status="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME",gpu_points=6524,gpu_mismatch_channels=0,calibration_points=170,calibration_mismatch_channels=0),
        mesh=dict(status="OBSERVED_WM01_ORIGINAL_GPU_MESH_READBACK",mesh_rows_exact=4,original_gpu_mesh_readback_verified=True,all_four_raw_serialization_exact=False),renderer_draw_verified=False,game_runtime=False)
    r=dict(run_id=run,material_bundle_sha256=ms,mesh_bundle_sha256=xs,input_sha256=ins,status="OBSERVED_ORIGINAL_ISOLATED_DRAW_ATTEMPTS",phase="complete",android_player=True,backend="Vulkan",device_family="lavapipe",unity_version="2021.3.45f2",guest_api=30,width=SIZE,height=SIZE,format="RGBA8_LINEAR",isolated_layer=True,diagnostic_lighting_restored=True,targets_released=True,rows=[])
    captures={};blank=bytes(CLEAR)*(SIZE*SIZE)
    for i in ORDINALS:
        row=dict(material_ordinal=i,canonical_mesh=True,canonical_material=True,canonical_shader=True,single_ordered_slot=True,unreadable=True,binding_unchanged=True,renderer_restored=True,forward_path=True,views=[])
        r["rows"].append(row)
        for v in (0,1):
            q=dict(view=v,frames=[]);row["views"].append(q)
            draw=(bytes((255,0,0,255)) if i!=2 else bytes((128,128,128,255)))+blank[4:]
            for k in FRAMES:
                b=draw if k in ("draw","repeat") else blank
                captures[i,v,k]=b;q["frames"].append(dict(label=k,bytes=len(b),sha256=sha(b)))
    return joint,run,ms,xs,ins,r,captures
class RasterContract(unittest.TestCase):
    def test_actual_authored_gate(self):raster_history()
    def test_visible_original_asset_not_game_proof(self):
        f=fixture();out=verify(*f)
        self.assertEqual(out["captures_compared"],32)
        self.assertEqual(out["mesh_cases_visible"],4)
        self.assertEqual(out["rows"][2]["chromatic_views"],0)
        self.assertFalse(out["white_mesh_repair_verified"])
        self.assertFalse(out["original_scene_renderer_verified"])
        self.assertFalse(out["original_game_runtime_verified"])
    def test_capture_and_repeat_fail_closed(self):
        f=fixture();r,c=f[-2:];b=bytes(CLEAR)*(SIZE*SIZE)
        c[0,0,"repeat"]=b
        with self.assertRaisesRegex(ValueError,"mesh_raster_capture"):verify(*f)
        r["rows"][0]["views"][0]["frames"][2]["sha256"]=sha(b)
        with self.assertRaisesRegex(ValueError,"mesh_raster_repeat_rollback"):verify(*f)
    def test_no_visible_contribution(self):
        f=fixture();r,c=f[-2:];b=bytes(CLEAR)*(SIZE*SIZE)
        for v in (0,1):
            for j,k in ((1,"draw"),(2,"repeat")):
                c[0,v,k]=b;r["rows"][0]["views"][v]["frames"][j]["sha256"]=sha(b)
        with self.assertRaisesRegex(ValueError,"mesh_raster_no_contribution"):verify(*f)
    def test_joint_and_identity(self):
        f=fixture();f[0]["mesh"]["original_gpu_mesh_readback_verified"]=False
        with self.assertRaisesRegex(ValueError,"mesh_raster_joint_gate"):verify(*f)
        f=fixture();f[-2]["rows"][1]["canonical_material"]=False
        with self.assertRaisesRegex(ValueError,"mesh_raster_binding"):verify(*f)
        f=fixture();f[-2]["input_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"mesh_raster_commitment"):verify(*f)

    def test_private_binary_capture_order_and_extent(self):
        f=fixture();captures=f[-1]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"raster-captures.rgba"
            raw=b"".join(captures[i,v,k] for i in ORDINALS for v in (0,1) for k in FRAMES)
            self.assertEqual(len(raw),CAPTURE_BYTES)
            p.write_bytes(raw)
            self.assertEqual(read_capture_file(p),captures)
            self.assertEqual(verify_capture_file(*f[:-1],p)["captures_compared"],32)
            p.write_bytes(raw[:-1])
            with self.assertRaisesRegex(ValueError,"mesh_raster_capture_file"):read_capture_file(p)
            p.write_bytes(raw+b"x")
            with self.assertRaisesRegex(ValueError,"mesh_raster_capture_file"):read_capture_file(p)
            p.unlink();other=Path(d)/"other.rgba";other.write_bytes(raw);p.symlink_to(other)
            with self.assertRaisesRegex(ValueError,"mesh_raster_capture_file"):read_capture_file(p)

    def test_diagnostic_measurement_preserves_strict_admission(self):
        from tools.white_mesh_batch.d_android_mesh_raster_contract import measurement_gate,measure_receipt,measurement_history
        measurement_history()
        f=fixture();joint,run,ms,xs,ins,r,c=f
        n=joint["native"]|{"observed_device_family":"lavapipe"}
        raw=dict(status="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS",distinct_mesh_objects=True,distinct_material_objects=True,bundle_unloaded=True)
        rows=[]
        for i in ORDINALS:
            ok=i in (0,1)
            row=dict(ordinal=i,identity_exact=True,metadata_exact=True,vertex_released=True,index_released=True)
            for p in ("vertex","index"):
                row.update({p+"_exact":ok,p+"_read_stage":"complete" if ok else "readback_status",p+"_failure_category":None if ok else "InvalidOperationException"})
            rows.append(row)
        partial=dict(phase="complete",receipt_commitment_exact=True,environment_exact=True,bundle_unloaded=True,observations_are_admission=False,rows_observed=4,rows_identity_exact=4,rows_metadata_exact=4,rows=rows)
        measurement_gate(n,partial,raw)
        o=measure_receipt(run,ms,xs,ins,r,c)
        self.assertEqual(o["mesh_cases_visible"],4)
        self.assertFalse(o["isolated_original_asset_draw_verified"])
        self.assertFalse(o["white_mesh_repair_verified"])
        joint["mesh"]["original_gpu_mesh_readback_verified"]=False
        with self.assertRaisesRegex(ValueError,"mesh_raster_joint_gate"):verify(*f)
        rows[2]["vertex_read_stage"]="extent_larger"
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_gate"):measurement_gate(n,partial,raw)
        rows[2]["vertex_read_stage"]="complete"
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_gate"):measurement_gate(n,partial,raw)
        b=bytes(CLEAR)*(SIZE*SIZE)
        for v in (0,1):
            for j,k in ((1,"draw"),(2,"repeat")):
                c[0,v,k]=b;r["rows"][0]["views"][v]["frames"][j]["sha256"]=sha(b)
        self.assertEqual(measure_receipt(run,ms,xs,ins,r,c)["mesh_cases_visible"],3)

    def test_color_partition_and_linear_white_thresholds(self):
        from tools.white_mesh_batch.d_android_mesh_raster_contract import measure
        blank=bytes(CLEAR)*(SIZE*SIZE)
        samples=[(255,255,255,255),(240,241,250,255),(239,239,239,255),
                 (128,128,128,255),(63,63,63,255),(1,1,1,255),
                 (240,252,240,255),(255,0,255,255),(0,0,0,0)]
        draw=b"".join(bytes(p) for p in samples)+blank[len(samples)*4:]
        q=measure(blank,draw)
        self.assertEqual(q["contribution"],8)
        self.assertEqual(q["chromatic"],2)
        self.assertEqual(q["magenta_like"],1)
        self.assertEqual(q["neutral_dark"],2)
        self.assertEqual(q["neutral_mid"],1)
        self.assertEqual(q["neutral_bright"],1)
        self.assertEqual(q["near_white"],2)
        self.assertEqual(q["exact_white"],1)
        self.assertEqual(q["alpha_only"],1)
        self.assertEqual(q["rgb_unchanged"],SIZE*SIZE-8)
        self.assertEqual(q["near_white_per_mille"],250)
        self.assertIsNone(measure(blank,blank)["near_white_per_mille"])

    def test_actual_original_helper_history_and_tamper(self):
        import json
        from tools.white_mesh_batch.d_android_mesh_raster_contract import original_helper_history_gate
        r=json.loads(Path("clients/WHITE_MESH/actual-47369276012.json").read_text())
        original_helper_history_gate(r)
        bad=copy.deepcopy(r);bad["observation"]["authored_original_helper_rows"][0]["color_pixels"]-=1
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_history"):original_helper_history_gate(bad)
        bad=copy.deepcopy(r);bad["observation"]["original_assets_loaded"]=True
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_history"):original_helper_history_gate(bad)

    def test_actual_native_texture_route_history_and_tamper(self):
        import json
        from tools.white_mesh_batch.d_android_mesh_raster_contract import authored_texture_route_history_gate
        r=json.loads(Path("clients/WHITE_MESH/actual-47372981783.json").read_text())
        authored_texture_route_history_gate(r)
        bad=copy.deepcopy(r);bad["observation"]["authored_original_texture_route_exact"]=False
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_history"):authored_texture_route_history_gate(bad)
        bad=copy.deepcopy(r);bad["observation"]["authored_original_helper_rows"][4]["color_exact"]=False
        with self.assertRaisesRegex(ValueError,"mesh_raster_measurement_history"):authored_texture_route_history_gate(bad)
