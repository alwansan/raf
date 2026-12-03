import unittest
from scripts.gt_nonfft_named_singleton_editor import validate_metrics

class Controls(unittest.TestCase):
    def test_exact_prior_cohort(self):
        validate_metrics([20,17,3,0,14,13,13,13])
    def test_wrong_population(self):
        with self.assertRaises(ValueError):validate_metrics([19,17,3,0,14,13,13,13])
    def test_wrong_name_partition(self):
        with self.assertRaises(ValueError):validate_metrics([20,17,2,1,14,13,13,13])
    def test_wrong_observation(self):
        with self.assertRaises(ValueError):validate_metrics([20,17,3,0,14,13,14,13])
    def test_wrong_type(self):
        with self.assertRaises(ValueError):validate_metrics([20,17,3,False,14,13,13,13])
