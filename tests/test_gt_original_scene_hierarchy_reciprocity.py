"""Authored hierarchy fixtures only. No original acquisition."""
import unittest
from scripts.gt_original_scene_hierarchy_reciprocity import audit, classify

def doc(label,children=None,father=None,extra=""):
    s=label+":\n"
    if children is not None:
        s+="  m_Children:"+("\n"+"".join("  - {fileID: %d}\n"%i for i in children) if children else " []\n")
    if father is not None:s+="  m_Father: {fileID: %d}\n"%father
    return (s+extra).encode()

class Controls(unittest.TestCase):
    def setUp(self):
        self.h={1:(4,False),2:(4,False),3:(224,False),4:(114,False)}
        self.d={1:doc("Transform",[2,3],0),2:doc("Transform",[],1),3:doc("RectTransform",[],1)}
    def test_exact(self):self.assertEqual(classify(1,2,self.h,self.d),7)
    def test_recttransform(self):self.assertEqual(classify(1,3,self.h,self.d),7)
    def test_missing_header(self):self.assertEqual(classify(1,99,self.h,self.d),0)
    def test_stripped(self):
        self.h[2]=(4,True);self.assertEqual(classify(1,2,self.h,self.d),1)
    def test_wrong_class(self):self.assertEqual(classify(1,4,self.h,self.d),2)
    def test_missing_child_document(self):
        del self.d[2];self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_missing_children_field(self):
        self.d[1]=doc("Transform",father=0);self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_external_child(self):
        self.d[1]=b"Transform:\n  m_Children:\n  - {fileID: 2, guid: 1234567890abcdef1234567890abcdef, type: 3}\n"
        self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_missing_child_link(self):
        self.d[1]=doc("Transform",[3],0);self.assertEqual(classify(1,2,self.h,self.d),4)
    def test_duplicate_child_link(self):
        self.d[1]=doc("Transform",[2,2],0);self.assertEqual(classify(1,2,self.h,self.d),5)
    def test_duplicate_other_child(self):
        self.d[1]=doc("Transform",[2,3,3],0);self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_father_mismatch(self):
        self.d[2]=doc("Transform",[],3);self.assertEqual(classify(1,2,self.h,self.d),6)
    def test_father_zero(self):
        self.d[2]=doc("Transform",[],0);self.assertEqual(classify(1,2,self.h,self.d),6)
    def test_self_link(self):self.assertEqual(classify(1,1,self.h,self.d),3)
    def test_nested_decoy(self):
        self.d[2]=doc("Transform",[],extra="  a:\n    m_Father: {fileID: 1}\n")
        self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_duplicate_key(self):
        self.d[2]=doc("Transform",[],1,extra="  m_Father: {fileID: 1}\n")
        self.assertEqual(classify(1,2,self.h,self.d),3)
    def test_load_scope(self):
        calls=[]
        def load(ids):
            calls.append(ids);return {i:self.d[i] for i in ids}
        q=audit([(1,2),(1,3),(1,4),(1,99)],self.h,load)
        self.assertEqual(calls,[{1,2,3}]);self.assertEqual(q["outcomes"],[1,0,1,0,0,0,0,2])
        self.assertEqual(q["distinct_documents_loaded"],3)
        self.assertFalse(q["projection_authorized"])
    def test_duplicate_pair(self):
        with self.assertRaises(ValueError):audit([(1,2),(1,2)],self.h,lambda _: {})
    def test_pair_bound(self):
        with self.assertRaises(ValueError):audit([(1,i) for i in range(2,27)],self.h,lambda _: {})
    def test_load_partition(self):
        with self.assertRaises(ValueError):audit([(1,2)],self.h,lambda _: {})
if __name__=="__main__":unittest.main()
