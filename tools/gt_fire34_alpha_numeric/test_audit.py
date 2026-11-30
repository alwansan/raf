import unittest
from tools.gt_fire34_alpha_numeric.audit import specialize,scalar_literal,ptr_root
FIXTURE="""
OpEntryPoint Fragment %30 "main" %10 %11 %12
OpName %10 "v0"
OpName %11 "stage_input.v1"
OpDecorate %10 Location 0
OpDecorate %11 Location 1
OpDecorate %12 Location 0
%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%3 = OpTypeVector %1 2
%4 = OpTypePointer Input %2
%5 = OpTypePointer Input %3
%6 = OpTypePointer Output %2
%7 = OpTypeInt 32 0
%8 = OpTypePointer Uniform %7
%10 = OpVariable %4 Input
%11 = OpVariable %5 Input
%12 = OpVariable %6 Output
%13 = OpVariable %8 Uniform
%30 = OpFunction %1 None %40
%31 = OpLoad %2 %10
%32 = OpLoad %3 %11
%33 = OpLoad %7 %13
%34 = OpImageSampleImplicitLod %2 %35 %32
OpStore %12 %34
OpFunctionEnd
"""
EXPECTED={0:dict(category="COLOR",width=4),1:dict(category="TEXCOORD",width=2)}
class Numeric(unittest.TestCase):
    def test_controlled_replacements(self):
        s,q=specialize(FIXTURE,EXPECTED,.5,1.)
        self.assertEqual(q,dict(sample_replacements=1,input_load_replacements=2,uniform_load_replacements=1))
        self.assertIn("OpConstant %7 1065353216",s)
        self.assertIn("%34 = OpCopyObject %2",s)
        self.assertIn("OpStore %12 %34",s)
        self.assertLess(s.index("OpConstant"),s.index("OpFunction"))
    def test_zero_and_one_distinct(self):
        a,_=specialize(FIXTURE,EXPECTED,0.,0.)
        b,_=specialize(FIXTURE,EXPECTED,1.,0.)
        self.assertNotEqual(a,b)
    def test_reject_unmapped_and_bad_sample(self):
        for text in (FIXTURE.replace('"v0"','"guess"'),FIXTURE.replace("v1","v0"),
                     FIXTURE.replace("OpImageSampleImplicitLod","OpImageFetch"),
                     FIXTURE.replace("OpStore %12 %34","%36 = OpImageSampleImplicitLod %2 %35 %32\nOpStore %12 %34")):
            with self.assertRaises(ValueError):specialize(text,EXPECTED,.5,0.)
    def test_pointer_and_bit_pattern(self):
        self.assertEqual(ptr_root({"%1":("OpVariable",("%2","Uniform")),"%3":("OpAccessChain",("%2","%1","%4"))},"%3"),("%1","Uniform"))
        self.assertEqual(scalar_literal("uint",1.),"1065353216")
        self.assertEqual(scalar_literal("int",-1.),"-1082130432")
        with self.assertRaises(ValueError):ptr_root({"%1":("OpAccessChain",("%2","%1","%3"))},"%1")
if __name__=="__main__":unittest.main()
