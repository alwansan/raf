"""Deterministic boundary regression for the fail-closed full-export line reader."""
import io
import re
import unittest

from scripts.gt_full_nonfft_consumer_census import read_bounded_line

G = b"abcdef0123456789abcdef0123456789"
H = b"0123456789abcdef0123456789abcdef"
PROBE = re.compile(rb"|".join([G, H]), re.I)

class BoundaryStress(unittest.TestCase):
    def test_exhaustive_small_chunk_boundaries(self):
        checks = 0
        for limit in (32, 33, 64, 127, 1024):
            for pos in range(3 * (limit + 1)):
                for guid in (G, H.upper()):
                    data = b"x" * pos + guid + b"x" * (limit + 11) + b"\n"
                    with self.subTest(limit=limit, pos=pos, guid=guid):
                        with self.assertRaisesRegex(ValueError, "^long_line_target_guid$"):
                            read_bounded_line(io.BytesIO(data), PROBE, limit)
                    checks += 1
        self.assertEqual(checks, 7710)

    def test_exact_bounds_eof_and_following_line(self):
        checks = 0
        for limit in (32, 33, 64, 127, 1024):
            for n in (0, 1, limit - 1, limit, limit + 1, limit * 2, limit * 4 + 1):
                for end in (b"", b"\n"):
                    data = b"x" * n + end
                    expected = (None, len(data)) if len(data) > limit else (data, 0)
                    self.assertEqual(read_bounded_line(io.BytesIO(data), PROBE, limit), expected)
                    checks += 1
            f = io.BytesIO(b"x" * (limit * 3) + b"\n" + b"abc\n")
            self.assertEqual(read_bounded_line(f, PROBE, limit), (None, limit * 3 + 1))
            self.assertEqual(read_bounded_line(f, PROBE, limit), (b"abc\n", 0))
            checks += 2
        self.assertEqual(checks, 80)

    def test_actual_8mib_limit(self):
        limit = 8 * 1024 * 1024
        f = io.BytesIO(b"x" * (limit * 2 + 33) + b"\n" + b"%YAML\n")
        self.assertEqual(read_bounded_line(f, PROBE), (None, limit * 2 + 34))
        self.assertEqual(read_bounded_line(f, PROBE), (b"%YAML\n", 0))
        for pos in (limit - 30, limit - 1, limit, limit + 1, limit + 2):
            with self.assertRaisesRegex(ValueError, "^long_line_target_guid$"):
                read_bounded_line(io.BytesIO(b"x" * pos + G + b"x" * 64 + b"\n"), PROBE)
