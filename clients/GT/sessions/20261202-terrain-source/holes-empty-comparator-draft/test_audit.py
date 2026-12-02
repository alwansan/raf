import unittest
from copy import deepcopy
from audit import FIELDS, PASS, compare_native, summarize
from holes import synthetic_node


class Controls(unittest.TestCase):
    def setUp(self):
        self.source = {i: dict.fromkeys(FIELDS, "reader_array_empty") for i in range(33)}
        self.results = {i: dict.fromkeys(FIELDS, "empty_payload_equal") for i in range(33)}

    def test_complete(self):
        q = summarize(self.source, self.results, 33)
        self.assertEqual(q["status"], PASS)
        self.assertEqual(q["empty_fields_equal"], 66)
        self.assertTrue(q["holes_payload_verified"])
        self.assertFalse(q["full_holes_geometry_verified"])
        self.assertFalse(q["production_integration"])

    def test_partial_field(self):
        self.results[0][FIELDS[1]] = "export_not_empty"
        q = summarize(self.source, self.results, 33)
        self.assertEqual(q["empty_fields_equal"], 65)
        self.assertFalse(q["holes_payload_verified"])

    def test_missing_document(self):
        self.results[0] = dict.fromkeys(FIELDS, "native_document_unproven")
        self.assertEqual(summarize(self.source, self.results, 32)["empty_fields_equal"], 64)
        with self.assertRaises(ValueError):
            summarize(self.source, self.results, 33)

    def test_partition_rejections(self):
        mutations = [lambda s, r: r.pop(0), lambda s, r: s.pop(0),
                     lambda s, r: r.update({33: r.pop(0)}),
                     lambda s, r: r[0].pop(FIELDS[0]),
                     lambda s, r: r[0].update(extra="empty_payload_equal"),
                     lambda s, r: s[0].update({FIELDS[0]: "byte_array_empty"}),
                     lambda s, r: r[0].update({FIELDS[0]: "unknown"}),
                     lambda s, r: r[0].update({FIELDS[0]: "native_document_unproven"})]
        for mutation in mutations:
            s, r = deepcopy(self.source), deepcopy(self.results)
            mutation(s, r)
            with self.assertRaises(ValueError):
                summarize(s, r, 33)
        for docs in (True, 32, 34, -1):
            with self.assertRaises(ValueError):
                summarize(self.source, self.results, docs)

    def test_native_fields(self):
        states = self.source[0]
        for yaml_text, expected in (("m_Holes:\nm_HolesLOD:\n", "empty_payload_equal"),
                                    ("m_Holes: 00\nm_HolesLOD:\n", "export_not_empty"),
                                    ("m_Holes: []\nm_HolesLOD:\n", "export_scalar_unproven"),
                                    ("m_Holes: ''\nm_HolesLOD:\n", "export_scalar_unproven"),
                                    ("m_HolesLOD:\n", "export_field_absent")):
            got = compare_native(states, {"m_Heightmap": synthetic_node(yaml_text)})
            self.assertEqual(got[FIELDS[0]], expected)
            self.assertEqual(got[FIELDS[1]], "empty_payload_equal")
        self.assertEqual(compare_native(states, {}), dict.fromkeys(FIELDS, "export_parent_unproven"))
        self.assertEqual(compare_native(states, {"m_Heightmap": synthetic_node("m_Holes:\nm_Holes:\n")}),
                         dict.fromkeys(FIELDS, "export_parent_unproven"))


if __name__ == "__main__":
    unittest.main()
