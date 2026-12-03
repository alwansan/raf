import unittest
from tools.gt_terrain_preload_shaders import padding_reflection as p
def ref():
    return {"entryPoints":[{"name":"main"}],"ubos":[],"types":{}}
def options(state):return {k:state for k in p.MODES}
class Controls(unittest.TestCase):
    def test_bad_reflection(self):
        self.assertEqual(p.reflection_cause(None,[]),"reflection_unavailable")
    def test_wrong_entry(self):
        self.assertEqual(p.reflection_cause({},[]),"entrypoint_mismatch")
    def test_empty_exact(self):
        self.assertEqual(p.reflection_cause(ref(),[]),"strict_offsets_pass")
    def test_missing(self):
        self.assertEqual(p.reflection_cause(ref(),[{"name":"Synthetic","translated_binding":0}]),"missing_block")
    def test_wrong_descriptor(self):
        q=ref();q["ubos"]=[{"name":"Synthetic","set":0,"binding":1}]
        self.assertEqual(p.reflection_cause(q,[{"name":"Synthetic","translated_binding":0}]),"wrong_descriptor")
    def test_empty_census(self):
        self.assertEqual(p.census("",ref(),[]),{k:0 for k in p.CENSUS_FIELDS})
    def test_unverified_census(self):
        self.assertIsNone(p.census("",ref(),[{"source_slot":0,"translated_binding":0}]))
    def test_aggregate(self):
        q=p.summarize_probes([("missing_block",{k:0 for k in p.CENSUS_FIELDS},options("strict_offsets_pass"),
                              "stage_local_strict_pair_pass")],{"parameter_binding":1})
        self.assertEqual(q["corrected_strict_full_pair_passes"],1)
        self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_failed_options_no_pair(self):
        with self.assertRaises(ValueError):p.summarize_probes([("missing_block",None,options("strict_offsets_failed"),"stage_local_strict_pair_pass")],{"parameter_binding":1})
    def test_unknown_category(self):
        with self.assertRaises(ValueError):p.summarize_probes([("private",None,{},"not_attempted")],{"parameter_binding":1})
    def test_missing_population(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
    def test_unobserved(self):
        q=p.summarize_probes([("trial_unproven",None,{},"not_attempted")],{"parameter_binding":1})
        self.assertEqual(q["corrected_option_passes_probed"],0)
if __name__=="__main__":unittest.main()
