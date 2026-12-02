import copy
from pathlib import Path
from types import SimpleNamespace as S
import unittest
from tools.gt_ambient_level38_same_export.test_audit import fields,tr,row,GUID
from tools.gt_render_settings_thirteen_scene_export import audit as a,stage_trace

def ptr(f=0,i=0):return {"m_FileID":f,"m_PathID":i}
def obj(name,cid,i,d):return S(type=S(name=name,value=cid),path_id=i,read_typetree=lambda **kw:d)
def fixture(owner,sky=None,external=None):
    name=a.EXPECTED[owner]
    d=fields()
    d.update(m_Sun=ptr(),m_SkyboxMaterial=sky if sky is not None else (ptr() if name=="null" else ptr(1,-9)))
    e=S(file=S(objects={1:obj("RenderSettings",104,1,d)},externals=[S(path=external or name)]))
    providers={k:S(file=S(objects={-9:obj("Material",21,-9,{})})) for k in ("sharedassets0.assets","sharedassets9.assets")}
    return e,d,providers
def traces():
    rows=[];models={}
    for i,o in enumerate(a.OWNERS):
        e,d,p=fixture(o)
        models[o]=a.read_settings(e,o,p)
        r=row(o,1,104,52)
        r["export"]["guid"]=format(i+1,"032x")
        rows.append(r)
    w=tr([row("sharedassets0.assets",-9,21,2100000)])
    return models,tr(rows,nonexportable_render_settings_skipped=0),w,tr([])
def actual(d,sky=None):
    x=copy.deepcopy(d);x.update(m_Sun={"fileID":0},m_SkyboxMaterial=sky if sky is not None else {"fileID":0})
    return x

class TestCohort(unittest.TestCase):
    def test_pinned_plan(self):
        p=a.plan();self.assertEqual(p["bytes"],115978112)
        self.assertEqual(len(a.OWNERS),13);self.assertEqual(len(a.EXPECTED),13)
    def test_all_source_models(self):
        for o in a.OWNERS:
            e,d,p=fixture(o);i,_,t=a.read_settings(e,o,p)
            self.assertEqual(i,1)
            self.assertEqual(t,None if a.EXPECTED[o]=="null" else (a.EXPECTED[o],-9))
    def test_wrong_external_slot(self):
        e,d,p=fixture("level9",ptr(2,-9))
        with self.assertRaisesRegex(a.a.Rejected,"source_external_slot"):a.read_settings(e,"level9",p)
    def test_wrong_catalog_provider(self):
        e,d,p=fixture("level9",external="sharedassets0.assets")
        with self.assertRaisesRegex(a.a.Rejected,"census_provider_drift"):a.read_settings(e,"level9",p)
    def test_wrong_material_class(self):
        e,d,p=fixture("level9");p["sharedassets9.assets"].file.objects[-9]=obj("Shader",48,-9,{})
        with self.assertRaisesRegex(a.a.Rejected,"source_target_not_typed_material"):a.read_settings(e,"level9",p)
    def test_expected_null_rejects_external(self):
        e,d,p=fixture("level10",ptr(1,-9),external="sharedassets9.assets")
        with self.assertRaisesRegex(a.a.Rejected,"expected_null_skybox"):a.read_settings(e,"level10",p)
    def test_wrong_sun(self):
        e,d,p=fixture("level8");d["m_Sun"]=ptr(0,2)
        with self.assertRaisesRegex(a.a.Rejected,"source_sun_not_null"):a.read_settings(e,"level8",p)
    def test_duplicate_settings(self):
        e,d,p=fixture("level8");e.file.objects[2]=obj("RenderSettings",104,2,d)
        with self.assertRaisesRegex(a.a.Rejected,"source_settings_population"):a.read_settings(e,"level8",p)
    def test_all_mappings(self):
        m,s,w,b=traces();self.assertEqual(len(a.mappings(m,s,w,b)),13)
    def test_wrong_instance(self):
        m,s,w,b=traces();b["export_instance"]="ef"*16
        with self.assertRaisesRegex(a.a.Rejected,"different_export_instance"):a.mappings(m,s,w,b)
    def test_wrong_source_id(self):
        m,s,w,b=traces();s["objects"][0]["source"]["path_id"]=2
        with self.assertRaisesRegex(a.a.Rejected,"settings_trace_identity"):a.mappings(m,s,w,b)
    def test_duplicate_guid(self):
        m,s,w,b=traces();s["objects"][1]["export"]["guid"]=s["objects"][0]["export"]["guid"]
        with self.assertRaisesRegex(a.a.Rejected,"cross_scene_guid_alias"):a.mappings(m,s,w,b)
    def test_unexportable(self):
        m,s,w,b=traces();s["nonexportable_render_settings_skipped"]=1
        with self.assertRaisesRegex(a.a.Rejected,"settings_trace_population"):a.mappings(m,s,w,b)
    def test_full_comparison(self):
        reports={}
        for owner in a.OWNERS:
            e,d,p=fixture(owner);source=a.read_settings(e,owner,p)
            t=source[2];w=tr([] if t is None else [row(t[0],t[1],21,2100000)])
            sky=None if t is None else {"fileID":2100000,"guid":GUID,"type":2}
            reports[owner]=a.compare_one(source,actual(d,sky),w,lambda p:None)
        result=a.summarize(reports);self.assertEqual(result["status"],a.PASS)
        self.assertEqual(result["fields_equal"],247);self.assertEqual(result["skybox_states"]["MATCH_TYPED_ACTUAL_MATERIAL"],11)
        reports["level8"]["skybox"]["status"]="UNKNOWN"
        self.assertNotEqual(a.summarize(reports)["status"],a.PASS)
    def test_bad_material_document_not_pass(self):
        e,d,p=fixture("level9");s=a.read_settings(e,"level9",p)
        w=tr([row("sharedassets9.assets",-9,21,2100000)])
        def reject(_):raise a.a.Rejected("fixture")
        result=a.compare_one(s,actual(d,{"fileID":2100000,"guid":GUID,"type":2}),w,reject)
        self.assertEqual(result["skybox"]["status"],"UNKNOWN")
    def test_actual_pointer_drift(self):
        e,d,p=fixture("level9");s=a.read_settings(e,"level9",p)
        w=tr([row("sharedassets9.assets",-9,21,2100000)])
        result=a.compare_one(s,actual(d,{"fileID":2100001,"guid":GUID,"type":2}),w,lambda p:None)
        self.assertEqual(result["skybox"]["status"],"DRIFT_MATERIAL_POINTER")
    def test_class104_trace_guard(self):
        raw=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        s=stage_trace.render(raw).decode()
        self.assertIn("asset.ClassID != 104",s)
        self.assertTrue(all('asset.Collection.Name != "'+o+'"' in s for o in a.OWNERS))
        self.assertNotIn('asset.Collection.Name != "level38"',s)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)

if __name__=="__main__":unittest.main()
