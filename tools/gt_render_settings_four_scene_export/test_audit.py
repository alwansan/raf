import copy
from pathlib import Path
import unittest
from tools.gt_render_settings_thirteen_scene_export.test_audit import fixture,actual,ptr,obj,tr,row,GUID
from tools.gt_render_settings_four_scene_export import audit as a,stage_trace

def model_fixture():
    e,d,p=fixture("level8")
    return e,d,p["sharedassets0.assets"]
def mapped():
    m={};rows=[]
    for i,o in enumerate(a.OWNERS):
        e,d,p=model_fixture();m[o]=a.model(e,p)
        r=row(o,1,104,52);r["export"]["guid"]=format(i+1,"032x");rows.append(r)
    w=tr([row(a.EXTRA,-9,21,2100000)])
    return m,tr(rows,nonexportable_render_settings_skipped=0),w,tr([])
class TestFour(unittest.TestCase):
    def test_plan(self):
        p=a.plan();self.assertEqual(len(p),13);self.assertEqual(sum(x["bytes"] for x in p.values()),350268421)
        self.assertEqual(sum(len(x.get("parts",[])) for x in p.values()),8)
    def test_conflicting_pin(self):
        with self.assertRaisesRegex(a.a.Rejected,"conflicting_prior_provider_pin"):a.merge_pins([{"x":(1,2,3)},{"x":(1,2,4)}])
    def test_source_model(self):
        e,d,p=model_fixture();self.assertEqual(a.model(e,p)[2],(a.EXTRA,-9))
    def test_wrong_external(self):
        e,d,p=model_fixture();e.file.externals[0].path="sharedassets9.assets"
        with self.assertRaisesRegex(a.a.Rejected,"census_provider_drift"):a.model(e,p)
    def test_wrong_type(self):
        e,d,p=model_fixture();p.file.objects[-9]=obj("Shader",48,-9,{})
        with self.assertRaisesRegex(a.a.Rejected,"source_target_not_typed_material"):a.model(e,p)
    def test_wrong_sun(self):
        e,d,p=model_fixture();d["m_Sun"]=ptr(0,2)
        with self.assertRaisesRegex(a.a.Rejected,"source_sun_not_null"):a.model(e,p)
    def test_no_default_null_skybox(self):
        e,d,p=model_fixture();d["m_SkyboxMaterial"]=ptr()
        with self.assertRaisesRegex(a.a.Rejected,"expected_external_skybox"):a.model(e,p)
    def test_mappings(self):
        m,s,w,b=mapped();self.assertEqual(set(a.mappings(m,s,w,b)),set(a.OWNERS))
    def test_alias(self):
        m,s,w,b=mapped();s["objects"][1]["export"]["guid"]=s["objects"][0]["export"]["guid"]
        with self.assertRaisesRegex(a.a.Rejected,"cross_scene_guid_alias"):a.mappings(m,s,w,b)
    def test_instance(self):
        m,s,w,b=mapped();b["export_instance"]="ef"*16
        with self.assertRaisesRegex(a.a.Rejected,"different_export_instance"):a.mappings(m,s,w,b)
    def test_report_and_drift(self):
        m,s,w,b=mapped();reports={}
        for owner,src in m.items():
            reports[owner]=a.old.compare_one(src,actual(src[1],{"fileID":2100000,"guid":GUID,"type":2}),w,lambda p:None)
        self.assertEqual(a.summarize(reports)["status"],a.PASS)
        self.assertEqual(a.summarize(reports)["fields_equal"],76)
        reports["level34"]["skybox"]["status"]="UNKNOWN"
        self.assertNotEqual(a.summarize(reports)["status"],a.PASS)
    def test_capture(self):
        s=stage_trace.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertTrue(all('asset.Collection.Name != "'+o+'"' in s for o in a.OWNERS))
        self.assertNotIn('asset.Collection.Name != "level9"',s)
        self.assertNotIn('asset.Collection.Name != "level38"',s)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)
if __name__=="__main__":unittest.main()
