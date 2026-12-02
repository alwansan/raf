import copy,unittest
from types import SimpleNamespace as S
from tools.gt_reflection_probe_source import audit as a
from tools.gt_render_settings_source_census.test_audit import ptr,obj
def fixture():
    d={"m_GameObject":ptr(0,2),"m_Intensity":1.5,"m_Resolution":128,"m_HDR":1,"m_BoxSize":{"x":1.0,"y":2.0,"z":3.0},"m_BakedTexture":ptr(0,3),"m_CustomBakedTexture":ptr(1,-8),"m_RealtimeTexture":ptr()}
    go={"m_Component":[{"component":ptr(0,1)}]}
    table={1:obj("ReflectionProbe",215,1,d),2:obj("GameObject",1,2,go),3:obj("Cubemap",89,3,{})}
    return S(file=S(objects=table,externals=[S(path="sharedassets0.assets")])),d,go
class TestReflectionProbe(unittest.TestCase):
    def setUp(self):self.catalog=a.r.catalog()
    def test_prior_coverage(self):
        p=a.c.pinned_json(a.RECEIPT,a.RECEIPT_BLOB)
        self.assertEqual(p["independent"]["distinct_completed_levels"],list(range(40)))
    def test_exact_owned_probe(self):
        e,d,go=fixture();r=a.inspect(e,self.catalog)
        self.assertEqual(r["probe_headers"],1);self.assertEqual(r["decoded_probes"],1)
        self.assertEqual(r["owner_bindings"],{"reciprocal_local_gameobject":1})
        self.assertEqual(r["texture_binding_states"]["m_BakedTexture"],{"local_typed_texture":1})
        self.assertEqual(r["external_provider_reference_counts"],{"sharedassets0.assets":1})
        self.assertEqual(r["texture_binding_states"]["m_RealtimeTexture"],{"null":1})
    def test_absent_not_known(self):
        e,d,_=fixture();del d["m_HDR"];d["m_Intensity"]="bad";r=a.inspect(e,self.catalog)
        self.assertEqual(r["field_schema_states"]["m_HDR"],{"absent":1});self.assertEqual(r["field_schema_states"]["m_Intensity"],{"schema_unknown":1})
    def test_duplicate_backlink(self):
        e,d,go=fixture();go["m_Component"]*=2
        self.assertEqual(a.inspect(e,self.catalog)["owner_bindings"],{"reciprocal_missing_or_duplicate":1})
    def test_wrong_texture_type(self):
        e,d,_=fixture();e.file.objects[3]=obj("Material",21,3,{})
        self.assertEqual(a.inspect(e,self.catalog)["texture_binding_states"]["m_BakedTexture"],{"local_target_not_admitted_texture_class":1})
    def test_external_unknown_not_fallback(self):
        e,d,_=fixture();e.file.externals[0].path="private\nsharedassets0.assets"
        self.assertEqual(a.inspect(e,self.catalog)["texture_binding_states"]["m_CustomBakedTexture"],{"external_path_schema_unknown":1})
    def test_wrong_native_identity(self):
        e,d,_=fixture();e.file.objects[1]=obj("ReflectionProbe",214,1,d)
        with self.assertRaisesRegex(a.a.Rejected,"probe_native_identity"):a.inspect(e,self.catalog)
    def test_aggregate_scope_and_partition(self):
        e,d,_=fixture();v=a.inspect(e,self.catalog);v.update(source_verified=True,source_unchanged=True,status="OBSERVED")
        results={k:copy.deepcopy(v) for k in a.OWNERS}
        report=a.summarize(results);self.assertEqual(report["status"],a.PASS);self.assertEqual(report["decoded_probes"],40)
        self.assertFalse(report["all_82_owner_probe_population_proven"])
        results["level0"]={"status":"INCONCLUSIVE","source_verified":False}
        report=a.summarize(results);self.assertNotEqual(report["status"],a.PASS);self.assertEqual(report["decoded_probes"],39)
if __name__=="__main__":unittest.main()
