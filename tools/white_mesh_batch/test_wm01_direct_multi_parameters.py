"""Source-free controls for the independent binding census."""
import unittest
from tools.white_mesh_batch.wm01_direct_multi_parameters import history,reason,tally
class MultiParameters(unittest.TestCase):
    def test_actual_program_history(self):history()
    def test_known_error_only_and_no_private_string(self):
        self.assertEqual(reason(ValueError("original_texture_or_sampler_binding_ambiguous")),"original_texture_or_sampler_binding_ambiguous")
        self.assertEqual(reason(ValueError("private/secret shader name")),"ValueError")
    def test_partial_resource_success_does_not_admit_stage(self):
        rows=[dict(accepted=True,resource_binding_exact=True,named_cb_offsets_exact=True),
              dict(accepted=False,resource_binding_exact=True,named_cb_offsets_exact=False,failure_phase="constant_buffer_compile_reflect",failure_reason="named_constant_buffer_offset_mismatch")]
        q=tally(rows,("accepted","resource_binding_exact","named_cb_offsets_exact"))
        self.assertEqual(q["counts"],dict(observed=2,accepted=1,resource_binding_exact=2,named_cb_offsets_exact=1))
        self.assertEqual(q["failures"],{"constant_buffer_compile_reflect:named_constant_buffer_offset_mismatch":1})
    def test_pair_prerequisite_is_not_pair_admission(self):
        q=tally([dict(original_signature_exact=True,bound_stages_admitted=False,vulkan_locations_exact=False,accepted=False,failure_phase="stage_prerequisite",failure_reason="bound_stage_unproved")],("original_signature_exact","bound_stages_admitted","vulkan_locations_exact","accepted"))
        self.assertEqual(q["counts"],dict(observed=1,original_signature_exact=1,bound_stages_admitted=0,vulkan_locations_exact=0,accepted=0))
