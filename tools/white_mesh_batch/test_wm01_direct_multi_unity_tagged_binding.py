import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_tagged_binding import history,decode,check_tagged_table,MODE
from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import encode,matches

def module(images,samplers,pairs):
    d=[dict(kind="separate_images",name=n,type="texture2D",set=s,binding=b,array=[]) for n,s,b in images]
    d.extend(dict(kind="separate_samplers",name=n,type="sampler",set=s,binding=b,array=[]) for n,s,b in samplers)
    return dict(descriptors=d,sampled_pairs=dict(pairs=pairs,unknown=0,total=len(pairs)))

class MultiUnityTaggedBinding(unittest.TestCase):
    def test_history(self):history()
    def test_full_word_decode(self):
        self.assertEqual(decode(0x08000007),(0,7))
        for n in (0,0x08000107,0x09000007,-1,0x08010007):self.assertIsNone(decode(n))
        self.assertEqual(encode(MODE,(0,7)),0x08000007)
        self.assertIsNone(encode(MODE,(1,7)))
        self.assertEqual(matches([(0x08000007,(0,7)),(0x08000009,(0,9))]),[MODE])
    def test_shared_sampler_group_preserved(self):
        original=module([("a",1,0),("b",1,1),("c",1,2)],[("shared",2,3),("other",2,4)],[[[1,0],[2,3]],[[1,1],[2,3]],[[1,2],[2,4]]])
        actual=module([(None,0,8),(None,0,9),(None,0,10)],[(None,0,0),(None,0,1)],[[[0,8],[0,0]],[[0,9],[0,0]],[[0,10],[0,1]]])
        table={0x08000008:("a",0x08000000),0x08000009:("b",0x08000000),0x0800000a:("c",0x08000001)}
        r=check_tagged_table(table,actual,original)
        self.assertTrue(r["tagged_metadata_map_exact"]);self.assertTrue(r["original_named_sampler_edge_groups_exact"]);self.assertFalse(r["runtime_binding_verified"])
        table[0x08000008]=("c",0x08000000);table[0x0800000a]=("a",0x08000001)
        r=check_tagged_table(table,actual,original)
        self.assertTrue(r["tagged_metadata_map_exact"]);self.assertFalse(r["original_named_sampler_edge_groups_exact"])
    def test_tag_or_pair_drift_fails(self):
        original=module([("a",0,0)],[("s",0,1)],[[[0,0],[0,1]]])
        actual=module([(None,0,0)],[(None,0,1)],[[[0,0],[0,1]]])
        r=check_tagged_table({0x08000100:("a",0x08000001)},actual,original)
        self.assertFalse(r["tagged_metadata_map_exact"]);self.assertEqual(r["unsupported_index_rows"],1)
        actual["sampled_pairs"]["pairs"]=[[[0,0],[0,9]]]
        r=check_tagged_table({0x08000000:("a",0x08000001)},actual,original)
        self.assertFalse(r["actual_sampled_edges_exact"])
