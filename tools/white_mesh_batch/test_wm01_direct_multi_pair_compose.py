import unittest
from tools.white_mesh_batch.wm01_direct_multi_pair_compose import history,fog_tokens,shape,resource_shape,summarize,safe_reason
class MultiPairCompose(unittest.TestCase):
    def test_history(self):history()
    def test_fog_symbols_lexical_only(self):
        q=fog_tokens("float4 unity_FogColor; unity_FogColor.x; float4 unity_FogParams; unrelated_unity_FogStart;")
        self.assertEqual(q["unity_FogColor"],"repeated")
        self.assertEqual(q["unity_FogParams"],"single")
        self.assertEqual(q["unity_FogStart"],"absent")
    def test_resource_names_types_not_descriptor_claim(self):
        a={"separate_images":[{"name":"_Authored","type":"texture2D","binding":1}]}
        b={"separate_images":[{"name":"_Authored","type":"texture2D","binding":2}]}
        self.assertEqual(resource_shape(a),resource_shape(b))
        b["separate_images"][0]["type"]="textureCube"
        self.assertNotEqual(resource_shape(a),resource_shape(b))
    def test_duplicate_interface_location_rejected(self):
        with self.assertRaises(ValueError):shape({"outputs":[{"location":0,"type":"vec4"}]*2},"outputs")
    def test_compile_only_not_resource_parity(self):
        q=summarize([{"accepted":True,"vertex_valid":True,"fragment_valid":True,"vertex_resource_names_types_exact":False}])
        self.assertEqual(q["counts"]["accepted"],1)
        self.assertEqual(q["counts"]["vertex_resource_names_types_exact"],0)
        self.assertEqual(safe_reason(ValueError("private name")),"ValueError")
