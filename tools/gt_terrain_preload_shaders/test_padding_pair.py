import unittest
from tools.gt_terrain_preload_shaders import padding_pair as p
def stats():
    q={k:0 for k in p.v.PROFILE_KEYS}
    q["compiled_member_offsets_match_original"]=2
    q["compiled_synthetic_padding_within_original_array_span"]=1
    return q
class Controls(unittest.TestCase):
    def test_eligible(self):
        self.assertTrue(p.eligible("member_overlap",stats()))
    def test_header_guard(self):
        self.assertFalse(p.eligible("other_validator",stats()))
    def test_no_array_padding(self):
        q=stats();q["compiled_synthetic_padding_within_original_array_span"]=0
        self.assertFalse(p.eligible("member_overlap",q))
    def test_offset_drift(self):
        q=stats();q["compiled_member_offsets_differ_original"]=1
        self.assertFalse(p.eligible("member_overlap",q))
    def test_unknown_profile(self):
        self.assertFalse(p.eligible("member_overlap",None))
    def test_proof_reason_exact(self):
        self.assertEqual(p.proof_category(ValueError("original_array_padding_source_full_vector_read_unproven")),"full_vector_read")
    def test_proof_reason_no_leak(self):
        self.assertEqual(p.proof_category(ValueError("private/source")),"other_proof_failure")
    def test_aggregate(self):
        q=p.summarize_probes([("strict_offsets_pass","none","stage_local_strict_pair_pass"),
                              ("proof_rejected","dynamic_read_unproven","not_attempted")],{"parameter_binding":2})
        self.assertEqual(q["padding_strict_full_pair_passes"],1)
        self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_proof_reject_cannot_pass(self):
        with self.assertRaises(ValueError):p.summarize_probes([("proof_rejected","full_vector_read","stage_local_strict_pair_pass")],{"parameter_binding":1})
    def test_no_unverified_pair(self):
        with self.assertRaises(ValueError):p.summarize_probes([("not_eligible","none","stage_local_strict_pair_pass")],{"parameter_binding":1})
    def test_population(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
    def test_unknown_reason(self):
        with self.assertRaises(ValueError):p.summarize_probes([("proof_rejected","private","not_attempted")],{"parameter_binding":1})
if __name__=="__main__":unittest.main()
