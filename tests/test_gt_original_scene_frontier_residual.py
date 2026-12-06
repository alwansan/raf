"""Source-free controls for the narrow public-component schema admission."""
import unittest
from scripts.gt_original_scene_frontier_residual import (
    shape_reason,public_component_schema,audit_residual,
)
def go(ids):
    return ("GameObject:\n  m_Component:\n"+"".join("  - component: {fileID: %d}\n"%i for i in ids)).encode()
def comp(owner):
    return ("FixtureComponent:\n  m_GameObject: {fileID: %d}\n"%owner).encode()
def refs(*ids):
    return [(("m_Component",n,"component"),(i,None,None)) for n,i in enumerate(ids)]
def schema(cls):
    return (3,"FixtureComponent") if cls==9999 else (1,None)
class Controls(unittest.TestCase):
    def run_one(self,docs=None,paths=None,headers=None,sch=schema):
        h={1:(1,False),2:(9999,False)} if headers is None else headers
        d={1:go([2]),2:comp(1)} if docs is None else docs
        p=refs(2) if paths is None else paths
        calls=[]
        def load(ids):
            calls.append(set(ids));return {i:d[i] for i in ids}
        q=audit_residual([(4,1,2)],h,{1:p},load,sch)
        return q,calls
    def test_exact_path_unsupported_class(self):
        self.assertEqual(shape_reason(1,("m_Component",0,"component"),9999),(1,1))
    def test_nested_path_wrong_target(self):
        self.assertEqual(shape_reason(1,("m_Component",0,"nested","component"),9999),(1,2))
    def test_nested_path_known_target(self):
        self.assertEqual(shape_reason(1,("m_Component",0,"nested","component"),114),(1,0))
    def test_wrong_transform_target(self):
        self.assertEqual(shape_reason(4,("m_Children",0),9999),(3,1))
    def test_existing_route_rejected(self):
        with self.assertRaises(ValueError):shape_reason(1,("m_Component",0,"component"),114)
    def test_schema_admission_reciprocity(self):
        q,calls=self.run_one()
        self.assertEqual(calls,[{1,2}])
        self.assertEqual(q["outcomes"],[0]*7+[1])
        self.assertEqual(q["public_schema_partition"],[0,0,0,1])
        self.assertEqual(q["new_component_schema_admitted"],1)
        self.assertFalse(q["projection_authorized"])
    def test_unknown_schema_never_loaded(self):
        q,calls=self.run_one(sch=lambda cls:(1,None))
        self.assertEqual(calls,[]);self.assertEqual(q["outcomes"][0],1)
        self.assertEqual(q["public_schema_partition"],[0,1,0,0])
    def test_noncomponent_schema_never_loaded(self):
        q,calls=self.run_one(sch=lambda cls:(2,None))
        self.assertEqual(calls,[]);self.assertEqual(q["outcomes"][0],1)
        self.assertEqual(q["public_schema_partition"],[0,0,1,0])
    def test_nested_never_loaded(self):
        q,calls=self.run_one(paths=[(("m_Component",0,"nested","component"),(2,None,None))])
        self.assertEqual(calls,[]);self.assertEqual(q["reason_partition"],[0,0,1])
    def test_first_pointer_authoritative(self):
        q,calls=self.run_one(paths=[(("m_Component",0,"nested","component"),(2,None,None)),*refs(2)])
        self.assertEqual(calls,[]);self.assertEqual(q["outcomes"][0],1)
    def test_unavailable_retained(self):
        q,calls=self.run_one(docs={1:go([2]),2:None})
        self.assertEqual(q["outcomes"][3],1);self.assertEqual(q["unavailable_endpoint_documents"],1)
    def test_wrong_owner(self):
        q,_=self.run_one(docs={1:go([2]),2:comp(3)})
        self.assertEqual(q["outcomes"][4],1)
    def test_missing_backlink(self):
        q,_=self.run_one(docs={1:go([3]),2:comp(1)})
        self.assertEqual(q["outcomes"][5],1)
    def test_duplicate_backlink(self):
        q,_=self.run_one(docs={1:go([2,2]),2:comp(1)})
        self.assertEqual(q["outcomes"][6],1)
    def test_stripped_not_admitted(self):
        q,calls=self.run_one(headers={1:(1,False),2:(9999,True)})
        self.assertEqual(calls,[]);self.assertEqual(q["outcomes"][0],1)
    def test_eight_residuals(self):
        h={1:(1,False),**{i:(9999,False) for i in range(2,10)}}
        d={1:go(range(2,10)),**{i:comp(1) for i in range(2,10)}}
        q=audit_residual([(4,1,i) for i in range(2,10)],h,{1:refs(*range(2,10))},
                         lambda ids:{i:d[i] for i in ids},schema)
        self.assertEqual(q["outcomes"],[0]*7+[8])
        self.assertEqual(q["selected_endpoint_documents"],9)
        with self.assertRaises(ValueError):
            audit_residual([(4,1,i) for i in range(2,11)],h,{1:refs(*range(2,11))},lambda ids:{},schema)
    def test_public_schema_pinned_library(self):
        self.assertEqual(public_component_schema(108),(3,"Light"))
        self.assertEqual(public_component_schema(1),(2,None))
        self.assertEqual(public_component_schema(-987654321),(1,None))
if __name__=="__main__":unittest.main()
