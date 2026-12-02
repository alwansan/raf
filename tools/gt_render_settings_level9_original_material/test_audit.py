import copy
from pathlib import Path
import tempfile
import unittest
from tools.gt_render_settings_level9_original_material import audit as a,patch

def fixture():
    return {"status":a.prior.PASS,"source_unchanged":True,"same_export_mapping_proven":True,
            "prior_fields_and_sun_match":True,"fields":{"fields_equal":19},"sun":{"status":"MATCH_NULL"},
            "skybox":{"status":"MATCH_TYPED_ACTUAL_MATERIAL","typed_source_material":True,
                      "same_export_trace_matched":True,"actual_material_document_verified":True}}
class TestOriginalMaterial(unittest.TestCase):
    def test_plan(self):self.assertEqual(a.plan()["bytes"],115978112)
    def test_scope(self):
        old="before\n"+patch.ANCHOR+"original\n}\nafter"
        out=patch.compose(old)
        self.assertEqual(out.replace(patch.INSERT,""),old)
        self.assertIn('asset is IMaterial && asset.Collection.Name == "sharedassets9.assets"',out)
        self.assertIn("originalMaterialId != 0 && asset.PathID == originalMaterialId",out)
        self.assertIn("goto returnFalse;",out)
        self.assertEqual(out.count(patch.MARKER),1)
    def test_missing_duplicate_anchor(self):
        for raw in ("not the exporter",patch.ANCHOR*2):
            with self.assertRaises(ValueError):patch.compose(raw)
    def test_wrong_blob(self):
        with self.assertRaisesRegex(ValueError,"engine_exporter_blob_pin"):patch.render(patch.ANCHOR.encode())
    def test_target_file_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"target"
            a.write_target(p,-77);a.verify_target(p,-77)
            with self.assertRaises(a.a.Rejected):a.verify_target(p,-78)
            with self.assertRaises(a.a.Rejected):a.write_target(p,-77)
    def test_zero_target_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(a.a.Rejected):a.write_target(Path(d)/"target",0)
    def test_hit_exact_line_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"log";p.write_text("private info\n"+patch.MARKER+"\n"+patch.MARKER+" extra\n")
            self.assertEqual(a.count_hits(p),1)
    def test_pass_requires_hit_and_strict_acceptance(self):
        self.assertEqual(a.assess(fixture(),1)["status"],a.PASS)
        self.assertNotEqual(a.assess(fixture(),0)["status"],a.PASS)
        for k in ("source_unchanged","same_export_mapping_proven","prior_fields_and_sun_match"):
            b=fixture();b[k]=False
            self.assertNotEqual(a.assess(b,1)["status"],a.PASS)
    def test_no_promotion_of_partial(self):
        for k in ("typed_source_material","same_export_trace_matched","actual_material_document_verified"):
            b=fixture();b["skybox"][k]=False
            self.assertNotEqual(a.assess(b,1)["status"],a.PASS)
        b=fixture();b["skybox"]["status"]="UNKNOWN"
        self.assertNotEqual(a.assess(b,1)["status"],a.PASS)
    def test_boolean_count_not_integer(self):
        with self.assertRaises(a.a.Rejected):a.assess(fixture(),True)
if __name__=="__main__":unittest.main()
