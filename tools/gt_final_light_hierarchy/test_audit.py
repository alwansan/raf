"""Final 15-scene cohort pin and admission checks, authored only."""
import copy
import unittest
from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_original_light_hierarchy.test_audit import fixture
from tools.gt_remaining_light_hierarchy.audit import assessment
from tools.gt_final_light_hierarchy.audit import selected_rows, EXPECTED


class TestFinalCohort(unittest.TestCase):
    def rows(self):
        return [{"level": n, **{k: copy.deepcopy(v) for k, v in e.items() if k != "lights"}}
                for n, e in EXPECTED.items()]

    def test_exact_population_and_byte_budget(self):
        rows = self.rows()
        self.assertEqual(len(rows), 15)
        self.assertEqual(sum(e["lights"] for e in EXPECTED.values()), 31)
        self.assertEqual(sum(r["bytes"] for r in rows), 92660176)
        self.assertEqual(selected_rows([{"level": 24}, *rows, {"level": 35}]), rows)
        self.assertEqual(sum(r["kind"] == "split" for r in rows), 1)

    def test_missing_duplicate_and_reordered(self):
        rows = self.rows()
        for bad in (rows[:-1], rows + rows[:1], rows[::-1]):
            with self.assertRaisesRegex(ValueError, "cohort_population"):
                selected_rows(bad)

    def test_plain_pin_mutations(self):
        for key in ("bytes", "sha256", "git_object", "kind"):
            rows = self.rows()
            rows[0][key] = None
            with self.assertRaisesRegex(ValueError, "cohort_pin"):
                selected_rows(rows)

    def test_split_part_mutations(self):
        for mutation in ("reverse", "size", "blob", "name", "missing"):
            rows = self.rows()
            split = next(r for r in rows if r["level"] == 34)
            parts = split["parts"]
            if mutation == "reverse":
                parts.reverse()
            elif mutation == "missing":
                parts.pop()
            else:
                parts[0][{"size": "bytes"}.get(mutation, mutation)] = None
            with self.assertRaisesRegex(ValueError, "cohort_pin"):
                selected_rows(rows)

    def test_same_admission_for_known_inactive_and_active(self):
        for state in (True, False):
            r = classify(fixture(ancestor=state)[0])
            self.assertEqual(assessment(r, 1), "PASS_COMPLETE_SOURCE_HIERARCHY")

    def test_not_admitted_on_unknown_or_wrong_population(self):
        self.assertNotEqual(assessment(classify(fixture(ancestor="unknown")[0]), 1),
                            "PASS_COMPLETE_SOURCE_HIERARCHY")
        self.assertNotEqual(assessment(classify(fixture()[0]), 2),
                            "PASS_COMPLETE_SOURCE_HIERARCHY")


if __name__ == "__main__":
    unittest.main()
