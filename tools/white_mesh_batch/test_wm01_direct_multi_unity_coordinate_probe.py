import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_coordinate_probe import history,diagnostic_class,cast_coordinates
class MultiUnityCoordinateProbe(unittest.TestCase):
    def test_history(self):history()
    def test_public_diagnostic_classes(self):
        self.assertEqual(diagnostic_class("Expected Coordinate to be float scalar or vector"),"image_coordinate_not_float")
        self.assertEqual(diagnostic_class("Expected input to be float scalar or vector"),"conversion_input_not_float")
        self.assertEqual(diagnostic_class("private error"),"other")
    def test_vertex_only_nested_arguments(self):
        text="Texture2D<float4> T;\nvoid gt_vs_spirv_cross_main(){float4 p=T.SampleLevel(S,foo(x,y).xy,0);}\nvoid gt_fs_spirv_cross_main(){float4 p=T.SampleLevel(S,uv,0);}"
        out,q=cast_coordinates(text)
        self.assertEqual(q["casts"],1)
        self.assertIn("T.SampleLevel(S, (float2)(foo(x,y).xy),0)",out)
        self.assertIn("gt_fs_spirv_cross_main(){float4 p=T.SampleLevel(S,uv,0);}",out)
    def test_dimension_and_comment(self):
        text="TextureCubeArray<float4> T; void gt_vs_spirv_cross_main(){// T.Sample(S,wrong)\nT.SampleLevel(S,uv,0);}"
        out,q=cast_coordinates(text)
        self.assertEqual(q["casts"],1);self.assertIn("(float4)(uv)",out)
        self.assertIn("// T.Sample(S,wrong)",out)
    def test_unknown_not_guessed(self):
        text="void gt_vs_spirv_cross_main(){T.SampleLevel(S,uv,0);}"
        out,q=cast_coordinates(text)
        self.assertEqual(text,out);self.assertEqual(q["unknown_texture_calls"],1)
