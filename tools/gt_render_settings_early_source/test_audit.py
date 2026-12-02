import copy,unittest
from tools.gt_render_settings_early_source import audit as a
from tools.gt_render_settings_source_census.test_audit import fixture,ptr,obj
class TestEarlySettings(unittest.TestCase):
    def setUp(self):self.catalog=a.r.catalog()
    def test_pins(self):
        rows=a.pins();self.assertEqual(set(rows),{f"level{i}" for i in range(6)})
        self.assertEqual(sum(p["bytes"] for p in rows.values()),6021696)
    def test_nulls(self):
        e,d=fixture();r=a.inspect(e,self.catalog)
        self.assertEqual(r["known_fields"],19);self.assertEqual(r["sun_binding"],"null")
    def test_local_sun_requires_light(self):
        e,d=fixture(sun=ptr(0,2));self.assertEqual(a.inspect(e,self.catalog)["sun_binding"],"local_missing")
        e.file.objects[2]=obj("Material",21,2,{})
        self.assertEqual(a.inspect(e,self.catalog)["sun_binding"],"local_wrong_class")
        e.file.objects[2]=obj("Light",108,2,{})
        self.assertEqual(a.inspect(e,self.catalog)["sun_binding"],"local_typed")
    def test_external_sun_not_assumed_null(self):
        e,d=fixture(sun=ptr(1,-5),names=["sharedassets0.assets"])
        self.assertEqual(a.inspect(e,self.catalog)["sun_binding"],"external_unverified")
    def test_external_skybox_provider_not_typed(self):
        e,d=fixture(sky=ptr(1,-7),names=["sharedassets0.assets"])
        self.assertEqual(a.inspect(e,self.catalog)["skybox"],{"status":"external_provider_identified_not_typed","provider":"sharedassets0.assets"})
    def test_partial_observation(self):
        e,d=fixture();v=a.inspect(e,self.catalog);v.update(source_verified=True,source_unchanged=True,status="OBSERVED")
        x={f"level{i}":copy.deepcopy(v) for i in range(6)}
        self.assertEqual(a.summarize(x)["status"],a.PASS)
        x["level5"]={"source_verified":False,"status":"INCONCLUSIVE"}
        r=a.summarize(x);self.assertEqual(r["known_fields"],95);self.assertEqual(r["unobserved_fields"],19)
        self.assertNotEqual(r["status"],a.PASS)
    def test_unknown_field_not_pass(self):
        e,d=fixture();del d["m_Fog"];v=a.inspect(e,self.catalog);v.update(source_verified=True,source_unchanged=True,status="OBSERVED")
        r=a.summarize({f"level{i}":copy.deepcopy(v) for i in range(6)})
        self.assertEqual(r["unknown_fields"],6);self.assertNotEqual(r["status"],a.PASS)
if __name__=="__main__":unittest.main()
