import unittest
from collections import Counter
from tools.gt_terrain_alpha_descriptors import audit as a

O="sharedassets1.assets"
R=O+".resS"

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        counts,rows,_,_=a.plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(counts.values()),33)
        self.assertEqual(sum(p["bytes"] for p in rows.values()),233248736)
    def test_link_multiplicity(self):
        q=a.owner_summary(O,2,Counter({(O,3):4}),{(O,3):(a.rem.BOUNDED,R,True)})
        self.assertEqual(q["distinct_alpha_targets"],1)
        self.assertEqual(q["alpha_links"],4)
        self.assertEqual(q["manifest_stream_provider_candidate_counts"],{R:1})
        self.assertEqual(q["manifest_stream_provider_link_counts"],{R:4})
    def test_target_join(self):
        obs={"counts":{"headers":1,"typed_headers":1,"strict_decoded":1},
             "dependency_list_states":{a.FIELD:{"array_nonempty":1}},
             "headers":{a.TARGET:{1,2}},
             "candidates":{a.FIELD:[("local_candidate",(O,1)),("local_candidate",(O,2))]}}
        self.assertEqual(a.collect_targets(O,obs,1,2),Counter({(O,1):1,(O,2):1}))
        obs["candidates"][a.FIELD][1]=("external_candidate",("sharedassets2.assets",2))
        with self.assertRaises(Exception):a.collect_targets(O,obs,1,2)
    def test_no_private_states_or_paths(self):
        for result in (("private exception",None,False),(a.rem.BOUNDED,"private/path",True),
                       ("strict_reader_unresolved",None,True),("inline_nonempty",R,True)):
            with self.assertRaises(Exception):a.owner_summary(O,1,Counter({(O,3):2}),{(O,3):result})
    def test_full_aggregate(self):
        counts={f"sharedassets{i}.assets":1 for i in range(1,33)}
        counts[O]=2
        rows={n:a.owner_summary(n,v,Counter({(n,5):2*v}),{(n,5):("inline_nonempty",None,True)}) for n,v in counts.items()}
        q=a.summarize(counts,rows)
        self.assertEqual(q["status"],a.PASS)
        self.assertEqual(q["distinct_alpha_targets"],32)
        self.assertEqual(q["local_alpha_links"],66)
        self.assertFalse(q["alpha_texture_payload_verified"])
        rows[O]=a.owner_summary(O,2,Counter({(O,5):4}),{(O,5):("strict_reader_unresolved",None,False)})
        self.assertNotEqual(a.summarize(counts,rows)["status"],a.PASS)
    def test_no_aggregate_drift(self):
        counts={f"sharedassets{i}.assets":1 for i in range(1,33)}
        counts[O]=2
        rows={n:a.owner_summary(n,v,Counter({(n,5):2*v}),{(n,5):("inline_nonempty",None,True)}) for n,v in counts.items()}
        rows[O]["alpha_links"]=3
        with self.assertRaises(Exception):a.summarize(counts,rows)
