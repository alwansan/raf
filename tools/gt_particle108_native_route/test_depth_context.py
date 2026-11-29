import unittest
import numpy as np
from tools.gt_particle108_native_route import depth_context as d
class DepthContext(unittest.TestCase):
    def fixture(self):
        bg=np.array([.125,.25,.5,1.],dtype=np.float32)
        p={k:np.tile(bg,(64,64,1)) for k in d.CASES};m=np.s_[20:40,20:40]
        p["marker"][m]=[.25,.375,.625,1]
        for key,z in (("witness_near",.3),("witness_far",.7),("witness_repeat",.3)):p[key][m]=[z,.375,.625,1]
        for k in ("off_near","off_far","ref_off_near","ref_off_far"):p[k][m]=[.9,.8,.7,1]
        for k in ("on_near","ref_on_near","on_repeat"):p[k][m]=[.3,.4,.5,1]
        for k in ("on_far","ref_on_far"):p[k][m]=[.7,.4,.5,1]
        return p
    def test_calibrated(self):
        r=d.classify(self.fixture(),1,.3,.7)
        self.assertTrue(r["fully_calibrated"]);self.assertEqual(r["soft_changed_pixels"],400)
    def test_wrong_depth(self):
        p=self.fixture();p["witness_far"][:]=p["witness_near"]
        self.assertFalse(d.classify(p,1,.3,.7)["fully_calibrated"])
    def test_nonsoft_depth_confounded(self):
        p=self.fixture();p["off_far"][20:40,20:40,0]=.2
        self.assertFalse(d.classify(p,1,.3,.7)["fully_calibrated"])
    def test_reference_mismatch(self):
        p=self.fixture();p["ref_on_far"][30,30,0]=0
        self.assertFalse(d.classify(p,1,.3,.7)["fully_calibrated"])
    def test_soft_invariant_calibrated(self):
        p=self.fixture();p["on_far"][:]=p["on_near"];p["ref_on_far"][:]=p["on_near"]
        r=d.classify(p,1,.3,.7);self.assertTrue(r["fully_calibrated"]);self.assertEqual(r["soft_changed_pixels"],0)
    def test_background_change_rejected(self):
        p=self.fixture();p["clear_far"][0,0,0]=0
        self.assertFalse(d.classify(p,1,.3,.7)["fully_calibrated"])
    def test_partial_receipt_safe_fields(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as td:
            p=Path(td);(p/"depth-0-clear_near.f32").touch()
            row=dict(index=0,submissions=16,phase="postconditions",failure_category="InvalidOperationException",
                     tap_native_phase="rejected",tap_raw_phase="PrivateTextSentinel",baseline_completed=True,
                     tap_native=dict(loaded=True,supported=False,errors=2,passes=1,syntax_errors=1,other_errors=1,message="PrivateTextSentinel"))
            r=d.safe_partial(dict(phase="final_contract",rows=[row]),p)
            self.assertEqual(r["rows"][0]["base_pixel_files"],1)
            self.assertEqual(r["rows"][0]["tap_native"]["errors"],2)
            self.assertEqual(r["rows"][0]["tap_raw_phase"],"unclassified")
            self.assertNotIn("PrivateTextSentinel",str(r))
    def test_partial_invalid_population(self):
        from pathlib import Path
        self.assertEqual(d.safe_partial(dict(rows=[{}]*4),Path("."))["rows"],[])
if __name__=="__main__":unittest.main()
