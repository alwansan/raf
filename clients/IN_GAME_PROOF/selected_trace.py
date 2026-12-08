"""Selected-source exact trace join; independent of unrelated full-population rows.

A full original project may contain additional generated/nonexportable rows.
Do not count them as matched target objects. Keep the global census result
as a separate observation, and never admit ambiguous requested identities
or mismatched same-instance texture pointers. No private names in receipts.
"""
from collections import Counter
from pathlib import PurePosixPath
import re
import unittest

def need(ok,code):
    if not ok:raise ValueError(code)

def source_id(row):
    s=row.get("source")
    need(type(s) is dict and set(s)=={"owner","path_id"} and type(s["owner"]) is str and
         bool(s["owner"]) and type(s["path_id"]) is int and s["path_id"]!=0,"trace_source_shape")
    return (PurePosixPath(s["owner"].replace("\\","/")).name,s["path_id"])

def export_ptr(row):
    p=row.get("export")
    need(type(p) is dict and set(p)=={"file_id","guid","type"} and type(p["file_id"]) is int and
         type(p["type"]) is int and p["type"] in (0,2,3) and type(p["guid"]) is str and
         re.fullmatch(r"[0-9a-fA-F]{32}",p["guid"]) and p["file_id"]!=0,"trace_pointer_shape")
    return (p["file_id"],p["guid"].lower(),p["type"])

def header(t):
    need(type(t) is dict and t.get("schema_version")==1 and
         type(t.get("export_instance")) is str and re.fullmatch(r"[0-9a-fA-F]{32}",t["export_instance"]) and
         type(t.get("objects")) is list and 0<len(t["objects"])<=2_000_000,"trace_header")
    return t["export_instance"].lower()

def select(t, keys, *, w1=False):
    header(t)
    need(bool(keys),"empty_requested_keys")
    rows={k:[] for k in keys}
    # Match exact normalized native owner + signed PathID + class, never name
    # search or a pointer-only match. Malformed unrelated records are counted.
    unreadable=0
    for row in t["objects"]:
        if type(row) is not dict:
            unreadable+=1;continue
        cls=row.get("class_id")
        if type(cls) is not int:
            unreadable+=1;continue
        try:k=(cls,*source_id(row))
        except ValueError:
            unreadable+=1;continue
        if k in rows:rows[k].append(row)
    stats=Counter()
    for k,rs in rows.items():
        stats["exact_single" if len(rs)==1 else "missing" if not rs else "ambiguous"]+=1
    need(stats["exact_single"]==len(keys),"requested_trace_missing_or_ambiguous")
    out={k:rs[0] for k,rs in rows.items()}
    # Only W1 serializes exportable. B02 and renderer trace are emitted
    # exclusively for exportable collections by the pinned helper.
    if w1:need(all(type(r.get("exportable")) is bool and type(r.get("collection_type")) is str for r in out.values()),"target_trace_row_shape")
    else:need(all(r.get("exportable",True) is True for r in out.values()),"target_trace_nonexportable")
    for r in out.values():export_ptr(r)
    return out,unreadable

def join(w,b,t,renderer_keys,material_keys,texture_keys):
    need(header(w)==header(b)==header(t),"mixed_export_instances")
    wr,wu=select(w,material_keys|texture_keys,w1=True)
    br,bu=select(b,texture_keys)
    tr,tu=select(t,renderer_keys)
    for k in texture_keys:
        need(wr[k]["exportable"] is True and
             export_ptr(wr[k])==export_ptr(br[k]) and
             wr[k]["source"]==br[k]["source"],"selected_w1_b02_mismatch")
    need(all(export_ptr(r)[2] in (2,3) for r in tr.values()),"target_renderer_not_physical")
    target_phys=[export_ptr(r)[:2] for r in tr.values()]
    need(len(target_phys)==len(set(target_phys)),"target_renderer_alias")
    tex_phys=[export_ptr(wr[k])[:2] for k in texture_keys]
    need(len(tex_phys)==len(set(tex_phys)),"target_texture_alias")
    return wr,br,tr,dict(selected_w1_count=len(wr),selected_b02_count=len(br),
         selected_renderer_count=len(tr),selected_w1_b02_exact=len(texture_keys),
         unrelated_unreadable_w1=wu,unrelated_unreadable_b02=bu,unrelated_unreadable_renderer=tu)

class Controls(unittest.TestCase):
    def row(self,c,n,i,g,f,typ=3,exp=True):
        return dict(class_id=c,source=dict(owner=n,path_id=i),
                    export=dict(file_id=f,guid=g*32,type=typ),exportable=exp,collection_type="fixture")
    def fixture(self):
        self.r={(23,"level0",1),(33,"level0",2),(43,"level0",3)}
        self.m={(21,"resources.assets",4),(48,"resources.assets",5)}
        self.x={(28,"resources.assets",6)}
        a=self.row(28,"resources.assets",6,"a",2800000)
        w=[a,self.row(21,"resources.assets",4,"b",2100000,2),self.row(48,"resources.assets",5,"f",48,0,False)]
        t=[self.row(23,"level0",1,"c",101),self.row(33,"level0",2,"c",102),self.row(43,"level0",3,"d",4300000,2)]
        b=[{k:v for k,v in a.items() if k not in ("exportable","collection_type")}]
        t=[{k:v for k,v in q.items() if k!="exportable"} for q in t]
        return [dict(schema_version=1,export_instance="1"*32,objects=o) for o in (w,b,t)]
    def test_exact_target(self):
        w,b,t=self.fixture();*_,q=join(w,b,t,self.r,self.m,self.x)
        self.assertEqual((q["selected_w1_count"],q["selected_b02_count"],q["selected_renderer_count"]),(3,1,3))
    def test_unrelated_not_target(self):
        w,b,t=self.fixture();w["objects"].append({"class_id":28})
        *_,q=join(w,b,t,self.r,self.m,self.x)
        self.assertEqual(q["unrelated_unreadable_w1"],1)
    def test_duplicate_target_rejected(self):
        w,b,t=self.fixture();t["objects"].append(t["objects"][0])
        with self.assertRaisesRegex(ValueError,"requested_trace_missing_or_ambiguous"):join(w,b,t,self.r,self.m,self.x)
    def test_cross_instance_rejected(self):
        w,b,t=self.fixture();b["export_instance"]="2"*32
        with self.assertRaisesRegex(ValueError,"mixed_export_instances"):join(w,b,t,self.r,self.m,self.x)
    def test_texture_pointer_drift(self):
        w,b,t=self.fixture();b["objects"][0]["export"]=dict(b["objects"][0]["export"],file_id=99)
        with self.assertRaisesRegex(ValueError,"selected_w1_b02_mismatch"):join(w,b,t,self.r,self.m,self.x)
    def test_no_target_alias(self):
        w,b,t=self.fixture();t["objects"][1]["export"]=t["objects"][0]["export"].copy()
        with self.assertRaisesRegex(ValueError,"target_renderer_alias"):join(w,b,t,self.r,self.m,self.x)
    def test_wrong_owner_rejected(self):
        w,b,t=self.fixture();t["objects"][0]["source"]=dict(owner="level1",path_id=1)
        with self.assertRaisesRegex(ValueError,"requested_trace_missing_or_ambiguous"):join(w,b,t,self.r,self.m,self.x)
    def test_nonexportable_renderer_rejected(self):
        w,b,t=self.fixture();t["objects"][0]["exportable"]=False
        with self.assertRaisesRegex(ValueError,"target_trace_nonexportable"):join(w,b,t,self.r,self.m,self.x)

if __name__=="__main__":unittest.main(verbosity=2)
