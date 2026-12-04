import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_detail import history,vocabulary,compare_resources
class MultiUnityDetail(unittest.TestCase):
    def test_history(self):history()
    def test_only_public_vocabulary(self):
        q=vocabulary("invalid _PrivateTexture_123 expected float4 at Secret/Path:999")
        self.assertEqual(q,["invalid","[redacted]","expected","[redacted]","at","[redacted]"])
        self.assertNotIn("Private",str(q))
    def test_names_only_drift_and_type_counts(self):
        e=[["separate_samplers","sampler_Private","sampler",[],1]]
        a=[["separate_samplers","samplerPrivate","sampler",[],1]]
        q=compare_resources(e,a)
        self.assertTrue(q["kind_type_array_counts_exact"]);self.assertFalse(q["kind_name_counts_exact"])
        self.assertTrue(q["sampler_prefix_projection_exact"]);self.assertFalse(q["exact"]);self.assertFalse(q["resource_binding_equivalence_verified"])
        self.assertNotIn("Private",str(q))
    def test_missing_resource_is_not_spelling_drift(self):
        e=[["separate_images","_Private","texture2D",[],1]]
        q=compare_resources(e,[])
        self.assertFalse(q["kind_type_array_counts_exact"]);self.assertEqual(q["missing_by_kind"],{"separate_images":1})
    def test_type_change_keeps_names(self):
        e=[["separate_images","_Private","texture2D",[],1]]
        a=[["separate_images","_Private","textureCube",[],1]]
        q=compare_resources(e,a)
        self.assertTrue(q["kind_name_counts_exact"]);self.assertFalse(q["kind_type_array_counts_exact"])
