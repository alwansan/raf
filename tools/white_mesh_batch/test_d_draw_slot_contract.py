import unittest
from copy import deepcopy
from tools.white_mesh_batch.d_draw_slot_contract import plan, verify_phase_contract

def h(i): return "%064x" % i

class Contract(unittest.TestCase):
    def setUp(self):
        self.edges = [("a", 1), ("b", 2), ("c", 3)]
        self.ranges = [(0, 3, 0, 0, 0, 3), (6, 3, 0, 0, 3, 3), (12, 3, 0, 0, 6, 3)]
        self.p = plan(self.edges, self.edges, 1, self.ranges, self.ranges, 0, 18, 9)
        a = dict(state="A", material_sha=[h(i) for i in (1,2,3)],
                 material_meta_sha=[h(i) for i in (4,5,6)],
                 shader_sha=[h(i) for i in (7,8,9)],
                 shader_meta_sha=[h(i) for i in (10,11,12)])
        b, a2 = deepcopy(a), deepcopy(a)
        b["state"], a2["state"] = "B", "A2"
        b["shader_sha"][1] = h(13)
        self.states = [a,b,a2]
    def test_multi_material_exact(self):
        r = verify_phase_contract(self.p, self.states, {0,1,2})
        self.assertEqual(r["non_target_slots"], 2)
        self.assertFalse(r["pixel_attribution_verified"])
        self.assertFalse(r["gameplay_verified"])
    def test_edge_order_rejected(self):
        with self.assertRaisesRegex(ValueError, "draw_ordered_edges"):
            plan(self.edges, self.edges[::-1], 1, self.ranges, self.ranges, 0, 18, 9)
    def test_null_and_duplicate_target_rejected(self):
        for edges, reason in (([None,*self.edges[1:]], "draw_null_or_untyped_edge"),
                              ([self.edges[1],*self.edges[1:]], "draw_target_slot_not_unique")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                plan(edges, edges, 1, self.ranges, self.ranges, 0, 18, 9)
    def test_mixed_sequence_duplicate_target_rejected(self):
        for edges in ([["b", 2], ("b", 2), ("c", 3)],
                      [("b", 2), ["b", 2], ("c", 3)]):
            with self.subTest(edges=edges), self.assertRaisesRegex(ValueError, "draw_target_slot_not_unique"):
                plan(edges, edges, 1, self.ranges, self.ranges, 0, 18, 9)
    def test_exported_identity_types_validated_independently(self):
        for malformed in ([("a", True), ("b", 2), ("c", 3)],
                          [("a", 1.0), ("b", 2), ("c", 3)]):
            with self.subTest(malformed=malformed), self.assertRaisesRegex(ValueError, "draw_null_or_untyped_edge"):
                plan(self.edges, malformed, 1, self.ranges, self.ranges, 0, 18, 9)
    def test_same_typed_identities_different_sequence_representation(self):
        exported = [list(k) for k in self.edges]
        self.assertEqual(plan(self.edges, exported, 1, self.ranges, self.ranges, 0, 18, 9), self.p)
    def test_extra_slots_and_submeshes_rejected(self):
        for ranges in (self.ranges[:2], self.ranges+[self.ranges[0]]):
            with self.assertRaisesRegex(ValueError, "draw_slot_submesh_count"):
                plan(self.edges,self.edges,1,ranges,ranges,0,18,9)
    def test_descriptor_and_extent_rejected(self):
        wrong = self.ranges.copy()
        wrong[1] = (6, 3, 0, 1, 3, 3)
        with self.assertRaisesRegex(ValueError, "draw_submesh_descriptor_drift"):
            plan(self.edges,self.edges,1,self.ranges,wrong,0,18,9)
        with self.assertRaisesRegex(ValueError, "draw_submesh_extent"):
            plan(self.edges,self.edges,1,self.ranges,self.ranges,0,16,9)
    def test_overlapping_ranges_rejected(self):
        wrong = self.ranges.copy()
        wrong[1] = (4,3,0,0,3,3)
        with self.assertRaisesRegex(ValueError, "draw_overlapping_index_ranges"):
            plan(self.edges,self.edges,1,wrong,wrong,0,18,9)
    def test_unrelated_closure_required(self):
        with self.assertRaisesRegex(ValueError, "draw_dependency_closure_required"):
            verify_phase_contract(self.p,self.states,{1})
    def test_non_target_shader_delta_rejected(self):
        self.states[1]["shader_sha"][0] = h(14)
        with self.assertRaisesRegex(ValueError, "draw_shader_only_delta"):
            verify_phase_contract(self.p,self.states,{0,1,2})
    def test_shared_target_shader_rejected(self):
        for row in self.states:
            row["shader_meta_sha"][0] = row["shader_meta_sha"][1]
        with self.assertRaisesRegex(ValueError, "draw_target_shader_shared_with_other_slot"):
            verify_phase_contract(self.p,self.states,{0,1,2})
    def test_material_or_rollback_drift_rejected(self):
        self.states[1]["material_sha"][0] = h(15)
        with self.assertRaisesRegex(ValueError, "draw_nonshader_drift"):
            verify_phase_contract(self.p,self.states,{0,1,2})
        self.states[1]["material_sha"][0] = self.states[0]["material_sha"][0]
        self.states[2]["shader_sha"][1] = h(13)
        with self.assertRaisesRegex(ValueError, "draw_phase_rollback"):
            verify_phase_contract(self.p,self.states,{0,1,2})
