import unittest
from collections import Counter
from tools.white_mesh_batch.wm01_direct_multi_pinned_varyings import history,location_population,exact_interstage,census,PASS_COUNTS
class MultiPinnedVaryings(unittest.TestCase):
    def test_history(self):history()
    def test_location_population_keeps_duplicates(self):
        self.assertEqual(location_population("[[vk::location(4)]] float2 v; [[vk::location(4)]] float2 o; [[vk::location(8)]] float x;"),Counter({4:2,8:1}))
    def test_compatibility_is_not_exact_interface(self):
        q=dict(accepted=True,pinned_attribute_population_preserved=True,vertex_outputs_locations_exact=True,fragment_inputs_locations_exact=False,combined_pair_varying_locations_compatible=True)
        self.assertFalse(exact_interstage(q))
        q["fragment_inputs_locations_exact"]=True
        self.assertTrue(exact_interstage(q))
    def test_exact_census_is_not_unity_admission(self):
        rows=[dict(pass_ordinal=i,accepted=True,pinned_attribute_population_preserved=True,vertex_outputs_locations_exact=True,fragment_inputs_locations_exact=True,combined_pair_varying_locations_compatible=True) for i,n in enumerate(PASS_COUNTS) for _ in range(n)]
        q=census(rows)
        self.assertTrue(q["multi_pinned_varyings_all_exact_interstage"])
        self.assertEqual(q["multi_pinned_varyings_compatible_delta"],126)
        self.assertFalse(q["multi_pinned_varyings_actual_unity_verified"])
        self.assertFalse(q["multi_pinned_varyings_production_authorized"])
        rows[0]["fragment_inputs_locations_exact"]=False
        self.assertFalse(census(rows)["multi_pinned_varyings_all_exact_interstage"])
