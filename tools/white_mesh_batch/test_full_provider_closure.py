"""Authored-only partition and exact-class controls."""
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.white_mesh_batch import full_provider_closure as f

class Controls(unittest.TestCase):
    def fixture(self):
        keys={(28,"author",i) for i in range(283)}|{(187,"author",i) for i in range(4)}
        slots=Counter({("material",i,"_T",*k):1 for i,k in enumerate(sorted(keys))})
        slots.update({("another",i,"_T",28,"author",i):1 for i in range(276)})
        return slots,keys
    def test_partition(self):
        s,k=self.fixture()
        a,b=f.partition(s,k)
        self.assertEqual((len(a),len(b)),(283,4))
    def test_missing_non28(self):
        s,k=self.fixture();k.remove((187,"author",0))
        with self.assertRaisesRegex(ValueError,"source_population"):f.partition(s,k)
    def test_wrong_class(self):
        s,k=self.fixture();k.remove((187,"author",0));k.add((21,"author",0))
        with self.assertRaises(ValueError):f.partition(s,k)
    def test_png_cannot_claim_native_cube(self):
        with patch.object(f.registry,"is_texture",return_value=True):
            self.assertFalse(f.type_exact(Path("x.png"),"",89,8900000,3))
            self.assertTrue(f.type_exact(Path("x.png"),"",187,18700000,3))
            self.assertTrue(f.type_exact(Path("x.png"),"",28,2800000,3))
            self.assertFalse(f.type_exact(Path("x.png"),"",187,2800000,3))
    def test_native_requires_same_class_document(self):
        with patch.object(f.registry,"is_texture",return_value=True),patch.object(f.probe,"document",side_effect=ValueError("wrong class")):
            self.assertFalse(f.type_exact(Path("x.asset"),"",89,8900000,2))
    def test_invalid_kind(self):
        self.assertFalse(f.type_exact(Path("x.asset"),"",89,8900000,0))
if __name__=="__main__":unittest.main()
