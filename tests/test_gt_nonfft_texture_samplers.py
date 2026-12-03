import unittest
from scripts.gt_nonfft_texture_samplers import classify,sampler_census

class Controls(unittest.TestCase):
    def test_absent_and_sentinel(self):
        self.assertEqual([classify(r,"k",[]) for r in ({},{"k":-1},{"k":4294967295})],[0,1,1])
    def test_unsupported(self):
        self.assertEqual([classify({"k":v},"k",[]) for v in (True,None,"1",-2,65536)],[2]*5)
    def test_exact_class_space_and_count(self):
        self.assertEqual(classify({"k":2},"k",[(4,0,2,1)]),3)
        self.assertEqual(classify({"k":2},"k",[(2,0,2,1),(4,1,2,1)]),5)
    def test_ambiguous_and_nonscalar(self):
        self.assertEqual(classify({"k":2},"k",[(4,0,2,1)]*2),4)
        self.assertEqual(classify({"k":2},"k",[(4,0,2,2)]),4)
    def test_forward_reverse_shared(self):
        f,r=sampler_census([{"samplerBindPoint":2},{"samplerBindPoint":2},{"samplerBindPoint":3}],[(4,0,2,1),(4,0,3,1),(4,0,4,1)])
        self.assertEqual(f[0],[0,0,0,3,0,0]);self.assertEqual(r[0],[1,1,1])
        self.assertEqual(f[1],[3,0,0,0,0,0]);self.assertEqual(r[1],[3,0,0])
    def test_duplicate_declarations_rejected(self):
        with self.assertRaises(ValueError):sampler_census([],[(4,0,1,1)]*2)
