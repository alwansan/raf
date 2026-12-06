"""Source-free controls of replay, batching, outcome preservation and load scope."""
import unittest
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import reconstruct,audit_nonchild
from scripts.gt_original_scene_hierarchy_frontier_gap import uncovered_parent_pairs

def doc(label,body):return (label+":\n"+body).encode()
def go(ids):
    return doc("GameObject","  m_Component:"+
        ("\n"+"".join("  - component: {fileID: %d}\n"%i for i in ids) if ids else " []\n"))
def comp(owner):return doc("MonoBehaviour","  m_GameObject: {fileID: %d}\n"%owner)
def t(father=0,children=()):
    return doc("Transform","  m_Father: {fileID: %d}\n"%father+
        "  m_Children:"+("\n"+"".join("  - {fileID: %d}\n"%i for i in children) if children else " []\n"))
class Controls(unittest.TestCase):
    def load(self,docs,calls):
        def f(ids):
            calls.append(set(ids));return {i:docs[i] for i in ids}
        return f
    def test_reconstruct_ownership(self):
        calls=[];h={1:(114,False),2:(1,False),3:(114,False)}
        _,f,c,s,n=reconstruct(h,{1},self.load({1:comp(2),2:go([1,3])},calls),max_depth=0)
        self.assertEqual(n,[(0,1,2)]);self.assertEqual(c,[]);self.assertEqual(calls,[{1}])
    def test_reconstruct_routes(self):
        h={1:(4,False),2:(4,False),3:(4,False),4:(9999,False)}
        _,f,c,s,n=reconstruct(h,{1},self.load({1:t(2,[3,4])},[]),max_depth=0)
        self.assertEqual(n,[(2,1,2),(4,1,4)]);self.assertEqual(c,[(1,3)])
    def test_first_discovery(self):
        h={1:(114,False),2:(114,False),3:(1,False)}
        _,f,c,s,n=reconstruct(h,{1,2},self.load({1:comp(3),2:comp(3)},[]),max_depth=0)
        self.assertEqual(n,[(0,1,3)])
    def test_batch_cap(self):
        h={1:(1,False),**{i:(114,False) for i in range(2,52)}}
        d={1:go(range(2,52)),**{i:comp(1) for i in range(2,52)}};calls=[]
        a=audit_nonchild([(1,1,i) for i in range(2,52)],h,self.load(d,calls))
        self.assertEqual(a["batch_sizes"],[24,24,2]);self.assertEqual(a["outcomes"][1][7],50)
        self.assertEqual([len(x) for x in calls],[25,25,3]);self.assertEqual(a["distinct_endpoint_documents_loaded"],51)
    def test_all_route_directions(self):
        h={1:(1,False),2:(114,False),3:(114,False),4:(4,False),5:(4,False)}
        d={1:go([2,3]),2:comp(1),3:comp(1),4:t(5),5:t(0,[4])}
        a=audit_nonchild([(0,2,1),(1,1,3),(2,4,5)],h,self.load(d,[]))
        self.assertEqual(a["route_counts"],[1,1,1]);self.assertEqual([x[7] for x in a["outcomes"]],[1,1,1])
    def test_unadmitted_never_loaded(self):
        calls=[];a=audit_nonchild([(4,1,2),(5,1,3)],{},self.load({},calls))
        self.assertEqual(calls,[]);self.assertEqual(a["retained_unadmitted"],[1,1])
    def test_missing_preserved(self):
        calls=[];a=audit_nonchild([(0,1,2)],{1:(114,False)},self.load({},calls))
        self.assertEqual(calls,[]);self.assertEqual(a["outcomes"][0][0],1)
    def test_stripped_preserved(self):
        calls=[];a=audit_nonchild([(1,1,2)],{1:(1,False),2:(114,True)},self.load({},calls))
        self.assertEqual(calls,[]);self.assertEqual(a["outcomes"][1][1],1)
    def test_wrong_class_preserved(self):
        calls=[];a=audit_nonchild([(2,1,2)],{1:(1,False),2:(4,False)},self.load({},calls))
        self.assertEqual(calls,[]);self.assertEqual(a["outcomes"][2][2],1)
    def test_bad_backlink_preserved(self):
        a=audit_nonchild([(0,2,1)],{1:(1,False),2:(114,False)},self.load({1:go([2]),2:comp(9)},[]))
        self.assertEqual(a["outcomes"][0][4],1)
    def test_duplicate_target_rejected(self):
        with self.assertRaises(ValueError):audit_nonchild([(0,1,3),(0,2,3)],{},self.load({},[]))
    def test_child_route_rejected(self):
        with self.assertRaises(ValueError):audit_nonchild([(3,1,2)],{},self.load({},[]))
    def test_load_partition_rejected(self):
        with self.assertRaises(ValueError):audit_nonchild([(0,2,1)],{1:(1,False),2:(114,False)},lambda ids:{})
    def test_population_bound(self):
        with self.assertRaises(ValueError):audit_nonchild([(4,1,i) for i in range(2,93)],{},self.load({},[]))
if __name__=="__main__":unittest.main()
