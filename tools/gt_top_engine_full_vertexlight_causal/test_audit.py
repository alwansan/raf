import unittest
import numpy as np
from tools.gt_top_engine_full_vertexlight_causal import audit
from tools.gt_top_engine_full_vertexlight_context import test_audit as prior_tests

class Causal(unittest.TestCase):
    def fixture(self):
        rows,ids,projection,bit,variants,available=prior_tests.Context().fixture()
        for s in audit.SCENARIOS:
            for r in rows[s]:
                if s.startswith("pixel"):
                    off=rows["off"][0]
                    r["noadd"]=off["noadd"].copy()
                    r["multi-normal"]=r["noadd"].copy()
                    for a,b in (("multi-tag","meter-tag"),("multi-envelope","envelope"),("multi-slots","single-slots")):
                        r[a]=off[b].copy()
                r["multi-swap"]=r["swapped"].copy()
                r["full-swap"]=r["full"].copy() if s.startswith("pixel") else r["swapped"].copy()
                r["full-clone"]=r["full"].copy()
        return rows,ids,projection,bit,variants,available,["DIRECTIONAL","INSTANCING_ON","VERTEXLIGHT_ON","LIGHTPROBE_SH","SHADOWS_SCREEN"]
    def test_causal(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertEqual(r["counts"]["pixel_causal_matched_pair"],6)
        self.assertFalse(r["isolated_full_projected_vertexlight_verified"])
        self.assertFalse(r["forwardadd_stage_identity_verified"])
    def test_cross_context_drift(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-swap"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_typed_clone_drift(self):
        f=self.fixture();f[0]["off"][0]["full-clone"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_full_swap_drift_pixel(self):
        f=self.fixture();f[0]["pixel_b"][0]["full-swap"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_full_swap_no_vertex_effect(self):
        f=self.fixture();r=f[0]["vertex_a"][0];r["full-swap"]=r["full"].copy()
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_different_pair_family(self):
        f=self.fixture();r=f[0]["pixel_a"][0]
        r["multi-tag"][1:7,1:7]=(*f[1][1],1);r["multi-envelope"][1:7,1:7]=(1,1,0,1)
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_pixel_noadd_intensity_drift(self):
        f=self.fixture();r=f[0]["pixel_b"][0];r["noadd"][2,2,0]+=.1;r["multi-normal"]=r["noadd"].copy()
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_marker_guard(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-envelope"][1:7,1:7]=(99,99,0,1)
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_keyword_table(self):
        f=self.fixture();f[6][2]="DIRECTIONAL"
        with self.assertRaises(ValueError):audit.summarize(*f)
    def test_nonfinite(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-swap"][2,2,0]=np.nan
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_public_delta(self):
        r=audit.summarize(*self.fixture())
        self.assertTrue(all(o["public_keyword_delta"]==["VERTEXLIGHT_ON"] for o in r["observations"] if o["scenario"].startswith("pixel")))
    def test_preexisting_failed_gate_not_waived(self):
        r=audit.summarize(*self.fixture())
        self.assertTrue(r["context_matched_vertex_contribution_verified"])
        self.assertFalse(r["context_gate"]["prior_full_gate"]["isolated_full_projected_vertexlight_verified"])

if __name__=="__main__":unittest.main()
