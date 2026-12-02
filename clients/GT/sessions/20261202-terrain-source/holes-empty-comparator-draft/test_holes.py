import unittest
from holes import FIELDS, compare_heightmap, source_state, synthetic_node


class HolesControls(unittest.TestCase):
    def setUp(self):
        self.source = dict.fromkeys(FIELDS, [])
        self.good = "m_Holes:\nm_HolesLOD:\n"

    def test_positive(self):
        for a, b in (([], []), (b"", bytearray()), ((), [])):
            with self.subTest(a=type(a), b=type(b)):
                self.assertEqual(compare_heightmap(dict(zip(FIELDS, (a, b))), synthetic_node(self.good)), dict.fromkeys(FIELDS, "empty_payload_equal"))

    def test_source_rejections(self):
        cases = (None, False, 0, "", [0], b"\x00", {}, [False])
        for value in cases:
            with self.subTest(value=value):
                result = compare_heightmap({"m_Holes": value, "m_HolesLOD": []}, synthetic_node(self.good))
                self.assertEqual(result["m_Holes"], "source_empty_unproven")
                self.assertEqual(result["m_HolesLOD"], "empty_payload_equal")
        self.assertEqual(source_state({}, "m_Holes"), "source_field_absent")
        self.assertEqual(source_state(None, "m_Holes"), "source_parent_unproven")

    def test_export_rejections(self):
        for value in ("[]", "{}", "null", "~", "0", "00", "zz", '\"\"', "!!null ''", "|\n  ", "' '"):
            with self.subTest(value=value):
                result = compare_heightmap(self.source, synthetic_node("m_Holes: " + value + "\nm_HolesLOD:\n"))
                self.assertNotEqual(result["m_Holes"], "empty_payload_equal")
                self.assertEqual(result["m_HolesLOD"], "empty_payload_equal")
        self.assertEqual(compare_heightmap(self.source, synthetic_node("m_HolesLOD:\n"))["m_Holes"], "export_field_absent")

    def test_invalid_mapping(self):
        for fixture in ("m_Holes:\nm_Holes:\nm_HolesLOD:\n", "[]", "!!str abc", "? []\n: ''\n"):
            with self.subTest(fixture=fixture):
                self.assertEqual(compare_heightmap(self.source, synthetic_node(fixture)), dict.fromkeys(FIELDS, "export_parent_unproven"))

    def test_alias_and_budget(self):
        with self.assertRaises(ValueError):
            synthetic_node("m_Holes: &a ''\nm_HolesLOD: *a\n")
        with self.assertRaises(ValueError):
            synthetic_node(" " * 4097)


if __name__ == "__main__":
    unittest.main()
