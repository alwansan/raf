import unittest
from scripts.gt_compute_managed_query import query, PINS, FFT

class Controls(unittest.TestCase):
    def names(self):
        return {k: str(i) for i, k in enumerate(sorted(PINS))}
    def test_population(self):
        names = self.names()
        q = query(names)
        self.assertEqual(q["fft_name"], names[FFT])
        self.assertEqual(len(q["nonfft_names"]), 8)
        self.assertEqual(q["nonfft_names"], [names[k] for k in sorted(PINS) if k != FFT])
    def test_missing(self):
        names = self.names()
        names.pop(FFT)
        with self.assertRaises(ValueError):
            query(names)
    def test_ambiguous_kept(self):
        names = {k: "same" for k in PINS}
        self.assertEqual(query(names)["nonfft_names"], ["same"] * 8)
    def test_bad_name(self):
        for invalid in ("", "x\n", "a"*257, None):
            names = self.names()
            names[FFT] = invalid
            with self.assertRaises(ValueError):
                query(names)
