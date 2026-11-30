import unittest
from tools.gt_fire34_sample_inputs.audit import argument_spans,instrument_argument,measured,compare_pairs,NAMES,MODES
from tools.gt_fire34_sample_cause.test_audit import SRC

REF={"texture":"tex","sampler":"samplertex"}

class SampleInputs(unittest.TestCase):
    def test_nested_constructor_and_exact_swizzle(self):
        a,b,method,parts=argument_spans(SRC,REF)
        self.assertEqual(method,"Sample")
        self.assertEqual(SRC[parts[1][0]:parts[1][1]].strip(),"float2(0.25, max(0.1,0.2))")
        self.assertTrue(SRC[b:].startswith(".xyzw"))
    def test_reject_extra_argument_and_duplicate(self):
        for text in (SRC.replace("max(0.1,0.2)))","max(0.1,0.2)),int2(0,0))"),
                     SRC+"\ntex.Sample(samplertex, float2(0,0));"):
            with self.assertRaises(ValueError):argument_spans(text,REF)
    def test_exact_coordinate_call_retained(self):
        x=instrument_argument(SRC,REF,"coord")
        self.assertIn("GT_Fire34_SampleInputs_Sample(tex.Sample(samplertex,GT_Fire34_SampleInputs_Argument( float2(0.25, max(0.1,0.2))))).xyzw",x)
        self.assertIn("ArgumentCount==1u && GT_Fire34_SampleInputs_SampleCount==1u",x)
        self.assertIn("float4(stage_output.color.a,GT_Fire34_SampleInputs_Value,GT_Fire34_SampleInputs_Alpha)",x)
    def test_derivative_and_explicit_gradient_modes(self):
        self.assertIn("=ddx(x);",instrument_argument(SRC,REF,"dx"))
        self.assertIn("=ddy(x);",instrument_argument(SRC,REF,"dy"))
        grad=SRC.replace("tex.Sample(samplertex, float2(0.25, max(0.1,0.2)))",
                         "tex.SampleGrad(samplertex, float2(0.1,0.2),float2(0.3,0.4),float2(0.5,0.6))")
        x=instrument_argument(grad,REF,"dx")
        self.assertIn("GT_Fire34_SampleInputs_Argument(float2(0.3,0.4))",x)
        self.assertNotIn("ddx(x)",x)
        self.assertIn("GT_Fire34_SampleInputs_Argument(float2(0.5,0.6))",instrument_argument(grad,REF,"dy"))
    def test_level_not_replaced_and_pass_through(self):
        level=SRC.replace("tex.Sample(samplertex, float2(0.25, max(0.1,0.2)))",
                          "tex.SampleLevel(samplertex, float2(0.1,0.2),3.0)")
        self.assertEqual(argument_spans(level,REF)[2],"SampleLevel")
        self.assertIn(",3.0)).xyzw",instrument_argument(level,REF,"coord"))
        self.assertNotIn("stage_output.color=(",instrument_argument(SRC,REF,"passthrough"))
    def fixture(self):
        raw={0:(.25,.5,.75,0.),1:(.25,.5,.75,0.)}
        taps={mode:{i:(0.,.25,.5,.5) if mode in ("coord","dx","dy") else
              (0.,.25,.5,1.) for i in raw} for mode in MODES if mode!="passthrough"}
        return raw,taps
    def test_measured_same_invocation_and_counts(self):
        raw,taps=self.fixture();coords,sample,stats=measured(raw,taps)
        self.assertEqual(stats["coverage"],2);self.assertEqual(sample[0],(.5,))
        self.assertEqual(compare_pairs(coords["coord"],coords["input0"])["bit_changed_pixels"],0)
        self.assertEqual(len(NAMES),18)
    def test_reject_sample_alpha_perturbation(self):
        raw,taps=self.fixture();taps["dx"][0]=(0.,.25,.5,.75)
        with self.assertRaisesRegex(ValueError,"sample_tap_sample_alpha_drift"):measured(raw,taps)
    def test_reject_sentinel_output_alpha_and_missing_coverage(self):
        raw,taps=self.fixture();taps["coord"][0]=(-2.,-2.,-2.,-2.)
        with self.assertRaisesRegex(ValueError,"sample_tap_execution"):measured(raw,taps)
        raw,taps=self.fixture();taps["coord"][0]=(.25,.25,.5,.5)
        with self.assertRaisesRegex(ValueError,"sample_tap_output_alpha_drift"):measured(raw,taps)
        raw,taps=self.fixture();del taps["dy"][0]
        with self.assertRaisesRegex(ValueError,"stimulus_coverage_drift"):measured(raw,taps)
    def test_difference_census_does_not_publish_values(self):
        a={0:(.25,.5),1:(.5,.5)};b={0:(.75,.5),1:(.5,.5)}
        self.assertEqual(compare_pairs(a,b),{"bit_changed_pixels":1,"tolerance_changed_pixels":1})
if __name__=="__main__":unittest.main()
