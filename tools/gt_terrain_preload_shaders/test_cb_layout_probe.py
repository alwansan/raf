import unittest
from tools.gt_terrain_preload_shaders import cb_layout_probe as p
def profile():
    return dict(validator_overlap_pair_reflection_matches=1,validator_overlap_previous_original_array=1,
        validator_overlap_current_synthetic_padding=1,compiled_synthetic_padding_within_original_array_span=1,
        compiled_member_offsets_differ_original=0,compiled_array_strides_differ_original=0,
        compiled_array_element_counts_differ_original=0)
class Controls(unittest.TestCase):
    def test_array_overlap(self):
        self.assertEqual(p.layout_state(profile()),"array_padding_overlap_candidate")
    def test_offset_drift(self):
        q=profile();q["compiled_member_offsets_differ_original"]=1
        self.assertEqual(p.layout_state(q),"other_validation")
    def test_unobserved(self):
        self.assertEqual(p.layout_state({}),"profile_unproven")
    def test_private_invalid(self):
        q=profile();q["compiled_member_offsets_differ_original"]="secret"
        self.assertEqual(p.layout_state(q),"profile_unproven")
    def test_padding_proof_positive(self):
        self.assertEqual(p.cb.prove_original_typed_padding_is_unread("a[0].x","a",{1,2,3}),1)
    def test_padding_proof_negative(self):
        with self.assertRaises(ValueError):p.cb.prove_original_typed_padding_is_unread("a[i].y","a",{1,2,3})
    def test_padding_full_vector_negative(self):
        with self.assertRaises(ValueError):p.cb.prove_original_typed_padding_is_unread("a[0]","a",{1,2,3})
    def test_missing_declaration(self):
        self.assertEqual(p.missing_state("cbuffer SyntheticOther {","Synthetic"),"not_declared_combined")
    def test_exact_declaration(self):
        self.assertEqual(p.missing_state("cbuffer Synthetic {","Synthetic"),"declared_missing_reflection")
    def test_no_ungated_trial(self):
        with self.assertRaises(ValueError):p.summarize_probes([("named",("other_validation","strict_offsets_pass"))],{"parameter_binding":1})
    def test_aggregate(self):
        q=p.summarize_probes([("named",("array_padding_overlap_candidate","strict_offsets_pass")),
                              ("combined",[("not_declared_combined",True)])],{"parameter_binding":1,"vertex_offsets":1})
        self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertEqual(q["missing_combined_global_buffers"],1)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_population_mismatch(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
if __name__=="__main__":unittest.main()
