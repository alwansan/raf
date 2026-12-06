"""Authored controls only; no original scene or resource access."""
import unittest
from scripts.gt_original_scene_dependency_frontier import attribute, kind, route

def d(label,body):
    return (label+":\n"+body).encode()

class Controls(unittest.TestCase):
    def run_graph(self,h,docs,seeds=(1,),**kw):
        calls=[]
        def load(ids):
            calls.append(set(ids))
            return {i:docs[i] for i in ids}
        old,q=attribute(h,set(seeds),load,**kw)
        self.assertEqual(sum(q["local_route_counts"]),old["local_edges"])
        self.assertEqual(sum(q["first_discovery_route_counts"]),old["discovered"]-old["seeds"])
        self.assertEqual(sum(q["frontier_kind_counts"]),old["frontier"])
        self.assertEqual(sum(q["frontier_origin_counts"]),old["frontier"])
        self.assertEqual(q["frontier_bodies_loaded"],0)
        return old,q,calls
    def test_owner(self):
        h={1:(114,False),2:(1,False)}
        old,q,c=self.run_graph(h,{1:d("MonoBehaviour","  m_GameObject: {fileID: 2}\n")},max_depth=0)
        self.assertEqual(c,[{1}])
        self.assertEqual(q["frontier_route_kind_matrix"][0],[1,0,0,0,0,0,0])
    def test_component(self):
        h={1:(1,False),2:(4,False),3:(114,False)}
        old,q,c=self.run_graph(h,{1:d("GameObject","  m_Component:\n  - component: {fileID: 2}\n  - component: {fileID: 3}\n")},max_depth=0)
        self.assertEqual(q["frontier_route_kind_matrix"][1],[0,1,1,0,0,0,0])
    def test_hierarchy(self):
        h={1:(4,False),2:(224,False),3:(4,False)}
        old,q,c=self.run_graph(h,{1:d("Transform","  m_Father: {fileID: 2}\n  m_Children:\n  - {fileID: 3}\n")},max_depth=0)
        self.assertEqual(q["frontier_origin_counts"],[0,0,1,1,0,0])
    def test_duplicate_first_discovery(self):
        h={1:(4,False),2:(4,False)}
        old,q,c=self.run_graph(h,{1:d("Transform","  unrelated: {fileID: 2}\n  m_Children:\n  - {fileID: 2}\n")},max_depth=0)
        self.assertEqual(q["local_route_counts"],[0,0,0,1,0,1])
        self.assertEqual(q["frontier_origin_counts"],[0,0,0,0,0,1])
    def test_cap_order(self):
        h={1:(1,False),2:(1,False),3:(1,False),4:(1,False)}
        docs={1:d("GameObject","  a: {fileID: 4}\n  b: {fileID: 3}\n  c: {fileID: 2}\n"),2:d("GameObject","  a: {fileID: 0}\n")}
        old,q,c=self.run_graph(h,docs,max_nodes=2)
        self.assertEqual(c,[{1},{2}]);self.assertEqual(old["frontier"],2)
        self.assertEqual(q["frontier_kind_counts"],[2,0,0,0,0,0,0])
    def test_unknown_and_stripped_frontier(self):
        h={1:(1,False),2:(9999,False),3:(4,True),4:(108,False)}
        old,q,c=self.run_graph(h,{1:d("GameObject","  a: {fileID: 2}\n  b: {fileID: 3}\n  c: {fileID: 4}\n")},max_depth=0)
        self.assertEqual(q["frontier_kind_counts"],[0,0,0,0,1,1,1])
        self.assertEqual(c,[{1}])
    def test_unknown_and_stripped_visited(self):
        h={1:(1,False),2:(9999,False),3:(4,True)}
        old,q,c=self.run_graph(h,{1:d("GameObject","  a: {fileID: 2}\n  b: {fileID: 3}\n")})
        self.assertEqual(old["outcomes"],[1,1,1,0]);self.assertEqual(c,[{1}])
        self.assertFalse(old["local_closure_complete"])
    def test_wrong_target(self):
        h={1:(4,False),2:(1,False)}
        old,q,c=self.run_graph(h,{1:d("Transform","  m_Children:\n  - {fileID: 2}\n")},max_depth=0)
        self.assertEqual(q["frontier_origin_counts"],[0,0,0,0,1,0])
    def test_wrong_shape(self):
        h={1:(4,False),2:(4,False)}
        old,q,c=self.run_graph(h,{1:d("Transform","  m_Children: {fileID: 2}\n")},max_depth=0)
        self.assertEqual(q["frontier_origin_counts"],[0,0,0,0,1,0])
    def test_unknown_component_not_admitted(self):
        self.assertEqual(route(1,("m_Component",0,"component"),9999),4)
        self.assertEqual(route(1,("m_Component",0,"component"),1001),4)
    def test_nested_decoy(self):
        self.assertEqual(route(114,("a","m_GameObject"),1),5)
        self.assertEqual(route(114,("m_GameObject","a"),1),4)
    def test_external_missing_null(self):
        h={1:(1,False)}
        old,q,c=self.run_graph(h,{1:d("GameObject","  a: {fileID: 0}\n  b: {fileID: 8}\n  c: {fileID: 8}\n  d: {fileID: 1, guid: 1234567890abcdef1234567890abcdef, type: 3}\n")})
        self.assertEqual(old["missing_local_edges"],2)
        self.assertEqual(old["distinct_missing_local"],1)
        self.assertEqual(old["external_edges"],[0,1])
        self.assertEqual(old["null_edges"],1)
        self.assertEqual(sum(q["local_route_counts"]),0)
    def test_invalid_document(self):
        old,q,c=self.run_graph({1:(1,False)},{1:d("GameObject","  x: {fileID: 2, extra: 1}\n")})
        self.assertEqual(old["outcomes"],[0,0,0,1])
        self.assertFalse(old["local_closure_complete"])
    def test_multiple_seeds(self):
        h={1:(1,False),2:(1,False),3:(1,False)}
        old,q,c=self.run_graph(h,{1:d("GameObject","  a: {fileID: 2}\n  b: {fileID: 3}\n"),2:d("GameObject","  a: {fileID: 3}\n")},seeds=(1,2),max_depth=0)
        self.assertEqual(old["already_discovered_local_edges"],2)
        self.assertEqual(q["first_discovery_route_counts"],[0,0,0,0,0,1])
    def test_header_kinds(self):
        self.assertEqual([kind(x) for x in [(1,False),(224,False),(114,False),(137,False),(108,False),(999,False),(1,True)]],list(range(7)))
    def test_bad_loader(self):
        with self.assertRaises(ValueError):attribute({1:(1,False)},{1},lambda _: {})
if __name__=="__main__":unittest.main()
