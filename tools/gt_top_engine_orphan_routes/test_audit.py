import unittest
from tools.gt_top_engine_orphan_routes import audit
class Orphans(unittest.TestCase):
    def v(self,bits,bucket=0,tier=0):
        return dict(player_bucket=bucket,original_variant_metadata=dict(m_KeywordIndices=bits,m_ShaderHardwareTier=tier))
    def p(self,bits,bucket=0,tier=0,pass_id=0):
        return {"subshader":0,"pass":pass_id,"fs":self.v(bits,bucket,tier)}
    def orphan(self,bits):
        return {"subshader":0,"pass":0,"variant":self.v(bits)}
    def check(self,bits,fs):
        return audit.projection(self.orphan(bits),fs,["A","B","C"])
    def test_unique_subset(self):
        x=self.check([0,1,2],[self.p([0,1]),self.p([0])]);self.assertEqual(x["kind"],"unique_one_bit_subset");self.assertEqual(x["removed"],{"C"})
    def test_ambiguous(self):
        self.assertEqual(self.check([0,1,2],[self.p([0,1]),self.p([0,2])])["kind"],"ambiguous_subset")
    def test_cross_pass_rejected(self):
        self.assertEqual(self.check([0,1],[self.p([0],pass_id=1)])["kind"],"no_subset")
    def test_cross_bucket_rejected(self):
        self.assertEqual(self.check([0,1],[self.p([0],bucket=1)])["kind"],"no_subset")
    def test_cross_tier_rejected(self):
        self.assertEqual(self.check([0,1],[self.p([0],tier=1)])["kind"],"no_subset")
    def test_exact_set_not_projected(self):
        self.assertEqual(self.check([0,1],[self.p([1,0]),self.p([0])])["kind"],"exact_set_metadata_difference")
    def test_more_than_one_bit(self):
        self.assertEqual(self.check([0,1,2],[self.p([0])])["kind"],"multiple_removed_bits")
    def test_incompatible_extra_bit(self):
        self.assertEqual(self.check([0,1],[self.p([0,2])])["kind"],"no_subset")
    def test_duplicate_indices(self):
        with self.assertRaises(ValueError):self.check([0,0],[self.p([])])
    def test_empty_raw_table_inventory(self):
        a,b,c,d,e=audit.inventory([(0,b"plain parameter bytes")],set())
        self.assertEqual((a,b,c,d,e),(set(),set(),{},{},0))
if __name__=="__main__":unittest.main()
