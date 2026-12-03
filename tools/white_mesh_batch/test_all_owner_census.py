"""Authored manifest population and budget controls."""
import unittest
from tools.white_mesh_batch import all_owner_census as r
class Controls(unittest.TestCase):
    def fixture(self):
        return {"Raft_Data/"+n:("plain",1024,"0"*64) for n in r.SCENES+r.RESOURCES}
    def test_population(self):
        rows,n=r.owner_plan(self.fixture());self.assertEqual(len(rows),82);self.assertEqual(n,82*1024)
    def test_missing_owner_rejected(self):
        rows=self.fixture();rows.pop("Raft_Data/level39")
        with self.assertRaisesRegex(ValueError,"original_owner_population"):r.owner_plan(rows)
    def test_single_budget(self):
        rows=self.fixture();rows["Raft_Data/level39"]=("plain",r.MAX_SINGLE+1,"0"*64)
        with self.assertRaisesRegex(ValueError,"original_owner_budget"):r.owner_plan(rows)
    def test_aggregate_budget(self):
        rows={k:("plain",r.MAX_SINGLE,"0"*64) for k in self.fixture()}
        with self.assertRaisesRegex(ValueError,"original_owner_budget"):r.owner_plan(rows)
    def test_safe_group_empty(self):
        a=r.safe_group(r.new_group());self.assertEqual(a["distinct_matching_materials"],0)
    def test_history(self):
        r.history()
if __name__=="__main__":unittest.main()
