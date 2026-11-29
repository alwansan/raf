import unittest
from copy import deepcopy
from tools.gt_top_engine_vertexlight_equivalence import audit

def fixture(member=False):
    def record(stage,idx,lit=False):
        return dict(stage=stage,original_parameter_blob_index=idx,source_texture_sampler_bindings=[],
            source_constant_buffer_layouts=[dict(members=[dict(name="unity_LightColor",type=0,matrix=False,array_size=8,columns=4)])] if lit else [])
    return dict(keys={"VERTEXLIGHT_ON","DIRECTIONAL"},projected_vs=b"vs2" if member else b"vs",paired_vs=b"vs",
        projected_fs=b"fs",paired_fs=b"fs",projected_params=((2,b"params2" if member else b"params"),(3,b"fsparams")),
        paired_params=((1,b"params"),(3,b"fsparams")),projected_records=[record(1,2,member),record(0,3)],
        paired_records=[record(1,1),record(0,3)],projected_body=b"body2" if member else b"body",paired_body=b"body")

class Equivalence(unittest.TestCase):
    def test_same(self):
        r=audit.observe(**fixture());self.assertTrue(r["exact_private_candidate_equivalence"]);self.assertFalse(r["same_vertex_parameter_blob_index"])
    def test_distinct(self):self.assertFalse(audit.observe(**fixture(True))["exact_private_candidate_equivalence"])
    def test_params_drift(self):
        f=fixture();f["projected_params"]=((2,b"changed"),f["projected_params"][1])
        self.assertFalse(audit.observe(**f)["exact_private_candidate_equivalence"])
    def test_layout_drift(self):
        f=fixture();f["projected_records"][0]["source_texture_sampler_bindings"]=[dict(kind="t")]
        self.assertFalse(audit.observe(**f)["exact_private_candidate_equivalence"])
    def test_body_drift(self):
        f=fixture();f["projected_body"]=b"changed";self.assertFalse(audit.observe(**f)["exact_private_candidate_equivalence"])
    def test_fragment_drift(self):
        f=fixture();f["projected_fs"]=b"changed"
        with self.assertRaises(ValueError):audit.observe(**f)
    def test_param_record_mismatch(self):
        f=fixture();f["projected_records"][0]["original_parameter_blob_index"]=7
        with self.assertRaises(ValueError):audit.observe(**f)
    def test_parameter_location(self):
        v=dict(player_bucket=0,bucket_ordinal=1);p=dict(original_vertex_program=dict(m_ParameterBlobIndices=[[0,1]]))
        self.assertEqual(audit.parameters(v,1,p,[(0,b"a"),(1,b"b")]),(1,b"b"))
        v["bucket_ordinal"]=2
        with self.assertRaises(ValueError):audit.parameters(v,1,p,[(0,b"a"),(1,b"b")])
    def test_historical_population(self):
        rows=[audit.observe(**fixture()) for _ in range(8)]
        with self.assertRaises(ValueError):audit.summarize(rows)
    def test_split(self):
        rows=[audit.observe(**fixture(i>=4)) for i in range(8)]
        r=audit.summarize(rows)
        self.assertTrue(r["all_four_absent_member_routes_exact_candidate_equivalent"])
        self.assertTrue(r["all_four_present_member_routes_distinct_vertex_bytes"])
        self.assertFalse(r["original_stage_sharing_verified"])
    def test_no_prediction_forced(self):
        f=fixture();f["projected_body"]=b"changed"
        rows=[audit.observe(**f)]+[audit.observe(**fixture(i>=4)) for i in range(1,8)]
        r=audit.summarize(rows);self.assertEqual(r["status"],audit.STATUS)
        self.assertFalse(r["all_four_absent_member_routes_exact_candidate_equivalent"])
    def test_private_keyword_filtered(self):
        f=fixture();f["keys"].add("PRIVATE_SYNTHETIC")
        r=audit.observe(**f);self.assertEqual(r["other_keyword_count"],1);self.assertNotIn("PRIVATE_SYNTHETIC",r["public_engine_bits"])

if __name__=="__main__":unittest.main()
