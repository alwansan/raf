import unittest
from tools.gt_distinct_rank_provider_closure import audit as a

class ProviderPlan(unittest.TestCase):
    def test_prior_observed_not_install(self):
        self.assertEqual(a.prior()["new_unproved_texture_targets"],39)
    def test_weighted_unique_provider(self):
        g={"a.resS":[1,2,3],"b.resS":[4],"c.resS":[5,6]}
        r={"Raft_Data/"+k:("plain",n,"x") for k,n in (("a.resS",5),("b.resS",3),("c.resS",5))}
        rows,total=a.provider_plan(g,r,set(),cap=8,single=6)
        self.assertEqual([(x[0],x[3]) for x in rows],[("a.resS","selected"),("c.resS","aggregate_cap"),("b.resS","selected")])
        self.assertEqual(total,8)
    def test_existing_and_missing_and_single_cap(self):
        g={"a.resS":[1],"b.resS":[2],"c.resS":[3]}
        r={"Raft_Data/a.resS":("plain",20,"x"),"Raft_Data/b.resS":("plain",20,"x")}
        rows,total=a.provider_plan(g,r,{"a.resS"},cap=8,single=6)
        self.assertEqual({x[0]:x[3] for x in rows},{"a.resS":"already_verified","b.resS":"single_cap","c.resS":"missing_manifest"})
        self.assertEqual(total,0)
    def test_existing_total_budget(self):
        rows,total=a.provider_plan({"a.resS":[1]},{"Raft_Data/a.resS":("plain",4,"x")},set(),total=5,cap=8,single=8)
        self.assertEqual((rows[0][3],total),("aggregate_cap",5))
    def test_population_fail_closed(self):
        docs=dict.fromkeys(range(14));targets={i:[i] for i in range(42)};known={0,1,2}
        self.assertTrue(a.matching_population(docs,targets,56,14,0,0,known))
        self.assertFalse(a.matching_population(docs,targets,56,14,1,0,known))
        targets[2]=[1,2]
        self.assertFalse(a.matching_population(docs,targets,56,14,0,0,known))
    def test_population_no_alias_or_missing_known(self):
        docs=dict.fromkeys(range(14));targets={i:[i] for i in range(42)}
        self.assertFalse(a.matching_population(docs,targets,56,14,0,0,{0,1,99}))
        self.assertFalse(a.matching_population(docs,targets,55,14,0,0,{0,1,2}))
if __name__=="__main__":unittest.main()
