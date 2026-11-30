import unittest
from tools.gt_fire34_stream_response.audit import measured,lane_response,stimulus_response,require_restore,NAMES,STIM,MODES

class StreamResponse(unittest.TestCase):
    def trial(self):
        raw={0:(.25,.5,.75,0.),1:(.25,.5,.75,0.)}
        taps={mode:{i:(0.,.25,.75,.5) if mode=="coord" else
              (0.,.25,.5,1.) for i in raw} for mode in MODES}
        return raw,taps
    def test_population(self):
        self.assertEqual(len(NAMES),12)
        self.assertEqual(STIM,("base","uv_x","uv_y","color_r","color_g","color_b","color_a","restore"))
        self.assertEqual(len(MODES),4)
    def test_measure_same_invocation(self):
        raw,taps=self.trial();v=measured(raw,taps)
        self.assertEqual(v["coord"][0],(.25,.75))
        self.assertEqual(v["sample_alpha"][0],(.5,))
        self.assertEqual(v["color"][0],(.25,.5,.25,.5))
        self.assertEqual(v["output_alpha"][0],(0.,))
    def test_reject_output_alpha_and_sample_mismatch(self):
        raw,taps=self.trial();taps["coord"][0]=(.125,.25,.75,.5)
        with self.assertRaisesRegex(ValueError,"sample_tap_output_alpha_drift"):measured(raw,taps)
        raw,taps=self.trial();taps["coord"][0]=(0.,.25,.75,.75)
        with self.assertRaisesRegex(ValueError,"sample_tap_sample_alpha_drift"):measured(raw,taps)
    def test_reject_execution_and_coverage(self):
        raw,taps=self.trial();taps["color0"][0]=(0.,.25,.5,0.)
        with self.assertRaisesRegex(ValueError,"sample_tap_execution"):measured(raw,taps)
        raw,taps=self.trial();del taps["color1"][1]
        with self.assertRaisesRegex(ValueError,"stimulus_coverage_drift"):measured(raw,taps)
    def test_response_lanes_not_only_pixel_count(self):
        a={0:(.25,.75),1:(.25,.75)}
        b={0:(.625,.75),1:(.25,.125)}
        q=lane_response(a,b)
        self.assertEqual(q["lane_bit_changed_pixels"],[1,1])
        self.assertEqual(q["lane_tolerance_changed_pixels"],[1,1])
        self.assertEqual(q["bit_changed_pixels"],2)
    def test_no_cross_role_values_published(self):
        raw,taps=self.trial();v=measured(raw,taps)
        taps["color0"][0]=(0.,.75,.5,1.)
        w=measured(raw,taps);q=stimulus_response(v,w)
        self.assertEqual(q["coord"]["bit_changed_pixels"],0)
        self.assertEqual(q["color"]["lane_bit_changed_pixels"],[1,0,0,0])
        self.assertEqual(set(q["color"]),{"bit_changed_pixels","tolerance_changed_pixels","lane_bit_changed_pixels","lane_tolerance_changed_pixels"})
    def test_restore_fail_closed(self):
        raw,taps=self.trial();v=measured(raw,taps);require_restore(v,v)
        taps["coord"][0]=(0.,.625,.75,.5);w=measured(raw,taps)
        with self.assertRaisesRegex(ValueError,"stream_stimulus_rollback"):require_restore(v,w)
if __name__=="__main__":unittest.main()
