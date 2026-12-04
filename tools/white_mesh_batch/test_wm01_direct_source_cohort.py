import struct,unittest
from tools.white_mesh_batch.wm01_direct_source_cohort import index_observation
class DirectSourceCohort(unittest.TestCase):
    def test_uint16_and_repeat(self):
        q=index_observation(4,0,struct.pack("<6H",0,1,2,1,1,3),[(0,6,0,0,0,4)])
        self.assertEqual(q,dict(submeshes=1,triangles=2,repeated_index_triangles=1,out_of_vertex_range_indices=0))
    def test_uint32_base_and_out_of_range(self):
        q=index_observation(4,1,struct.pack("<3I",0,1,2),[(0,3,0,2,0,4)])
        self.assertEqual(q["out_of_vertex_range_indices"],1)
    def test_invalid_extent_and_overlap(self):
        raw=struct.pack("<6H",0,1,2,0,2,3)
        for ranges in ([(1,3,0,0,0,4)],[(0,9,0,0,0,4)],[(0,3,0,0,0,4),(0,3,0,0,0,4)]):
            with self.assertRaises(ValueError):index_observation(4,0,raw,ranges)
    def test_invalid_types(self):
        with self.assertRaises(ValueError):index_observation(True,0,b"123456",[(0,3,0,0,0,4)])
        with self.assertRaises(ValueError):index_observation(4,False,b"123456",[(0,3,0,0,0,4)])
