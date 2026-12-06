"""Source-free controls of replay, batching, outcome preservation and load scope."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import reconstruct,audit_nonchild,bounded_endpoint_scan,safe_code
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
class EndpointControls(unittest.TestCase):
    def run_scan(self,b,ids,limit=128):
        with TemporaryDirectory() as d:
            path=Path(d)/"authored.unity";path.write_bytes(b)
            return bounded_endpoint_scan(path,ids,{"a"*32},limit)
    def test_exact_selected_document(self):
        body=comp(2)
        h,d=self.run_scan(b"--- !u!114 &1\n"+body+b"--- !u!1 &2\n"+go([1]),{1})
        self.assertEqual(h,{1:(114,False),2:(1,False)});self.assertEqual(d,{1:body})
    def test_bounded_selected_document(self):
        h,d=self.run_scan(b"--- !u!114 &1\n"+b"x"*130+b"\n--- !u!1 &2\n"+go([1]),{1,2})
        self.assertEqual(d,{1:None,2:go([1])})
        q=audit_nonchild([(0,1,2)],h,lambda ids:{i:d[i] for i in ids})
        self.assertEqual(q["outcomes"][0][3],1)
        self.assertEqual(q["distinct_endpoint_documents_loaded"],1)
        self.assertEqual(q["unavailable_endpoint_documents"],1)
    def test_empty_document(self):
        _,d=self.run_scan(b"--- !u!114 &1\n--- !u!1 &2\n"+go([1]),{1})
        self.assertEqual(d,{1:None})
    def test_missing_document_remains_failure(self):
        with self.assertRaises(ValueError):self.run_scan(b"--- !u!1 &2\n"+go([]),{1})
    def test_duplicate_header_remains_failure(self):
        with self.assertRaises(ValueError):self.run_scan(b"--- !u!1 &2\n"+go([])+b"--- !u!1 &2\n"+go([]),{2})
    def test_unselected_oversize_not_loaded(self):
        _,d=self.run_scan(b"--- !u!114 &1\n"+b"x"*130+b"\n--- !u!1 &2\n"+go([1]),{2})
        self.assertEqual(d,{2:go([1])})
    def test_only_allowlisted_diagnostics(self):
        self.assertEqual(safe_code(ValueError("selected_document_bound")),"selected_document_bound")
        self.assertEqual(safe_code(ValueError("private_name")),"unclassified")
        self.assertEqual(safe_code(KeyError("private_name")),"key_error")
if __name__=="__main__":unittest.main()
