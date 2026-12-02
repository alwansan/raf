import unittest
from pathlib import Path
from types import SimpleNamespace as S
from tools.gt_render_settings_early_export import audit as a
from tools.gt_render_settings_source_census.test_audit import fixture,ptr,obj
from tools.gt_render_settings_thirteen_scene_export.test_audit import row,tr,actual,GUID
def model_fixture(owner):
    e,d=fixture(sky=ptr() if owner in a.NULLS else ptr(1,-9),names=["sharedassets0.assets"])
    p=S(file=S(objects={-9:obj("Material",21,-9,{})}))
    return e,d,p
def sources():
    return {k:a.model(e,p,k) for k in a.OWNERS for e,d,p in [model_fixture(k)]}
def traces():
    rows=[]
    for i,k in enumerate(a.OWNERS):
        r=row(k,1,104,52);r["export"]["guid"]=format(i+1,"032x");rows.append(r)
    return tr(rows,nonexportable_render_settings_skipped=0),tr([row("sharedassets0.assets",-9,21,2100000)]),tr([])
class TestEarlyExport(unittest.TestCase):
    def test_plan(self):
        p=a.plan();self.assertEqual(len(p),15);self.assertEqual(sum(x["bytes"] for x in p.values()),167041702)
    def test_models(self):
        m=sources()
        for k,v in m.items():self.assertEqual(v[2],None if k in a.NULLS else ("sharedassets0.assets",-9))
    def test_wrong_provider(self):
        e,d,p=model_fixture("level0");e.file.externals[0].path="sharedassets1.assets"
        with self.assertRaisesRegex(a.a.Rejected,"census_provider_drift"):a.model(e,p,"level0")
    def test_wrong_class(self):
        e,d,p=model_fixture("level1");p.file.objects[-9]=obj("Shader",48,-9,{})
        with self.assertRaisesRegex(a.a.Rejected,"source_target_not_typed_material"):a.model(e,p,"level1")
    def test_wrong_sun(self):
        e,d,p=model_fixture("level2");d["m_Sun"]=ptr(0,2)
        with self.assertRaisesRegex(a.a.Rejected,"source_sun_not_null"):a.model(e,p,"level2")
    def test_mappings(self):
        s,w,b=traces();self.assertEqual(len(a.mappings(sources(),s,w,b)),6)
        s["objects"][1]["export"]["guid"]=s["objects"][0]["export"]["guid"]
        with self.assertRaisesRegex(a.a.Rejected,"cross_scene_guid_alias"):a.mappings(sources(),s,w,b)
    def test_different_instance(self):
        s,w,b=traces();b["export_instance"]="ef"*16
        with self.assertRaisesRegex(a.a.Rejected,"different_export_instance"):a.mappings(sources(),s,w,b)
    def test_compare_and_partial(self):
        reports={};s,w,b=traces()
        for k,r in sources().items():
            sky=None if r[2] is None else {"fileID":2100000,"guid":GUID,"type":2}
            reports[k]=a.b.old.compare_one(r,actual(r[1],sky),w,lambda p:None)
        self.assertEqual(a.summarize(reports,{})["status"],a.PASS)
        del reports["level0"];result=a.summarize(reports,{"level0":{"phase":"scene_yaml","reason":"unclassified_error"}})
        self.assertEqual(result["fields_equal"],95);self.assertEqual(result["fields_unobserved"],19);self.assertNotEqual(result["status"],a.PASS)
    def test_trace(self):
        s=a.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        for k in a.OWNERS:self.assertIn('asset.Collection.Name != "'+k+'"',s)
        self.assertNotIn('asset.Collection.Name != "level38"',s)
if __name__=="__main__":unittest.main()
