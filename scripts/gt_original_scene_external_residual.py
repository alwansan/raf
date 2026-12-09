"""Source-free residual classifier for the exact G4 bounded external frontier.

Only count partitions. Same GUID with another fileID/type is not identity.
Physical YAML class is not original source provenance. No importer inference.
Actual private replay must separately authenticate the admitted boundary.
"""
import argparse,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts.gt_original_scene_external_pointer_boundary import (
    trace_match,meta_match,header_match,nonexportable_row,partition,need,MAX_ASSET,MAX_HEADERS,
)
from scripts.gt_original_scene_consumer_admission import HEADER,LIMIT,safe
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index

ALTERNATES=("none","same_guid_other_local_same_type","same_guid_same_local_other_type",
            "same_guid_other_local_other_type","mixed")
CLASS=("unavailable_or_ambiguous","native_class_114","native_class_115","native_class_72","other_native_class")
NONEXPORTABLE=("not_unique_explicit_false","invalid_class_or_source","monoscript_shape","other_class_shape")
def alternatives(key,index):
    """Classify valid alternative exact keys; never return a replacement."""
    g,local,t=key
    cats=set()
    for alt,rows in index.items():
        if alt==key or alt[0]!=g:continue
        need(rows and alt[2] in (2,3),"alternate_shape")
        cats.add(1 if alt[2]==t else 2 if alt[1]==local else 3)
    return 0 if not cats else next(iter(cats)) if len(cats)==1 else 4

def physical_class(path,local):
    # Reuse strict prior physical-header admission before exposing a class bucket.
    if header_match(path,local,None)!=5:return 0
    with path.open("rb") as f:
        n=0
        while True:
            line=f.readline(LIMIT+1)
            if not line:break
            need(len(line)<=LIMIT,"header_bound")
            if not line.startswith(b"---"):continue
            m=HEADER.fullmatch(line);need(m is not None,"header_shape")
            n+=1;need(n<=MAX_HEADERS,"header_bound")
            if int(m[2])==local:
                c=int(m[1])
                return {114:1,115:2,72:3}.get(c,4)
    return 0

def nonexportable_shape(rows):
    if len(rows)!=1 or rows[0].get("exportable") is not False:return 0
    r=rows[0];c=r.get("class_id");s=r.get("source")
    if not (type(c) is int and 0<c<=2**31-1 and type(s) is dict and set(s)=={"owner","path_id"}
            and type(s["owner"]) is str and 0<len(s["owner"])<=1024
            and not any(x in s["owner"] for x in "\0\r\n")
            and type(s["path_id"]) is int and -2**63<=s["path_id"]<2**63 and s["path_id"]!=0):return 1
    return 2 if nonexportable_row(rows) else 3

def summarize(refs,classified,index,metadata,direct):
    need(set(refs)==set(classified) and set(direct)<=set(refs),"partition")
    need(all(type(n) is int and 0<=n<=refs[k] for k,n in direct.items()),"direct_partition")
    a=[0]*len(ALTERNATES);c=[0]*len(CLASS);n=[0]*len(NONEXPORTABLE)
    alt_distinct=[0]*len(ALTERNATES);class_distinct=[0]*len(CLASS);shape_distinct=[0]*len(NONEXPORTABLE)
    residual=[0,0];direct_counts=[0,0];distinct=[0,0]
    for k,count in refs.items():
        tr,meta,dst,role=classified[k]
        if role:continue
        need(type(count) is int and count>0,"count")
        kind=0 if k[2]==2 and tr==0 and meta==3 and dst==5 else 1 if k[2]==3 and tr==2 and meta==3 and dst==1 else -1
        need(kind>=0,"unexpected_residual")
        residual[kind]+=count;direct_counts[kind]+=direct.get(k,0);distinct[kind]+=1
        if kind==0:
            need(trace_match(index.get(k,()))==(0,None),"exact_absence")
            match,asset=meta_match(metadata.get(k[0],()))
            need(match==3 and asset is not None,"physical_meta")
            aa=alternatives(k,index);cc=physical_class(asset,k[1])
            need(cc!=0,"physical_class_drift")
            a[aa]+=count;alt_distinct[aa]+=1;c[cc]+=count;class_distinct[cc]+=1
        else:
            need(trace_match(index.get(k,()))==(2,None),"nonexportable_trace")
            nn=nonexportable_shape(index.get(k,()))
            n[nn]+=count;shape_distinct[nn]+=1
    need(sum(a)==sum(c)==residual[0] and sum(n)==residual[1],"residual_partition")
    need(sum(alt_distinct)==sum(class_distinct)==distinct[0] and sum(shape_distinct)==distinct[1],"distinct_partition")
    return dict(residual_type_rows=[2,3],residual_occurrences=residual,residual_distinct=distinct,
        direct_consumer_occurrences=direct_counts,other_visited_occurrences=[x-y for x,y in zip(residual,direct_counts)],
        alternate_columns=list(ALTERNATES),alternate_occurrences=a,alternate_distinct=alt_distinct,
        physical_class_columns=list(CLASS),physical_class_occurrences=c,physical_class_distinct=class_distinct,
        nonexportable_shape_columns=list(NONEXPORTABLE),nonexportable_shape_occurrences=n,nonexportable_shape_distinct=shape_distinct,
        alternate_tuple_admitted=False,physical_class_original_source_verified=False,additional_importer_identity_verified=False,
        external_runtime_resolution_verified=False,original_scene_loaded=False,production=False,device=False,XAPK=False)

def prior(path):
    r=json.loads(path.read_text(encoding="utf-8"))
    need(r["run"]==48208194630 and r["conclusion"]=="success" and r["independent_aggregate_pass"] is True
         and r["private_cleanup_pass"] is True,"prior")
    g=r["observed"];a=g["global_aggregate"]
    need(g["original_export_unchanged"] is True and g["visited_documents"]==192 and g["scene_count"]==3
         and a["distinct_tuples"]==4 and a["occurrences"]==31
         and a["occurrence_partitions"][3]==[13,9,0,9]
         and a["type_destination_occurrence_matrix"]==[[0,0,0,0,0,9,0,9],[0,13,0,0,0,0,0,0]]
         and g["external_runtime_resolution_verified"] is False,"prior_boundary")
    return g

class Controls(unittest.TestCase):
    def setUp(self):
        self.key=("a"*32,11400000,2);self.other=("b"*32,11500000,3)
        self.row=dict(exportable=False,class_id=115,source=dict(owner="fixture",path_id=9))
    def test_alternate_none(self):self.assertEqual(alternatives(self.key,{self.other:[self.row]}),0)
    def test_alternate_other_local(self):self.assertEqual(alternatives(self.key,{(self.key[0],1,2):[self.row]}),1)
    def test_alternate_other_type(self):self.assertEqual(alternatives(self.key,{(self.key[0],self.key[1],3):[self.row]}),2)
    def test_alternate_other_both(self):self.assertEqual(alternatives(self.key,{(self.key[0],1,3):[self.row]}),3)
    def test_alternate_mixed(self):self.assertEqual(alternatives(self.key,{(self.key[0],1,2):[self.row],(self.key[0],1,3):[self.row]}),4)
    def test_exact_not_alternate(self):self.assertEqual(alternatives(self.key,{self.key:[self.row]}),0)
    def test_nonexportable_exact_shape(self):self.assertEqual(nonexportable_shape([self.row]),2)
    def test_nonexportable_other_class(self):self.assertEqual(nonexportable_shape([dict(self.row,class_id=114)]),3)
    def test_nonexportable_duplicate(self):self.assertEqual(nonexportable_shape([self.row,self.row]),0)
    def test_nonexportable_unknown_flag(self):self.assertEqual(nonexportable_shape([dict(self.row,exportable=None)]),0)
    def test_nonexportable_bad_source(self):self.assertEqual(nonexportable_shape([dict(self.row,source={"owner":"fixture","path_id":True})]),1)
    def fixture(self,root):
        path=root/"x.asset";path.write_bytes(b"\xef\xbb\xbf%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n")
        meta=root/"x.asset.meta";meta.write_text("guid: fixture\n")
        return path,meta
    def test_physical_class(self):
        with tempfile.TemporaryDirectory() as td:
            p,_=self.fixture(Path(td));self.assertEqual(physical_class(p,self.key[1]),1)
            self.assertEqual(physical_class(p,7),0)
    def test_duplicate_header(self):
        with tempfile.TemporaryDirectory() as td:
            p,_=self.fixture(Path(td));p.write_bytes(p.read_bytes()+b"--- !u!114 &11400000\nMonoBehaviour:\n")
            self.assertEqual(physical_class(p,self.key[1]),0)
    def test_residual_partition(self):
        with tempfile.TemporaryDirectory() as td:
            _,m=self.fixture(Path(td))
            known=("c"*32,7200000,2);script=("d"*32,11500000,3)
            refs={self.key:9,self.other:4,known:9,script:9}
            classified={self.key:(0,3,5,0),self.other:(2,3,1,0),known:(4,3,7,1),script:(2,3,1,3)}
            ix={self.other:[self.row],(self.key[0],7,2):[self.row]}
            r=summarize(refs,classified,ix,{self.key[0]:[m]},{self.key:9,known:9,script:9})
            self.assertEqual(r["residual_occurrences"],[9,4])
            self.assertEqual(r["direct_consumer_occurrences"],[9,0])
            self.assertEqual(r["other_visited_occurrences"],[0,4])
            self.assertEqual(r["alternate_occurrences"],[0,9,0,0,0])
            self.assertEqual(r["physical_class_occurrences"],[0,9,0,0,0])
            self.assertEqual(r["nonexportable_shape_occurrences"],[0,0,4,0])
            self.assertFalse(r["alternate_tuple_admitted"])
    def test_unexpected_residual_rejected(self):
        with self.assertRaisesRegex(ValueError,"unexpected_residual"):
            summarize({self.key:9},{self.key:(4,3,7,0)},{},{},{})
    def test_direct_overcount_rejected(self):
        with self.assertRaisesRegex(ValueError,"direct_partition"):
            summarize({self.key:9},{self.key:(0,3,5,0)},{},{},{self.key:10})

def main():
    p=argparse.ArgumentParser();p.add_argument("--prior",type=Path,required=True);a=p.parse_args()
    prior(a.prior)
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_G4_EXTERNAL_RESIDUAL_CONTROLS_PASS="+str(r.testsRun))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
