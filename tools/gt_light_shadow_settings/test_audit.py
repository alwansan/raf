import unittest
from pathlib import Path
from tools.gt_light_shadow_settings.audit import field_value,compare_row,aggregate,equal,null_pointer,FIELDS

class ExtendedLightTest(unittest.TestCase):
    def fixture(self):
        return {"m_Shadows":{"m_Type":2,"m_Resolution":-1,"m_CustomResolution":-1,
                 "m_Strength":0.8,"m_Bias":0.05,"m_NormalBias":0.4,"m_NearPlane":0.2},
                 "m_CullingMask":{"m_Bits":4294967295},"m_RenderMode":0,"m_SpotAngle":30.0,
                 "m_BounceIntensity":1.0,"m_Cookie":{"m_FileID":0,"m_PathID":0}}
    def test_mask_signed_unsigned_bit_pattern(self):
        self.assertEqual(field_value({"m_Bits":-1},"m_Bits","mask"),(4294967295,"known"))
        self.assertEqual(field_value({"m_Bits":4294967296},"m_Bits","mask"),(None,"schema"))
    def test_unknown_enum_and_missing_fields(self):
        self.assertEqual(field_value({"a":9},"a","enum_shadow"),(None,"schema"))
        self.assertEqual(field_value({},"a","float"),(None,"missing"))
        self.assertEqual(field_value({"a":"1"},"a","int"),(None,"schema"))
    def test_bool_is_not_arbitrary_integer(self):
        self.assertEqual(field_value({"a":True},"a","bool"),(1,"known"))
        self.assertEqual(field_value({"a":2},"a","bool"),(None,"schema"))
        self.assertEqual(field_value({"a":True},"a","int"),(None,"schema"))
    def test_float_drift_distinct_from_integer(self):
        self.assertTrue(equal(0.1000001,0.1,"float"))
        self.assertFalse(equal(0.101,0.1,"float"))
        self.assertFalse(equal(0,1,"enum_shadow"))
    def test_null_vs_nonnull_never_claim_identity(self):
        self.assertEqual(null_pointer({"m_FileID":0,"m_PathID":0},True),"null")
        self.assertEqual(null_pointer({"fileID":8,"guid":"synthetic"},False),"nonnull_unresolved")
        self.assertEqual(null_pointer({"fileID":0,"guid":"synthetic"},False),"unknown")
    def test_required_parity_and_optional_unknown_separate(self):
        a=self.fixture();b=self.fixture();b["m_CullingMask"]["m_Bits"]=-1;b["m_Cookie"]={"fileID":0}
        f,c=compare_row(a,b);s=aggregate([dict(fields=f,cookie=c,effective_active=True)])
        self.assertEqual(s["required_source_export_equal"],s["required_source_export_expected"])
        self.assertGreater(s["optional_source_export_unknown"],0)
        self.assertEqual(s["all_source_export_drift"],0)
        self.assertEqual(s["active_source_shadow_type_population"],{"2":1})
        self.assertEqual(s["cookie_pointer_observations"],{"equal_null":1})
    def test_drift_not_waived_and_unknown_not_equal(self):
        a=self.fixture();b=self.fixture();b["m_Shadows"]["m_Bias"]=0.9
        b["m_Shadows"].pop("m_Type");b["m_Cookie"]={"fileID":8}
        f,c=compare_row(a,b);s=aggregate([dict(fields=f,cookie=c,effective_active=False)])
        self.assertEqual(s["all_source_export_drift"],2)
        self.assertEqual(s["fields"]["shadow_type"]["unknown"],1)
        self.assertLess(s["required_source_export_equal"],s["required_source_export_expected"])
    def test_observer_reads_actual_component_no_setters(self):
        c=Path(__file__).with_name("ExtendedLightImport.cs").read_text()
        self.assertIn("found.TryGetValue(n.id,out UObject o)&&o is Light",c)
        self.assertIn("FreshSha(file)==FreshExpected.extended",c)
        self.assertEqual(c.count("ExtendedGet(row,"),len(FIELDS))
        for bad in ("l.shadows=","l.enabled=","SaveScene(","new GameObject("):self.assertNotIn(bad,c)
