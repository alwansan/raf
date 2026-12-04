import unittest
from pathlib import Path
from scripts.gt_full_nonfft_projected_resource_editor_query import editor_query
from test_gt_full_nonfft_projected_resource_keys import fixture

def args():
    keys,paths,groups,before=fixture();project=Path("/private/test")
    gids={k:format(k+1,"032x") for k in groups}
    pairs=[];rows=[]
    for k in range(7):
        old=project/"Assets"/paths[k];new=old.with_suffix(".compute")
        pairs.append((old,new,b"synthetic",b"meta"))
        rows.append(dict(file=str(k)+".compute",guid=gids[k],target=new.name))
    return [keys,paths,groups,before,gids,pairs,rows,project]

class Controls(unittest.TestCase):
    def test_five_exact_keys_two_no_key(self):
        rows,r=editor_query(*args())
        self.assertEqual([x["keyJoined"] for x in rows],[True]*5+[False]*2)
        self.assertEqual([x["sourceKey"] for x in rows[:5]],["key"+str(i) for i in range(5)])
        self.assertEqual([x["exportedKey"] for x in rows[:5]],["Key"+str(i) for i in range(5)])
        self.assertEqual([(x["sourceKey"],x["exportedKey"]) for x in rows[5:]],[("","")]*2)
        self.assertFalse(r["source_key_runtime_verified"])
    def test_wrong_guid_rejected(self):
        a=args();a[6][0]["guid"]=a[4][1]
        with self.assertRaisesRegex(ValueError,"pair_identity"):editor_query(*a)
    def test_wrong_target_rejected(self):
        a=args();a[6][0]["target"]="Different.compute"
        with self.assertRaisesRegex(ValueError,"pair_identity"):editor_query(*a)
    def test_excluded_pair_rejected(self):
        a=args();old=a[7]/"Assets"/a[1][7]
        a[5][0]=(old,old.with_suffix(".compute"),b"x",b"y")
        with self.assertRaisesRegex(ValueError,"admitted_pair"):editor_query(*a)
    def test_duplicate_guid_rejected(self):
        a=args();a[4][8]=a[4][0]
        with self.assertRaisesRegex(ValueError,"guid_population"):editor_query(*a)
