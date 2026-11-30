import unittest
from tools.gt_fire34_sample_cause.audit import call_span,instrument,evaluate,NAMES,STIM,SENTINEL
from tools.gt_fire34_fragment_inputs.audit import MARKERS
SRC="""Texture2D<float4> tex : register(t0);
SamplerState samplertex : register(s0);
struct SPIRV_Cross_Input { float2 uv : TEXCOORD0; };
struct SPIRV_Cross_Output { float4 color : SV_Target0; };
static float4 sampled;
void frag_main() { sampled = tex.Sample(samplertex, float2(0.25, max(0.1,0.2))).xyzw; }
SPIRV_Cross_Output main(SPIRV_Cross_Input stage_input) {
    frag_main();
    SPIRV_Cross_Output stage_output;
    stage_output.color = sampled;
    return stage_output;
}
"""
def frame(color=None):
    b=[0.,0.,0.,.375]*1024;g=[.5,.5,.5,.375]*1024;c=b[:];c[0]=.5
    if color is not None:b[:4]=color;g[:4]=color
    return dict(black=b,gray=g,repeat=b[:],control=c)
def trial():
    m=dict(runId="test",baselineSha="fixture",active=False,arms=[dict(name=n,sha="fixture") for n in NAMES])
    a={"baseline":frame(),"rollback":frame(),"route-white":frame(list(MARKERS[False]))}
    for s in STIM:
        a["neutral_original-"+s]=frame([.25,.5,.75,0.])
        a["passthrough-"+s]=frame([.25,.5,.75,0.])
        a["tap-"+s]=frame([.2,.3,.4,.5])
        a["alpha_zero-"+s]=frame([.25,.5,.75,0.])
        a["alpha_one-"+s]=frame([.25,.5,.75,.8])
    return m,a
class SampleCause(unittest.TestCase):
    def test_nested_call_span_and_swizzle(self):
        a,b=call_span(SRC,"tex","samplertex")
        self.assertEqual(SRC[a:b],"tex.Sample(samplertex, float2(0.25, max(0.1,0.2)))")
        self.assertTrue(SRC[b:].startswith(".xyzw"))
    def test_reject_duplicate_and_wrong_sampler(self):
        with self.assertRaises(ValueError):call_span(SRC+"tex.Sample(samplertex,uv);","tex","samplertex")
        with self.assertRaises(ValueError):call_span(SRC.replace("tex.Sample(samplertex","tex.Sample(other"),"tex","samplertex")
    def test_tap_and_alpha_edits(self):
        tap=instrument(SRC,"tex","samplertex","tap")
        self.assertIn("stage_output.color = GT_Fire34_Diag_Value;",tap)
        self.assertIn("GT_Fire34_Diag_Value = float4(-2.0,-2.0,-2.0,-2.0);",tap)
        self.assertIn("GT_Fire34_Diag_Sample(tex.Sample(samplertex, float2(0.25, max(0.1,0.2)))).xyzw",tap)
        one=instrument(SRC,"tex","samplertex","alpha_one")
        self.assertIn("x.a = 1.0; return x;",one)
        self.assertNotIn("stage_output.color = GT_Fire34_Diag_Value",one)
    def test_tap_requires_unique_output(self):
        with self.assertRaises(ValueError):instrument(SRC.replace("return stage_output;","return stage_output; return stage_output;"),"tex","samplertex","tap")
    def test_causal_counterfactual(self):
        m,a=trial();out=evaluate(m,a)
        self.assertTrue(out["passthrough_pixel_parity"])
        self.assertEqual(out["stimuli"]["white"]["sample"]["positive_sample_but_no_positive_output_alpha"],1)
        self.assertEqual(out["stimuli"]["white"]["one_vs_zero_alpha_changed_pixels"],1)
    def test_unexecuted_tap_and_range(self):
        m,a=trial();a["tap-white"]=frame(list(SENTINEL))
        self.assertEqual(evaluate(m,a)["stimuli"]["white"]["sample"]["sample_not_observed_pixels"],1)
        a["tap-white"]=frame([.2,.3,.4,2.])
        with self.assertRaisesRegex(ValueError,"sample_normalized_range"):evaluate(m,a)
    def test_passthrough_required(self):
        m,a=trial();a["passthrough-white"]=frame([.25,.5,.75,.1])
        with self.assertRaisesRegex(ValueError,"passthrough_pixel_drift"):evaluate(m,a)
    def test_marker_and_rollback_required(self):
        m,a=trial();a["route-white"]=frame(list(MARKERS[True]))
        with self.assertRaisesRegex(ValueError,"saved_route_marker_mismatch"):evaluate(m,a)
        m,a=trial();a["rollback"]=frame([.1,0.,0.,.375])
        with self.assertRaisesRegex(ValueError,"rollback_drift"):evaluate(m,a)
if __name__=="__main__":unittest.main()
