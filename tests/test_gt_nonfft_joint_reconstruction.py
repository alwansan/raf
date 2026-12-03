import unittest
from scripts.gt_nonfft_joint_reconstruction import outcome

class Controls(unittest.TestCase):
    def test_all_admitted_exact(self):
        self.assertEqual(outcome(True,True,True,True),5)
    def test_original_name_drift(self):
        self.assertEqual(outcome(True,True,False,True),4)
    def test_sampler_name_drift(self):
        self.assertEqual(outcome(True,True,True,False),4)
    def test_image_mismatch_precedence(self):
        self.assertEqual(outcome(False,True,False,False),3)
    def test_capability_mismatch(self):
        self.assertEqual(outcome(True,False,True,True),3)
