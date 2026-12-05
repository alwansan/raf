import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_shared_sampler import history,source,graph,calibrate_control,check_table
from tools.white_mesh_batch.test_wm01_direct_multi_unity_samplerless import mod

class MultiUnitySharedSampler(unittest.TestCase):
    def test_history(self):history()
    def test_source(self):
        for mode in ("dxc","default"):
            s=source(mode);self.assertIn(b"_Cal2D.Sample(sampler_Cal3D",s);self.assertNotIn(b"sampler_Cal2D",s);self.assertEqual(s.count(b".Sample("),3)
    def test_authored_calibration(self):
        m=mod([(None,"texture2D",0,0),(None,"texture3D",0,2),(None,"textureCube",0,4)],[(None,0,3),(None,0,5)],[[[0,0],[0,3]],[[0,2],[0,3]],[[0,4],[0,5]]],[])
        t={0x08000000:("_Cal2D",-1),0x08000002:("_Cal3D",0x08000003),0x08000004:("_CalCube",0x08000005)}
        r=calibrate_control([t],[m]);self.assertEqual(r["shared_sentinel"],-1);self.assertTrue(r["shared_sentinel_calibrated"])
        t[0x08000000]=("_Cal2D",0x08000003)
        r=calibrate_control([t],[m]);self.assertFalse(r["shared_sentinel_calibrated"]);self.assertEqual(r["authored_explicit_shared_index_rows"],1)
    def test_source_edge_and_calibration_separate(self):
        orig=mod([("a","texture2D",1,0),("b","texture2D",1,1)],[("s",2,3)],[[[1,0],[2,3]],[[1,1],[2,3]]],[])
        act=mod([(None,"texture2D",0,4),(None,"texture2D",0,5)],[(None,0,6)],[[[0,4],[0,6]],[[0,5],[0,6]]],[])
        t={0x08000004:("a",-1),0x08000005:("b",0x08000006)}
        r=check_table(t,act,orig,{});self.assertTrue(r["original_named_edges_exact"]);self.assertFalse(r["extended_metadata_map_exact"])
        r=check_table(t,act,orig,{"shared_sentinel_calibrated":True,"shared_sentinel":-1});self.assertTrue(r["extended_metadata_map_exact"])
        self.assertFalse(r["runtime_binding_verified"])
    def test_all_explicit_metadata_independent_of_sentinel(self):
        m=mod([("a","texture2D",0,4)],[("s",0,6)],[[[0,4],[0,6]]],[])
        self.assertTrue(check_table({0x08000004:("a",0x08000006)},m,m,{})["extended_metadata_map_exact"])
    def test_ambiguous_graph_and_unknown_tag_rejected(self):
        m=mod([("a","texture2D",0,4)],[("s",0,6),("t",0,7)],[[[0,4],[0,6]],[[0,4],[0,7]]],[])
        self.assertIsNone(graph(m));self.assertFalse(check_table({0x08000004:("a",-1)},m,m,{})["extended_metadata_map_exact"])
