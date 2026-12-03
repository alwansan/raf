import unittest
from scripts.gt_nonfft_image_format_compiler_ab import caps_exact,slot_categories
from scripts.gt_nonfft_image_type_format import image_slots
from test_gt_nonfft_image_format_restore import fixture

class Controls(unittest.TestCase):
    def test_reference_write_only(self):
        self.assertTrue(caps_exact({1,56},{1},{1,56}))
    def test_extra_read_rejected(self):
        self.assertFalse(caps_exact({1,56},{1},{1,55,56}))
    def test_unrelated_capability_change_rejected(self):
        self.assertFalse(caps_exact({1,56},{1,49},{1,56}))
    def test_unrelated_baseline_caps_preserved(self):
        self.assertTrue(caps_exact({1,56},{1,49},{1,49,56}))
    def test_slot_categories(self):
        a=image_slots(fixture(0,1));b=image_slots(fixture(4,1))
        self.assertEqual(slot_categories(a,b),[3,1])
    def test_missing_slot_rejected(self):
        with self.assertRaises(ValueError):slot_categories(image_slots(fixture(0,1)),image_slots(fixture(0)))
