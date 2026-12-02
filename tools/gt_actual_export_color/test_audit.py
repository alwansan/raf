"""Independent authored YAML oracle controls, no original input."""
import unittest
from tools.gt_actual_export_color.audit import expected_bytes, owner_fields

YAML = b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ActiveColorSpace: 0\n  m_ColorGamuts: 01000000\n  m_CompanyName: Test\n"


class TestOracle(unittest.TestCase):
    def test_exact_independent_bytes(self):
        sample = YAML.replace(b"Test", "عين".encode()).replace(b"\n", b"\r\n")
        out, fields = expected_bytes(sample)
        self.assertEqual(fields["m_ActiveColorSpace"][0], "0")
        self.assertEqual(out, sample.replace(b"m_ActiveColorSpace: 0", b"m_ActiveColorSpace: 1").replace(b"m_ColorGamuts: 01000000", b"m_ColorGamuts: 00000000"))

    def test_already_matching(self):
        good, _ = expected_bytes(YAML)
        self.assertEqual(expected_bytes(good)[0], good)

    def test_reject_other_owner_and_ambiguous_field(self):
        for data in (YAML.replace(b"!u!129", b"!u!114"), YAML.replace(b"  m_ColorGamuts: 01000000\n", b"OtherRoot:\n  m_ColorGamuts: 01000000\n"),
                     YAML + b"  m_ActiveColorSpace: 1\n", YAML.replace(b"01000000", b"[0]"), YAML.replace(b"01000000", b"03000000")):
            with self.subTest(), self.assertRaises(ValueError):
                owner_fields(data)


if __name__ == "__main__":
    unittest.main()
