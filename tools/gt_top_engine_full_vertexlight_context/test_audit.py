import unittest
import numpy as np
from tools.gt_top_engine_full_vertexlight_context import audit
from tools.gt_top_engine_full_vertexlight import test_audit as prev_tests

class Context(unittest.TestCase):
    def fixture(self):
        rows,ids,projection,bit,variants=prev_tests.FullVertex().fixture()
        for s in audit.SCENARIOS:
            for r in rows[s]:
                active=s not in ("off","restored")
                slot=r["marker"].copy();slot[1:7,1:7]=((2,5 if s.endswith("_b") else 2,1,1) if active else (0,0,0,1))
                r.update({"single-normal":r["base"].copy(),"single-tag":r["meter-tag"].copy(),
                    "single-slots":slot.copy(),"multi-normal":r["noadd"].copy(),"multi-tag":r["meter-tag"].copy(),
                    "multi-slots":slot.copy(),"multi-envelope":r["envelope"].copy()})
        available={m:(4 if m in (4,5,6,7) else 0) for m in projection}
        return rows,ids,projection,bit,variants,available
    def test_context(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertEqual(r["counts"]["classified_views"],18)
        self.assertFalse(r["original_stage_sharing_verified"])
    def test_slot_drift_correlation(self):
        f=self.fixture();r=f[0]["pixel_a"][0];r["noadd"][2,2,0]+=.1;r["multi-normal"]=r["noadd"].copy()
        r["multi-slots"][1:7,1:7]=(1,1,1,1)
        out=audit.summarize(*f);self.assertEqual(out["status"],audit.STATUS)
        self.assertEqual(out["counts"]["color_drift_with_slot_change"],1)
        self.assertFalse(out["isolated_full_projected_vertexlight_verified"])
    def test_equal_slots_unexplained(self):
        f=self.fixture();r=f[0]["pixel_a"][0];r["noadd"][2,2,0]+=.1;r["multi-normal"]=r["noadd"].copy()
        out=audit.summarize(*f);self.assertEqual(out["counts"]["color_drift_with_equal_slots"],1)
        self.assertFalse(out["isolated_full_projected_vertexlight_verified"])
    def test_route_drift(self):
        f=self.fixture();r=f[0]["pixel_a"][0];r["noadd"][2,2,0]+=.1;r["multi-normal"]=r["noadd"].copy()
        r["multi-tag"]=f[0]["off"][0]["meter-tag"].copy();r["multi-envelope"]=f[0]["off"][0]["marker"].copy()
        out=audit.summarize(*f);self.assertEqual(out["counts"]["color_drift_with_route_change"],1)
        self.assertEqual(out["status"],audit.STATUS)
    def test_meter_drift(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-normal"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_marker_mismatch(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-envelope"]=f[0]["off"][0]["marker"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_unknown_tag(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-tag"][1:7,1:7]=(99,99,99,1)
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_invalid_slots(self):
        f=self.fixture();f[0]["pixel_a"][0]["multi-slots"][2,2,1]=np.nan
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_missing_member(self):
        f=self.fixture();f[5][4]=0;f[5][12]=4
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_inactive_invalid(self):
        f=self.fixture();f[0]["off"][0]["multi-slots"]=f[0]["pixel_a"][0]["multi-slots"].copy()
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_prior_controls_still_required(self):
        f=self.fixture();f[0]["off"][0]["repeat"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_identify_observed_not_expected(self):
        f=self.fixture();r=f[0]["pixel_a"][0]
        self.assertEqual(audit.identify(r["multi-tag"],r["clear"],f[1]),4)
        self.assertEqual(audit.identify(f[0]["off"][0]["meter-tag"],r["clear"],f[1]),0)

if __name__=="__main__":unittest.main()
