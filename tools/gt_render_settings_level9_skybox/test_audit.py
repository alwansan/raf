import unittest
from pathlib import Path
from tools.gt_render_settings_thirteen_scene_export.test_audit import fixture,actual,fields,tr,row,GUID
from tools.gt_render_settings_level9_skybox import audit as a,stage_trace
from tools.gt_ambient_level38_same_export.audit import Rejected

class TestLevel9(unittest.TestCase):
    def setUp(self):
        env,d,p=fixture("level9")
        self.src=a.cohort.read_settings(env,"level9",p)
        self.actual=actual(d,{"guid":GUID,"fileID":2100000,"type":2})
        self.w=tr([row("sharedassets9.assets",-9,21,2100000)])
    def test_pinned_plan(self):
        self.assertEqual(a.plan()["bytes"],115978112)
        self.assertEqual(len(a.BASE),6)
    def test_match(self):
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None)["status"],"MATCH_TYPED_ACTUAL_MATERIAL")
    def test_drift(self):
        self.actual["m_SkyboxMaterial"]["fileID"]=2100001
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None)["status"],"DRIFT_MATERIAL_POINTER")
    def test_invalid_pointer(self):
        self.actual["m_SkyboxMaterial"]={}
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None),{"status":"UNKNOWN","phase":"actual_pointer","reason":"export_pointer_schema"})
    def test_missing_trace(self):
        self.w["objects"]=[]
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None)["reason"],"skybox_material_trace_missing_or_duplicate")
    def test_nonexportable_trace(self):
        self.w["objects"][0]["exportable"]=False
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None)["reason"],"skybox_material_nonexportable")
    def test_collapsed_trace(self):
        self.w["objects"].append(row("sharedassets0.assets",99,21,2100000))
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,lambda p:None)["reason"],"skybox_material_trace_collapsed")
    def test_material_document_rejected(self):
        def reject(_):raise Rejected("actual_native_document_missing_or_wrong_class")
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,reject),{"status":"UNKNOWN","phase":"material_document","reason":"actual_native_document_missing_or_wrong_class"})
    def test_unknown_sanitized(self):
        def reject(_):raise Rejected("private/path/secret identifier")
        self.assertEqual(a.diagnose(self.src,self.actual,self.w,reject)["reason"],"unclassified_rejection")
        self.assertEqual(a.reason("material_trace",RuntimeError("private data")),"unclassified_error")
    def test_phase_allowlist(self):
        self.assertEqual(a.reason("actual_pointer",Rejected("skybox_material_nonexportable")),"unclassified_rejection")
    def test_trace_scope(self):
        s=stage_trace.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertIn('asset.ClassID != 104 || asset.Collection.Name != "level9"',s)
        self.assertNotIn('asset.Collection.Name != "level38"',s)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)
if __name__=="__main__":unittest.main()
