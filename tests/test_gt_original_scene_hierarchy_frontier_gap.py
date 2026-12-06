"""Authored tests only: no original files, Unity process or projection."""
import unittest
from scripts.gt_original_scene_hierarchy_frontier_gap import (
    uncovered_parent_pairs, owner_outcome, classify_nonchild)
from scripts.gt_original_scene_hierarchy_original_audit import select_pairs

def doc(label,body):return (label+":\n"+body).encode()
def go(ids):
    return doc("GameObject","  m_Component:"+
               ("\n"+"".join("  - component: {fileID: %d}\n"%i for i in ids) if ids else " []\n"))
def comp(owner):
    return doc("MonoBehaviour","  m_GameObject: {fileID: %d}\n"%owner)
def transform(father,children=()):
    return doc("Transform","  m_Father: {fileID: %d}\n"%father+
        "  m_Children:"+("\n"+"".join("  - {fileID: %d}\n"%i for i in children) if children else " []\n"))

class Controls(unittest.TestCase):
    def setUp(self):
        self.h={1:(1,False),2:(114,False)}
        self.d={1:go([2]),2:comp(1)}
    def test_one_gap(self):
        c=[(p,100+p) for p in range(1,26)]
        self.assertEqual(uncovered_parent_pairs(c,select_pairs(c)),[(25,125)])
    def test_deterministic_gap(self):
        c=[(p,100+p) for p in range(1,26)]+[(25,999)]
        self.assertEqual(uncovered_parent_pairs(c[::-1],select_pairs(c)),[(25,125)])
    def test_no_gap(self):
        c=[(1,i) for i in range(2,40)]
        self.assertEqual(uncovered_parent_pairs(c,select_pairs(c)),[])
    def test_reject_prior_drift(self):
        with self.assertRaises(ValueError):uncovered_parent_pairs([(1,2)],[])
    def test_reject_gap_overflow(self):
        c=[(p,100+p) for p in range(1,50)]
        with self.assertRaises(ValueError):uncovered_parent_pairs(c,select_pairs(c))
    def test_duplicate_candidate(self):
        with self.assertRaises(ValueError):uncovered_parent_pairs([(1,2),(1,2)],[(1,2)])
    def test_owner_reciprocal(self):
        self.assertEqual(owner_outcome(2,1,self.h,self.d),7)
    def test_missing_header(self):
        self.assertEqual(owner_outcome(2,9,self.h,self.d),0)
    def test_stripped(self):
        self.h[2]=(114,True);self.assertEqual(owner_outcome(2,1,self.h,self.d),1)
    def test_wrong_class(self):
        self.h[2]=(1,False);self.assertEqual(owner_outcome(2,1,self.h,self.d),2)
    def test_owner_mismatch(self):
        self.d[2]=comp(9);self.assertEqual(owner_outcome(2,1,self.h,self.d),4)
    def test_component_missing(self):
        self.d[1]=go([3]);self.assertEqual(owner_outcome(2,1,self.h,self.d),5)
    def test_duplicate_component(self):
        self.d[1]=go([2,2]);self.assertEqual(owner_outcome(2,1,self.h,self.d),6)
    def test_other_duplicate(self):
        self.d[1]=go([2,3,3]);self.assertEqual(owner_outcome(2,1,self.h,self.d),3)
    def test_invalid_shape(self):
        self.d[1]=doc("GameObject","  m_Component:\n  - component: {fileID: 2}\n    extra: 9\n")
        self.assertEqual(owner_outcome(2,1,self.h,self.d),3)
    def test_external_owner_rejected(self):
        self.d[2]=doc("MonoBehaviour","  m_GameObject: {fileID: 1, guid: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa, type: 3}\n")
        self.assertEqual(owner_outcome(2,1,self.h,self.d),3)
    def test_owner_routes(self):
        self.assertEqual(classify_nonchild(0,2,1,self.h,self.d),("ownership",7))
        self.assertEqual(classify_nonchild(1,1,2,self.h,self.d),("ownership",7))
    def test_parent_route_direction(self):
        h={1:(4,False),2:(4,False)}
        d={1:transform(0,[2]),2:transform(1)}
        self.assertEqual(classify_nonchild(2,2,1,h,d),("hierarchy",7))
        self.assertEqual(classify_nonchild(2,1,2,h,d),("hierarchy",4))
    def test_unadmitted_preserved(self):
        for k in (4,5):self.assertEqual(classify_nonchild(k,1,2,{},{}),("unresolved",None))
    def test_child_route_refused(self):
        with self.assertRaises(ValueError):classify_nonchild(3,1,2,self.h,self.d)
if __name__=="__main__":unittest.main()
