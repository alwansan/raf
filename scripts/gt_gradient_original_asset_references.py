"""Bounded source reference census for one previously authenticated Gradient asset.
A raw exact pointer-byte candidate is NOT proof. Only a matching typed tree
PPtr in an independently authenticated owner is admitted; opaque rows remain.
No names, path IDs, original values or source bytes are published.
"""
import argparse,gc,json,re,struct
from collections import Counter
from pathlib import Path
from scripts.gt_zip2_payloads import safe,manifest,stage,fingerprint
from scripts.gt_stage_serialized_owners import OWNERS

def need(ok,code):
    if not ok:raise ValueError(code)

def ids_for(local,external,target):
    # Retain multiple exact external indices, not a guessed basename.
    return ([0] if local==target else [])+[i for i,x in enumerate(external,1) if type(x) is str and x in (target,"archive:/"+target+"/"+target)]

def signatures(ids,path_id,endian,version):
    need(endian in ("<",">") and type(version) is int and version>=14,"pointer_layout")
    need(type(path_id) is int and -2**63<=path_id<2**63 and path_id!=0,"target_id")
    need(len(ids)<=1025 and all(type(i) is int and 0<=i<=1024 for i in ids),"file_id")
    return [struct.pack(endian+"iq",i,path_id) for i in ids]

def typed_matches(tree,ids,pid):
    stack=[(tree,0)];visited=0;matches=0
    while stack:
        x,d=stack.pop();visited+=1
        need(visited<=200000 and d<=64,"tree_bound")
        if type(x) is dict:
            if set(x)=={"m_FileID","m_PathID"}:
                a,b=x["m_FileID"],x["m_PathID"]
                if type(a) is int and type(b) is int and a in ids and b==pid:matches+=1
                continue
            stack.extend((v,d+1) for v in x.values() if type(v) in (dict,list,tuple))
        elif type(x) in (list,tuple):stack.extend((v,d+1) for v in x if type(v) in (dict,list,tuple))
    return matches

def selftest():
    t="sharedassets0.assets";p=123456789
    need(ids_for(t,[],t)==[0],"fixture")
    need(ids_for("level1",["archive:/"+t+"/"+t],t)==[1],"fixture")
    need(ids_for("level1",["wrong/"+t,t],t)==[2],"fixture")
    need(ids_for("level1",[t,t],t)==[1,2],"fixture")
    need(ids_for("level1",["wrong/"+t],t)==[],"fixture")
    s=signatures([0,2],p,"<",17)
    need(len(s)==2 and len(s[0])==12 and s[1]==struct.pack("<iq",2,p),"fixture")
    need(signatures([1],p,">",17)==[struct.pack(">iq",1,p)],"fixture")
    need(typed_matches({"p":{"m_FileID":2,"m_PathID":p}},[2],p)==1,"fixture")
    need(typed_matches({"p":{"m_FileID":1,"m_PathID":p}},[2],p)==0,"fixture")
    need(typed_matches({"p":{"m_FileID":True,"m_PathID":p}},[1],p)==0,"fixture")
    need(typed_matches({"p":{"m_FileID":2,"m_PathID":p,"extra":1}},[2],p)==0,"fixture")
    need(typed_matches([{"m_FileID":0,"m_PathID":p},{"q":{"m_FileID":2,"m_PathID":p}}],[0,2],p)==2,"fixture")
    print("GT_GRADIENT_SOURCE_REFERENCE_SELFTEST_PASS=12")

def run(zip2,scratch,capture):
    import UnityPy
    safe(capture);need(capture.stat().st_size<=1048576,"capture_bound")
    c=json.loads(capture.read_text());target=c["asset"]
    need(set(target)=={"owner","path_id"} and target["owner"] in OWNERS,"target")
    n,pid=target["owner"],target["path_id"]
    records=manifest(zip2)
    names=["Raft_Data/"+x for x in OWNERS]
    restored=stage(zip2,scratch,names,byte_budget=1000000000)
    need(restored["files_selected"]==82 and restored["original_bytes_verified"]==819595355 and restored["file_sha256_and_size_verified"] and not restored["git_lfs_used"],"source_stage")
    rows=[]
    for name in OWNERS:
        path=scratch/"Raft"/"Raft_Data"/name
        pin=records["Raft_Data/"+name][1:]
        need(fingerprint(path)==pin,"source_hash")
        env=UnityPy.load(str(path));o=env.file
        need(hasattr(o,"objects") and hasattr(o,"externals") and len(o.objects)<=500000 and len(o.externals)<=1024,"owner_bound")
        ext=[getattr(x,"path",None) for x in o.externals]
        ids=ids_for(name,ext,n)
        count=Counter()
        if name==n:
            target_obj=o.objects.get(pid)
            need(target_obj is not None and target_obj.type.name=="MonoBehaviour","target_object")
        for ob in o.objects.values():
            if ob.type.name!="MonoBehaviour":continue
            count["components"]+=1
            if not ids:
                count["no_exact_owner_route"]+=1;continue
            if name==n and ob.path_id==pid:
                count["self_excluded"]+=1;continue
            if not 0<ob.byte_size<=8*1024*1024:
                count["size_excluded"]+=1;continue
            try:
                sig=signatures(ids,pid,ob.reader.endian,o.header.version)
                raw=ob.get_raw_data()
                need(type(raw) is bytes and len(raw)==ob.byte_size,"raw_shape")
            except Exception:
                count["raw_unreadable"]+=1;continue
            if not any(s in raw for s in sig):
                count["raw_no_candidate"]+=1;continue
            count["raw_candidate"]+=1
            try:
                tree=ob.read_typetree(check_read=True)
                k=typed_matches(tree,ids,pid)
            except Exception:
                count["candidate_opaque"]+=1;continue
            if k:
                count["candidate_typed_match"]+=1
                count["typed_references"]+=k
            else:count["candidate_typed_no_match"]+=1
        keys=("components","no_exact_owner_route","self_excluded","size_excluded","raw_unreadable","raw_no_candidate","raw_candidate","candidate_opaque","candidate_typed_match","candidate_typed_no_match","typed_references")
        r={k:count[k] for k in keys}
        need(r["components"]==sum(r[k] for k in ("no_exact_owner_route","self_excluded","size_excluded","raw_unreadable","raw_no_candidate","raw_candidate")),"component_partition")
        need(r["raw_candidate"]==sum(r[k] for k in ("candidate_opaque","candidate_typed_match","candidate_typed_no_match")),"candidate_partition")
        rows.append({"scene_owner":name.startswith("level"),"exact_route":bool(ids),"counts":r})
        del env,o
        gc.collect()
        need(fingerprint(path)==pin,"source_hash")
    need(len(rows)==82 and sum(x["counts"]["self_excluded"] for x in rows)==1,"source_coverage")
    return {"owners_examined":82,"scene_owners_examined":40,"original_bytes_verified":819595355,"rows":rows,"source_unchanged":True,"raw_candidates_are_not_proof":True,"complete_reference_coverage":False,"scene_association_verified":False,"runtime_reachability_verified":False,"production":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("zip2","scratch","capture","report"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    q=run(a.zip2,a.scratch,a.capture)
    a.report.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("GT_GRADIENT_SOURCE_REFERENCE_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
