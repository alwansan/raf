"""Private same-instance export parity for 17 source objects / 51 scalar Gradients.
Only aggregate categories leave the runner. No Unity activation or runtime claims.
"""
import argparse,json,tempfile
from pathlib import Path
from scripts.gt_zip2_payloads import safe,fingerprint,manifest
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_gradient_export_join import lookup,meta_guid,compare_gradient
from scripts.gt_gradient_consumer_export_join import read_doc,exported_pointer

OBJECT=("trace_absent","trace_ambiguous","trace_not_exportable","tuple_invalid","meta_absent_or_ambiguous","document_unreadable","script_trace_unresolved","script_tuple_mismatch","exact_document_and_script")
FIELD=("not_compared_object_unadmitted","field_absent","key_schema_mismatch","key_value_mismatch","exact_keys")
def need(ok,code):
    if not ok:raise ValueError(code)
def source_tuple(x):
    return type(x) is dict and set(x)=={"owner","path_id"} and x["owner"] in OWNERS and type(x["path_id"]) is int and -2**63<=x["path_id"]<2**63 and x["path_id"]!=0
def validate(rows):
    need(type(rows) is list and len(rows)==17,"capture_count")
    objects=set();scripts=set();fields=None
    for r in rows:
        need(type(r) is dict and set(r)=={"source","script","fields"} and source_tuple(r["source"]) and source_tuple(r["script"]),"capture_schema")
        k=(r["source"]["owner"],r["source"]["path_id"]);need(k not in objects,"duplicate_source");objects.add(k)
        scripts.add((r["script"]["owner"],r["script"]["path_id"]))
        need(type(r["fields"]) is list and len(r["fields"])==3,"field_count")
        names=[]
        for i,f in enumerate(r["fields"]):
            need(type(f) is dict and set(f)=={"ordinal","name","keys"} and type(f["ordinal"]) is int and f["ordinal"]==i,"field_schema")
            need(type(f["name"]) is str and 0<len(f["name"])<=512 and type(f["keys"]) is dict and bool(f["keys"]),"field_shape")
            names.append(f["name"])
        need(len(set(names))==3 and (fields is None or fields==names),"field_identity");fields=names
    need(len(scripts)==1,"script_population")
def classify_field(doc,f):
    if type(doc) is not dict:return 0
    if f["name"] not in doc:return 1
    return compare_gradient(f["keys"],doc[f["name"]])+2
def object_route(rows,r,known):
    n,p,e=lookup(rows,r["source"],114,known)
    if n==0:return 0,None
    if n!=1:return 1,None
    if not e:return 2,None
    if p is None:return 3,None
    return 4,p
def script_category(rows,r,doc,known):
    n,p,_=lookup(rows,r["script"],115,known)
    if n!=1 or p is None:return 6
    return 8 if exported_pointer(doc.get("m_Script"))==p else 7
def selftest():
    f={"name":"G","keys":{"x":-0.0}}
    need(classify_field(None,f)==0,"fixture")
    need(classify_field({},f)==1,"fixture")
    need(classify_field({"G":{"y":-0.0}},f)==2,"fixture")
    need(classify_field({"G":{"x":0.0}},f)==3,"fixture")
    need(classify_field({"G":{"x":-0.0,"serializedVersion":2}},f)==4,"fixture")
    need(classify_field({"G":{"x":-0.0,"serializedVersion":True}},f)==2,"fixture")
    need(classify_field({"G":{"x":-0.0,"extra":1}},f)==2,"fixture")
    owner=OWNERS[0];source={"owner":owner,"path_id":42};known=["Raft_Data/"+owner]
    r={"source":source,"script":dict(source,path_id=43)}
    t={"guid":"a"*32,"file_id":11400000,"type":2}
    row={"class_id":114,"source":source,"exportable":True,"export":t}
    need(object_route([],r,known)==(0,None),"fixture")
    need(object_route([row,row],r,known)==(1,None),"fixture")
    need(object_route([dict(row,exportable=False)],r,known)==(2,None),"fixture")
    need(object_route([dict(row,export={"bad":1})],r,known)==(3,None),"fixture")
    need(object_route([row],r,known)==(4,("a"*32,11400000,2)),"fixture")
    s=dict(row,class_id=115,source=r["script"])
    need(script_category([s],r,{"m_Script":{"guid":"a"*32,"fileID":11400000,"type":2}},known)==8,"fixture")
    need(script_category([s],r,{"m_Script":{"guid":"a"*32,"fileID":11400001,"type":2}},known)==7,"fixture")
    print("GT_GRADIENT_SCALAR_EXPORT_SELFTEST_PASS=14")
def run(a):
    for p in (a.capture,a.trace,a.project,a.zip2,a.report):safe(p)
    need(0<a.capture.stat().st_size<=1048576 and 0<a.trace.stat().st_size<=256*1024*1024,"private_bound")
    pins={p:fingerprint(p) for p in (a.capture,a.trace)}
    c=json.loads(a.capture.read_text());validate(c)
    t=json.loads(a.trace.read_text());need(t.get("schema_version")==1 and type(t.get("export_instance")) is str and len(t["export_instance"])==32 and all(k in "0123456789abcdef" for k in t["export_instance"]),"trace_schema")
    rows=t["objects"];need(type(rows) is list and 0<len(rows)<=500000,"trace_bound");known=manifest(a.zip2)
    by_guid={};count=0
    assets=a.project/"Assets";safe(assets)
    for m in assets.rglob("*.meta"):
        if not m.name.endswith((".asset.meta",".prefab.meta",".unity.meta")):continue
        count+=1;need(count<=500000,"meta_bound")
        g=meta_guid(m)
        if g:by_guid.setdefault(g,[]).append(m)
    objects=[0]*len(OBJECT);fields=[[0]*len(FIELD) for _ in range(3)];destination=[0]*4;seen=set()
    for r in c:
        cat,p=object_route(rows,r,known);doc=None;kind=0
        if cat==4:
            matches=by_guid.get(p[0],[])
            if len(matches)==1:
                m=matches[0];path=m.with_suffix("");safe(path)
                kind={".asset":1,".prefab":2,".unity":3}[path.suffix]
                pins.update({q:fingerprint(q) for q in (m,path)})
                cat=5
                try:doc=read_doc(path,p[1])
                except Exception:doc=None
                if doc is not None:
                    cat=script_category(rows,r,doc,known)
                    if cat==8:
                        need(p not in seen,"destination_alias");seen.add(p)
        objects[cat]+=1;destination[kind]+=1
        for f in r["fields"]:
            fields[f["ordinal"]][classify_field(doc if cat==8 else None,f)]+=1
    need(all(fingerprint(p)==v for p,v in pins.items()),"private_changed")
    need(sum(objects)==17 and all(sum(row)==17 for row in fields),"partition")
    result={"scope":"exact_same_instance_scalar_gradient_export_key_parity","objects":17,"field_occurrences":51,"object_categories":list(OBJECT),"object_counts":objects,"field_categories":list(FIELD),"field_rows":fields,"destination_kind_categories":["unresolved","asset","prefab","scene"],"destination_kind_counts":destination,"source_and_export_unchanged":True,"complete_occurrence_coverage":False,"unity_import_verified":False,"runtime_identity_verified":False,"production":False,"device":False,"XAPK":False}
    with a.report.open("x",encoding="utf-8") as f:json.dump(result,f,sort_keys=True)
    print("GT_GRADIENT_SCALAR_EXPORT_CENSUS "+json.dumps(result,sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("capture","trace","project","zip2","report"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest()
    else:
        need(all(getattr(a,k) is not None for k in ("capture","trace","project","zip2","report")),"args");run(a)
if __name__=="__main__":main()
