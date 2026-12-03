import unittest
from tools.gt_terrain_preload_shaders import cb_probe as p
def modes(value):return {k:value for k in p.MODES}
class Controls(unittest.TestCase):
    def test_known_category(self):
        self.assertEqual(p.base_category(ValueError("named_constant_buffer_candidate_compile_failed")),"named_compile")
    def test_unknown_never_disclosed(self):
        self.assertEqual(p.base_category(ValueError("/private/secret")),"unknown_contract")
    def test_exact_match_only(self):
        self.assertEqual(p.base_category(ValueError("named_constant_buffer_offset_mismatch private")),"unknown_contract")
    def test_missing(self):
        self.assertEqual(p.final_offset_category({"ubos":[]},[{"name":"Synthetic"}],"vs"),"buffer_lookup_missing")
    def test_duplicate(self):
        ref={"ubos":[{"name":"Synthetic","set":0,"binding":1}]*2}
        self.assertEqual(p.final_offset_category(ref,[{"name":"Synthetic"}],"vs"),"buffer_lookup_duplicate")
    def test_invalid_descriptor(self):
        self.assertEqual(p.final_offset_category({"ubos":[{"name":"Synthetic","set":1,"binding":0}]},[{"name":"Synthetic"}],"vs"),"buffer_descriptor_schema")
    def test_count(self):
        a=modes("compile_failed");a["hlsl_offsets"]="strict_offsets_pass"
        q=p.summarize_probes([("named","named_compile",a),("combined","member_offset",modes("strict_offsets_failed"))],
                            {"parameter_binding":1,"vertex_offsets":1})
        self.assertEqual(q["cb_failures_with_any_strict_offset_counterfactual"],{"named":1})
        self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_unknown_mode_rejected(self):
        a=modes("compile_failed");a["private"]="strict_offsets_pass"
        with self.assertRaises(ValueError):p.summarize_probes([("named","named_compile",a)],{"parameter_binding":1})
    def test_unknown_value_rejected(self):
        with self.assertRaises(ValueError):p.summarize_probes([("named","named_compile",modes("private"))],{"parameter_binding":1})
    def test_population_mismatch(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
if __name__=="__main__":unittest.main()
