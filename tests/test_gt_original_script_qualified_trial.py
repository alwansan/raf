import unittest
from scripts.gt_patch_script_qualified_trial import patch,ANCHOR
from scripts.gt_original_script_qualified_trial import validate,empty
class Controls(unittest.TestCase):
    def row(self):
        return dict(baseline_tokens=2,alternate_tokens=0,baseline_roles=[0,0,0,2]+[0]*9,
            alternate_roles=[0]*13,baseline_site_roles=[0,0,0,2]+[0]*9,
            baseline_missing_sites=0,baseline_parse_errors=0,alternate_parse_errors=0)
    def test_patch_preserves_baseline(self):
        out=patch("head\n"+ANCHOR+"\ntail")
        self.assertEqual(out.count(ANCHOR),1)
        self.assertIn("trialSettings.AlwaysUseGlobal = true",out)
        self.assertIn("trialSettings.UsingDeclarations = false",out)
        self.assertTrue(out.endswith("\ntail"))
    def test_patch_rejects_repeat(self):
        with self.assertRaises(ValueError):patch(patch(ANCHOR))
    def test_patch_rejects_missing_anchor(self):
        with self.assertRaises(ValueError):patch("absent")
    def test_valid(self):
        self.assertEqual(validate(self.row(),2)["baseline_tokens"],2)
    def test_bad_site_count(self):
        with self.assertRaises(ValueError):validate(self.row(),1)
    def test_reject_raw(self):
        row=self.row();row["source"]="private"
        with self.assertRaises(ValueError):validate(row,2)
    def test_no_semantic_claim(self):
        self.assertFalse(empty()["semantic_binding_verified"])
if __name__=="__main__":unittest.main()
