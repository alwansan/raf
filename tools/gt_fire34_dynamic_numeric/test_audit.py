import unittest
from tools.gt_fire34_dynamic_numeric.audit import external_rows,specialize,profile,access
from tools.gt_fire34_alpha_numeric.audit import type_info
from tools.gt_fire34_fragment_alpha_flow.flow import parse
FIXTURE="""
OpEntryPoint Fragment %30 "main" %10 %11 %12
OpName %10 "v0"
OpName %11 "stage_input.v1"
OpDecorate %10 Location 0
OpDecorate %11 Location 1
OpDecorate %12 Location 0
OpDecorate %13 DescriptorSet 0
OpDecorate %13 Binding 2
OpDecorate %17 ArrayStride 16
OpMemberDecorate %18 0 Offset 0
%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%3 = OpTypeVector %1 2
%4 = OpTypePointer Input %2
%5 = OpTypePointer Input %3
%6 = OpTypePointer Output %2
%7 = OpTypeInt 32 0
%14 = OpConstant %7 0
%15 = OpConstant %7 1
%16 = OpConstant %7 2
%17 = OpTypeArray %2 %16
%18 = OpTypeStruct %17
%8 = OpTypePointer Uniform %18
%9 = OpTypePointer Uniform %2
%10 = OpVariable %4 Input
%11 = OpVariable %5 Input
%12 = OpVariable %6 Output
%13 = OpVariable %8 Uniform
%30 = OpFunction %1 None %40
%31 = OpLoad %2 %10
%32 = OpLoad %3 %11
%33 = OpAccessChain %9 %13 %14 %15
%34 = OpLoad %2 %33
%35 = OpImageSampleImplicitLod %2 %36 %32
OpStore %12 %35
OpFunctionEnd
"""
EXPECTED={0:dict(category="COLOR",width=4),1:dict(category="TEXCOORD",width=2)}
class Dynamic(unittest.TestCase):
    def test_exact_register_offset(self):
        _,_,_,c,offset,b=external_rows(FIXTURE,EXPECTED)
        self.assertEqual((offset,b),(16,2))
        self.assertEqual(c,dict(uniform=1,sample=1,color=1,texcoord=1))
        with self.assertRaises(ValueError):external_rows(FIXTURE,EXPECTED,0)
    def test_dynamic_vs_literal(self):
        vals=profile((.5,.75,.25,1.),.25)
        d,c=specialize(FIXTURE,EXPECTED,16,vals,True)
        l,lc=specialize(FIXTURE,EXPECTED,16,vals,False)
        self.assertEqual(c,lc)
        self.assertIn("OpDecorate %gt_runtime_data Binding 4",d)
        self.assertIn("%35 = OpCopyObject %2 %gt_runtime_val",d)
        self.assertIn("%35 = OpCopyObject %2 %gt_runtime_literal",l)
        self.assertNotIn("OpImageSampleImplicitLod",d)
        self.assertNotIn("OpDecorate %gt_runtime_data",l)
    def test_static_access_rejection(self):
        for s in (FIXTURE.replace("ArrayStride 16","ArrayStride 8"),
                  FIXTURE.replace("%13 %14 %15","%13 %14 %31"),
                  FIXTURE.replace("%32 = OpLoad %3 %11","%32 = OpLoad %2 %10")):
            with self.assertRaises((ValueError,KeyError)):external_rows(s,EXPECTED,16)
    def test_duplicate_sample_and_unknown_load(self):
        with self.assertRaises(ValueError):external_rows(FIXTURE.replace("OpStore %12 %35","%37 = OpImageSampleImplicitLod %2 %36 %32\nOpStore %12 %35"),EXPECTED)
    def test_payload_profiles(self):
        a=profile((.5,.75,.25,1.),.25,.5)
        self.assertEqual(a[0],(.5,.75,.25,1.))
        self.assertEqual(a[1],(.25,.5,.75,.25))
        self.assertEqual(a[2],(1.,1.,1.,.5))
if __name__=="__main__":unittest.main()
