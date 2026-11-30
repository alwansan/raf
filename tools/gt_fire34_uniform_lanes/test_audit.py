import unittest
from tools.gt_fire34_uniform_lanes.audit import direct_register,raw_register,call_spans,instrument,source_lanes,evaluate,NAMES,STIM
from tools.gt_fire34_fragment_inputs.audit import MARKERS
SPV="""OpDecorate %10 DescriptorSet 0
OpDecorate %10 Binding 2
OpDecorate %4 ArrayStride 16
OpMemberDecorate %5 0 Offset 0
%1 = OpTypeFloat 32
%2 = OpTypeVector %1 4
%3 = OpTypeInt 32 0
%11 = OpConstant %3 0
%12 = OpConstant %3 1
%13 = OpConstant %3 2
%4 = OpTypeArray %2 %13
%5 = OpTypeStruct %4
%6 = OpTypePointer Uniform %5
%7 = OpTypePointer Uniform %2
%10 = OpVariable %6 Uniform
%20 = OpAccessChain %7 %10 %11 %12
%21 = OpLoad %2 %20
"""
RAW="cbuffer cb0 : register(b2) { float4 cb0_0_m0[2] : packoffset(c0); }; float4 z(){return cb0_0_m0[1u];}"
BUFFER=dict(translated_binding=2,source_slot=0,variant_size_bytes=32,members=[dict(name="col",index=16,type=0,rows=1,columns=4,matrix=False,array_size=0)],structs=[])
NAMED="""float4 raft921_cb0_read(uint index) { return float4(0,0,0,0); }
struct SPIRV_Cross_Input { float4 v0 : TEXCOORD0; };
struct SPIRV_Cross_Output { float4 color : SV_Target0; };
static float4 v;
void frag_main(){v=raft921_cb0_read(1u);}
SPIRV_Cross_Output main(SPIRV_Cross_Input stage_input) {
    frag_main(); SPIRV_Cross_Output stage_output;
    stage_output.color = v; return stage_output;
}
"""
def frame(color=None):
    b=[0.,0.,0.,.375]*1024;g=[.5,.5,.5,.375]*1024;c=b[:];c[0]=.5
    if color is not None:b[:4]=color;g[:4]=color
    return dict(black=b,gray=g,repeat=b[:],control=c)
def trial():
    lanes=[dict(index=i,kind="saved_color",name="col",component=i,expected=.5) for i in range(4)]
    m=dict(runId="fixture",baselineSha="fixture",active=False,lanes=lanes,arms=[dict(name=x,sha="fixture") for x in NAMES])
    a={"baseline":frame(),"rollback":frame(),"route-white":frame(list(MARKERS[False]))}
    for stim in STIM:
        for name in NAMES:
            if name=="route":continue
            value=[.25,.5,.75,0.]
            if name=="register":value=[.5,.5,.5,0.]
            elif name=="sample":value=[.25,.5,.75,.5]
            elif name in ("source_values","all_one","lane3_one"):value=[.25,.5,.75,.5]
            a[name+"-"+stim]=frame(value)
    p=[dict(index=i,available=True,raw=.5,linear=.5) for i in range(4)]
    return m,a,{x:[r.copy() for r in p] for x in ("baseline","register","rollback")}
class UniformLanes(unittest.TestCase):
    def test_direct_register_layout(self):
        self.assertEqual(direct_register(SPV),(2,1))
        with self.assertRaises(ValueError):direct_register(SPV.replace("ArrayStride 16","ArrayStride 8"))
        with self.assertRaises(ValueError):direct_register(SPV+"%22 = OpLoad %2 %20\n")
    def test_exact_raw_register(self):
        slot,lanes,n=raw_register(RAW,2,1,[BUFFER])
        self.assertEqual((slot,n),(0,1));self.assertEqual([x["row"] for x in lanes],[0,1,2,3])
        with self.assertRaises(ValueError):raw_register(RAW.replace("[1u]","[0u]"),2,1,[BUFFER])
    def test_named_call_and_reversible_edit(self):
        self.assertEqual(len(call_spans(NAMED,0,1)),1)
        self.assertIn("x.w = 1.0;",instrument(NAMED,0,1,"lane3_one",[]))
        self.assertIn("stage_output.color = GT_Fire34_Diag_Value;",instrument(NAMED,0,1,"register",[]))
        with self.assertRaises(ValueError):call_spans(NAMED.replace("(1u)","(0u)"),0,1)
    def test_source_lane_mapping(self):
        _,lanes,_=raw_register(RAW,2,1,[BUFFER])
        mat=dict(m_SavedProperties=dict(m_Floats=[["f",.25]],m_Colors=[["col",dict(r=.5,g=.25,b=.75,a=1.)]]),m_ShaderKeywords="")
        props=[dict(name="col",type=0),dict(name="f",type=2),dict(name="tex",type=4)]
        rows=source_lanes(lanes,mat,props,"KW","tex",(1.,1.,0.,0.))
        self.assertEqual([r["expected"] for r in rows],[.5,.25,.75,1.])
        self.assertTrue(all(r["kind"]=="saved_color" for r in rows))
        self.assertIn("x.w = 1.0;",instrument(NAMED,0,1,"source_values",rows))
    def test_actual_metrics(self):
        m,a,p=trial();q=evaluate(m,a,p)
        self.assertEqual(q["lane_comparison_counts"]["source_raw_gpu_matching_lanes"],3)
        self.assertEqual(q["lane_comparison_counts"]["gpu_neither_getter_matching_lanes"],1)
        self.assertEqual(q["stimuli"]["white"]["counterfactuals"]["lane3_one"]["positive_alpha"],1)
    def test_fail_closed_readback_and_register(self):
        m,a,p=trial();p["rollback"][0]["raw"]=.25
        with self.assertRaisesRegex(ValueError,"uniform_property_readback_drift"):evaluate(m,a,p)
        m,a,p=trial();a["register-uv"]=frame([0.,.5,.5,0.])
        with self.assertRaisesRegex(ValueError,"uniform_register_stimulus_drift"):evaluate(m,a,p)
    def test_passthrough_and_rollback_required(self):
        m,a,p=trial();a["passthrough-white"]=frame([.25,.5,.75,.5])
        with self.assertRaisesRegex(ValueError,"passthrough_pixel_drift"):evaluate(m,a,p)
        m,a,p=trial();a["rollback"]=frame([.1,.1,.1,.375])
        with self.assertRaisesRegex(ValueError,"rollback_drift"):evaluate(m,a,p)
if __name__=="__main__":unittest.main()
