import tempfile
import unittest
from pathlib import Path
from scripts.gt_compute_resource_relocation import snapshot,plan_moves,transaction

class RelocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/"Assets/Old").mkdir(parents=True)
        (self.root/"Assets/Old/a.asset").write_bytes(b"asset")
        (self.root/"Assets/Old/a.asset.meta").write_bytes(b"meta")
        (self.root/"Assets/keep.txt").write_bytes(b"protected")
        self.c={1:"Folder/A"}
        self.p={1:"Old/a.asset"}
    def plan(self):
        before=snapshot(self.root)
        pairs,dirs=plan_moves(self.c,self.p,before)
        return before,pairs,dirs
    def test_aba(self):
        before,pairs,dirs=self.plan()
        def mid():
            self.assertEqual((self.root/"Assets/Resources/Folder/A.asset").read_bytes(),b"asset")
            self.assertEqual((self.root/"Assets/Resources/Folder/A.asset.meta").read_bytes(),b"meta")
            self.assertFalse((self.root/"Assets/Old/a.asset").exists())
        self.assertEqual(transaction(self.root,before,pairs,dirs,mid)[0],1)
        self.assertEqual(snapshot(self.root),before)
    def test_verifier_failure_rolls_back(self):
        before,pairs,dirs=self.plan()
        def mid():
            raise ValueError("fixture")
        with self.assertRaisesRegex(ValueError,"fixture"):
            transaction(self.root,before,pairs,dirs,mid)
        self.assertEqual(snapshot(self.root),before)
    def test_destination_collision(self):
        p=self.root/"Assets/Resources/Folder"
        p.mkdir(parents=True)
        (p/"a.asset").write_bytes(b"other")
        with self.assertRaises(ValueError):
            self.plan()
    def test_directory_case_collision(self):
        (self.root/"Assets/resources").mkdir()
        with self.assertRaises(ValueError):
            self.plan()
    def test_meta_missing(self):
        (self.root/"Assets/Old/a.asset.meta").unlink()
        with self.assertRaises(ValueError):
            self.plan()
    def test_unsafe_or_nested_resources(self):
        for k in ("../A","Resources/A"):
            self.c={1:k}
            with self.assertRaises(ValueError):
                self.plan()
    def test_snapshot_change_rejected(self):
        before,pairs,dirs=self.plan()
        (self.root/"Assets/keep.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            transaction(self.root,before,pairs,dirs,lambda:None)
    def test_symlink_rejected(self):
        (self.root/"Assets/link").symlink_to(self.root/"Assets/keep.txt")
        with self.assertRaises(ValueError):
            snapshot(self.root)
    def test_planned_case_collision(self):
        (self.root/"Assets/Old/b.asset").write_bytes(b"b")
        (self.root/"Assets/Old/b.asset.meta").write_bytes(b"m")
        self.c={1:"Folder/A",2:"folder/B"}
        self.p={1:"Old/a.asset",2:"Old/b.asset"}
        with self.assertRaises(ValueError):
            self.plan()
