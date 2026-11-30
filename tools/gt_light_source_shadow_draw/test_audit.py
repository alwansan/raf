import unittest
from pathlib import Path
import numpy as np
from tools.gt_light_source_shadow_draw.audit import pixels,LABELS,SIZE

class SourceShadowTest(unittest.TestCase):
    def fixture(self):
        frames={}
        clear=np.zeros((SIZE,SIZE,4),dtype=np.float32);clear[:]=[.1,.2,.3,.4]
        for name in LABELS:frames[name]=clear.copy()
        vals={"dark":.2,"dark_repeat":.2,"source_lit":.8,"source_no_shadow":.8,
              "source_shadow":.4,"source_restored":.4,"control_lit":.9,"control_repeat":.9,"control_shadow":.3}
        for k,v in vals.items():frames[k][20:80,20:80]=[v,v,v,1.]
        return frames
    def test_source_shadow_and_positive_control(self):
        r=pixels(self.fixture());self.assertTrue(r["calibration_pass"]);self.assertTrue(r["source_shadow_effect"])
        self.assertEqual(r["source_shadow"]["decreased"],3600)
    def test_exact_zero_effect_is_not_shadow_proof(self):
        f=self.fixture();f["source_shadow"]=f["source_no_shadow"].copy();f["source_restored"]=f["source_shadow"].copy()
        r=pixels(f);self.assertTrue(r["calibration_pass"]);self.assertTrue(r["source_shadow_zero_exact"])
        self.assertFalse(r["source_shadow_effect"])
    def test_failed_positive_control_not_admitted(self):
        f=self.fixture();f["control_shadow"]=f["control_lit"].copy()
        r=pixels(f);self.assertFalse(r["calibration_pass"]);self.assertFalse(r["source_shadow_effect"])
    def test_nonexact_rollback_is_failure(self):
        f=self.fixture();f["source_restored"][40,40,0]+=.00001
        self.assertFalse(pixels(f)["calibration_pass"])
    def test_background_change_rejected(self):
        f=self.fixture();f["source_shadow"][1,1,0]+=.3
        self.assertFalse(pixels(f)["calibration_pass"])
    def test_no_caster_color_identity_required(self):
        f=self.fixture();f["source_no_shadow"][40,40,0]+=.01
        self.assertFalse(pixels(f)["calibration_pass"])
    def test_nonfinite_and_invisible_rejected(self):
        f=self.fixture();f["source_lit"][20,20,0]=np.nan
        with self.assertRaises(Exception):pixels(f)
        f=self.fixture();f["dark"]=f["clear"].copy()
        with self.assertRaises(Exception):pixels(f)
    def test_same_imported_component_and_no_save(self):
        c=Path(__file__).with_name("SourceShadowDraw.cs").read_text()
        self.assertIn("source=(Light)found[spec.id]",c)
        self.assertIn("source.shadows=LightShadows.None",c)
        self.assertIn("source.shadows=initialShadows",c)
        self.assertIn("EditorJsonUtility.ToJson(source)==initialJson",c)
        self.assertNotIn("SaveScene(",c)
