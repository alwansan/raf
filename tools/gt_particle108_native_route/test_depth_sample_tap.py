import unittest
import numpy as np
from tools.gt_particle108_native_route import depth_sample_tap as t
class DepthSampleTap(unittest.TestCase):
    def body(self):
        return """Texture2D<float4> _CameraDepthTexture;
SamplerState s;
float4 gt_fs_main(float4 p:SV_POSITION):SV_Target0 {
    float4 value = _CameraDepthTexture.Sample(s,p.xy);
    return value;
}
"""
    def test_reversible_single_site(self):
        out,m=t.instrument(self.body())
        self.assertEqual(m["typed_sample_width"],4)
        self.assertIn("GTDepthTapCapture(_CameraDepthTexture.Sample(s,p.xy))",out)
        self.assertIn("v.x=",out)
        self.assertIn("gt_depth_tap_hit>0.5",out)
    def test_numeric_injection_and_source_uniform_opt_in(self):
        body="#pragma target 5.0\n"+self.body()
        out,_=t.instrument(body,projection=True,zparam=True)
        self.assertTrue(out.startswith("#pragma target 5.0\n"))
        self.assertIn("v.x=_GTParticleDepthTapValue",out)
        self.assertIn("==7.0)",out)
        self.assertIn("=_ZBufferParams;",out)
    def test_scalar(self):
        out,m=t.instrument(self.body().replace("Texture2D<float4>","Texture2D<float>"))
        self.assertEqual(m["typed_sample_width"],1)
        self.assertIn("v=(",out)
    def test_wrong_site_rejected(self):
        for raw in (self.body().replace("_CameraDepthTexture.Sample","_CameraDepthTexture.Gather"),self.body().replace("return value;","return value+_CameraDepthTexture.Sample(s,p.xy);")):
            with self.assertRaises(t.Reject):t.instrument(raw)
    def fixture(self):
        bg=np.array([.125,.25,.5,1.],dtype=np.float32);m=np.s_[20:40,20:40]
        base={k:np.tile(bg,(64,64,1)) for k in ("marker","on_near","on_far")}
        base["marker"][m]=[.375,.375,.625,1]
        p={k:np.tile(bg,(64,64,1)) for k in t.CASES}
        for key,z in (("tap_sample_near",.3),("tap_sample_far",.7),("tap_inject_witness_low",0),("tap_inject_witness_high",1)):p[key][m]=[z,.375,.625,1]
        p["tap_raw_high"][m]=[.125,.25,.5,.5]
        return base,p
    def test_raw_vs_natural(self):
        b,p=self.fixture();r=t.classify(b,p,2,.3,.7)
        self.assertTrue(r["fully_calibrated"]);self.assertEqual(r["sample_matches_camera_depth_pixels"],400)
        self.assertEqual(r["natural_injected_changed_pixels"],0);self.assertEqual(r["raw_injected_alpha_changed_pixels"],400)
    def test_sample_mismatch_is_not_missing_calibration(self):
        b,p=self.fixture();p["tap_sample_far"][20:40,20:40,0]=.3
        r=t.classify(b,p,2,.3,.7);self.assertTrue(r["fully_calibrated"]);self.assertEqual(r["sample_matches_camera_depth_pixels"],0)
    def test_mode0_mismatch(self):
        b,p=self.fixture();p["tap_normal_near"][0,0,0]=0
        self.assertFalse(t.classify(b,p,2,.3,.7)["fully_calibrated"])
    def test_positive_rejected(self):
        b,p=self.fixture();p["tap_inject_witness_high"][20:40,20:40,0]=0
        self.assertFalse(t.classify(b,p,2,.3,.7)["fully_calibrated"])
if __name__=="__main__":unittest.main()
