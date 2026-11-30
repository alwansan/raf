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
