import unittest,struct
from tools.gt_fire34_uniform_read.audit import dynamic_expressions,replace_read,bit_probe,decode_probe,bits,fixed_delta,evaluate,NAMES,STIM
from tools.gt_fire34_fragment_inputs.audit import MARKERS
SRC="""cbuffer C : register(b2) { float4 col : packoffset(c1.x); };
float4 raft921_cb0_read(uint index) {
switch (index) {
case 0: return float4(0,0,0,0);
case 1: return float4(col.x, col.y, col.z, col.w);
default: return float4(0,0,0,0);
}
}
struct SPIRV_Cross_Input { float4 v0 : TEXCOORD0; };
struct SPIRV_Cross_Output { float4 color : SV_Target0; };
static float4 v;
void frag_main(){v=raft921_cb0_read(1u);}
SPIRV_Cross_Output main(SPIRV_Cross_Input stage_input) {
    frag_main(); SPIRV_Cross_Output stage_output;
    stage_output.color = v; return stage_output;
}
"""
LANES=[dict(index=i,kind="saved_color",name="col",component=i,expected=1.) for i in range(4)]
def encoded(v,alpha=0.):
    b=bits(v)
    return [alpha,float(b&65535),float(b>>16),1.]
def frame(color=None,fixed=False):
    b=[0.,0.,0.,.375]*1024;g=[.5,.5,.5,.375]*1024;c=b[:];c[0]=.5
    if color is not None:
        b[:4]=color
        g[:4]=[x+.5 for x in color[:3]]+[.375] if fixed else color
    return dict(black=b,gray=g,repeat=b[:],control=c)
def trial():
    m=dict(runId="fixture",baselineSha="fixture",active=False,lanes=LANES,arms=[dict(name=x,sha="fixture") for x in NAMES])
    a={"baseline":frame(),"rollback":frame(),"route-white":frame(list(MARKERS[False]))}
    for s in STIM:
        for n in NAMES:
            if n=="route":continue
            if n.startswith("bits"):a[n+"-"+s]=frame(encoded(1.))
            elif n=="fixed_corrected":a[n+"-"+s]=frame()
            elif n.startswith("fixed_"):a[n+"-"+s]=frame([.125,.25,.375,.375],fixed=True)
            elif n=="neutral_original":a[n+"-"+s]=frame([.25,.5,.75,0.])
            else:a[n+"-"+s]=frame([.25,.5,.75,.5])
    p=[dict(index=i,available=True,raw=1.,linear=1.,rawBits=bits(1.),linearBits=bits(1.)) for i in range(4)]
    return m,a,{x:[r.copy() for r in p] for x in ("baseline","bits0","rollback")}
class UniformRead(unittest.TestCase):
    def test_source_dynamic_case(self):
        expr,name=dynamic_expressions(SRC,0,1,LANES)
        self.assertEqual(name,"col")
        self.assertIn("(float4(col.x, col.y, col.z, col.w))",replace_read(SRC,0,1,expr))
        self.assertIn("v=(col);",replace_read(SRC,0,1,name))
    def test_wrong_source_case_or_layout(self):
        for s in (SRC.replace("col.w);","col.z);"),SRC.replace("c1.x","c0.x")):
            with self.assertRaises(ValueError):dynamic_expressions(s,0,1,LANES)
        with self.assertRaises(ValueError):replace_read(SRC.replace("(1u)","(0u)"),0,1,"col")
    def test_bit_probe_preserves_alpha(self):
        x=bit_probe(SRC,0,1,LANES,3)
        self.assertIn("float4(stage_output.color.a, float(asuint(GT_Fire34_Diag_Value.w) & 65535u)",x)
        self.assertIn(">> 16u",x)
    def test_bits_not_tolerance(self):
        v=struct.unpack("<f",struct.pack("<I",bits(1.)-1))[0]
        word,q=decode_probe({0:encoded(v)},{0:[.25,.5,.75,0.]},LANES[0],bits(1.))
        self.assertEqual(word,bits(1.)-1);self.assertEqual(q["exact_source_bit_pixels"],0)
        self.assertEqual(q["approx_source_value_pixels"],1)
    def test_probe_marks_perturbation(self):
        _,q=decode_probe({0:encoded(1.,.5)},{0:[.25,.5,.75,0.]},LANES[0],bits(1.))
        self.assertEqual(q["original_alpha_changed_by_probe_pixels"],1)
        with self.assertRaises(ValueError):decode_probe({0:[0.,.25,16256.,1.]},{0:[0.,0.,0.,0.]},LANES[0],bits(1.))
    def test_evaluate_dynamic_and_fixed(self):
        m,a,p=trial();q=evaluate(m,a,p)
        self.assertEqual(q["lane_bit_comparison_counts"]["source_gpu_bit_equal_lanes"],4)
        self.assertEqual(q["stimuli"]["white"]["original_fixed_state"]["inline"]["rgb_changed_vs_corrected"],1)
        self.assertEqual(q["stimuli"]["white"]["neutral_dynamic_and_literal"]["vector"]["rgba_changed_vs_source"],0)
    def test_bit_drift_and_rollback(self):
        m,a,p=trial();a["bits0-uv"]=frame(encoded(.5))
        with self.assertRaisesRegex(ValueError,"uniform_register_stimulus_drift"):evaluate(m,a,p)
        m,a,p=trial();a["rollback"]=frame([.1,0.,0.,.375])
        with self.assertRaisesRegex(ValueError,"rollback_drift"):evaluate(m,a,p)
if __name__=="__main__":unittest.main()
