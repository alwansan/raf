"""Authored fixtures only: bounded graph traversal, no original resource."""
import unittest
from scripts.gt_original_scene_dependency_closure import closure,bucket

G="1234567890abcdef1234567890abcdef"
def doc(label,refs):
    return (label+":\n"+"".join("  r%d: %s\n"%(i,r) for i,r in enumerate(refs))).encode()
def ptr(n):return "{fileID: %d}"%n
def ext(n,t):return "{fileID: %d, guid: %s, type: %d}"%(n,G,t)

class Controls(unittest.TestCase):
    def run_graph(self,h,d,seeds=(1,),**kw):
        calls=[]
        def load(ids):
            calls.append(set(ids))
            return {i:d[i] for i in ids}
        q=closure(h,set(seeds),load,**kw)
        self.assertEqual(sum(q["outcomes"]),q["visited"])
        self.assertEqual(q["frontier"]+q["visited"],q["discovered"])
        self.assertEqual(sum(q["depth_counts"]),q["visited"])
        return q,calls
    def test_cycle_and_duplicate(self):
        h={1:(1,False),2:(4,False)}
        d={1:doc("GameObject",[ptr(2),ptr(2)]),2:doc("Transform",[ptr(1)])}
        q,c=self.run_graph(h,d)
        self.assertEqual(c,[{1},{2}]);self.assertEqual(q["local_edges"],3)
        self.assertEqual(q["already_discovered_local_edges"],2)
        self.assertTrue(q["local_closure_complete"])
    def test_external_and_null(self):
        q,_=self.run_graph({1:(114,False)},{1:doc("MonoBehaviour",[ptr(0),ext(7,2),ext(7,2),ext(8,3)])})
        self.assertEqual(q["external_edges"],[2,1]);self.assertEqual(q["distinct_external"],2)
        self.assertEqual(q["null_edges"],1)
        self.assertTrue(q["local_closure_complete"])
    def test_missing(self):
        q,_=self.run_graph({1:(1,False)},{1:doc("GameObject",[ptr(99),ptr(99)])})
        self.assertEqual(q["missing_local_edges"],2);self.assertEqual(q["distinct_missing_local"],1)
        self.assertFalse(q["local_closure_complete"])
    def test_depth_bound(self):
        h={1:(1,False),2:(4,False),3:(4,False)}
        d={1:doc("GameObject",[ptr(2)]),2:doc("Transform",[ptr(3)])}
        q,c=self.run_graph(h,d,max_depth=1)
        self.assertEqual(c,[{1},{2}]);self.assertEqual(q["frontier"],1)
        self.assertFalse(q["local_closure_complete"])
    def test_node_bound(self):
        h={i:(1,False) for i in range(1,5)}
        q,c=self.run_graph(h,{1:doc("GameObject",[ptr(4),ptr(3),ptr(2)]),2:doc("GameObject",[ptr(0)])},max_nodes=2)
        self.assertEqual(c,[{1},{2}]);self.assertEqual(q["frontier"],2)
        self.assertFalse(q["local_closure_complete"])
    def test_stripped(self):
        q,c=self.run_graph({1:(1,False),2:(4,True)},{1:doc("GameObject",[ptr(2)])})
        self.assertEqual(c,[{1}]);self.assertEqual(q["outcomes"],[1,1,0,0])
        self.assertFalse(q["local_closure_complete"])
    def test_unsupported(self):
        q,c=self.run_graph({1:(1,False),2:(9999,False)},{1:doc("GameObject",[ptr(2)])})
        self.assertEqual(c,[{1}]);self.assertEqual(q["outcomes"],[1,0,1,0])
        self.assertFalse(q["local_closure_complete"])
    def test_bad_document(self):
        q,_=self.run_graph({1:(1,False)},{1:doc("Transform",[ptr(0)])})
        self.assertEqual(q["outcomes"],[0,0,0,1]);self.assertFalse(q["local_closure_complete"])
    def test_ambiguous_pointer(self):
        q,_=self.run_graph({1:(1,False)},{1:doc("GameObject",["{fileID: 2, extra: 1}"])})
        self.assertEqual(q["outcomes"],[0,0,0,1]);self.assertFalse(q["local_closure_complete"])
    def test_duplicate_key(self):
        q,_=self.run_graph({1:(1,False)},{1:b"GameObject:\n  a: 0\n  a: 1\n"})
        self.assertEqual(q["outcomes"],[0,0,0,1])
    def test_load_partition(self):
        with self.assertRaises(ValueError):closure({1:(1,False)},{1},lambda _: {})
    def test_bounds(self):
        for args in (dict(max_nodes=0),dict(max_nodes=65),dict(max_depth=4),dict(max_depth=-1)):
            with self.subTest(args=args),self.assertRaises(ValueError):
                closure({1:(1,False)},{1},lambda _: {},**args)
    def test_multiple_seeds(self):
        h={1:(1,False),2:(4,False)}
        q,c=self.run_graph(h,{1:doc("GameObject",[ptr(2)]),2:doc("Transform",[ptr(1)])},seeds=(1,2))
        self.assertEqual(c,[{1,2}]);self.assertEqual(q["already_discovered_local_edges"],2)
        self.assertTrue(q["local_closure_complete"])
    def test_direct_buckets(self):
        self.assertEqual([bucket(x) for x in [(1,False),(4,False),(224,False),(114,False),(33,False),(999,False),(1,True),None]],[0,1,1,2,3,4,5,6])
if __name__=="__main__":unittest.main()
