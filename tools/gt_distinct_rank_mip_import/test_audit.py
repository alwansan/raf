import tempfile,unittest
from pathlib import Path
from tools.gt_distinct_rank_mip_import import audit as a
from tools.gt_top_engine_mip_import import audit as base

class DistinctRankMipTests(unittest.TestCase):
    def test_prior(self):a.history()
    def test_no_material_stage(self):
        s=a.editor_source((Path(base.__file__).parent/"MipImportValidation.cs").read_text())
        self.assertNotIn("StageBlob(cfg.link_shader",s)
        self.assertIn('Need(!Directory.Exists(Path.Combine(root,"Assets","GTLink")))',s)
        self.assertIn("row.imported_mips==item.mips",s)
    def test_changed_editor_anchor_rejects(self):
        t=(Path(base.__file__).parent/"MipImportValidation.cs").read_text()
        with self.assertRaises(base.Failure):a.editor_source(t.replace('r.phase="native_transaction";',""))
    def test_protected_file_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/"material";f.write_bytes(b"original keyword and pptr")
            h=a.protect(p,[f]);self.assertTrue(a.protection_matches(p,h))
            f.write_bytes(b"modified");self.assertFalse(a.protection_matches(p,h))
    def test_protected_escape_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);q=p/"outside";q.write_bytes(b"x");(p/"root").mkdir()
            with self.assertRaises(base.Failure):a.protect(p/"root",[q])
    def test_unknown_snapshot_label(self):
        with self.assertRaises(base.Failure):a.snapshot_proof(Path("."),{"label":"bc1_color"})
    def test_reject_material_link(self):
        with self.assertRaises(base.Failure):
            a.lower_observation({"label":"rank2_tex0"},{"label":"rank2_tex0"},{"label":"rank2_tex0","material_link_requested":True})
if __name__=="__main__":unittest.main()
