import unittest
from tools.gt_terrain_preload_shaders import final_retention as p
def states():
    return {k:("vertex_offsets","buffer_lookup_missing") for k in p.MODES}
class Controls(unittest.TestCase):
    def test_default(self):self.assertEqual(p.flags("default",1,1),[])
    def test_affected_vertex(self):self.assertEqual(p.flags("affected_no_optimization",1,1),["-Od"])
    def test_affected_fragment(self):self.assertEqual(p.flags("affected_no_optimization",0,0),["-Od"])
    def test_unaffected(self):self.assertEqual(p.flags("affected_no_optimization",1,0),[])
    def test_both(self):self.assertEqual(p.flags("both_no_optimization",0,1),["-Od"])
    def test_hlsl(self):self.assertEqual(p.flags("both_hlsl_offsets_no_optimization",0,1),["--hlsl-offsets","-Od"])
    def test_aggregate(self):
        s=states();s["affected_no_optimization"]=("strict_pair_pass","none")
        s["both_no_optimization"]=s["both_hlsl_offsets_no_optimization"]=("not_needed","none")
        q=p.summarize_probes([("stage_local_strict_pair_pass",s)],{"parameter_binding":1})
        self.assertEqual(q["final_retention_strict_pair_passes"],1);self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_blocked(self):
        q=p.summarize_probes([("stage_local_strict_pair_blocked",states())],{"parameter_binding":1})
        self.assertEqual(q["final_retention_strict_pair_passes"],0)
    def test_no_skipping(self):
        s=states();s["both_no_optimization"]=("not_needed","none")
        with self.assertRaises(ValueError):p.summarize_probes([("stage_local_strict_pair_blocked",s)],{"parameter_binding":1})
    def test_no_false_pass(self):
        with self.assertRaises(ValueError):p.summarize_probes([("stage_local_strict_pair_pass",states())],{"parameter_binding":1})
    def test_population(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
    def test_unobserved(self):
        q=p.summarize_probes([("not_attempted",{})],{"parameter_binding":1})
        self.assertEqual(q["final_retention_matrices_observed"],0)
if __name__=="__main__":unittest.main()
