import unittest
from scripts.gt_nonfft_kernel_identity import partition, selector

G=(1,1,1)
H=(2,1,1)
def r(*rows):
    return partition([("k",d,g,k) for d,g,k in rows])

class Controls(unittest.TestCase):
    def test_single(self):
        self.assertEqual(r(("a",G,selector(1)))["program_group_counts"],[1,0,0,0,0])
    def test_identical(self):
        q=r(("a",G,selector(1)),("a",G,selector(1)))
        self.assertEqual(q["program_group_counts"],[0,1,0,0,0])
        self.assertEqual(q["same_selector_conflict_groups"],0)
    def test_binary_conflict(self):
        q=r(("a",G,selector(1)),("b",G,selector(1)))
        self.assertEqual(q["program_group_counts"],[0,0,1,0,0])
        self.assertEqual(q["same_selector_conflict_groups"],1)
    def test_workgroup_only(self):
        q=r(("a",G,selector(1)),("a",H,selector(2)))
        self.assertEqual(q["program_group_counts"],[0,0,0,1,0])
        self.assertEqual(q["repeated_selector_group_counts"],[0,1,0,0])
    def test_both_and_partial_selector(self):
        q=r(("a",G,selector(1)),("b",H,selector(1)),("c",H,selector(2)))
        self.assertEqual(q["program_group_counts"],[0,0,0,0,1])
        self.assertEqual(q["repeated_selector_group_counts"],[0,0,1,0])
    def test_unknown_keeps_known_conflict(self):
        q=r(("a",G,None),("b",G,selector(1)),("c",G,selector(1)))
        self.assertEqual(q["repeated_selector_group_counts"],[0,0,0,1])
        self.assertEqual(q["unsupported_selector_entries"],1)
        self.assertEqual(q["same_selector_conflict_groups"],1)
    def test_case_sensitive_names(self):
        q=partition([("k","a",G,None),("K","a",G,None)])
        self.assertEqual(q["distinct_name_groups"],2)
        self.assertEqual(q["repeated_name_entries"],0)
    def test_selector_types_and_bounds(self):
        self.assertNotEqual(selector(True),selector(1))
        self.assertNotEqual(selector([1]),selector((1,)))
        self.assertNotEqual(selector({"a":1,"b":2}),selector({"b":2,"a":1}))
        for x in (object(),1.0,"a"*1025,[[[[[[1]]]]]],1<<64):
            with self.assertRaises(ValueError):
                selector(x)
