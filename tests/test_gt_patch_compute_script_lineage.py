import unittest
from pathlib import Path
from scripts.gt_patch_compute_script_lineage import script_helper,SCRIPT_DECL,SCRIPT_GATE,MESH_METHOD
from scripts.patch_export_lineage import add_mesh_lineage,add_compute_lineage
RAW=(Path(__file__).resolve().parents[1]/"android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
class Controls(unittest.TestCase):
    def test_pristine_pin(self):
        with self.assertRaisesRegex(ValueError,"helper_pin"):script_helper(RAW+b"\n")
    def test_exact_extension(self):
        out=script_helper(RAW).decode()
        prior=add_compute_lineage(add_mesh_lineage(RAW)).decode()
        self.assertEqual(out.replace(SCRIPT_DECL,"",1).replace(SCRIPT_GATE,"",1),prior)
    def test_mesh_unchanged(self):
        out=script_helper(RAW).decode()
        prior=add_compute_lineage(add_mesh_lineage(RAW)).decode()
        self.assertEqual(out[out.index(MESH_METHOD):],prior[prior.index(MESH_METHOD):])
    def test_primary_opt_in(self):
        out=script_helper(RAW).decode()
        self.assertEqual(out.count(SCRIPT_DECL),1)
        self.assertEqual(out.count(SCRIPT_GATE),1)
        self.assertEqual(out.count("includeComputeObjects && asset.ClassID == 72"),1)
        self.assertLess(out.index(SCRIPT_GATE),out.index(MESH_METHOD))
    def test_repeat_composition_rejected(self):
        with self.assertRaisesRegex(ValueError,"helper_pin"):script_helper(script_helper(RAW))
