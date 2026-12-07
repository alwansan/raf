"""Build runner-private exact source script/field query from admitted consumers.
Rehash source owners and managed providers. Do not emit original identities.
"""
import argparse,json
from pathlib import Path
from scripts.gt_zip2_payloads import safe,manifest,fingerprint
from scripts.gt_gradient_original_script_join_export_capture import identity
from scripts.gt_stage_serialized_owners import OWNERS

def need(ok,code):
    if not ok:raise ValueError(code)
def run(a):
    import UnityPy
    for p in (a.refs,a.capture,a.scratch,a.zip2,a.managed,a.query):safe(p)
    need(a.refs.stat().st_size<=1048576 and a.capture.stat().st_size<=1048576,"query_bound")
    rs=json.loads(a.refs.read_text());c=json.loads(a.capture.read_text());m=manifest(a.zip2)
    need(type(rs) is list and len(rs)==5,"consumer_population")
    h=c["identity"];need(set(h)=={"assembly","namespace","root_class","root_field","gradient_fields"},"identity")
    rows=[];cache={};pins={}
    for r in rs:
        s=r["script"];name,pid=s["owner"],s["path_id"];need(name in OWNERS and type(pid) is int and pid!=0,"script_source")
        key=(name,pid)
        if key not in cache:
            p=a.scratch/"Raft"/"Raft_Data"/name;pin=m["Raft_Data/"+name][1:]
            need(fingerprint(p)==pin,"script_hash")
            env=UnityPy.load(str(p));ob=env.file.objects.get(pid)
            need(ob is not None and ob.type.name=="MonoScript" and 0<ob.byte_size<=1048576,"script_object")
            rec=identity(ob.read_typetree(check_read=True));need(rec is not None,"script_identity")
            del ob,env
            need(fingerprint(p)==pin,"script_hash")
            cache[key]=rec
        asm,ns,cls=cache[key]
        for path in r["paths"]:
            if len(path)!=1:continue
            need(type(path[0]) is str and 0<len(path[0])<=512,"field")
            rows.append({"assembly":asm,"namespace":ns,"class":cls,"field":path[0],"source_mode":r["mode"]})
    need(len(rows)==9 and sum(r["source_mode"]=="prefix" for r in rows)==6 and len(cache)==2,"query_partition")
    paths=sorted(a.managed.glob("*.dll"));need(len(paths)==151,"provider_population")
    for p in paths:
        safe(p);pin=m["Raft_Data/Managed/"+p.name][1:];need(fingerprint(p)==pin,"provider_hash");pins[p.name]=[pin[0],pin[1]]
    for asm in {r["assembly"] for r in rows}|{h["assembly"]}:need(asm in pins,"provider")
    with a.query.open("x",encoding="utf-8") as f:json.dump({"target":h,"rows":rows,"providers":pins},f,allow_nan=False)
    print("GT_GRADIENT_CONSUMER_IL_QUERY_READY rows=9 providers=151")
def main():
    p=argparse.ArgumentParser()
    for k in ("refs","capture","scratch","zip2","managed","query"):p.add_argument("--"+k,type=Path,required=True)
    run(p.parse_args())
if __name__=="__main__":main()
