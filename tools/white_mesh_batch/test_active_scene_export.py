"""Authored controls for bounded deterministic scene selection."""
import unittest
from tools.white_mesh_batch import active_scene_export as r
class Controls(unittest.TestCase):
    def test_rank_bytes_first(self):
        a=dict(extra_bytes=10,scene_bytes=1,scene="level9",renderer=1)
        b=dict(extra_bytes=1,scene_bytes=20,scene="level8",renderer=2)
        self.assertEqual(r.rank([a,b]),[b,a])
    def test_rank_scene_size_tie(self):
        a=dict(extra_bytes=1,scene_bytes=20,scene="level9",renderer=1)
        b=dict(extra_bytes=1,scene_bytes=10,scene="level8",renderer=2)
        self.assertEqual(r.rank([a,b]),[b,a])
    def test_unique_trace(self):
        self.assertEqual(r.one({(1,2):[3]},(1,2)),3)
        with self.assertRaisesRegex(ValueError,"scene_export_trace"):r.one({(1,2):[3,4]},(1,2))
    def test_missing_trace(self):
        with self.assertRaisesRegex(ValueError,"scene_export_trace"):r.one({},(1,2))
    def test_history(self):r.history()
if __name__=="__main__":unittest.main()
