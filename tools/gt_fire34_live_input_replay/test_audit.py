import unittest
from tools.gt_fire34_live_input_replay.audit import measured,choose,instrument,ROLES,const_shader,role_census,swap_role
from tools.gt_fire34_uniform_lanes.audit import instrument as literal_source
from tools.gt_fire34_uniform_read.test_audit import SRC
class Live(unittest.TestCase):
    def trial(self):
        raw={i:(.25,.5,.75,0.) for i in range(3)}
        lanes=[dict(expected=(i+1)/8) for i in range(4)]
        taps={r+str(k):{i:(0.,.125,.25,1.) if k==0 else (0.,.375,.5,1.) for i in raw}
              for r in ROLES for k in (0,1)}
        return raw,taps,lanes
    def test_capture_and_selection(self):
        r,t,l=self.trial();v,s=measured(r,t,l);self.assertEqual(s["coverage"],3)
        self.assertEqual(choose(v),(0,1,2));self.assertEqual(v[0][0],(.125,.25,.375,.5))
    def test_reject_alpha_perturbation(self):
        r,t,l=self.trial();t["sample0"][0]=(.5,.125,.25,1.)
        with self.assertRaisesRegex(ValueError,"live_tap_alpha_perturbed"):measured(r,t,l)
    def test_reject_missing_or_multiple_call(self):
        r,t,l=self.trial();t["uniform0"][0]=(0.,.125,.25,0.)
        with self.assertRaisesRegex(ValueError,"live_tap_execution"):measured(r,t,l)
    def test_reject_uniform_bit_change(self):
        r,t,l=self.trial();t["uniform0"][0]=(0.,.25,.25,1.)
        with self.assertRaisesRegex(ValueError,"live_uniform_bit_drift"):measured(r,t,l)
    def test_reject_coverage_change(self):
        r,t,l=self.trial();del t["sample0"][0]
        with self.assertRaisesRegex(ValueError,"stimulus_coverage_drift"):measured(r,t,l)
    def test_uniform_wrap_preserves_original_call_and_alpha(self):
        s=instrument(SRC,"uniform",0,{},(0,1))
        self.assertIn("GT_Fire34_LiveReplay_Tap(raft921_cb0_read(1u))",s)
        self.assertIn("GT_Fire34_LiveReplay_Count==1u",s)
        self.assertIn(".a,(GT_Fire34_LiveReplay_Value).xy",s)
    def test_const_control(self):
        self.assertIn("vec4(0.0,0.25,0.5,1.0)",const_shader((0,.25,.5,1)))
    def test_literal_tap_captures_effective_outer_vector(self):
        l=[dict(index=i,kind="saved_color",expected=.25) for i in range(4)]
        src=literal_source(SRC,0,1,"source_values",l)
        patched=instrument(src,"uniform",0,{},(0,1),literal=True)
        self.assertIn("GT_Fire34_LiveReplay_Tap(GT_Fire34_Diag_Uniform(raft921_cb0_read(1u)))",patched)
        with self.assertRaisesRegex(ValueError,"literal_effective_register"):instrument(SRC,"uniform",0,{},(0,1),literal=True)
    def test_exact_role_counterfactual_no_other_change(self):
        a=tuple((float(i),)*4 for i in range(4));b=tuple((float(i+5),)*4 for i in range(4))
        for i in range(4):
            v=swap_role(a,b,i)
            self.assertEqual(v[i],b[i]);self.assertTrue(all(v[j]==a[j] for j in range(4) if i!=j))
    def test_role_census_counts_only_changed_role(self):
        a=((.125,.25,.375,.5),)*4;b=swap_role(a,((1.,1.,1.,1.),)*4,1)
        q=role_census({0:a},{0:b})
        self.assertEqual(q["sample"]["bit_changed_pixels"],1)
        self.assertEqual(q["uniform"]["bit_changed_pixels"],0)
        self.assertEqual(q["sample"]["fourth_lane_bit_changed_pixels"],1)
if __name__=="__main__":unittest.main()
