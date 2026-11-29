import unittest
from tools.gt_top_material_pass_routes.audit import keyword_state,classify,cohort_report,route_sets,load_history

ROW={"subshader":0,"pass":0,"keyword_universe":[{"name":x,"serialized_flag":0} for x in ("A","B","C")],
     "routes":[{"enabled":["A"],"vs":"v","fs":"f"},{"enabled":["A","B"],"vs":"v2","fs":"f2"},{"enabled":["C"],"vs":"v3","fs":"f3"}],
     "unmatched_vertex_keywords":[["A","C"]]}
class RouteCohorts(unittest.TestCase):
    def test_legacy_ambiguity_not_runtime(self):
        a=classify(ROW,keyword_state({"m_ShaderKeywords":"A"}))
        self.assertEqual(a["saved_projection"]["compatible_pairs"],2)
        self.assertEqual(a["saved_projection"]["compatible_orphans"],1)
        self.assertEqual(a["saved_projection"]["unique_pair_no_orphan"],0)
        self.assertNotIn("valid_projection",a)
    def test_invalid_union_not_enablement(self):
        a=classify(ROW,keyword_state({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"]}))
        self.assertEqual(a["saved_projection"]["compatible_pairs"],1)
        self.assertEqual(a["valid_projection"]["compatible_pairs"],2)
        self.assertEqual(a["invalid_changes_candidate_count"],1)
    def test_orphan_separate(self):
        a=classify(ROW,keyword_state({"m_ShaderKeywords":"A C"}))
        self.assertEqual(a["saved_projection"]["exact_orphan"],1)
        self.assertEqual(a["saved_projection"]["pairless"],1)
    def test_unknown_bits_not_context(self):
        a=classify(ROW,keyword_state({"m_ShaderKeywords":"C OUTSIDE"}))
        self.assertEqual(a["outside_pass_saved"],1)
        self.assertEqual(a["saved_projection"]["compatible_pairs"],1)
        self.assertEqual(a["saved_projection"]["unique_pair_no_orphan"],0)
    def test_weight_conservation(self):
        src=keyword_state({"m_ShaderKeywords":"A B"})
        exp=keyword_state({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"]})
        a=cohort_report([ROW],[{"source":src,"export":exp,"renderers":118}])[0]
        self.assertEqual(a["material_counts"]["invalid_changes_candidate_count"],1)
        self.assertEqual(a["renderer_weighted_counts"]["invalid_changes_candidate_count"],118)
        self.assertEqual(a["renderer_schema_counts"]["split"],118)
    def test_duplicate_route_rejected(self):
        r=dict(ROW,routes=ROW["routes"]+[ROW["routes"][0]])
        with self.assertRaises(ValueError):route_sets(r)
    def test_changed_union_rejected(self):
        a=keyword_state({"m_ShaderKeywords":"A"})
        b=keyword_state({"m_ShaderKeywords":"B"})
        with self.assertRaises(ValueError):cohort_report([ROW],[{"source":a,"export":b,"renderers":1}])
    def test_historical_receipt(self):
        self.assertEqual(load_history()["source_exact_keyword_routes_by_pass"],[8,13,8,4])
