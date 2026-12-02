import copy
from pathlib import Path
import unittest
from tools.gt_render_settings_thirteen_scene_export.test_audit import fixture,actual,ptr,obj,tr,row,GUID
from tools.gt_render_settings_remaining_later_export import audit as a,stage_trace

def model_fixture(owner):
    e,d,p=fixture("level10" if owner in a.NULLS else "level8")
    return e,d,p["sharedassets0.assets"]
def mapped():
    m={};rows=[]
    for i,o in enumerate(a.OWNERS):
        e,d,p=model_fixture(o);m[o]=a.model(e,p,o)
        r=row(o,1,104,52);r["export"]["guid"]=format(i+1,"032x");rows.append(r)
    w=tr([row(a.EXTRA,-9,21,2100000)])
    return m,tr(rows,nonexportable_render_settings_skipped=0),w,tr([])
def reports():
    m,s,w,b=mapped();out={}
    for owner,src in m.items():
        sky={"fileID":0} if owner in a.NULLS else {"fileID":2100000,"guid":GUID,"type":2}
        out[owner]=a.old.compare_one(src,actual(src[1],sky),w,lambda p:None)
    return out
class TestRemaining(unittest.TestCase):
    def test_plan(self):
        p=a.plan();self.assertEqual(len(p),38);self.assertEqual(sum(x["bytes"] for x in p.values()),345220901)
        self.assertEqual(sum(len(x.get("parts",[])) for x in p.values()),5)
        self.assertEqual(len(a.NULLS),6);self.assertEqual(set(a.OWNERS)-a.NULLS,{"level"+str(n) for n in (11,18,19,20,21,22,23,29,30)})
    def test_models(self):
        for o in a.OWNERS:
            e,d,p=model_fixture(o);self.assertEqual(a.model(e,p,o)[2],None if o in a.NULLS else (a.EXTRA,-9))
    def test_wrong_external(self):
        e,d,p=model_fixture("level11");e.file.externals[0].path="sharedassets9.assets"
        with self.assertRaisesRegex(a.a.Rejected,"census_provider_drift"):a.model(e,p,"level11")
    def test_wrong_type(self):
        e,d,p=model_fixture("level11");p.file.objects[-9]=obj("Shader",48,-9,{})
        with self.assertRaisesRegex(a.a.Rejected,"source_target_not_typed_material"):a.model(e,p,"level11")
    def test_wrong_sun(self):
        e,d,p=model_fixture("level7");d["m_Sun"]=ptr(0,2)
        with self.assertRaisesRegex(a.a.Rejected,"source_sun_not_null"):a.model(e,p,"level7")
    def test_null_expected(self):
        e,d,p=model_fixture("level11")
        with self.assertRaisesRegex(a.a.Rejected,"expected_null_skybox"):a.model(e,p,"level7")
    def test_external_expected(self):
        e,d,p=model_fixture("level7")
        with self.assertRaisesRegex(a.a.Rejected,"expected_external_skybox"):a.model(e,p,"level11")
    def test_wrong_owner(self):
        e,d,p=model_fixture("level7")
        with self.assertRaisesRegex(a.a.Rejected,"scene_owner"):a.model(e,p,"level9")
    def test_mappings(self):
        m,s,w,b=mapped();self.assertEqual(set(a.mappings(m,s,w,b)),set(a.OWNERS))
    def test_alias(self):
        m,s,w,b=mapped();s["objects"][1]["export"]["guid"]=s["objects"][0]["export"]["guid"]
        with self.assertRaisesRegex(a.a.Rejected,"cross_scene_guid_alias"):a.mappings(m,s,w,b)
    def test_instance(self):
        m,s,w,b=mapped();b["export_instance"]="ef"*16
        with self.assertRaisesRegex(a.a.Rejected,"different_export_instance"):a.mappings(m,s,w,b)
    def test_report_and_drift(self):
        x=reports();self.assertEqual(a.summarize(x)["status"],a.PASS)
        self.assertEqual(a.summarize(x)["fields_equal"],285)
        x["level11"]["skybox"]["status"]="UNKNOWN"
        self.assertNotEqual(a.summarize(x)["status"],a.PASS)
    def test_swapped_skybox_states_not_pass(self):
        x=reports();x["level7"]["skybox"],x["level11"]["skybox"]=x["level11"]["skybox"],x["level7"]["skybox"]
        self.assertNotEqual(a.summarize(x)["status"],a.PASS)
    def test_capture(self):
        s=stage_trace.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertTrue(all('asset.Collection.Name != "'+o+'"' in s for o in a.OWNERS))
        self.assertNotIn('asset.Collection.Name != "level9"',s)
        self.assertNotIn('asset.Collection.Name != "level38"',s)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)
if __name__=="__main__":unittest.main()
