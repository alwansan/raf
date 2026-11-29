import unittest
import numpy as np
from tools.gt_top_engine_route_draw import audit

class Contract(unittest.TestCase):
    def fixture(self):
        pairs=list(range(8));out={}
        for s in audit.SCENARIOS:
            mask=1 if s=="lightmap" else 0
            c=1 if s=="lightmap" else 0
            clear=np.zeros((4,4,4),np.float32)
            marker=np.tile(np.array([mask,mask,c,1],np.float32),(4,4,1))
            oracles={p:np.full((4,4,4),p+1,np.float32) for p in pairs}
            out[s]=[dict(clear=clear.copy(),marker=marker.copy(),routed=oracles[mask].copy(),
                         repeat=oracles[mask].copy(),oracles={p:v.copy() for p,v in oracles.items()}) for _ in range(3)]
        return out,pairs
    def test_exact_unique(self):
        self.assertEqual(audit.compare_context(*self.fixture())["status"],audit.STATUS)
    def test_wrong_oracle(self):
        cap,p=self.fixture()
        for row in cap["lightmap"]:row["routed"]=row["repeat"]=row["oracles"][2].copy()
        self.assertNotEqual(audit.compare_context(cap,p)["status"],audit.STATUS)
    def test_tied_oracle(self):
        cap,p=self.fixture()
        for row in cap["baseline"]:row["oracles"][3]=row["routed"].copy()
        self.assertNotEqual(audit.compare_context(cap,p)["status"],audit.STATUS)
    def test_nonrepeat(self):
        cap,p=self.fixture();cap["baseline"][0]["repeat"][:]=0
        self.assertNotEqual(audit.compare_context(cap,p)["status"],audit.STATUS)
    def test_orphan(self):
        cap,p=self.fixture();cap["baseline"][0]["marker"][...,:2]=8
        with self.assertRaises(ValueError):audit.compare_context(cap,p)
    def test_stage_disagreement(self):
        cap,p=self.fixture();cap["baseline"][0]["marker"][...,1]=1
        with self.assertRaises(ValueError):audit.compare_context(cap,p)
    def test_sentinel(self):
        cap,p=self.fixture();cap["baseline"][0]["routed"][:]=[-101,-102,-103,1]
        with self.assertRaises(ValueError):audit.compare_context(cap,p)
    def test_empty(self):
        cap,p=self.fixture();cap["baseline"][0]["marker"][:]=0
        with self.assertRaises(ValueError):audit.compare_context(cap,p)
    def test_route_no_first_program_fallback(self):
        s=audit.routed(["A","B","C","D","E"],{p:"// route "+str(p) for p in range(8)})
        self.assertEqual(s.count("#elif "),7)
        self.assertIn("!defined(A) && !defined(B)",s)
        self.assertIn("float4(-101,-102,-103,1)",s)
        self.assertEqual(s.count("// route 0"),1)
    def test_unmatched_population(self):
        with self.assertRaises(ValueError):audit.routed(["A","B","C","D","E"],{0:"// one"})
if __name__=="__main__":unittest.main()
