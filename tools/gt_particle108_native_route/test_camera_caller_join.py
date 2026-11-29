import unittest
from tools.gt_particle108_native_route import camera_caller_join as j
class CallerJoin(unittest.TestCase):
    def rows(self):
        cats=["constant_depth_on"]*4+["constant_depth_off"]*10+["typed_get_or_depth_bit"]*2+["other_or_unproven"]
        return [dict(ns="N",name=str(i),joinable=True,category=c,receiver="other_or_unproven") for i,c in enumerate(cats)]
    def test_exact_scope_partition(self):
        rows=self.rows();rows[3]["joinable"]=False
        r=j.partitions(rows,{("N","0")},{("N","1")},{("N",str(i)) for i in range(4)})
        self.assertEqual(r["caller_scope_counts"],dict(camera_object=1,camera_ancestor=1,scene_other=1,unjoinable=1,not_observed=13))
    def test_case_sensitive(self):
        r=j.partitions(self.rows(),{("n","0")},set(),{("n","0")})
        self.assertEqual(r["caller_scope_counts"],{"not_observed":17})
    def test_prior_counts_rejected(self):
        rows=self.rows();rows[0]["category"]="constant_depth_off"
        with self.assertRaises(j.ctx.Reject):j.partitions(rows,set(),set(),set())
    def test_scope_conservation(self):
        with self.assertRaises(j.ctx.Reject):j.partitions(self.rows(),{("N","0")},set(),set())
    def test_private_identifier_not_exported(self):
        rows=self.rows();rows[0].update(ns="PrivateNamespaceSentinel",name="PrivateClassSentinel")
        r=j.partitions(rows,set(),set(),set())
        self.assertNotIn("PrivateNamespaceSentinel",str(r));self.assertNotIn("PrivateClassSentinel",str(r))
if __name__=="__main__":unittest.main()
