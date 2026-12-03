import unittest
from scripts.gt_nonfft_explicit_bindings import expected,partition

def row(binding,setno=0,arr=None):
    r={"set":setno,"binding":binding}
    if arr is not None:r.update(array=arr,array_size_is_literal=[True]*len(arr))
    return r

class Controls(unittest.TestCase):
    def test_disjoint_maps(self):
        d=[(4,0,1,1),(0,0,3,1),(2,0,1,1)]
        self.assertEqual(expected(d,"A"),{0:0,1:2,2:4})
        self.assertEqual(expected(d,"B"),{130:0,129:2,128:4})
    def test_bad_shape(self):
        for d in ([(0,1,3,1)],[(0,0,3,2)],[(0,0,3,1)]*2):
            with self.assertRaises(ValueError):expected(d,"A")
    def test_exact(self):
        self.assertEqual(partition({0:0,1:4},{"ubos":[row(0)],"separate_samplers":[row(1)]}),[2,0,0,0])
    def test_missing_extra(self):
        self.assertEqual(partition({0:0},{"ubos":[row(4)]}),[0,1,0,1])
    def test_wrong_kind_and_array(self):
        self.assertEqual(partition({0:0,1:4},{"images":[row(0)],"separate_samplers":[row(1,arr=[1])]}),[0,0,2,0])
    def test_duplicate_and_other_set(self):
        self.assertEqual(partition({0:0},{"ubos":[row(0),row(0),row(0,1)]}),[0,0,1,1])
