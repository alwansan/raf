import json
import unittest
from tools.gt_render_settings_thirteen_scene_export.test_audit import fixture,actual,tr,row,GUID
from tools.gt_render_settings_level9_pointer_shape import audit as a
from tools.gt_ambient_level38_same_export.audit import Rejected

class TestShape(unittest.TestCase):
    def setUp(self):
        e,d,p=fixture("level9")
        self.src=a.prior.cohort.read_settings(e,"level9",p)
        self.d=d
        self.w=tr([row("sharedassets9.assets",-9,21,2100000)])
    def test_plan(self):self.assertEqual(a.plan()["bytes"],115978112)
    def test_all_first_predicates_and_parser(self):
        cases=[
            (None,"not_mapping"),({},"file_id_missing"),({"fileID":True},"file_id_not_integer"),
            ({"fileID":1<<63},"file_id_outside_int64"),({"fileID":0,"guid":GUID},"null_with_extra_keys"),
            ({"fileID":0},"valid_null"),({"fileID":12},"valid_local"),
            ({"fileID":12,"secret":5},"external_key_set"),
            ({"fileID":12,"guid":123,"type":2},"guid_not_string"),
            ({"fileID":12,"guid":"bad","type":2},"guid_not_32_hex"),
            ({"fileID":12,"guid":"0"*32,"type":2},"guid_all_zero"),
            ({"fileID":12,"guid":GUID,"type":True},"type_not_integer"),
            ({"fileID":12,"guid":GUID,"type":0},"type_outside_contract"),
            ({"fileID":12,"guid":GUID,"type":2},"valid_external"),
            ({"fileID":12,"guid":GUID.upper(),"type":3},"valid_external"),
        ]
        for raw,category in cases:
            with self.subTest(category=category):
                d=actual(self.d);d["m_SkyboxMaterial"]=raw
                observed=a.inspect(self.src,d,self.w,lambda p:None)
                self.assertEqual(observed["first_pointer_shape_category"],category)
                self.assertEqual(observed["strict_pointer_parser_accepted"],category.startswith("valid_"))
    def test_missing_field(self):
        d=actual(self.d);del d["m_SkyboxMaterial"]
        self.assertEqual(a.inspect(self.src,d,self.w,lambda p:None)["first_pointer_shape_category"],"field_missing")
    def test_first_failure_order(self):
        d=actual(self.d,{"fileID":"bad","guid":0,"type":False})
        self.assertEqual(a.shape(d),"file_id_not_integer")
        d=actual(self.d,{"fileID":1,"guid":0,"type":False})
        self.assertEqual(a.shape(d),"guid_not_string")
    def test_independent_checks_on_invalid_pointer(self):
        d=actual(self.d,{"fileID":2100000,"guid":GUID,"type":0})
        x=a.inspect(self.src,d,self.w,lambda p:None)
        self.assertEqual(x["strict_skybox"]["status"],"UNKNOWN")
        self.assertEqual(x["independent_material_trace"]["status"],"VERIFIED_UNIQUE_TYPED_MATERIAL_TRACE")
        self.assertEqual(x["independent_material_document"]["status"],"VERIFIED_ACTUAL_MATERIAL21_DOCUMENT")
        self.assertEqual(x["typed_pointer_component_equalities"],{"guid_equal":True,"file_id_equal":True,"type_equal":False})
    def test_invalid_and_missing_trace(self):
        d=actual(self.d,{"fileID":1,"guid":"bad","type":0})
        x=a.inspect(self.src,d,tr([]),lambda p:None)
        self.assertEqual(x["independent_material_trace"]["reason"],"skybox_material_trace_missing_or_duplicate")
        self.assertEqual(x["independent_material_document"]["status"],"NOT_REACHED")
        self.assertEqual(x["typed_pointer_component_equalities"],{})
    def test_invalid_and_failed_document(self):
        def reject(_):raise Rejected("actual_native_document_missing_or_wrong_class")
        x=a.inspect(self.src,actual(self.d,{"fileID":1,"guid":GUID,"type":0}),self.w,reject)
        self.assertEqual(x["independent_material_document"]["reason"],"actual_native_document_missing_or_wrong_class")
        self.assertEqual(x["strict_skybox"]["status"],"UNKNOWN")
    def test_strict_match(self):
        x=a.inspect(self.src,actual(self.d,{"fileID":2100000,"guid":GUID,"type":2}),self.w,lambda p:None)
        self.assertEqual(x["strict_skybox"]["status"],"MATCH_TYPED_ACTUAL_MATERIAL")
    def test_strict_drift(self):
        x=a.inspect(self.src,actual(self.d,{"fileID":2100001,"guid":GUID,"type":2}),self.w,lambda p:None)
        self.assertEqual(x["strict_skybox"]["status"],"DRIFT_MATERIAL_POINTER")
    def test_no_raw_data_or_extra_keys(self):
        raw={"fileID":456789123,"guid":"a"*32,"type":1,"PRIVATE_KEY":"PRIVATE_VALUE"}
        d=actual(self.d,raw)
        def reject(_):raise Rejected("private/path/native identifier")
        out=json.dumps(a.inspect(self.src,d,self.w,reject))
        for s in ("PRIVATE_KEY","PRIVATE_VALUE","456789123","a"*32,"private/path","native identifier"):
            self.assertNotIn(s,out)
        self.assertIn("unclassified_rejection",out)
if __name__=="__main__":unittest.main()
