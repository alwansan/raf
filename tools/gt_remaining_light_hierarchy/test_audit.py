"""Authored cohort admission controls; no original source access."""
import copy
import unittest
from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_original_light_hierarchy.test_audit import fixture
from tools.gt_remaining_light_hierarchy.audit import assessment, selected_rows, EXPECTED


class TestCohort(unittest.TestCase):
    def result(self):
        return classify(fixture()[0])

    def test_actual_classifier_positive_authored(self):
        self.assertEqual(assessment(self.result(), 1), "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_inactive_ancestor_is_valid_known_inactivity(self):
        self.assertEqual(assessment(classify(fixture(ancestor=False)[0]), 1),
                         "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_unknown_ancestor_is_not_admitted(self):
        self.assertNotEqual(assessment(classify(fixture(ancestor="unknown")[0]), 1),
                            "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_population_and_incomplete_transform_reject(self):
        self.assertNotEqual(assessment(self.result(), 2), "PASS_COMPLETE_SOURCE_HIERARCHY")
        r = self.result()
        del r["counts"]["finite_local_trs_and_composed_forward"]
        self.assertNotEqual(assessment(r, 1), "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_boolean_counter_reject(self):
        r = self.result()
        r["counts"]["light_headers"] = True
        self.assertEqual(assessment(r, 1), "INVALID_COUNTER")

    def test_depth_and_chain_count_reject(self):
        for depth in ({}, {"1": 2}, {"-1": 1}, {"2": 1}):
            with self.subTest(depth=depth):
                r = self.result()
                r["root_depth_histogram"] = depth
                self.assertNotEqual(assessment(r, 1), "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_activation_partition_reject(self):
        r = self.result()
        r["counts"]["serialized_light_and_hierarchy_active"] = 0
        r["counts"]["serialized_light_and_hierarchy_inactive"] = 1
        self.assertEqual(assessment(r, 1), "INCOMPLETE_ACTIVATION")

    def test_exact_cohort_and_pin_reject(self):
        rows = [{"level": n, **{k:v for k,v in e.items() if k != "lights"}}
                for n,e in EXPECTED.items()]
        self.assertEqual(selected_rows([{"level": 24}, *rows]), rows)
        for bad in (rows[:1], rows[::-1], rows + rows[:1]):
            with self.assertRaisesRegex(ValueError, "cohort_population"):
                selected_rows(bad)
        for key in ("bytes", "kind", "git_object", "sha256"):
            bad = copy.deepcopy(rows)
            bad[1][key] = None
            with self.assertRaisesRegex(ValueError, "cohort_pin"):
                selected_rows(bad)


if __name__ == "__main__":
    unittest.main()
