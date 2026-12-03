import unittest
from types import SimpleNamespace
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import audit as a
def env(*paths,objects=None):return SimpleNamespace(file=SimpleNamespace(externals=[SimpleNamespace(path=p) for p in paths],objects=objects or {}))
def p(f,i):return {"m_FileID":f,"m_PathID":i}
class Controls(unittest.TestCase):
    def test_external_normalization(self):
        self.assertEqual(a.external_name("library/unity builtin extra"),("engine_builtin_extra",None))
        self.assertEqual(a.external_name("archive:/x/unity_builtin_extra"),("engine_builtin_extra",None))
        self.assertEqual(a.external_name("other/unity_builtin_extra"),("other_external","unity_builtin_extra"))
        self.assertEqual(a.external_name("a\\b\\sharedassets0.assets"),("other_external","sharedassets0.assets"))
    def test_invalid_external(self):
        self.assertEqual(a.external_name("bad\npath"),(None,None))
        with self.assertRaises(ValueError):a.classify(env(),"a",p(1,2),{})
    def test_catalog_and_uncataloged(self):
        e=env("archive:/x/sharedassets0.assets","not_catalog")
        self.assertEqual(a.classify(e,"a",p(1,9),{"sharedassets0.assets":{}}),("other_external",("sharedassets0.assets",9),"catalog_candidate"))
        self.assertEqual(a.classify(e,"a",p(2,9),{}),("other_external",None,"outside_catalog"))
    def test_engine_not_catalog(self):
        self.assertEqual(a.classify(env("unity_builtin_extra"),"a",p(1,9),{"unity_builtin_extra":{}}),("engine_builtin_extra",None,"engine"))
    def test_local_requires_typed_header(self):
        with self.assertRaises(ValueError):a.classify(env(),"a",p(0,9),{})
        with patch.object(a.d.prior,"native_id",return_value=True):
            self.assertEqual(a.classify(env(objects={9:object()}),"a",p(0,9),{}),("local_shader_header",("a",9),"local"))
    def test_no_null_or_boolean_pointer(self):
        for raw in (p(0,0),p(True,5),p(-1,5),p(1,2**63),dict(p(1,7),extra=1)):
            with self.assertRaises(ValueError):a.classify(env(),"a",raw,{})
    def test_partition_and_dedup(self):
        rows={"a":{}};cat={"a":{},"b":{"bytes":100,"parts":[1,2]}}
        docs=[];k=("a",1);ext=("b",2)
        for i in range(33):
            docs.append([("engine_builtin_extra",None,"engine")]+[("local_shader_header",k,"local") if i<20 and j==0 else ("other_external",ext,"catalog_candidate") for j in range(10)])
        r=a.summarize(docs,rows,cat,{k:"typed_shader48_header"},{k:"parsed_form_nonempty_subshader_list"})
        self.assertEqual(r["source_state_counts"],a.EXPECTED)
        self.assertEqual(r["distinct_catalog_target_union"],2)
        self.assertEqual(r["catalog_candidate_provider_link_counts"],{"b":310})
        self.assertEqual(r["additional_catalog_candidate_bytes"],100)
        self.assertEqual(r["weighted_target_header_states"],{"typed_shader48_header":20,"catalog_provider_outside_admitted_scope":310})
        self.assertEqual(r["additional_catalog_candidate_chunks"],2)
        self.assertFalse(r["external_candidate_provider_identity_proven"])
    def test_header_partition_rejects_unproved_local(self):
        k=("a",1);ext=("b",2);docs=[[("engine_builtin_extra",None,"engine")]+[("local_shader_header",k,"local") if i<20 and j==0 else ("other_external",ext,"catalog_candidate") for j in range(10)] for i in range(33)]
        with self.assertRaises(ValueError):a.summarize(docs,{"a":{}},{"a":{},"b":{"bytes":1}},{k:"target_missing"},{})
    def test_payload_shape(self):
        o=SimpleNamespace(read_typetree=lambda **kw:{"m_ParsedForm":{"m_SubShaders":[{}]}})
        self.assertEqual(a.payload_state(o),"parsed_form_nonempty_subshader_list")
        o.read_typetree=lambda **kw:{"m_ParsedForm":{"m_SubShaders":[]}}
        self.assertEqual(a.payload_state(o),"subshader_list_absent_or_unproven")
if __name__=="__main__":unittest.main()
