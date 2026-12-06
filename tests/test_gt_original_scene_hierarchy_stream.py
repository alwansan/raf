"""Source-free controls: compare the unchanged per-pair classifier to streaming."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from collections import Counter
from scripts.gt_original_scene_hierarchy_reciprocity import classify
from scripts.gt_original_scene_hierarchy_stream import audit_stream,MAX_STREAM_PAIRS

def transform(father=0,children=(),label="Transform"):
    s=label+":\n  m_Father: {fileID: %d}\n"%father
    s+="  m_Children:"+("\n"+"".join("  - {fileID: %d}\n"%c for c in children) if children else " []\n")
    return s.encode()

class Controls(unittest.TestCase):
    def run_audit(self,pairs,headers,docs,sample=(),limit=None,actual_headers=None,raw=None):
        with TemporaryDirectory() as d:
            path=Path(d)/"fixture.unity"
            hh=headers if actual_headers is None else actual_headers
            if raw is None:
                raw=b"".join(("--- !u!%d &%d%s\n"%(cls,i," stripped" if stripped else "")).encode()+docs.get(i,b"")
                             for i,(cls,stripped) in hh.items())
            path.write_bytes(raw)
            kwargs={} if limit is None else {"limit":limit}
            return audit_stream(path,pairs,headers,{"a"*32},sample,**kwargs)
    def compare(self,pairs,h,d,sample=()):
        q=self.run_audit(pairs,h,d,sample)
        c=Counter(classify(p,k,h,d) for p,k in pairs)
        a=Counter(classify(p,k,h,d) for p,k in sample)
        self.assertEqual(q["outcomes"],[c[i] for i in range(8)])
        self.assertEqual(q["sample_outcomes"],[a[i] for i in range(8)])
        self.assertEqual(q["remaining_outcomes"],[c[i]-a[i] for i in range(8)])
        self.assertTrue(q["full_header_replay"]);self.assertEqual(q["scene_passes"],1)
        return q
    def test_reciprocal(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(children=[2]),2:transform(1)},[(1,2)])
    def test_mixed_classes(self):
        self.compare([(1,2)],{1:(224,False),2:(4,False)},{1:transform(children=[2],label="RectTransform"),2:transform(1)})
    def test_missing_header(self):
        self.compare([(1,2)],{1:(4,False)},{1:transform(children=[2])})
    def test_stripped(self):
        q=self.compare([(1,2)],{1:(4,True),2:(4,False)},{1:transform(children=[2]),2:transform(1)})
        self.assertEqual(q["distinct_endpoint_documents_requested"],0)
    def test_wrong_class(self):
        self.compare([(1,2)],{1:(4,False),2:(1,False)},{1:transform(children=[2]),2:b"GameObject: {}\n"})
    def test_bad_document(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(children=[2]),2:b"bad: {}\n"})
    def test_missing_child(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(),2:transform(1)})
    def test_duplicate_child(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(children=[2,2]),2:transform(1)})
    def test_unrelated_duplicate(self):
        self.compare([(1,2),(1,4),(1,3)],{1:(4,False),2:(4,False),3:(4,False),4:(4,False)},
                     {1:transform(children=[2,3,3]),2:transform(1),3:transform(1),4:transform(1)})
    def test_father_mismatch(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(children=[2]),2:transform(99)})
    def test_invalid_child_precedes_missing_parent_backlink(self):
        self.compare([(1,2)],{1:(4,False),2:(4,False)},{1:transform(),2:b"Transform: {}\n"})
    def test_shared_parent_and_child_role(self):
        p=[(1,2),(2,3),(1,4)]
        h={i:(4,False) for i in range(1,5)}
        d={1:transform(children=[2,4]),2:transform(1,[3]),3:transform(2),4:transform(1)}
        q=self.compare(p,h,d,[p[1]])
        self.assertEqual(q["distinct_endpoint_documents_available"],4)
    def test_unavailable_body(self):
        h={1:(4,False),2:(4,False)}
        q=self.run_audit([(1,2)],h,{1:transform(children=[2]),2:transform(1)+b"x"*200+b"\n"},limit=128)
        self.assertEqual(q["outcomes"],[0,0,0,1,0,0,0,0])
        self.assertEqual(q["unavailable_endpoint_documents"],1)
        self.assertLessEqual(q["max_selected_body_bytes"],128)
    def test_empty_body(self):
        q=self.run_audit([(1,2)],{1:(4,False),2:(4,False)},{1:transform(children=[2])})
        self.assertEqual(q["unavailable_endpoint_documents"],1);self.assertEqual(q["outcomes"][3],1)
    def test_header_replay_rejects_change(self):
        h={1:(4,False),2:(4,False)}
        with self.assertRaises(ValueError):self.run_audit([(1,2)],h,{1:transform(),2:transform()},actual_headers={1:(4,False),2:(224,False)})
    def test_duplicate_header_rejected(self):
        h={1:(4,False),2:(4,False)}
        raw=b"--- !u!4 &1\n"+transform()+b"--- !u!4 &1\n"+transform()+b"--- !u!4 &2\n"+transform()
        with self.assertRaises(ValueError):self.run_audit([(1,2)],h,{},raw=raw)
    def test_invalid_selection(self):
        h={1:(4,False),2:(4,False)};d={1:transform(),2:transform()}
        for p,s in [([(1,2),(1,2)],()), ([(1,1)],()), ([(1,2)],[(2,1)]), ([],())]:
            with self.assertRaises(ValueError):self.run_audit(p,h,d,s)
    def test_bound_rejected(self):
        with self.assertRaises(ValueError):self.run_audit([(1,i) for i in range(2,MAX_STREAM_PAIRS+3)],{}, {})
    def test_large_one_pass(self):
        p=[(1,i) for i in range(3,503)]+[(2,i) for i in range(503,1003)]
        h={i:(4,False) for i in range(1,1003)}
        d={1:transform(children=range(3,503)),2:transform(children=range(503,1003))}
        d.update({c:transform(a) for a,c in p})
        q=self.run_audit(p,h,d,[p[0],p[-1]])
        self.assertEqual(q["outcomes"],[0]*7+[1000]);self.assertEqual(q["remaining_outcomes"],[0]*7+[998])
        self.assertEqual(q["distinct_endpoint_documents_available"],1002)
        self.assertEqual(q["scene_passes"],1)
if __name__=="__main__":unittest.main()
