"""Source-free synthetic direct-raster contract tests, never Android evidence."""
import copy,hashlib,unittest
from tools.white_mesh_batch import wm01_direct_raster as raster
from tools.white_mesh_batch import d_android_native_runtime as native
from tools.white_mesh_batch.test_d_android_native_runtime import fixture

def request():
    rows=[dict(mesh=i,material=0,source_instances=1) for i in range(14)]
    rows += [dict(mesh=i,material=i+1,source_instances=1) for i in range(3)]
    rows.sort(key=lambda x:(x["mesh"],x["material"]))
    rows[-1]["source_instances"]+=1754
    return dict(direct_source_raster=True,direct_bindings=rows)

def raster_fixture():
    run="123-1";sha="a"*64;inp="b"*64;req=request()
    clear=bytes((0,0,0,255))*128*128
    # Four different diagnostic cases; none implies game/repair admission.
    pixel=[bytes((128,32,16,255)),bytes((255,255,255,255)),bytes((255,0,255,255)),bytes((0,0,0,255))]
    blocks=[];rows=[]
    for i in range(17):
        row=dict(material_ordinal=i,canonical_mesh=True,canonical_material=True,canonical_shader=True,single_ordered_slot=True,
            readable=True,binding_unchanged=True,renderer_restored=True,forward_path=True,views=[])
        for v in range(2):
            draw=(pixel[i] if i<4 else pixel[3])+clear[4:]
            frames=[]
            for label,data in zip(("empty0","draw","repeat","empty1"),(clear,draw,draw,clear)):
                blocks.append(data);frames.append(dict(label=label,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
            row["views"].append(dict(view=v,frames=frames))
        rows.append(row)
    q=dict(run_id=run,material_bundle_sha256=sha,mesh_bundle_sha256=sha,input_sha256=inp,
        status="OBSERVED_DIRECT_SOURCE_ISOLATED_DRAW_ATTEMPTS",phase="complete",android_player=True,backend="Vulkan",
        device_family="lavapipe",unity_version="2021.3.45f2",guest_api=30,width=128,height=128,format="RGBA8_LINEAR",
        isolated_layer=True,diagnostic_lighting_restored=True,targets_released=True,rows=rows)
    return run,sha,inp,q,b"".join(blocks),req

class DirectRasterContract(unittest.TestCase):
    def test_authored_measurement_classifies_zero_white_and_chroma_without_admission(self):
        q=raster_fixture();o=raster.measure_receipt(*q)
        self.assertEqual(o["captures_compared"],136)
        self.assertEqual(o["visible_pairs"],3)
        self.assertEqual(o["chromatic_pairs"],2)
        self.assertEqual(o["rows"][1]["views"][0]["near_white"],1)
        self.assertEqual(o["rows"][2]["views"][0]["magenta_like"],1)
        self.assertEqual(o["rows"][3]["visible_views"],0)
        self.assertTrue(o["measurement_only"])
        self.assertFalse(o["white_mesh_repair_verified"])
        self.assertFalse(o["original_game_runtime_verified"])
    def test_reject_truncated_capture_and_changed_bytes(self):
        run,s,h,q,data,req=raster_fixture()
        for bad in (data[:-1],bytes((1,))+data[1:]):
            with self.assertRaises(ValueError):raster.measure_receipt(run,s,h,q,bad,req)
    def test_reject_nonrepeat_even_if_frame_hash_recomputed(self):
        run,s,h,q,data,req=raster_fixture()
        size=128*128*4;buf=bytearray(data);buf[2*size]=127
        q["rows"][0]["views"][0]["frames"][2]["sha256"]=hashlib.sha256(buf[2*size:3*size]).hexdigest()
        with self.assertRaisesRegex(ValueError,"direct_raster_repeat"):
            raster.measure_receipt(run,s,h,q,bytes(buf),req)
    def test_runtime_partial_keeps_exact_native_evidence_but_rejects_stale_commitment(self):
        cfg,run,sha,_,r=fixture();req=request()
        data=native.exact_runtime_input(cfg,run,sha,direct_request=req)
        r.update(input_sha256=native.bundle.digest(data),phase="direct_raster",status="INCONCLUSIVE",failure_category="InvalidOperationException")
        o=native.partial_observation(cfg,run,sha,data,r,direct_request=req)
        self.assertTrue(o["receipt_commitment_exact"])
        self.assertFalse(o["observations_are_admission"])
        self.assertEqual(o["phase"],"direct_raster")
        self.assertEqual(o["textures"]["rows_complete_exact"],12)
        self.assertEqual(o["textures"]["points_compared"],6524)
        self.assertEqual(o["materials"]["runtime_edges_exact"],29)
        with self.assertRaises(ValueError):native.validate(cfg,run,sha,data,r,direct_request=req)
        r["input_sha256"]="f"*64
        self.assertFalse(native.partial_observation(cfg,run,sha,data,r,direct_request=req)["receipt_commitment_exact"])
