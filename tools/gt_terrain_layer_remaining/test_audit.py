import copy
import json
import unittest
from collections import Counter
from tools.gt_terrain_layer_remaining import audit as a

O="sharedassets29.assets"
P="sharedassets35.assets"
R="sharedassets29.assets.resS"

def row(owner,local,unresolved=False):
    # Deliberately reuse one target across all links.
    targets=Counter({(owner,7):local})
    result=("strict_reader_unresolved",None,False) if unresolved else (a.BOUNDED,R,True)
    return a.summarize_owner(owner,targets,{(owner,7):result})

class Controls(unittest.TestCase):
    def test_pinned_plan(self):
        rows,_,scope=a.plan()
        self.assertEqual(set(rows),{O,P})
        self.assertEqual(sum(v["bytes"] for v in rows.values()),36043492)
        self.assertEqual(sum(v["layer_count"] for v in scope.values()),11)
    def test_duplicate_links_distinct_targets(self):
        x=row(O,10)
        self.assertEqual(x["distinct_texture_targets"],1)
        self.assertEqual(x["link_weighted_states"],{a.BOUNDED:10})
        self.assertEqual(x["manifest_stream_provider_candidate_counts"],{R:1})
    def test_cross_owner_same_id_not_alias(self):
        x=a.summarize({O:row(O,10),P:row(P,11)})
        self.assertEqual(x["status"],a.PASS)
        self.assertEqual(x["distinct_texture_targets"],2)
        self.assertEqual(x["local_texture_links"],21)
        self.assertEqual(x["exact_null_links"],12)
        self.assertFalse(x["texture_payload_or_importer_verified"])
        self.assertFalse(x["stream_payload_read"])
    def test_collect_targets_and_null(self):
        q={"m_DiffuseTexture":{"local_typed_header":5},
           "m_NormalMapTexture":{"local_typed_header":5},
           "m_MaskMapTexture":{"exact_null":5}}
        obs={"counts":{"headers":5,"typed_headers":5,"strict_decoded":5},
             "headers":set(range(1,200)),
             "candidates":{"m_DiffuseTexture":[("local_candidate",(O,7))]*5,
                           "m_NormalMapTexture":[("local_candidate",(O,7))]*5,
                           "m_MaskMapTexture":[("exact_null",None)]*5}}
        self.assertEqual(a.collect_targets(O,obs,q),Counter({(O,7):10}))
        obs["candidates"]["m_NormalMapTexture"][0]=("external_candidate",(P,7))
        with self.assertRaises(Exception): a.collect_targets(O,obs,q)
    def test_unknown_never_passes(self):
        x=a.summarize({O:row(O,10,True),P:row(P,11)})
        self.assertNotEqual(x["status"],a.PASS)
        self.assertNotIn("path_id",json.dumps(x))
    def test_reject_invalid_results(self):
        t=Counter({(O,7):10})
        for result in ((a.BOUNDED,"private/path",True),("inline_nonempty",R,True),
                       ("arbitrary private error",None,False),("strict_reader_unresolved",None,True)):
            with self.assertRaises(Exception): a.summarize_owner(O,t,{(O,7):result})
        with self.assertRaises(Exception): a.summarize_owner(O,t,{(P,7):(a.BOUNDED,R,True)})
    def test_aggregate_partition_rejects_drift(self):
        p=row(P,11)
        p["local_links"]=10
        with self.assertRaises(Exception): a.summarize({O:row(O,10),P:p})
    def test_descriptor_boundary(self):
        m={R:(100,"plain")}
        t={"image data":b"","m_StreamData":{"path":R,"offset":80,"size":20}}
        self.assertEqual(a.stream.descriptor(t,m),(a.BOUNDED,R))
        t["m_StreamData"]["size"]=21
        self.assertEqual(a.stream.descriptor(t,m),("stream_extent_outside_manifest",None))
