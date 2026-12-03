"""Authored-only controls for the new additive transaction, not game evidence."""
import tempfile
import unittest
from pathlib import Path
from tools.gt_rank2_b46_missing_guid.test_census import material, pp, G, H, I, M, N
from tools.white_mesh_batch import additive_native as a

def entry(guid=G, rel="Assets/recovered.asset", kind=2, cls=28, root="Texture2D", meta_guid=None):
    raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!%d &2800000\n%s:\n  m_Name: authored\n"%(cls,root)).encode()
    meta=("fileFormatVersion: 2\nguid: "+(meta_guid or guid)+"\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n").encode()
    return a.Entry((2800000,guid,kind),rel,raw,meta)

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.assets=self.root/"Assets"
        self.assets.mkdir()
        self.mat=self.assets/"a.mat"
        material(self.mat,M,[pp(G),pp(G),pp(H)])
        material(self.assets/"b.mat",N,[pp(G),pp(I)])
        self.before=a.inventory(self.root)

    def after(self):
        self.assertEqual(a.inventory(self.root),self.before)
        self.assertEqual(sum(a.census.census(self.root,set()).values()),5)

    def reject(self,entries,reason):
        with self.assertRaisesRegex(ValueError,reason):
            a.transaction(self.root,entries)
        self.after()

    def test_exact_three_consumers_and_rollback(self):
        r=a.transaction(self.root,[entry()])
        self.assertEqual((r["scoped_registered_targets"],r["exact_removed_slots"],
                          r["remaining_missing_targets"],r["remaining_missing_slots"]),(1,3,2,2))
        self.assertTrue(r["exact_rollback"])
        self.assertFalse(r["original_game_runtime_verified"])
        self.after()

    def test_two_targets_same_transaction(self):
        r=a.transaction(self.root,[entry(H,"Assets/h.asset"),entry()])
        self.assertEqual((r["exact_removed_slots"],r["remaining_missing_slots"]),(4,1))
        self.after()

    def test_wrong_guid_and_kind(self):
        self.reject([entry(meta_guid=H)],"installed_meta_identity")
        self.reject([entry(kind=3)],"missing_target_scope")

    def test_nontexture_and_wrong_native_class(self):
        self.reject([entry(cls=89,root="Cubemap")],"large_native_texture2d_document")
        self.reject([entry(root="Mesh")],"large_native_texture2d_document")

    def test_duplicate_guid_and_case_collision(self):
        self.reject([entry(),entry(G,"Assets/other.asset")],"duplicate_target_guid")
        self.reject([entry(),entry(H,"Assets/Recovered.asset")],"target_collision")

    def test_traversal_new_directory_and_unplanned_guid(self):
        self.reject([entry(rel="Assets/../bad.asset")],"target_path")
        self.reject([entry(rel="Assets/new/bad.asset")],"target_parent_or_type")
        self.reject([entry("9"*32)],"missing_target_scope")

    def test_missing_cohort_mixed_fileid_rejected(self):
        material(self.mat,M,[pp(G),pp(G,fid=18700000),pp(H)])
        self.before=a.inventory(self.root)
        self.reject([entry()],"missing_target_scope")

    def test_original_file_collision(self):
        p=self.assets/"recovered.asset"
        p.write_text("authored protected")
        self.before=a.inventory(self.root)
        self.reject([entry()],"target_collision")

if __name__=="__main__":
    unittest.main()
