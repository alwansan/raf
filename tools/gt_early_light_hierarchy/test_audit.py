"""Authored early-scene pin and hierarchy admission controls."""
import unittest
from tools.gt_early_light_hierarchy.audit import EXPECTED, selected_rows
from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_original_light_hierarchy.test_audit import fixture
from tools.gt_remaining_light_hierarchy.audit import assessment


HEADER = "kind\tbytes\tsha256\tmode\trelative_path_under_Raft\n"


def rows():
    return [f"{r['kind']}\t{r['bytes']}\t{r['sha256']}\t660\tRaft_Data/level{n}\n"
            for n, r in EXPECTED.items()]


class TestEarlyCohort(unittest.TestCase):
    def test_exact_manifest_population(self):
        self.assertEqual(selected_rows(HEADER + "".join(rows())), list(EXPECTED.values()))
        self.assertEqual(sum(x["bytes"] for x in EXPECTED.values()), 5928940)

    def test_duplicate_missing_or_wrong_identity(self):
        a, b = rows()
        for text in (a, a+b+a, a+b.replace("level1", "level2")):
            with self.assertRaises(ValueError):
                selected_rows(HEADER+text)

    def test_altered_manifest_fields(self):
        a,b = rows()
        for altered in (b.replace("plain", "split"), b.replace("2001504", "2001505"),
                        b.replace(EXPECTED[1]["sha256"], "0"*64)):
            with self.assertRaises(ValueError):
                selected_rows(HEADER+a+altered)

    def test_strict_hierarchy_admission(self):
        self.assertEqual(assessment(classify(fixture(ancestor=False)[0]), 1),
                         "PASS_COMPLETE_SOURCE_HIERARCHY")
        self.assertNotEqual(assessment(classify(fixture(ancestor=None)[0]), 1),
                            "PASS_COMPLETE_SOURCE_HIERARCHY")
        self.assertNotEqual(assessment(classify(fixture()[0]), 2),
                            "PASS_COMPLETE_SOURCE_HIERARCHY")


if __name__ == "__main__":
    unittest.main()
