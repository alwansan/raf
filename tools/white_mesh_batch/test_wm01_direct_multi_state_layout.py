import unittest
from scripts.t3_particle108_source_propstate import PrivateContractError
from tools.white_mesh_batch.wm01_direct_multi_state_layout import history,safe_error,PROFILES
class MultiStateLayout(unittest.TestCase):
    def test_history(self):history()
    def test_private_error_category_preserved(self):
        self.assertEqual(safe_error(PrivateContractError("PROPERTY_FLAGS_OR_ATTRIBUTES")),"PROPERTY_FLAGS_OR_ATTRIBUTES")
    def test_private_strings_not_emitted(self):
        self.assertEqual(safe_error(ValueError("private source name")),"ValueError")
        self.assertEqual(safe_error(KeyError("private source property")),"KeyError")
    def test_profiles_do_not_relax_strict_default(self):
        self.assertEqual(PROFILES["strict"],{})
        self.assertNotIn("allow_next23b_texture_hdr_flags",PROFILES["drawer_exact"])
        self.assertTrue(PROFILES["drawer_hdr_range_exact"]["allow_original_per_renderer_and_drawer"])
