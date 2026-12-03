import unittest
from tools.gt_terrain_preload_shaders import retained_interface as p
def row(loc,kind="vec4"):return {"location":loc,"type":kind}
def data(ins,outs):return {"inputs":ins,"outputs":outs}
class Controls(unittest.TestCase):
    def test_extra_only(self):
        bvs=data([row(0)],[row(1)]);bfs=data([row(1)],[row(0)])
        v=data([row(0),row(2)],[row(1)])
        states,safe=p.classify(v,bfs,bvs,bfs,bvs)
        self.assertEqual(states,("extra_locations","equal","equal","equal"))
        self.assertTrue(p.eligible(states,safe))
    def test_missing(self):
        bvs=data([row(0)],[row(1)]);bfs=data([row(1)],[row(0)])
        states,safe=p.classify(data([],[row(1)]),bfs,bvs,bfs,bvs)
        self.assertFalse(p.eligible(states,safe))
    def test_type_drift(self):
        bvs=data([row(0)],[row(1)]);bfs=data([row(1)],[row(0)])
        states,safe=p.classify(data([row(0,"vec3")],[row(1)]),bfs,bvs,bfs,bvs)
        self.assertFalse(p.eligible(states,safe))
    def test_relocation(self):
        bvs=data([row(0)],[row(1)]);bfs=data([row(1)],[row(0)])
        states,safe=p.classify(data([row(2)],[row(1)]),bfs,bvs,bfs,bvs)
        self.assertFalse(p.eligible(states,safe))
    def test_equal_not_eligible(self):
        self.assertFalse(p.eligible(("equal",)*4,True))
    def test_no_unproven_subset(self):
        self.assertFalse(p.eligible(("extra_locations","equal","equal","equal"),False))
    def test_success(self):
        s={p.MODES[0]:(("extra_locations","equal","equal","equal"),"strict_pair_pass")}
        q=p.summarize_probes([("stage_local_strict_pair_pass",s)],{"parameter_binding":1})
        self.assertEqual(q["retained_interface_strict_pair_passes"],1)
        self.assertEqual(q["counterfactuals_admitted"],0)
    def test_blocked(self):
        s={m:(("relocation_only","equal","equal","equal"),"not_eligible") for m in p.MODES}
        q=p.summarize_probes([("stage_local_strict_pair_blocked",s)],{"parameter_binding":1})
        self.assertEqual(q["retained_interface_strict_pair_passes"],0)
    def test_unknown_trial(self):
        with self.assertRaises(ValueError):p.summarize_probes([("stage_local_strict_pair_blocked",{p.MODES[0]:(None,"private")})],{"parameter_binding":1})
    def test_false_success(self):
        with self.assertRaises(ValueError):p.summarize_probes([("stage_local_strict_pair_pass",{p.MODES[0]:(None,"unobserved")})],{"parameter_binding":1})
    def test_population(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
    def test_unobserved(self):
        q=p.summarize_probes([("not_attempted",{})],{"parameter_binding":1})
        self.assertEqual(q["retained_interface_maps_observed"],{})
if __name__=="__main__":unittest.main()
