import unittest
from scripts.gt_nonfft_kernel_metadata import signature,group_profile

class Controls(unittest.TestCase):
    def test_absent(self):
        self.assertEqual(group_profile([{},{}]),[(0,0,0,0)]*4)
    def test_equal(self):
        self.assertEqual(group_profile([{("kernel","flag"):1}]*3)[0],(2,1,0,0))
    def test_partial_variation(self):
        k=("variant","other")
        self.assertEqual(group_profile([{k:1},{k:2},{k:2}])[1],(3,1,0,0))
    def test_joint_unique(self):
        a=("variant","x");b=("variant","y")
        self.assertEqual(group_profile([{a:0,b:0},{a:0,b:1},{a:1,b:1}])[1],(4,2,0,0))
    def test_keyword_and_resource_independent(self):
        a=("kernel","keywordMask");b=("variant","textures")
        q=group_profile([{a:1,b:[1]},{a:2,b:[1]}])
        self.assertEqual(q,[(4,1,0,1),(2,1,0,0),(4,1,0,1),(2,1,0,0)])
    def test_missing_not_distinct(self):
        a=("kernel","keyword")
        q=group_profile([{a:1},{}])
        self.assertEqual(q[0],(1,1,1,0))
        self.assertEqual(q[2],(1,1,1,0))
    def test_unknown_not_distinct(self):
        a=("variant","textures")
        self.assertEqual(group_profile([{a:1},{a:object()}])[3],(1,1,1,0))
    def test_type_order_and_bounds(self):
        self.assertNotEqual(signature(True),signature(1))
        self.assertNotEqual(signature(1),signature(1.0))
        self.assertNotEqual(signature(-0.0),signature(0.0))
        self.assertNotEqual(signature({"a":1,"b":2}),signature({"b":2,"a":1}))
        for x in (float("nan"),object(),"a"*4097,[0]*4097):
            with self.assertRaises(ValueError):signature(x)
