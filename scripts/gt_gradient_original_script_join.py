"""Read-only bounded original ambient Gradient script join; aggregate only."""
from pathlib import Path, PurePosixPath
from collections import Counter
import argparse
import gc
import json
import os
from scripts.gt_zip2_payloads import fingerprint, manifest, stage

OWNERS = ("globalgamemanagers.assets", "resources.assets", "sharedassets0.assets")
LIMIT = 300000

def require(ok, message):
    if not ok:
        raise ValueError(message)

def identity(raw):
    if type(raw) is not dict:
        return None
    a, n, c = (raw.get(k) for k in ("m_AssemblyName", "m_Namespace", "m_ClassName"))
    if any(type(x) is not str or len(x) > 512 or any(ord(z) < 32 for z in x) for x in (a,n,c)) or not a or not c:
        return None
    return a,n,c

def pointer(file_id, path_id, owner, externals, scripts):
    if type(file_id) is not int or type(path_id) is not int or file_id < 0:
        return "unknown"
    if path_id == 0:
        return "null"
    if file_id == 0:
        target = owner
    elif file_id <= len(externals):
        raw = externals[file_id-1]
        if type(raw) is not str:
            return "unknown"
        # No basename-only inference, aliases, GUID synthesis or path guessing.
        target = next((x for x in OWNERS if raw in (x, "archive:/"+x+"/"+x)), None)
        if target is None:
            return "unknown"
    else:
        return "unknown"
    if target not in scripts:
        return "unknown"
    return scripts[target].get(path_id, "unknown")

def arrays(tree, root_field, field_names):
    if type(tree) is not dict or type(tree.get(root_field)) is not dict:
        return 0
    r = tree[root_field]
    if not all(type(r.get(k)) is list for k in field_names):
        return 1
    return 3 if all(len(r[k]) >= 3 for k in field_names) else 2

def selftest():
    t=("A.dll","","R")
    require(identity({"m_AssemblyName":"A.dll","m_Namespace":"","m_ClassName":"R"})==t,"fixture")
    require(identity({"m_AssemblyName":"A.dll","m_Namespace":"","m_ClassName":None}) is None,"fixture")
    require(identity({"m_AssemblyName":"A.dll","m_Namespace":"N","m_ClassName":"R"})!=t,"fixture")
    a,b,_=OWNERS
    s={a:{1:"target",2:"other"},b:{}}
    require(pointer(0,1,a,[],s)=="target","fixture")
    require(pointer(1,1,b,[a],s)=="target","fixture")
    require(pointer(1,1,b,["wrong/"+a],s)=="unknown","fixture")
    require(pointer(0,2,a,[],s)=="other","fixture")
    require(pointer(2,1,b,[a],s)=="unknown","fixture")
    require(pointer(0,0,a,[],s)=="null","fixture")
    require(arrays({}, "root", ["a","b","c"])==0,"fixture")
    require(arrays({"root":{"a":[]}}, "root", ["a","b","c"])==1,"fixture")
    require(arrays({"root":{"a":[],"b":[1,2,3],"c":[1,2,3]}}, "root", ["a","b","c"])==2,"fixture")
    require(arrays({"root":{k:[1,2,3] for k in ("a","b","c")}}, "root", ["a","b","c"])==3,"fixture")
    print("GT_GRADIENT_ORIGINAL_JOIN_SELFTEST_PASS=13")

def inspect(zip2, scratch, handoff):
    import UnityPy
    h=json.loads(handoff.read_text(encoding="utf-8"))
    require(set(h)=={"assembly","namespace","root_class","root_field","gradient_fields"},"identity_schema")
    require(all(type(h[k]) is str and 0<len(h[k])<=512 for k in ("assembly","root_class","root_field")) and type(h["namespace"]) is str and len(h["namespace"])<=512,"identity_shape")
    f=h["gradient_fields"]
    require(type(f) is list and len(f)==3 and len(set(f))==3 and all(type(x) is str and 0<len(x)<=512 for x in f),"gradient_field_shape")
    target=(h["assembly"],h["namespace"],h["root_class"])
    paths=["Raft_Data/"+x for x in OWNERS]
    known=manifest(zip2)
    result=stage(zip2,scratch,paths,byte_budget=250000000)
    require(result["files_selected"]==3 and result["file_sha256_and_size_verified"] is True and result["git_lfs_used"] is False,"stage")
    def source(n):
        return scratch/"Raft"/"Raft_Data"/n
    def auth():
        for rel,n in zip(paths,OWNERS):
            require(fingerprint(source(n))==known[rel][1:],"source_hash")
    def load(n):
        env=UnityPy.load(str(source(n)))
        owner=env.file
        require(hasattr(owner,"objects") and hasattr(owner,"externals") and len(owner.objects)<=LIMIT,"owner_bound")
        return env,owner
    auth()
    scripts={}
    rows=[]
    for n in OWNERS:
        env,o=load(n)
        records={}
        counts=Counter()
        for ob in o.objects.values():
            if ob.type.name!="MonoScript":
                continue
            require(type(ob.path_id) is int and ob.path_id!=0 and ob.path_id not in records,"script_path_id")
            try:
                rec=identity(ob.read_typetree())
            except Exception:
                rec=None
            category="unknown" if rec is None else ("target" if rec==target else "other")
            records[ob.path_id]=category
            counts[category]+=1
        scripts[n]=records
        rows.append({"mono_scripts":len(records),"exact_scripts":counts["target"],"unreadable_scripts":counts["unknown"],"other_scripts":counts["other"]})
        del o,env
        gc.collect()
    exact=sum(x["exact_scripts"] for x in rows)
    # If multiple exact MonoScript objects exist, never silently select one.
    for n,row in zip(OWNERS,rows):
        env,o=load(n)
        ext=[getattr(x,"path",None) for x in o.externals]
        count=Counter()
        for ob in o.objects.values():
            if ob.type.name!="MonoBehaviour":
                continue
            count["behaviours"]+=1
            if exact!=1:
                count["identity_unadmitted"]+=1
                continue
            try:
                ptr=ob.read().m_Script
                kind=pointer(ptr.m_FileID,ptr.m_PathID,n,ext,scripts)
            except Exception:
                kind="header_unreadable"
            count[kind]+=1
            if kind=="target":
                try:
                    shape=arrays(ob.read_typetree(),h["root_field"],f)
                except Exception:
                    count["target_tree_unreadable"]+=1
                else:
                    count["shape_"+str(shape)]+=1
        row.update({k:count[k] for k in ("behaviours","identity_unadmitted","header_unreadable","unknown","null","other","target","target_tree_unreadable","shape_0","shape_1","shape_2","shape_3")})
        require(row["behaviours"]==sum(row[k] for k in ("identity_unadmitted","header_unreadable","unknown","null","other","target")),"pointer_partition")
        require(row["target"]==sum(row[k] for k in ("target_tree_unreadable","shape_0","shape_1","shape_2","shape_3")),"target_partition")
        del o,env
        gc.collect()
    auth()
    return {"owners_examined":3,"source_bytes":result["original_bytes_verified"],"source_unchanged":True,"mono_script_exact_matches":exact,"unique_script_admitted":exact==1,"rows":rows,"full_original_coverage":False,"scene_association_verified":False,"gradient_values_verified":False,"runtime_reachability_verified":False,"device":False,"production":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--zip2",type=Path)
    p.add_argument("--scratch",type=Path)
    p.add_argument("--handoff",type=Path)
    p.add_argument("--report",type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest()
        return
    result=inspect(a.zip2,a.scratch,a.handoff)
    a.report.write_text(json.dumps(result,sort_keys=True)+"\n",encoding="utf-8")
    print("GT_GRADIENT_ORIGINAL_JOIN_CENSUS "+json.dumps(result,sort_keys=True))
if __name__=="__main__":
    main()
