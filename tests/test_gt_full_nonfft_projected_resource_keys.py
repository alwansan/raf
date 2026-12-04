import unittest
from scripts.gt_full_nonfft_projected_resource_keys import projected_keys

def fixture():
    groups={i:0 if i<7 else i-6 for i in range(9)}
    paths={i:("Resources/Key"+str(i)+".asset" if i in (0,1,2,3,4,7)
              else "Other/Compute"+str(i)+".asset") for i in groups}
    keys={i:"key"+str(i) for i in (0,1,2,3,4,7)}
    files={"Assets/"+p+s:(1,"dummy") for p in paths.values() for s in ("",".meta")}
    files["Assets/Resources/Unrelated.png"]=(1,"dummy")
    return keys,paths,groups,(files,set())

class Controls(unittest.TestCase):
    def test_exact_subset_and_projection(self):
        rows,r=projected_keys(*fixture())
        self.assertEqual(len(rows),5)
        self.assertEqual([x["projected_path"] for x in rows],["Resources/Key"+str(i)+".compute" for i in range(5)])
        self.assertEqual(r["admitted_without_unique_original_key"],2)
        self.assertTrue(r["projected_index_exact"])
        self.assertFalse(r["source_key_runtime_verified"])
    def test_source_collision(self):
        keys,paths,groups,before=fixture()
        before[0]["Assets/Other/Resources/key0.png"]=(1,"dummy")
        with self.assertRaisesRegex(ValueError,"source_key_collision"):
            projected_keys(keys,paths,groups,before)
    def test_destination_collision(self):
        keys,paths,groups,before=fixture()
        before[0]["Assets/Resources/KEY0.compute"]=(1,"dummy")
        with self.assertRaisesRegex(ValueError,"collision"):
            projected_keys(keys,paths,groups,before)
    def test_missing_meta(self):
        keys,paths,groups,before=fixture()
        del before[0]["Assets/"+paths[0]+".meta"]
        with self.assertRaisesRegex(ValueError,"asset_pair"):
            projected_keys(keys,paths,groups,before)
    def test_no_invented_key(self):
        keys,paths,groups,before=fixture()
        keys[5]="key5"
        with self.assertRaisesRegex(ValueError,"source_keys"):
            projected_keys(keys,paths,groups,before)
    def test_excluded_key_not_relabelled(self):
        keys,paths,groups,before=fixture()
        keys[8]=keys.pop(7)
        with self.assertRaisesRegex(ValueError,"source_subset"):
            projected_keys(keys,paths,groups,before)
    def test_case_exact_not_assumed(self):
        keys,paths,groups,before=fixture()
        keys[0]="Key0"
        with self.assertRaisesRegex(ValueError,"source_key_join"):
            projected_keys(keys,paths,groups,before)
