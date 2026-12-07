"""Compare exact source consumer field paths with same-instance export YAML.
All identifiers and raw data stay in disposable runner; only counts are emitted.
Prefix proof remains prefix proof, never full-object or runtime admission.
"""
import argparse,json,re,tempfile
from pathlib import Path
from scripts.gt_zip2_payloads import safe,fingerprint,manifest
from scripts.gt_gradient_export_join import compose as original_compose,DECL,GATE,lookup,tuple_of,meta_guid,report as asset_report
from scripts.patch_export_lineage import patch

def need(ok,code):
    if not ok:raise ValueError(code)

DECL2='        string? gradientIds = Environment.GetEnvironmentVariable("RAFT_PRIVATE_GRADIENT_PATHIDS");\n        long[] gradientPathIds = string.IsNullOrEmpty(gradientIds) ? Array.Empty<long>() : Array.ConvertAll(gradientIds.Split(\',\'), long.Parse);\n'
GATE2='\n                    !(asset.ClassID == 114 && Array.IndexOf(gradientPathIds, asset.PathID) >= 0) &&'

def compose(raw):
    s=original_compose(raw).decode("utf-8")
    need(s.count(DECL)==s.count(GATE)==1,"hook")
    out=s.replace(DECL,DECL2).replace(GATE,GATE2)
    need(out.replace(DECL2,DECL).replace(GATE2,GATE)==s,"hook")
    return out.encode("utf-8")

def patch_tool(tool,helper):
    safe(tool);safe(helper)
    with tempfile.TemporaryDirectory(prefix="gt-gradient-consumer-helper-") as td:
        h=Path(td)/"RaftExportLineage.cs";h.write_bytes(compose(helper.read_bytes()))
        patch(tool,h,native_texture_arrays=True)

def path_value(root,path):
    x=root
    for k in path:
        if type(k) is str and type(x) is dict and k in x:x=x[k]
        elif type(k) is int and type(x) is list and 0<=k<len(x):x=x[k]
        else:return None
    return x

def exported_pointer(v):
    if type(v) is not dict or set(v)!={"guid","fileID","type"}:return None
    return tuple_of({"guid":v["guid"],"file_id":v["fileID"],"type":v["type"]})

def classify(doc,path,target):
    v=path_value(doc,path)
    if v is None:return 0
    p=exported_pointer(v)
    return 1 if p is None else 3 if p==target else 2

HEADER=re.compile(rb"^--- !u!(\d+) &(-?\d+)(?: (stripped))?\r?\n?$")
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
    safe(path);need(path.is_file() and 0<path.stat().st_size<=512*1024*1024,"scene_bound")
    data=bytearray();active=False;hits=0
    with path.open("rb") as f:
        while True:
            line=f.readline(8*1024*1024+1)
            if not line:break
            need(len(line)<=8*1024*1024,"line_bound")
            if line.startswith(b"--- !u!"):
                m=HEADER.fullmatch(line)
                need(m is not None,"header_shape")
                active=int(m.group(1))==114 and int(m.group(2))==local and m.group(3) is None
                if active:hits+=1;need(hits==1,"duplicate_local")
                continue
            if active:
                data.extend(line);need(len(data)<=8*1024*1024,"document_bound")
    if hits!=1:return None
    d=yaml.load(bytes(data),Loader=UniqueLoader)
    return d["MonoBehaviour"] if type(d) is dict and set(d)=={"MonoBehaviour"} and type(d["MonoBehaviour"]) is dict else None

OBJECT_CATEGORIES=("trace_absent","trace_ambiguous","trace_not_exportable","tuple_invalid","meta_absent_or_ambiguous","document_unreadable","script_trace_unresolved","script_tuple_mismatch","exact_document_and_script")
FIELD_CATEGORIES=("path_absent","pointer_shape","different_target","exact_target")
def report(capture,refs,trace,project,zip2):
    for p in (capture,refs,trace,project,zip2):safe(p)
    need(refs.stat().st_size<=1048576 and capture.stat().st_size<=1048576 and trace.stat().st_size<=256*1024*1024,"private_bound")
    pins={p:fingerprint(p) for p in (capture,refs,trace)}
    c=json.loads(capture.read_text());rs=json.loads(refs.read_text());t=json.loads(trace.read_text());known=manifest(zip2)
    need(type(rs) is list and len(rs)==5 and t.get("schema_version")==1,"capture")
    rows=t["objects"];need(type(rows) is list and 0<len(rows)<=500000,"trace_bound")
    asset=asset_report(capture,trace,project,zip2)
    need(asset["exact_document"] and asset["exact_script_tuple"] and asset["key_categories"]==[[2,2,2]]*3,"prior_gradient_values")
    a,ap,ae=lookup(rows,c["asset"],114,known);need(a==1 and ap and ae,"target_tuple")
    by_guid={};count=0
    for m in (project/"Assets").rglob("*.meta"):
        if not m.name.endswith((".unity.meta",".prefab.meta",".asset.meta")):continue
        count+=1;need(count<=500000,"meta_population")
        g=meta_guid(m)
        if g:by_guid.setdefault(g,[]).append(m)
    out=[]
    for r in rs:
        need(set(r)=={"source","script","mode","paths"} and r["mode"] in ("prefix","full") and type(r["paths"]) is list and 0<len(r["paths"])<=12,"consumer_shape")
        paths=r["paths"]
        need(all(type(p) is list and 0<len(p)<=64 and all((type(k) is str and 0<len(k)<=512) or (type(k) is int and 0<=k<=1000000) for k in p) for p in paths) and len({tuple(p) for p in paths})==len(paths),"path_shape")
        rec={"source_mode":r["mode"],"source_paths":len(paths),"source_direct_paths":sum(len(p)==1 for p in paths),"object_category":0,"destination_kind":0,"field_categories":[0]*4,"direct_field_categories":[0]*4}
        n,p,e=lookup(rows,r["source"],114,known)
        category=0 if n==0 else 1 if n!=1 else 2 if not e else 3 if p is None else 4
        if n==1 and p and e:
            ms=by_guid.get(p[0],[])
            if len(ms)==1:
                m=ms[0];docpath=m.with_suffix("")
                rec["destination_kind"]={".unity":1,".prefab":2,".asset":3}[docpath.suffix]
                pins.update({x:fingerprint(x) for x in (m,docpath)})
                try:doc=read_doc(docpath,p[1])
                except Exception:doc=None
                category=5
                if doc is not None:
                    sn,sp,se=lookup(rows,r["script"],115,known)
                    category=6 if sn!=1 or sp is None else 7
                    if sn==1 and sp and exported_pointer(doc.get("m_Script"))==sp:
                        category=8
                        for path in paths:
                            k=classify(doc,path,ap)
                            rec["field_categories"][k]+=1
                            if len(path)==1:rec["direct_field_categories"][k]+=1
        rec["object_category"]=category
        out.append(rec)
    need(sum(r["source_mode"]=="prefix" for r in out)==2 and sum(r["source_paths"] for r in out if r["source_mode"]=="prefix")==9 and sum(r["source_paths"] for r in out if r["source_mode"]=="full")==3,"consumer_partition")
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"private_changed")
    return {"asset_replay":asset,"object_categories":list(OBJECT_CATEGORIES),"field_categories":list(FIELD_CATEGORIES),"rows":out,"source_and_export_unchanged":True,"prefix_proof_not_full":True,"unity_import_verified":False,"runtime_reachability_verified":False,"production":False,"device":False,"XAPK":False}

def selftest():
    target=("a"*32,11400000,2)
    v={"guid":target[0],"fileID":target[1],"type":target[2]}
    need(classify({"x":v},["x"],target)==3,"fixture")
    need(classify({"x":[v]},["x",0],target)==3,"fixture")
    need(classify({"x":{"y":v}},["x","y"],target)==3,"fixture")
    need(classify({"x":v},["y"],target)==0,"fixture")
    need(classify({"x":[v]},["x",1],target)==0,"fixture")
    need(classify({"x":dict(v,fileID=True)},["x"],target)==1,"fixture")
    need(classify({"x":dict(v,fileID=1)},["x"],target)==2,"fixture")
    need(classify({"x":dict(v,type=3)},["x"],target)==2,"fixture")
    need(classify({"x":{"fileID":11400000}},["x"],target)==1,"fixture")
    need(path_value({"x":[v]},["x",True]) is None,"fixture")
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"t.unity"
        p.write_text("--- !u!114 &42\nMonoBehaviour:\n  x: {fileID: 7}\n--- !u!1 &99\nGameObject: {}\n")
        need(read_doc(p,42)=={"x":{"fileID":7}},"fixture")
        need(read_doc(p,43) is None,"fixture")
        p.write_text("--- !u!114 &42 stripped\nMonoBehaviour: {}\n")
        need(read_doc(p,42) is None,"fixture")
    print("GT_GRADIENT_CONSUMER_EXPORT_SELFTEST_PASS=13")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("tool-source","helper","capture","refs","trace","project","zip2","report"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    if a.tool_source:patch_tool(a.tool_source,a.helper);return
    q=report(a.capture,a.refs,a.trace,a.project,a.zip2)
    a.report.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("GT_GRADIENT_CONSUMER_EXPORT_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
