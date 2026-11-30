import unittest
from tools.gt_fire34_compiled_bundle.audit import route_modules,compare,census,NAMES
from tools.gt_fire34_dynamic_numeric.test_audit import FIXTURE
from tools.gt_fire34_compiled_bundle.numeric_compare import join_inputs,join_uniform,normalize_names,join_sample
from tools.gt_fire34_alpha_numeric.audit import parse
from tools.gt_fire34_compiled_bundle.parameter_join import selected_metadata,layout,uniform_identity,sample_identity
from tools.gt_fire34_compiled_bundle import calibration,interface_link
from tools.gt_fire34_dynamic_numeric.audit import external_rows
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
    def test_metadata_exact_route_and_blob(self):
        parsed=tree();p=parsed["m_SubShaders"][0]["m_Passes"][0]
        p["m_NameIndices"]=[["Color",0],["Block",1],["Tex",2]]
        p["progVertex"]["m_CommonParameters"]=dict(m_ConstantBufferBindings=[],m_ConstantBuffers=[],m_TextureParams=[])
        packet=selected_metadata(parsed,data(),"FEATURE",True,1)
        self.assertEqual(packet["ordinal"],1)
        self.assertEqual(layout(packet,{})["names"][0],"Color")
        with self.assertRaisesRegex(ValueError,"compiler_metadata_route"):selected_metadata(parsed,data(),"FEATURE",True,0)
    def test_stripped_uniform_exact_metadata_no_offset_guess(self):
        data=dict(names={0:"Color",1:"Block",2:"Wrong"},
                  common=dict(m_ConstantBufferBindings=[dict(m_Index=2,m_NameIndex=1)],
                              m_ConstantBuffers=[dict(m_NameIndex=1,m_Size=16,m_VectorParams=[dict(m_Index=0,m_NameIndex=0,m_Type=0,m_Dim=4,m_ArraySize=0)],m_MatrixParams=[],m_StructParams=[])],
                              m_TextureParams=[]),variant=dict(groups=[],resources=[]))
        asm=FIXTURE.replace("%18 = OpTypeStruct %17","%18 = OpTypeStruct %2").replace("%13 %14 %15","%13 %14")
        defs,rows,names,_,_,_=parse(asm);out={}
        self.assertEqual(join_uniform(defs,rows,names,dict(uniform="Color"),out,lambda:data),0)
        self.assertTrue(out["compiler_uniform_serialized_member_joined"])
        for binding,offset,name in ((3,0,"Color"),(2,16,"Color"),(2,0,"Wrong")):
            with self.assertRaisesRegex(ValueError,"compiler_metadata_uniform_"):uniform_identity(data,binding,offset,name,{})
        data["variant"]["resources"]=[dict(name="Wrong",kind=1,index=2)]
        with self.assertRaisesRegex(ValueError,"compiler_metadata_uniform_binding"):uniform_identity(data,2,0,"Color",{})
    def test_serialized_sample_exact_association(self):
        data=dict(names={0:"Tex"},common=dict(m_TextureParams=[dict(m_Index=7,m_NameIndex=0,m_SamplerIndex=8)]),variant=dict(resources=[]))
        out={};sample_identity(data,7,8,"Tex","samplerTex",out);self.assertTrue(out["compiler_sample_serialized_pair_joined"])
        for t,s in ((6,8),(7,9)):
            with self.assertRaisesRegex(ValueError,"compiler_metadata_(texture|sampler)_binding"):sample_identity(data,t,s,"Tex","samplerTex",{})
    def test_full_coordinate_not_binding_only(self):
        views=((8,16,4),(16,16,4))
        self.assertTrue(calibration.exact_coordinate(0x30007,(3,7),views))
        self.assertFalse(calibration.exact_coordinate(0x30007,(0,7),views))
        self.assertFalse(calibration.exact_coordinate(0x30107,(3,7),views))
    def test_nonzero_set_only_after_explicit_diagnostic_admission(self):
        expected={0:dict(category="COLOR",width=4),1:dict(category="TEXCOORD",width=2)}
        asm=FIXTURE.replace("DescriptorSet 0","DescriptorSet 3")
        with self.assertRaisesRegex(ValueError,"uniform_descriptor_set"):external_rows(asm,expected)
        self.assertEqual(external_rows(asm,expected,uniform_set=3)[4],16)
    def test_calibration_negative_sample_pair(self):
        v=(8,16,4);meta=dict(groups={"F":dict(members={"_GTCalF2":0,"_GTCalF4":16})},buffers={"F":0x30007},textures={})
        slots=[dict(kind="ubos",set=3,binding=7,members=[dict(type="vec2",offset=0),dict(type="vec4",offset=16)])]
        pairs=set()
        for i,(name,typ) in enumerate(calibration.TEXTURES.items()):
            b=2*i+8;s=b+1;meta["textures"][name]=(0x30000+b,0x30000+s)
            slots.extend([dict(kind="separate_images",set=3,binding=b,type=typ,array=()),dict(kind="separate_samplers",set=3,binding=s,type="sampler",array=())])
            pairs.add(((3,b),(3,s)))
        self.assertTrue(calibration.match((meta,slots,pairs,"fs"),v))
        self.assertFalse(calibration.match((meta,slots,set(),"fs"),v))
        self.assertFalse(calibration.match((meta,slots,pairs,"fs"),(8,8,4)))
    def test_interface_identity_not_location(self):
        row=lambda name,loc,width:dict(name=name,semantic=None,location=loc,component=0,width=width,kind="float",interp=())
        a=[row("out.var.TEXCOORD2",1,2),row("out.var.TEXCOORD3",0,2)]
        self.assertEqual(interface_link.identify(a,"o0","TEXCOORD2","Output")["location"],1)
        self.assertIsNone(interface_link.identify(a,"o0","TEXCOORD0","Output"))
        f=row("in.var.TEXCOORD2",0,2)
        self.assertNotEqual(interface_link.coords(a[0]),interface_link.coords(f))
        self.assertEqual(interface_link.coords(a[1]),interface_link.coords(f))
    def test_interface_conflicting_semantic(self):
        r=dict(name="stage_input.v0",semantic="TEXCOORD1")
        with self.assertRaisesRegex(ValueError,"serialized_link_identity_conflict"):
            interface_link.identify([r],"v0","TEXCOORD2","Input")
    def test_interface_ambiguous_name(self):
        r=dict(name="out.var.TEXCOORD2",semantic=None)
        with self.assertRaisesRegex(ValueError,"serialized_link_identity_conflict"):
            interface_link.identify([r,r],"o0","TEXCOORD2","Output")
if __name__=="__main__":unittest.main()
