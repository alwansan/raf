"""GT read-only exact same-instance asset trace and Gradient YAML key comparison.
Private source tuple and values never appear in stdout, reports or artifacts.
"""
import argparse
import json
import math
import re
import struct
import tempfile
from pathlib import Path, PurePosixPath
from scripts.gt_zip2_payloads import safe, fingerprint, manifest
from scripts.gt_patch_compute_script_lineage import script_helper, COND, ANCHOR, MESH_METHOD
from scripts.patch_export_lineage import patch

def need(ok,code):
    if not ok:raise ValueError(code)

GUID=re.compile(r"[0-9a-f]{32}")
HEADER=re.compile(rb"^--- !u!114 &(-?\d+)\r?$",re.M)
DECL='        bool includeGradientObject = long.TryParse(Environment.GetEnvironmentVariable("RAFT_PRIVATE_GRADIENT_PATHID"), out long gradientPathId);\n'
GATE='\n                    !(includeGradientObject && asset.ClassID == 114 && asset.PathID == gradientPathId) &&'

def compose(raw):
    s=script_helper(raw).decode("utf-8")
    need(s.count(COND)==1 and s.count(ANCHOR)==2 and "includeGradientObject" not in s,"hook")
    i=s.index(ANCHOR)
    out=(s[:i]+DECL+s[i:]).replace(COND,COND+GATE,1)
    need(out.replace(DECL,"",1).replace(GATE,"",1)==s and out.index(GATE)<out.index(MESH_METHOD),"hook")
    return out.encode("utf-8")

def patch_tool(tool,helper):
    safe(tool);safe(helper)
    with tempfile.TemporaryDirectory(prefix="gt-gradient-helper-") as tmp:
        h=Path(tmp)/"RaftExportLineage.cs";h.write_bytes(compose(helper.read_bytes()))
        patch(tool,h,native_texture_arrays=True)

def f32(v):
    if type(v) not in (float,int) or not math.isfinite(v):return None
    try:return struct.pack("<f",v)
    except (OverflowError,struct.error):return None

def equal(a,b):
    # Original floats must retain IEEE single bits, including signed zero.
    if type(a) is float:return f32(a) is not None and f32(a)==f32(b)
    if type(a) is int:return type(b) is int and a==b
    if type(a) is dict:return type(b) is dict and set(a)==set(b) and all(equal(v,b[k]) for k,v in a.items())
    return False

def compare_gradient(a,b):
    if type(a) is not dict or type(b) is not dict:return 0
    if "serializedVersion" in b:
        if type(b["serializedVersion"]) is not int or not 1<=b["serializedVersion"]<=10:return 0
        b={k:v for k,v in b.items() if k!="serializedVersion"}
    if set(a)!=set(b):return 0
    return 2 if equal(a,b) else 1

def tuple_of(p):
    if type(p) is not dict or set(p)!={"guid","file_id","type"}:return None
    g,f,t=p["guid"],p["file_id"],p["type"]
    if type(g) is not str or not GUID.fullmatch(g) or int(g,16)==0 or type(f) is not int or f==0 or not -2**63<=f<2**63 or type(t) is not int or t not in (2,3):return None
    return g,f,t

def lookup(rows,source,cls,known):
    def matches(r):
        if r.get("class_id")!=cls:return False
        s=r.get("source")
        if type(s) is not dict or set(s)!={"owner","path_id"} or type(s["path_id"]) is not int or s["path_id"]!=source["path_id"] or type(s["owner"]) is not str:return False
        n=PurePosixPath(s["owner"].replace("\\","/")).name
        candidates=[p for p in known if PurePosixPath(p).name==n]
        return candidates==["Raft_Data/"+source["owner"]]
    hits=[r for r in rows if matches(r)]
    if len(hits)!=1:return len(hits),None,None
    return 1,tuple_of(hits[0].get("export")),hits[0].get("exportable") is True

def meta_guid(path):
    safe(path)
    need(path.is_file() and path.stat().st_size<=1048576,"meta_bound")
    matches=re.findall(rb"(?m)^guid:[ \t]*([0-9a-f]{32})[ \t]*\r?$",path.read_bytes())
    return matches[0].decode() if len(matches)==1 else None

def read_doc(path,local):
    import yaml
    class UniqueLoader(yaml.SafeLoader):pass
    def mapping(loader,node,deep=False):
        out={}
        for kn,vn in node.value:
            k=loader.construct_object(kn,deep=deep)
            need(type(k) is str and k not in out,"duplicate_yaml_key")
            out[k]=loader.construct_object(vn,deep=deep)
        return out
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    safe(path);need(path.is_file() and 0<path.stat().st_size<=8*1024*1024,"asset_bound")
    raw=path.read_bytes()
    # Exactly one matching class114 document with a complete local file ID.
    all_headers=list(re.finditer(rb"(?m)^--- !u!\d+ &-?\d+(?: stripped)?\r?$",raw))
    hits=[m for m in HEADER.finditer(raw) if int(m.group(1))==local]
    if len(hits)!=1:return None
    m=hits[0];end=next((n.start() for n in all_headers if n.start()>m.start()),len(raw))
    doc=yaml.load(raw[m.end():end],Loader=UniqueLoader)
    if type(doc) is not dict or set(doc)!={"MonoBehaviour"} or type(doc["MonoBehaviour"]) is not dict:return None
    return doc["MonoBehaviour"]

def selftest():
    need(compare_gradient({"x":0.25},{"x":0.25,"serializedVersion":2})==2,"fixture")
    need(compare_gradient({"x":0.25},{"x":0.5})==1,"fixture")
    need(compare_gradient({"x":0.25},{"y":0.25})==0,"fixture")
    need(compare_gradient({"x":-0.0},{"x":0.0})==1,"fixture")
    need(compare_gradient({"x":1},{"x":True})==1,"fixture")
    need(compare_gradient({"x":1.0},{"x":float("nan")})==1,"fixture")
    need(compare_gradient({"x":1.0},{"x":1})==2,"fixture")
    p={"guid":"a"*32,"file_id":11400000,"type":2};need(tuple_of(p)==("a"*32,11400000,2),"fixture")
    need(tuple_of(dict(p,file_id=True)) is None,"fixture")
    source={"owner":"x.assets","path_id":42}
    row={"class_id":114,"source":source,"export":p,"exportable":True}
    need(lookup([row],source,114,["Raft_Data/x.assets"])==(1,tuple_of(p),True),"fixture")
    need(lookup([row,row],source,114,["Raft_Data/x.assets"])==(2,None,None),"fixture")
    need(lookup([row],source,115,["Raft_Data/x.assets"])==(0,None,None),"fixture")
    need(lookup([row],source,114,["Raft_Data/x.assets","other/x.assets"])==(0,None,None),"fixture")
    print("GT_GRADIENT_EXPORT_SELFTEST_PASS=13")

def report(capture,trace,project,zip2):
    for p in (capture,trace,project,zip2):safe(p)
    need(capture.stat().st_size<=1048576 and trace.stat().st_size<=256*1024*1024,"private_bound")
    c=json.loads(capture.read_text());t=json.loads(trace.read_text());known=manifest(zip2)
    need(set(c)=={"identity","script","asset","keys"} and len(c["keys"])==3 and all(len(r)==3 for r in c["keys"]),"capture")
    need(t.get("schema_version")==1 and type(t.get("export_instance")) is str and GUID.fullmatch(t["export_instance"]) is not None,"trace")
    rows=t["objects"];need(type(rows) is list and 0<len(rows)<=500000,"trace_bound")
    a,ap,ae=lookup(rows,c["asset"],114,known)
    s,sp,se=lookup(rows,c["script"],115,known)
    result={"asset_trace_matches":a,"script_trace_matches":s,"asset_trace_exportable":ae is True,"script_trace_exportable":se is True,"asset_tuple_valid":ap is not None,"script_tuple_valid":sp is not None,"matching_meta":0,"exact_document":False,"exact_script_tuple":False,"key_categories":[],"source_values_published":False,"unity_import_verified":False,"scene_association_verified":False,"runtime_reachability_verified":False,"production":False,"device":False,"XAPK":False}
    if not (ap and sp and ae):return result
    matches=[]
    assets=project/"Assets";safe(assets)
    count=0
    for m in assets.rglob("*.asset.meta"):
        count+=1;need(count<=500000,"meta_population")
        if meta_guid(m)==ap[0]:matches.append(m)
    result["matching_meta"]=len(matches)
    if len(matches)!=1:return result
    m=matches[0];p=m.with_suffix("");pins={x:fingerprint(x) for x in (m,p,capture,trace)}
    doc=read_doc(p,ap[1]);result["exact_document"]=doc is not None
    if doc is None:return result
    script=doc.get("m_Script")
    if type(script) is dict and set(script)=={"guid","fileID","type"}:
        result["exact_script_tuple"]=tuple_of({"guid":script["guid"],"file_id":script["fileID"],"type":script["type"]})==sp
    h=c["identity"];r=doc.get(h["root_field"])
    if result["exact_script_tuple"] and type(r) is dict:
        for name,src in zip(h["gradient_fields"],c["keys"]):
            dst=r.get(name)
            result["key_categories"].append([compare_gradient(x,y) for x,y in zip(src,dst)] if type(dst) is list and len(dst)==3 else [0,0,0])
    need(all(fingerprint(x)==pin for x,pin in pins.items()),"private_changed")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("tool-source","helper","capture","trace","project","zip2","report"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    if a.tool_source:patch_tool(a.tool_source,a.helper);return
    result=report(a.capture,a.trace,a.project,a.zip2)
    a.report.write_text(json.dumps(result,sort_keys=True)+"\n")
    print("GT_GRADIENT_EXPORT_JOIN_CENSUS "+json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
