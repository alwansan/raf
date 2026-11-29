import unittest
import numpy as np
from tools.gt_top_engine_route_transport import audit
from tools.gt_top_engine_route_witness import test_audit as fixture_module

class Transport(unittest.TestCase):
    def fixture(self):
        c,t=fixture_module.Contract().fixture()
        for rows in c.values():
            for row in rows:
                row["transport"]=row["tag"].copy()
                if "oracles" in row:row["oracles"]={m:(a,b,d,d.copy()) for m,(a,b,d) in row["oracles"].items()}
        return c,t
    def test_transport_success(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertEqual(r["neutral_transport_tag_outcomes"],{"match":33})
    def test_original_state_corruption_is_retained_not_accepted_as_original(self):
        c,t=self.fixture()
        c["baseline"][0]["tag"][...,0]=20
        r=audit.summarize(c,t);self.assertEqual(r["status"],audit.STATUS)
        self.assertEqual(r["original_state_tag_outcomes"]["identity_mismatch"],1)
        self.assertFalse(r["original_state_witness_all_views_verified"])
    def test_neutral_wrong_stage_fails(self):
        c,t=self.fixture();c["baseline"][0]["transport"][...,1]=20
        r=audit.summarize(c,t);self.assertNotEqual(r["status"],audit.STATUS)
        self.assertEqual(r["neutral_transport_pixel_counts"]["fragment_mismatch_pixels"],16)
    def test_partial_pixels_not_accepted(self):
        c,t=self.fixture();c["baseline"][0]["transport"][0,0,0]=20
        r=audit.summarize(c,t);self.assertNotEqual(r["status"],audit.STATUS)
        self.assertEqual(r["neutral_transport_tag_outcomes"]["identity_mismatch"],1)
    def test_nonfinite_retained(self):
        c,t=self.fixture();c["baseline"][0]["tag"][0,0,0]=np.nan
        r=audit.summarize(c,t);self.assertEqual(r["original_state_tag_outcomes"]["nonfinite"],1)
        self.assertFalse(r["original_state_witness_all_views_verified"])
    def test_neutral_nonfinite_rejected(self):
        c,t=self.fixture();c["baseline"][0]["transport"][0,0,0]=np.nan
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_normal_drift(self):
        c,t=self.fixture();c["baseline"][0]["normal"][0,0,0]=1
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_missing_extent(self):
        c,t=self.fixture();c["baseline"][0]["transport"]=None
        r=audit.summarize(c,t);self.assertEqual(r["neutral_transport_tag_outcomes"]["invalid_extent"],1)
        self.assertNotEqual(r["status"],audit.STATUS)
    def test_all_explicit_calibrated(self):
        c,t=self.fixture()
        for row in c["baseline"]:
            a,b,d,_=row["oracles"][7];row["oracles"][7]=(a,b,d,row["clear"].copy())
        r=audit.summarize(c,t);self.assertEqual(r["explicit_calibrated_pairs"],7)
        self.assertNotEqual(r["status"],audit.STATUS)
    def test_state_only(self):
        s='Shader "Hidden/A" {\nProperties {\n}\nSubShader {\nPass {\nTags { "LightMode" = "ForwardBase" }\nBlend SrcAlpha OneMinusSrcAlpha, One Zero\nBlendOp Add, Add\nColorMask RGB\nAlphaToMask On\nZWrite Off\nCull Back\nHLSLPROGRAM\n// body\nENDHLSL\n}\n}\n}'
        x,c=audit.transport_shader(s,"Hidden/A","Hidden/B")
        self.assertEqual(c,{"Blend":True,"BlendOp":False,"ColorMask":True,"AlphaToMask":True})
        self.assertIn("ZWrite Off\nCull Back\nHLSLPROGRAM\n// body",x)
        self.assertIn("ColorMask RGBA",x)
        with self.assertRaises(ValueError):audit.transport_shader(s.replace("BlendOp Add, Add","BlendOp Add, Add\nBlendOp Sub, Sub"),"Hidden/A","Hidden/B")
if __name__=="__main__":unittest.main()
