import copy
import unittest
from types import SimpleNamespace
from tools.gt_render_settings_source_census import audit as a
from tools.gt_ambient_level38_same_export.test_audit import fields

def ptr(f=0,i=0):return {"m_FileID":f,"m_PathID":i}
def obj(name,cid,i,d):return SimpleNamespace(type=SimpleNamespace(name=name,value=cid),path_id=i,read_typetree=lambda **kw:d)
def fixture(sky=None,sun=None,names=()):
    d=fields();d.update(m_Sun=ptr() if sun is None else sun,m_SkyboxMaterial=ptr() if sky is None else sky)
    return SimpleNamespace(file=SimpleNamespace(objects={1:obj("RenderSettings",104,1,d)},externals=[SimpleNamespace(path=n) for n in names])),d

class TestCensus(unittest.TestCase):
    def setUp(self):self.catalog=a.r.catalog()
    def test_exact_historical_partition(self):
        rows=a.pinned_json(a.PINS,a.PINS_BLOB)["levels"]
        self.assertEqual([p["level"] for p in a.history(rows)],list(a.LEVELS))
        self.assertEqual(len(a.LEVELS),32)
    def test_all_fields_and_nulls(self):
        env,d=fixture();r=a.inspect(env,self.catalog)
        self.assertEqual(r["known_fields"],19);self.assertEqual(r["sun"],"null");self.assertEqual(r["skybox"],{"status":"null"})
    def test_fields_unknown_not_equal(self):
        env,d=fixture();del d["m_Fog"];d["m_FogMode"]="bad";r=a.inspect(env,self.catalog)
        self.assertEqual(r["known_fields"],17);self.assertEqual(r["fields"]["m_Fog"],"missing");self.assertEqual(r["fields"]["m_FogMode"],"schema_unknown")
    def test_exact_external_slot_only(self):
        env,d=fixture(ptr(2,-7),names=["sharedassets0.assets","archive:/foo/sharedassets5.assets"])
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"external_provider_identified_not_typed","provider":"sharedassets5.assets"})
    def test_invalid_slot_and_injection(self):
        env,d=fixture(ptr(2,-7),names=["sharedassets0.assets"])
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"external_slot_unknown"})
        env,d=fixture(ptr(1,-7),names=["bad\nsharedassets0.assets"])
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"external_path_schema_unknown"})
    def test_unknown_provider_no_fallback(self):
        env,d=fixture(ptr(1,-7),names=["unknown.assets","sharedassets0.assets"])
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"external_provider_outside_catalog"})
    def test_local_requires_exact_material(self):
        env,d=fixture(ptr(0,2));self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"local_target_missing"})
        env.file.objects[2]=obj("Shader",48,2,{})
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"local_target_not_material"})
        env.file.objects[2]=obj("Material",21,2,{})
        self.assertEqual(a.inspect(env,self.catalog)["skybox"],{"status":"local_typed_material"})
    def test_duplicate_or_wrong_class(self):
        env,d=fixture();env.file.objects[2]=obj("RenderSettings",104,2,d)
        with self.assertRaisesRegex(a.a.Rejected,"source_render_settings_population"):a.inspect(env,self.catalog)
        env,d=fixture();env.file.objects[1]=obj("RenderSettings",105,1,d)
        with self.assertRaisesRegex(a.a.Rejected,"source_render_settings_population"):a.inspect(env,self.catalog)
    def test_nonnull_sun_and_malformed_pointer(self):
        env,d=fixture(ptr(1,0),ptr(0,2));r=a.inspect(env,self.catalog)
        self.assertEqual(r["sun"],"nonnull");self.assertEqual(r["skybox"],{"status":"unknown_pointer_schema"})
