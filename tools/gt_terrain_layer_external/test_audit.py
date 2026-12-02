import copy
import json
import unittest
from types import SimpleNamespace as S
from tools.gt_terrain_layer_external import audit as a

def fixture():
    owner=a.OWNER
    provider=a.PROVIDER
    candidates={
        "m_DiffuseTexture":[("local_candidate",(owner,1))]*11+[("external_candidate",(provider,1001))]*3,
        "m_NormalMapTexture":[("local_candidate",(owner,2))]*10+[("exact_null",None)]*2+[("external_candidate",(provider,1002))]*2,
        "m_MaskMapTexture":[("exact_null",None)]*14}
    private={owner:{"counts":{"headers":14,"typed_headers":14,"strict_decoded":14},
                    "headers":set(range(1,417)),"candidates":candidates},
             provider:{"headers":{1001,1002},"invalid_headers":0}}
    rows={k:{"status":"OBSERVED","source_verified":True,"source_unchanged":True} for k in private}
    return rows,private

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        rows,_=a.plan()
        self.assertEqual(set(rows),{a.OWNER,a.PROVIDER})
        self.assertEqual(sum(v["bytes"] for v in rows.values()),150866500)
        self.assertEqual(len(rows[a.PROVIDER]["parts"]),3)
    def test_complete_and_duplicates(self):
        x=a.summarize(*fixture())
        self.assertEqual(x["status"],a.PASS)
        self.assertEqual(x["distinct_resolved_target_count"],2)
        self.assertTrue(x["all_75_retained_layer_pointer_states_accounted"])
        self.assertFalse(x["full_dependency_closure_proven"])
        self.assertNotIn("1001",json.dumps(x))
    def test_missing_target(self):
        rows,p=fixture()
        p[a.PROVIDER]["headers"].remove(1001)
        x=a.summarize(rows,p)
        self.assertNotEqual(x["status"],a.PASS)
        self.assertEqual(x["external_candidate_resolution_states"]["m_DiffuseTexture"]["target_class_or_identity_unproven"],3)
    def test_unobserved_provider(self):
        rows,p=fixture()
        del p[a.PROVIDER]
        rows[a.PROVIDER]={"status":"INCONCLUSIVE","source_verified":False}
        x=a.summarize(rows,p)
        self.assertNotEqual(x["status"],a.PASS)
        self.assertEqual(x["external_candidate_resolution_states"]["m_NormalMapTexture"]["provider_not_observed"],2)
    def test_wrong_provider(self):
        rows,p=fixture()
        p[a.OWNER]["candidates"]["m_DiffuseTexture"][-1]=("external_candidate",("private.invalid",1001))
        x=a.summarize(rows,p)
        self.assertNotEqual(x["status"],a.PASS)
        self.assertFalse(x["baseline_replay_matches_retained_owner"])
        self.assertNotIn("private.invalid",json.dumps(x))
    def test_baseline_null_drift(self):
        rows,p=fixture()
        p[a.OWNER]["candidates"]["m_MaskMapTexture"][0]=("absent",None)
        self.assertNotEqual(a.summarize(rows,p)["status"],a.PASS)
    def test_target_class_identity(self):
        def obj(i,name,cid):
            return S(path_id=i,type=S(name=name,value=cid),
                     read_typetree=lambda **kw: self.fail("target payload read"))
        env=S(file=S(unity_version=a.layer.dep.shapes.EXPECTED_VERSION,
                     objects={1001:obj(1001,"Texture2D",28),1002:obj(1002,"Material",21),
                              1003:obj(1003,"Texture2D",21),1004:obj(9999,"Texture2D",28)}))
        x=a.target_headers(env)
        self.assertEqual(x["headers"],{1001})
        self.assertEqual(x["invalid_headers"],2)
        env.file.unity_version="unknown"
        with self.assertRaises(Exception): a.target_headers(env)
    def test_source_recheck_required(self):
        rows,p=fixture()
        rows[a.PROVIDER]["source_unchanged"]=False
        self.assertNotEqual(a.summarize(rows,p)["status"],a.PASS)
