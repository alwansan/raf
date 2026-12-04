import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_one_stage import history,vertex_stub,variants,FRAGMENT_STUB,compare_retained
class MultiUnityOneStage(unittest.TestCase):
    def test_history(self):history()
    def test_original_output_struct_unchanged(self):
        output="struct gt_vs_SPIRV_Cross_Output { float4 pos : SV_Position; [[vk::location(3)]] float2 uv : TEXCOORD3; };"
        stub=vertex_stub(output+"\nprivate_vertex_code")
        self.assertTrue(stub.startswith(output))
        self.assertIn("result.pos=float4",stub)
        self.assertNotIn("private_vertex_code",stub)
    def test_reject_missing_position(self):
        with self.assertRaises(ValueError):vertex_stub("struct gt_vs_SPIRV_Cross_Output { float2 uv:TEXCOORD0; };")
    def test_two_variants_retain_exact_other_stage(self):
        v="struct gt_vs_SPIRV_Cross_Output { float4 pos:SV_POSITION; };\ngt_vs_SPIRV_Cross_Output gt_vs_main(){return originalVertex;}"
        f="float4 gt_fs_main():SV_Target{return originalFragment;}"
        parts=[["Texture2D<float4> T;"],v,f]
        vs=variants(parts,"0");fs=variants(parts,"4")
        self.assertIn(v,vs);self.assertIn(FRAGMENT_STUB,vs);self.assertNotIn(f,vs)
        self.assertIn(f,fs);self.assertNotIn("originalVertex",fs)
    def test_retained_comparison_does_not_require_stub_parity(self):
        r={"inputs":{"3":"vec2"},"outputs":{},"resources":[]}
        q=compare_retained({"4":r},{"4":[r]},"4")
        self.assertTrue(q["retained_inputs_exact"]);self.assertTrue(q["retained_outputs_exact"])
        self.assertFalse(q["retained_runtime_equivalence_verified"])
