import unittest
from pathlib import Path
from tools.gt_light_extended_export.contract import field_value,compare_row,aggregate,equal,null_pointer,FIELDS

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
    def test_pinned_contract_and_previous_export(self):
        from tools.gt_light_thirteen_scene_extended_export import audit as a
        a.contract_history()
        self.assertEqual(a.history()["lights"],13)
    def test_extended_identity_and_required_drift(self):
        from tools.gt_light_thirteen_scene_extended_export import audit as a
        from tools.gt_light_thirteen_scene_export import audit as cohort
        from tools.gt_light_thirteen_scene_export.test_audit import cohort as authored
        spec=cohort.SPECS["level25"]
        model=cohort.source_model(authored(spec),spec)
        mapping={i:("ab"*16,n+1) for n,i in enumerate(model)}
        src={i:self.fixture() for i,r in model.items() if r["class"]==108}
        docs={}
        for i in src:
            b=self.fixture();b["m_Cookie"]={"fileID":0}
            docs[mapping[i][1]]=(108,b)
        cases=a.compare_extended(model,mapping,docs,src,spec)
        stats=a.result_for(cases)
        self.assertEqual(a.status_for(stats),a.PASS)
        self.assertEqual(sum(c["effective_active"] for c in cases),1)
        self.assertEqual(stats["required_source_export_expected"],10)
        self.assertGreater(stats["optional_source_export_unknown"],0)
        first=next(iter(src))
        docs[mapping[first][1]][1]["m_Shadows"]["m_Bias"]=0.9
        stats=a.result_for(a.compare_extended(model,mapping,docs,src,spec))
        self.assertEqual(a.status_for(stats),a.OBSERVED)
        self.assertEqual(stats["all_source_export_drift"],1)
        del src[first]
        with self.assertRaises(a.same.Rejected):
            a.compare_extended(model,mapping,docs,src,spec)
    def test_unknown_required_never_passes(self):
        from tools.gt_light_thirteen_scene_extended_export import audit as a
        x=self.fixture();y=self.fixture();y["m_Cookie"]={"fileID":0}
        del y["m_Shadows"]["m_Type"]
        rows,cookie=compare_row(x,y)
        stats=a.result_for([dict(fields=rows,cookie=cookie,effective_active=True)])
        self.assertEqual(a.status_for(stats),a.OBSERVED)
        self.assertEqual(stats["fields"]["shadow_type"]["unknown"],1)

    def test_source_scene_load_for_all_pinned_specs(self):
        from types import SimpleNamespace
        from tools.gt_light_thirteen_scene_extended_export import audit as a
        from tools.gt_light_thirteen_scene_export import audit as cohort
        from tools.gt_light_thirteen_scene_export.test_audit import cohort as authored
        for scene,spec in cohort.SPECS.items():
            with self.subTest(scene=scene):
                objects=authored(spec)
                env=SimpleNamespace(file=SimpleNamespace(objects={o.path_id:o for o in objects}))
                model,rows=a.load_source_scene(env,spec)
                self.assertEqual(len(rows),spec["lights"])
                self.assertEqual(set(rows),{i for i,r in model.items() if r["class"]==108})
                self.assertTrue(all(isinstance(d,dict) for d in rows.values()))
    def test_source_scene_rejects_wrong_spec_and_missing_body(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from tools.gt_light_thirteen_scene_extended_export import audit as a
        from tools.gt_light_thirteen_scene_export import audit as cohort
        from tools.gt_light_thirteen_scene_export.test_audit import cohort as authored
        spec=cohort.SPECS["level25"]
        objects=authored(spec)
        env=SimpleNamespace(file=SimpleNamespace(objects={o.path_id:o for o in objects}))
        with self.assertRaises(a.same.Rejected):
            a.load_source_scene(env,{**spec,"lights":2})
        with patch.object(a,"tree",return_value=None),self.assertRaisesRegex(a.same.Rejected,"extended_source_rows"):
            a.load_source_scene(env,spec)
