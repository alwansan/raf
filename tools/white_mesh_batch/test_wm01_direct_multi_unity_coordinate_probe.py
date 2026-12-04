import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_coordinate_probe import history,scanner_history,diagnostic_class,cast_coordinates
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

    def test_actual_failed_scanner_receipt(self):scanner_history()
    def test_stage_wrapper_calls_generated_vert_main(self):
        text="Texture2D<float4> T;\nvoid vert_main(){float4 p=T.SampleLevel(S,uv,0);float a=abs(p.x);}\nvoid frag_main(){T.SampleLevel(S,uv,0);}\ngt_vs_SPIRV_Cross_Output gt_vs_main(gt_vs_SPIRV_Cross_Input input){vert_main();return output;}"
        out,q=cast_coordinates(text)
        self.assertEqual(q["vertex_function_count"],2)
        self.assertEqual(q["vertex_intrinsic_counts"],{"abs":1})
        self.assertEqual(q["casts"],1);self.assertIn("T.SampleLevel(S, (float2)(uv),0)",out)
        self.assertIn("void frag_main(){T.SampleLevel(S,uv,0);}",out)
    def test_entry_only_no_sampling(self):
        text="gt_vs_SPIRV_Cross_Output gt_vs_main(gt_vs_SPIRV_Cross_Input input){int a=asint(x);return output;}"
        out,q=cast_coordinates(text)
        self.assertEqual(text,out);self.assertTrue(q["vertex_body_recognized"]);self.assertEqual(q["vertex_intrinsic_counts"],{"asint":1})
    def test_uncalled_helper_not_scanned(self):
        text="Texture2D<float4> T; void vert_main(){T.SampleLevel(S,uv,0);} gt_vs_SPIRV_Cross_Output gt_vs_main(gt_vs_SPIRV_Cross_Input input){return output;}"
        out,q=cast_coordinates(text)
        self.assertEqual(text,out);self.assertEqual(q["casts"],0)
    def test_fixed_type_classification(self):
        self.assertEqual(diagnostic_class("Expected Operand Type to be float scalar or vector"),"operand_type_not_float")
        self.assertEqual(diagnostic_class("Expected _PrivateID to be float scalar or vector"),"unclassified_float_type_expectation")
