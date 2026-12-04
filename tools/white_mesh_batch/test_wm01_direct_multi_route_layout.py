import unittest
from tools.white_mesh_batch.wm01_direct_multi_route_layout import history,keyword_key,classify

class MultiRouteLayout(unittest.TestCase):
    def test_history(self):history()
    def test_keyword_normalized_but_bucket_not_selected(self):
        k=(3,(("m_ShaderHardwareTier","1"),("m_KeywordIndices","[2, 0]"),("m_GlobalKeywordIndices","null"),("m_LocalKeywordIndices","null")))
        self.assertEqual(keyword_key(k,3),(0,2))
        with self.assertRaises(ValueError):keyword_key(k,2)
    def test_identical_and_conflicting_pairs_separate(self):
        q=classify([((0,),"same"),((0,),"same"),((1,),"a"),((1,),"b"),((2,),"c")],[],[])
        self.assertEqual((q["duplicate_byte_identical_pair_sets"],q["conflicting_pair_sets"],q["unambiguous_singleton_sets"]),(1,1,1))
    def test_orphan_overlap_blocks_singleton_and_never_pairs(self):
        q=classify([((0,),"a")],[(0,),(1,)],[(1,)])
        self.assertEqual((q["paired_sets_with_orphans"],q["unambiguous_singleton_sets"],q["orphan_only_sets"],q["sets_with_both_orphan_stages"]),(1,0,1,1))
