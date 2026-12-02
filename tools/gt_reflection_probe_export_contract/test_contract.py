import copy
import unittest
from contract import compare, FLOATS, INTS, FLAGS, VECTORS, NULL, SCOPE


def fixture():
    source = {k: 1.25 for k in FLOATS}
    source.update({k: 3 for k in INTS})
    source.update({k: 1 for k in FLAGS})
    source.update({k: {n: 0.5 for n in ns} for k, ns in VECTORS.items()})
    source["m_CullingMask"] = {"m_Bits": 4294967295}
    source.update({k: {"m_FileID": 0, "m_PathID": 0} for k in NULL})
    actual = copy.deepcopy(source)
    actual.update({k: {"fileID": 0} for k in NULL})
    return source, actual


class ContractTest(unittest.TestCase):
    def test_match(self):
        result = compare(*fixture())
        self.assertEqual(len(SCOPE), 25)
        self.assertTrue(result["field_contract_matched"])
        self.assertFalse(result["same_export_mapping_proven"])

    def test_mask_shapes_are_not_aliases(self):
        for v in (4294967295, {"m_Bits": -1}, {"m_Bits": True}, {"m_Bits": 4294967296}, {"m_Bits": 1, "extra": 2}):
            s, a = fixture()
            a["m_CullingMask"] = v
            self.assertEqual(compare(s, a)["states"]["m_CullingMask"], "export_schema_unknown")

    def test_intensity_is_not_an_alias(self):
        s, a = fixture()
        a["m_Intensity"] = a.pop("m_IntensityMultiplier")
        r = compare(s, a)
        self.assertEqual(r["states"]["m_Intensity"], "export_presence_drift")
        self.assertEqual(r["states"]["m_IntensityMultiplier"], "export_missing")
        self.assertFalse(r["field_contract_matched"])

    def test_absence_is_not_null(self):
        s, a = fixture()
        a["m_RealtimeTexture"] = {"fileID": 0}
        self.assertEqual(compare(s, a)["states"]["m_RealtimeTexture"], "export_presence_drift")
        del a["m_BakedTexture"]
        self.assertEqual(compare(s, a)["states"]["m_BakedTexture"], "export_null_unproven")

    def test_null_rejects_ambiguous_or_nonzero(self):
        for v in ({"fileID": 0, "guid": "ignored"}, {"fileID": False}, {"fileID": 1}):
            s, a = fixture()
            a["m_BakedTexture"] = v
            self.assertEqual(compare(s, a)["states"]["m_BakedTexture"], "export_null_unproven")

    def test_finite_numeric_only(self):
        for v in (True, "1.25", float("nan"), float("inf"), 10**400):
            s, a = fixture()
            a["m_IntensityMultiplier"] = v
            self.assertEqual(compare(s, a)["states"]["m_IntensityMultiplier"], "export_schema_unknown")

    def test_drift_and_partition(self):
        s, a = fixture()
        a["m_IntensityMultiplier"] = 2.5
        a["m_CullingMask"]["m_Bits"] = 7
        a["m_Enabled"] = 0
        r = compare(s, a)
        self.assertEqual(r["counts"]["drift"], 3)
        self.assertEqual(sum(r["counts"].values()), 25)
        self.assertFalse(r["field_contract_matched"])

    def test_no_raw_value_in_report(self):
        s, a = fixture()
        a["m_IntensityMultiplier"] = "secret-sentinel"
        self.assertNotIn("secret-sentinel", str(compare(s, a)))


if __name__ == "__main__":
    unittest.main()
