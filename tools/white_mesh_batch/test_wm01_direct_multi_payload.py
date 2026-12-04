"""Synthetic projection and provider budget controls."""
import unittest
from tools.white_mesh_batch.wm01_direct_multi_payload import history,projection,provider_plan
from tools.white_mesh_batch.wm01_direct_source_cohort import MAX_STREAM_TOTAL
class MultiPayload(unittest.TestCase):
    def test_actual_metadata_history(self):history()
    def test_projection_keeps_orphans_and_bucket_drift_separate(self):
        v=[("a",0,{"A","ENGINE"}),("b",0,{"B"}),("c",1,{"A"})]
        f=[("a",0,{"A","ENGINE"}),("b",1,{"B"}),("d",0,{"B","ENGINE"})]
        o=projection(v,f,[{"A"},{"B"}])
        self.assertEqual((o["paired"],o["orphan_vs"],o["orphan_fs"]),(2,1,1))
        self.assertEqual(o["materials"][0],dict(paired_saved_projection_matches=1,paired_same_bucket_matches=1,orphan_vs_saved_projection_matches=1,orphan_fs_saved_projection_matches=0))
        self.assertEqual(o["materials"][1],dict(paired_saved_projection_matches=1,paired_same_bucket_matches=0,orphan_vs_saved_projection_matches=0,orphan_fs_saved_projection_matches=1))
    def test_reject_duplicate_serialized_key(self):
        with self.assertRaises(ValueError):projection([("a",0,{"A"}),("a",1,{"A"})],[],[{"A"}])
    def test_per_provider_budget_not_total(self):
        self.assertEqual(provider_plan([MAX_STREAM_TOTAL,1])["multi_texture_provider_bytes_planned"],MAX_STREAM_TOTAL+1)
        for sizes in ([],[True],[MAX_STREAM_TOTAL+1],[1]*6):
            with self.assertRaises(ValueError):provider_plan(sizes)
