import unittest
from tools.gt_distinct_rank_owner_closure import audit as a
from tools.gt_top_engine_mip_import import audit as base
class OwnerClosureTests(unittest.TestCase):
    def test_history(self):a.history()
    def test_only_referenced(self):
        records={"Raft_Data/sharedassets2.assets":("plain",20,"x"),"Raft_Data/sharedassets3.assets":("plain",30,"y")}
        rows=a.owner_plan({"sharedassets2.assets":[1,2]}, {},records)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0][3],"eligible")
    def test_missing_manifest(self):
        self.assertEqual(a.owner_plan({"sharedassets2.assets":[1]}, {},{})[0][3],"not_admitted")
    def test_unexpected_owner(self):
        self.assertEqual(a.owner_plan({"unrelated.bin":[1]}, {},{"Raft_Data/unrelated.bin":("plain",20,"x")})[0][3],"not_admitted")
    def test_base_pin(self):
        with self.assertRaises(base.Failure):a.owner_plan({"sharedassets0.assets":[1]},{"sharedassets0.assets":(1,"x")},{"Raft_Data/sharedassets0.assets":("plain",1,"y")})
    def test_size(self):
        self.assertEqual(a.owner_plan({"sharedassets2.assets":[1]}, {},{"Raft_Data/sharedassets2.assets":("plain",a.SINGLE_CAP+1,"x")})[0][3],"owner_too_large")
    def test_weighted_budget(self):
        groups={f"sharedassets{i}.assets":list(range(i)) for i in (1,2,3)}
        records={"Raft_Data/"+k:("plain",a.SINGLE_CAP,"x") for k in groups}
        plan=a.selection(a.owner_plan(groups,{},records))
        self.assertEqual([x[3] for x in plan],["selected","selected","aggregate_cap"])
        self.assertEqual([len(x[1]) for x in plan],[3,2,1])
    def test_no_stream_acquisition(self):
        source=(a.Path(a.__file__)).read_text()
        self.assertIn("stream_acquisition_attempted=False",source)
        self.assertEqual(source.count("src.acquire("),1)
if __name__=="__main__":unittest.main()
