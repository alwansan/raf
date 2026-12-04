import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_fragment_coordinate import history,coordinate_edits,apply_edits
class MultiUnityFragmentCoordinate(unittest.TestCase):
    def test_history(self):history()
    def test_fragment_only_sample_and_load(self):
        parts=[["Texture2D<float4> T;","SamplerState S;"],"float4 gt_vs_main(){return T.SampleLevel(S,uv,0);}", "float4 gt_fs_main(){return T.SampleLevel(S,asfloat(uv),0)+T.Load(int3(uv,0));}"]
        edits,q=coordinate_edits(parts)
        self.assertEqual(q["fragment_sampling_calls"],1)
        self.assertEqual(q["fragment_load_calls"],1)
        self.assertEqual(q["coordinate_type_token_counts"],{"asfloat":1})
        text=apply_edits(parts,edits)
        self.assertIn(parts[1],text)
        self.assertIn("T.SampleLevel(S, (float2)(asfloat(uv)),0)",text)
        self.assertIn("T.Load(int3(uv,0))",text)
    def test_gather_array_coordinates(self):
        parts=[["Texture2DArray<float4> T;"],"float4 gt_vs_main(){}", "float4 gt_fs_main(){return T.GatherRed(S,foo(x,y));}"]
        edits,q=coordinate_edits(parts)
        self.assertEqual(q["coordinate_dimensions"],{"3":1})
        self.assertIn("T.GatherRed(S, (float3)(foo(x,y)))",apply_edits(parts,edits))
    def test_unknown_texture_not_guessed(self):
        edits,q=coordinate_edits([[],"void gt_vs_main(){}","void gt_fs_main(){T.Sample(S,uv);}"])
        self.assertEqual(edits,[]);self.assertEqual(q["unknown_texture_calls"],1)
    def test_comments_and_multiple_calls(self):
        parts=[["TextureCube<float4> T;"],"void gt_vs_main(){}", "void gt_fs_main(){/* T.Sample(S,ignored) */ T.Sample(S,a);T.SampleLevel(S,b,0);}"]
        edits,q=coordinate_edits(parts)
        self.assertEqual(q["fragment_sampling_calls"],2)
        text=apply_edits(parts,edits)
        self.assertIn("/* T.Sample(S,ignored) */",text)
        self.assertEqual(text.count("(float3)"),2)
