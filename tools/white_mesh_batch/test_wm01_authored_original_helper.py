import unittest,tempfile,json
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_raster_contract import SIZE,FRAMES,CLEAR,ORDINALS,sha
from tools.white_mesh_batch.wm01_authored_original_helper import COLORS,SYNTHETIC_MESH_SHA,observe,color_observation,expected_texture_route,texture_route_exact
from tools.white_mesh_batch.wm01_transport_control import fixture
def authored():
    blank=bytes(CLEAR)*(SIZE*SIZE)
    run="123-1";ms="a"*64;ins="b"*64
    q=dict(run_id=run,material_bundle_sha256=ms,mesh_bundle_sha256=SYNTHETIC_MESH_SHA,input_sha256=ins,status="OBSERVED_ORIGINAL_ISOLATED_DRAW_ATTEMPTS",phase="complete",android_player=True,backend="Vulkan",device_family="lavapipe",unity_version="2021.3.45f2",guest_api=30,width=SIZE,height=SIZE,format="RGBA8_LINEAR",isolated_layer=True,diagnostic_lighting_restored=True,targets_released=True,rows=[])
    captures={}
    for i,color in zip(ORDINALS,COLORS):
        row=dict(material_ordinal=i,canonical_mesh=True,canonical_material=True,canonical_shader=True,single_ordered_slot=True,unreadable=True,binding_unchanged=True,renderer_restored=True,forward_path=True,views=[])
        q["rows"].append(row)
        draw=b"".join(color if 32<=x<96 and 32<=y<96 else bytes(CLEAR) for y in range(SIZE) for x in range(SIZE))
        for v in (0,1):
            view=dict(view=v,frames=[]);row["views"].append(view)
            for k in FRAMES:
                b=draw if k in ("draw","repeat") else blank
                captures[i,v,k]=b;view["frames"].append(dict(label=k,bytes=len(b),sha256=sha(b)))
    return dict(transport_control=True,run_id=run,bundle_sha256=ms,input_sha256=ins,authored_original_helper_json=json.dumps(q),authored_original_texture_route_json=json.dumps(expected_texture_route())),captures
class AuthoredOriginalHelper(unittest.TestCase):
    def test_opt_in_flag(self):
        self.assertNotIn("authored_original_helper",json.loads(fixture("123-1")[1]))
        self.assertIs(json.loads(fixture("123-1",original_helper=True)[1])["authored_original_helper"],True)
    def test_exact_and_forged_capture(self):
        r,c=authored();g=dict(authored_original_helper_raster_pulled=True)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"raster-captures.rgba"
            raw=b"".join(c[i,v,k] for i in ORDINALS for v in (0,1) for k in FRAMES)
            p.write_bytes(raw);o=observe(r,g,p)
            self.assertTrue(o["authored_original_helper_exact"]);self.assertEqual(o["authored_original_helper_frames"],32)
            self.assertFalse(o["original_renderer_draw_verified"])
            p.write_bytes(raw[:65536]+bytes((255,255,255,255))+raw[65540:])
            self.assertFalse(observe(r,g,p)["authored_original_helper_exact"])
    def test_wrong_color_is_not_admitted(self):
        _,c=authored();c[0,0,"draw"]=c[1,0,"draw"]
        self.assertFalse(color_observation(c)[0]["color_exact"])

    def test_texture_route_requires_exact_native_format_uv_and_post_binding(self):
        r,_=authored()
        self.assertTrue(texture_route_exact(r))
        for k,v in (("format",12),("offset_bits",[0,0]),("post_exact",False),("raw_sha256","0"*64)):
            q=expected_texture_route();q["rows"][1][k]=v
            r["authored_original_texture_route_json"]=json.dumps(q)
            self.assertFalse(texture_route_exact(r))
