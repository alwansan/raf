import unittest
from scripts.gt_nonfft_original_selector_census import typed,key_shape,repeated_metrics,keyword_fields,receipt_gate
class Controls(unittest.TestCase):
    def test_scalar_types(self):
        self.assertNotEqual(typed(True),typed(1));self.assertNotEqual(typed("1"),typed(1))
    def test_mapping_order(self):
        self.assertEqual(typed({"b":2,"a":1}),typed({"a":1,"b":2}))
    def test_sequence_order(self):
        self.assertNotEqual(typed([1,2]),typed([2,1]))
    def test_empty_shape(self):
        self.assertEqual([key_shape(x) for x in ([],{},None,"",b"",0,[1],{"a":1},b"a")],[0,0,0,0,0,1,2,3,4])
    def test_binary_conflict_without_selector(self):
        self.assertEqual(repeated_metrics([(1,2,3,4,5),(1,2,3,4,6)]),(1,[0,0,0,0,1],[1,0,0,0]))
    def test_selector_distinction(self):
        self.assertEqual(repeated_metrics([(1,2,3,4,5),(2,3,4,5,6)]),(1,[1,1,1,1,1],[0,0,0,1]))
    def test_three_pair_partition(self):
        p,d,m=repeated_metrics([(1,2,3,4,5),(2,2,3,4,5),(1,3,3,4,5)])
        self.assertEqual((p,d,m),(3,[2,2,0,0,0],[0,1,1,1]))
    def test_unknown_metadata(self):
        with self.assertRaises(ValueError):typed(object())
    def test_keyword_presence_lexical_only(self):
        self.assertEqual(keyword_fields({"m_Keywords":[],"defineFlags":0,"name":"x"}),2)
    def test_wrong_receipt(self):
        with self.assertRaises(ValueError):receipt_gate({"actual_run":0})
