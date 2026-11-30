import unittest
from collections import Counter
from tools.gt_fire34_fragment_alpha_flow.flow import analyze,FlowError
from tools.gt_fire34_fragment_alpha_flow.audit import compare_flows
# Source-free authored text fixture for the bounded SSA walker. Runtime modules
# are additionally assembled/optimized and spirv-val checked by the workflow.
BASE="""OpEntryPoint Fragment %100 "main" %30
OpName %20 "AUTH_T"
OpName %21 "AUTH_S"
OpDecorate %30 Location 0
%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%3 = OpTypeVector %1 2
%4 = OpTypeBool
%5 = OpTypeImage %1 2D 0 0 0 1 Unknown
%6 = OpTypeSampler
%7 = OpTypeSampledImage %5
%8 = OpTypePointer UniformConstant %5
%9 = OpTypePointer UniformConstant %6
%10 = OpTypePointer Output %2
%11 = OpTypeVoid
%12 = OpTypeFunction %11
%20 = OpVariable %8 UniformConstant
%21 = OpVariable %9 UniformConstant
%30 = OpVariable %10 Output
%31 = OpConstant %1 0
%32 = OpConstantComposite %3 %31 %31
%100 = OpFunction %11 None %12
%101 = OpLabel
%40 = OpLoad %5 %20
%41 = OpLoad %6 %21
%42 = OpSampledImage %7 %40 %41
%43 = OpImageSampleImplicitLod %2 %42 %32
"""
PAIR=("AUTH_T","AUTH_S")
def fixture(code):return BASE+code+"\nOpReturn\nOpFunctionEnd\n"
def run(code):return analyze(fixture(code),Counter({PAIR:1}),PAIR)
class FlowTests(unittest.TestCase):
    def test_sample_lanes(self):
        a=run("OpStore %30 %43")
        self.assertTrue(a["target_alpha_reaches_output_alpha"])
        self.assertEqual(a["target_alpha_reaches_output_rgb_channels"],0)
        self.assertFalse(a["target_rgb_reaches_output_alpha"])
        self.assertEqual(a["target_rgb_reaches_output_rgb_channels"],3)
    def test_alpha_swizzle_to_rgb_and_not_alpha(self):
        a=run("%44 = OpVectorShuffle %2 %43 %43 3 3 3 0\nOpStore %30 %44")
        self.assertFalse(a["target_alpha_reaches_output_alpha"])
        self.assertEqual(a["target_alpha_reaches_output_rgb_channels"],3)
        self.assertTrue(a["target_rgb_reaches_output_alpha"])
    def test_alpha_control_and_scalar_multiply(self):
        a=run("%44 = OpCompositeExtract %1 %43 3\n%45 = OpVectorTimesScalar %2 %43 %44\n"
              "%46 = OpFOrdGreaterThan %4 %44 %31\nOpBranchConditional %46 %102 %103\nOpStore %30 %45")
        self.assertTrue(a["target_alpha_reaches_control_condition"])
        self.assertEqual(a["target_alpha_reaches_output_rgb_channels"],3)
    def test_wrong_pair_and_unsupported_producer_fail_closed(self):
        with self.assertRaisesRegex(FlowError,"^sample_pair_population_drift$"):
            analyze(fixture("OpStore %30 %43"),Counter({("OTHER","AUTH_S"):1}),("OTHER","AUTH_S"))
        with self.assertRaisesRegex(FlowError,"^unsupported_value_producer$"):
            run("%44 = OpUndef %2\nOpStore %30 %44")
    def test_flow_compare_not_vacuous(self):
        a=run("OpStore %30 %43")
        b=run("%44 = OpVectorShuffle %2 %43 %43 3 3 3 0\nOpStore %30 %44")
        self.assertTrue(compare_flows(a,a))
        self.assertFalse(compare_flows(a,b))
    def test_memory_and_cycle_fail_closed(self):
        with self.assertRaisesRegex(FlowError,"^unresolved_mutable_load$"):
            run("%50 = OpVariable %10 Function\n%44 = OpLoad %2 %50\nOpStore %30 %44")
        with self.assertRaisesRegex(FlowError,"^cyclic_or_deep_ssa$"):
            run("%44 = OpPhi %2 %44 %101 %43 %102\nOpStore %30 %44")

# Private authored component pointer fixture; no original names/bytes.
COMPONENTS="""%60 = OpTypeInt 32 0
%61 = OpConstant %60 0
%62 = OpConstant %60 1
%63 = OpConstant %60 2
%64 = OpConstant %60 3
%65 = OpTypePointer Output %1
%70 = OpAccessChain %65 %30 %61
%71 = OpAccessChain %65 %30 %62
%72 = OpAccessChain %65 %30 %63
%73 = OpAccessChain %65 %30 %64
%80 = OpCompositeExtract %1 %43 0
%81 = OpCompositeExtract %1 %43 1
%82 = OpCompositeExtract %1 %43 2
%83 = OpCompositeExtract %1 %43 3
"""
def components(body):
    return COMPONENTS+body
class OutputStoreTests(unittest.TestCase):
    def test_component_writes_same_lanes_as_whole_vector(self):
        shape={};masks=[]
        a=analyze(fixture(components("OpStore %70 %80\nOpStore %71 %81\nOpStore %72 %82\nOpStore %73 %83")),
                  Counter({PAIR:1}),PAIR,shape=shape,private_masks=masks)
        self.assertEqual(masks,[1,2,4,8])
        self.assertTrue(compare_flows(a,run("OpStore %30 %43")))
        self.assertEqual(shape["component_color_stores"],4)
        self.assertEqual(shape["covered_color_channels"],4)
    def test_union_overwritten_lane_is_structural_not_final_value(self):
        masks=[]
        a=analyze(fixture(components("OpStore %30 %43\nOpStore %70 %83")),
                  Counter({PAIR:1}),PAIR,private_masks=masks)
        self.assertEqual(masks,[9,2,4,8])
        self.assertEqual(a["target_alpha_reaches_output_rgb_channels"],1)
    def test_missing_lane_not_inferred(self):
        shape={}
        with self.assertRaisesRegex(FlowError,"^color_store_rgba_incomplete$"):
            analyze(fixture(components("OpStore %70 %80\nOpStore %71 %81\nOpStore %72 %82")),
                    Counter({PAIR:1}),PAIR,shape=shape)
        self.assertEqual(shape["covered_color_channels"],3)
    def test_dynamic_index_rejected(self):
        with self.assertRaisesRegex(FlowError,"^color_store_dynamic_component$"):
            run(components("%90 = OpConvertFToU %60 %83\n%91 = OpAccessChain %65 %30 %90\nOpStore %91 %83"))
    def test_split_declared_component_outputs(self):
        text=fixture("OpStore %30 %43").replace("%30\n","%30 %35\n",1)
        text=text.replace("OpDecorate %30 Location 0","OpDecorate %30 Location 0\nOpDecorate %35 Location 0\nOpDecorate %35 Component 3")
        text=text.replace("%10 = OpTypePointer Output %2",
            "%90 = OpTypeVector %1 3\n%10 = OpTypePointer Output %90\n%91 = OpTypePointer Output %1")
        text=text.replace("%30 = OpVariable %10 Output","%30 = OpVariable %10 Output\n%35 = OpVariable %91 Output")
        text=text.replace("OpStore %30 %43","%92 = OpVectorShuffle %90 %43 %43 0 1 2\n%93 = OpCompositeExtract %1 %43 3\nOpStore %30 %92\nOpStore %35 %93")
        m=[]
        r=analyze(text,Counter({PAIR:1}),PAIR,private_masks=m)
        self.assertEqual(m,[1,2,4,8]);self.assertEqual(r["output_store_shape"]["location_zero_variables"],2)
        with self.assertRaisesRegex(FlowError,"^color_output_component_overlap$"):
            analyze(text.replace("OpDecorate %35 Component 3","OpDecorate %35 Component 2"),Counter({PAIR:1}),PAIR)
    def test_auxiliary_store_kept_separate(self):
        text=fixture("%93 = OpCompositeExtract %1 %43 3\nOpStore %30 %43\nOpStore %35 %93")
        text=text.replace("%30\n","%30 %35\n",1)
        text=text.replace("OpDecorate %30 Location 0","OpDecorate %30 Location 0\nOpDecorate %35 BuiltIn FragDepth")
        text=text.replace("%10 = OpTypePointer Output %2","%10 = OpTypePointer Output %2\n%91 = OpTypePointer Output %1")
        text=text.replace("%30 = OpVariable %10 Output","%30 = OpVariable %10 Output\n%35 = OpVariable %91 Output")
        r=analyze(text,Counter({PAIR:1}),PAIR)
        self.assertEqual(r["output_store_shape"]["auxiliary_output_stores"],1)
        self.assertTrue(r["target_alpha_reaches_auxiliary_output"])
        self.assertFalse(compare_flows(r,run("OpStore %30 %43")))
