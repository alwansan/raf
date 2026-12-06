"""Synthetic selection and replay controls; original acquisition prohibited."""
import unittest
from scripts.gt_original_scene_hierarchy_original_audit import discover,select_pairs

def d(label,body):return (label+":\n"+body).encode()
def t(children=(),father=0):
    body="  m_Father: {fileID: %d}\n"%father
    body+="  m_Children:"+("\n"+"".join("  - {fileID: %d}\n"%i for i in children) if children else " []\n")
    return d("Transform",body)

class Controls(unittest.TestCase):
    def graph(self,h,docs,seeds,**kwargs):
        calls=[]
        def load(ids):
            calls.append(set(ids));return {i:docs[i] for i in ids}
        a,b,c,s=discover(h,set(seeds),load,**kwargs)
        self.assertEqual(len(c),b["frontier_origin_counts"][3])
        self.assertEqual(len(s),min(24,len(c)))
        self.assertEqual(len({i for _,i in s}),len(s))
        return a,b,c,s,calls
    def test_parent_round_robin(self):
        self.assertEqual(select_pairs([(2,9),(1,8),(1,7),(2,6),(1,5)],4),[(1,5),(2,6),(1,7),(2,9)])
    def test_input_order(self):
        a=[(4,8),(4,9),(6,10)]
        self.assertEqual(select_pairs(a),select_pairs(list(reversed(a))))
    def test_empty(self):self.assertEqual(select_pairs([]),[])
    def test_duplicate(self):
        with self.assertRaises(ValueError):select_pairs([(1,3),(1,3)])
    def test_shared_child(self):
        with self.assertRaises(ValueError):select_pairs([(1,3),(2,3)])
    def test_self_pair(self):
        with self.assertRaises(ValueError):select_pairs([(1,1)])
    def test_bound(self):
        self.assertEqual(len(select_pairs([(1,i) for i in range(2,40)])),24)
        with self.assertRaises(ValueError):select_pairs([(1,2)],25)
    def test_depth_zero(self):
        h={i:(4,False) for i in range(1,4)}
        a,b,c,s,calls=self.graph(h,{1:t([2,3])},[1],max_depth=0)
        self.assertEqual(calls,[{1}]);self.assertEqual(s,[(1,2),(1,3)])
    def test_first_discovery_parent(self):
        h={i:(4,False) for i in range(1,4)}
        a,b,c,s,calls=self.graph(h,{1:t([3]),2:t([3])},[1,2],max_depth=0)
        self.assertEqual(s,[(1,3)])
        self.assertEqual(a["already_discovered_local_edges"],1)
    def test_prior_other_route(self):
        h={i:(4,False) for i in range(1,3)}
        a,b,c,s,calls=self.graph(h,{1:d("Transform","  other: {fileID: 2}\n  m_Children:\n  - {fileID: 2}\n")},[1],max_depth=0)
        self.assertEqual(s,[]);self.assertEqual(b["frontier_origin_counts"][5],1)
    def test_visited_not_selected(self):
        h={i:(4,False) for i in range(1,4)}
        a,b,c,s,calls=self.graph(h,{1:t([2,3]),2:t([],1)},[1],max_nodes=2)
        self.assertEqual(s,[(1,3)]);self.assertEqual(calls,[{1},{2}])
    def test_unknown_and_missing(self):
        h={1:(4,False),2:(9999,False),3:(4,False)}
        a,b,c,s,calls=self.graph(h,{1:t([2,3,99])},[1],max_depth=0)
        self.assertEqual(s,[(1,3)]);self.assertEqual(a["missing_local_edges"],1)
        self.assertEqual(b["frontier_origin_counts"][4],1)
    def test_stripped_frontier_preserved(self):
        h={1:(4,False),2:(4,True)}
        a,b,c,s,calls=self.graph(h,{1:t([2])},[1],max_depth=0)
        self.assertEqual(s,[(1,2)]);self.assertEqual(b["frontier_kind_counts"][6],1)
    def test_invalid_document(self):
        a,b,c,s,calls=self.graph({1:(4,False)},{1:d("Transform","  a: {fileID: 2, extra: 1}\n")},[1])
        self.assertEqual(s,[]);self.assertEqual(a["outcomes"][3],1)
if __name__=="__main__":unittest.main()
