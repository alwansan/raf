import unittest
from tools.gt_fire34_compiled_bundle.audit import route_modules,compare,census,NAMES
from tools.gt_fire34_dynamic_numeric.test_audit import FIXTURE
from tools.gt_fire34_compiled_bundle.numeric_compare import join_inputs,join_uniform,normalize_names,join_sample
from tools.gt_fire34_alpha_numeric.audit import parse
def module(model,id):return dict(model=model,raw=id,canonical=id,counts={})
def tree():
    rows=[dict(m_KeywordIndices=[],m_BlobIndex=0),dict(m_KeywordIndices=[0],m_BlobIndex=1)]
    return dict(m_KeywordNames=["FEATURE"],m_SubShaders=[dict(m_Passes=[dict(m_Type=0,progVertex=dict(m_SubPrograms=rows),progFragment=dict(m_SubPrograms=[]))])])
def data():return [(None,[module(0,"v0"),module(4,"f0")]),(None,[module(0,"v1"),module(4,"f1")])]
class Bundle(unittest.TestCase):
    def test_combined_routes(self):
        x,n,c=route_modules(tree(),data(),"FEATURE",lambda x:x)
        self.assertEqual((len(x),n,c),(4,2,True))
    def test_missing_or_ambiguous_stage(self):
        a=data();a[1][1].pop()
        with self.assertRaisesRegex(ValueError,"missing_or_ambiguous_stage"):route_modules(tree(),a,"FEATURE",lambda x:x)
        a=data();a[1][1].append(module(4,"other"))
        with self.assertRaisesRegex(ValueError,"missing_or_ambiguous_stage"):route_modules(tree(),a,"FEATURE",lambda x:x)
    def test_aba_and_other_route(self):
        a,_,_=route_modules(tree(),data(),"FEATURE",lambda x:x)
        v={k:dict(a) for k in NAMES};v["fixed_reemit"][(True,4)]=module(4,"b")
        q=compare(v,True);self.assertTrue(q["canonical_aba_all_routes_and_stages"])
        self.assertTrue(q["alternate_fragment_canonical_parity"]);self.assertFalse(q["saved_reemit_fragment_canonical_equal"])
        v["fixed_restored"][(True,4)]=module(4,"c")
        self.assertFalse(compare(v,True)["canonical_aba_all_routes_and_stages"])
    def test_load_census(self):
        q=census(FIXTURE);self.assertEqual(q["uniform_loads"],1)
        self.assertEqual(q["sample_operations"],1);self.assertEqual(q["input_loads"],2)
    def test_explicit_compiler_input_join_not_location_guess(self):
        ref=dict(interfaces=[dict(register=0,category="COLOR",width=4,field="v0",generated_semantic="TEXCOORD3"),
                             dict(register=1,category="TEXCOORD",width=2,field="v1",generated_semantic="TEXCOORD5")])
        asm=FIXTURE.replace('"v0"','"vs_TEXCOORD3"').replace('"stage_input.v1"','"in.var.TEXCOORD5"')
        defs,rows,names,aliases=join_inputs(asm,ref,{})
        self.assertEqual(aliases,{"%10":"v0","%11":"v1"})
        patched=normalize_names(asm,rows,names,aliases)
        self.assertIn('OpName %10 "v0"',patched)
        with self.assertRaisesRegex(ValueError,"compiler_input_identity"):join_inputs(asm.replace('"vs_TEXCOORD3"','"unknown"'),ref,{})
    def test_uniform_member_name_and_layout(self):
        asm=FIXTURE.replace("OpDecorate %10 Location 0",'OpMemberName %18 0 "Color"\nOpDecorate %10 Location 0')
        asm=asm.replace("%18 = OpTypeStruct %17","%18 = OpTypeStruct %2").replace("%13 %14 %15","%13 %14")
        defs,rows,names,_,_,_=parse(asm)
        self.assertEqual(join_uniform(defs,rows,names,dict(uniform="Color"),{}),0)
        with self.assertRaisesRegex(ValueError,"compiler_uniform_identity"):join_uniform(defs,rows,names,dict(uniform="Wrong"),{})
    def test_sample_identity_rejects_unproved_resource(self):
        defs={"%1":("OpSampledImage",("%2","%3","%4")),
              "%3":("OpLoad",("%5","%7")),"%4":("OpLoad",("%6","%8")),
              "%7":("OpVariable",("%9","UniformConstant")),"%8":("OpVariable",("%9","UniformConstant"))}
        rows=[("%10","OpImageSampleImplicitLod",("%11","%1","%12"))]
        names={"%7":"Tex","%8":"samplerTex"}
        join_sample(defs,rows,names,dict(texture="Tex",sampler="samplerTex"),{})
        with self.assertRaisesRegex(ValueError,"compiler_sample_identity"):join_sample(defs,rows,names,dict(texture="Tex",sampler="Other"),{})
if __name__=="__main__":unittest.main()
