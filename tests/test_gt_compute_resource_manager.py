import unittest
from scripts.gt_compute_resource_manager import (
    FFT, PINS, exact_slots, path_shape, row_kind, table_rows, summarize
)

def row(name, f, p):
    return (name, {"m_FileID": f, "m_PathID": p})

class ResourceManagerTests(unittest.TestCase):
    def setUp(self):
        self.other = next(k for k in PINS if k != FFT)
        self.mapping = {0: "globalgamemanagers", 1: FFT[0], 2: self.other[0]}

    def test_exact_slots(self):
        self.assertEqual(exact_slots("globalgamemanagers", ["resources.assets", "sharedassets0.assets", "sharedassets0.assets", "x/resources.assets"]), {0: "globalgamemanagers", 1: "resources.assets"})

    def test_path_shapes(self):
        self.assertTrue(path_shape("fixture/compute"))
        for value in ("", "/fixture", "a/../b", "a//b", "x\\y", "a\n", "a:b", 12):
            self.assertFalse(path_shape(value))

    def test_fft(self):
        self.assertEqual(row_kind(row("x", 1, FFT[1]), self.mapping), ("fft", "x", FFT))

    def test_nonfft(self):
        self.assertEqual(row_kind(row("y", 2, self.other[1]), self.mapping), ("nonfft", "y", self.other))

    def test_no_pathid_only_admission(self):
        self.assertEqual(row_kind(row("x", 3, FFT[1]), self.mapping)[0], "unadmitted_slot")

    def test_invalid_and_null(self):
        self.assertEqual(row_kind(row("x", 0, 0), self.mapping)[0], "null")
        self.assertEqual(row_kind(row("x", 1, 0), self.mapping)[0], "invalid_shape")
        self.assertEqual(row_kind(row("x", True, FFT[1]), self.mapping)[0], "invalid_shape")
        self.assertEqual(row_kind(("x", {"m_FileID": 1, "m_PathID": FFT[1], "extra": 0}), self.mapping)[0], "invalid_shape")

    def test_table_preserves_duplicates(self):
        rows = [row("x", 1, FFT[1]), row("x", 2, self.other[1])]
        self.assertEqual(table_rows({"m_Container": rows}), rows)
        self.assertIsNone(table_rows({"m_Container": {"x": rows[0][1]}}))

    def test_duplicate_key_not_unique(self):
        records = [(row("x", 1, FFT[1]), self.mapping),
                   (row("x", 2, self.other[1]), self.mapping),
                   (row("y", 2, self.other[1]), self.mapping)]
        r = summarize(records)
        self.assertEqual(r["row_counts"], [0, 0, 0, 0, 1, 2])
        self.assertEqual(r["distinct_exact_targets"], 2)
        self.assertEqual(r["distinct_targets_with_unique_table_key"], 1)
        self.assertEqual(r["exact_target_keys_with_duplicate_rows"], 1)
        self.assertEqual(r["exact_target_keys_with_conflicting_pinned_targets"], 1)

    def test_malformed_duplicate_key_blocks_unique(self):
        r = summarize([(row("x", 1, FFT[1]), self.mapping), (("x", {}), self.mapping)])
        self.assertEqual(r["distinct_targets_with_unique_table_key"], 0)
        self.assertEqual(r["exact_target_keys_with_duplicate_rows"], 1)

if __name__ == "__main__":
    unittest.main()
