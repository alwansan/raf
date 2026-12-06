"""Read-only bounded original ambient Gradient script join; aggregate only."""
from pathlib import Path, PurePosixPath
from collections import Counter
import argparse
import gc
import json
import os
import math
from scripts.gt_zip2_payloads import fingerprint, manifest, stage, safe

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

def script_tuple(header):
    p=getattr(header,"m_Script",None)
    f,pid=getattr(p,"m_FileID",None),getattr(p,"m_PathID",None)
    require(type(f) is int and type(pid) is int and f>=0,"script_pointer_invalid")
    return f,pid

def read_pair(ob):
    # Class-DB base header does not depend on the generated custom script tree.
    full=base=None
    try:
        full=script_tuple(ob.read())
    except Exception:
        pass
    try:
        base=script_tuple(ob.parse_monobehaviour_head())
    except Exception:
        pass
    require(full is None or base is None or full==base,"header_pointer_crosscheck_mismatch")
    return full,base

# Exact helper implementations reused from hash-pinned scripts/gt_nonfft_generated_scene_typetree.py.
HEADER=("m_GameObject","m_Enabled","m_Script","m_Name")
need=require

def header_suffix(builtin,generated):
    # Only the published player header shape is supported. A changed or
    # repeated prefix must not silently drop or re-order custom fields.
    b=list(builtin.m_Children);g=list(generated.m_Children)
    need(tuple(x.m_Name for x in b)==HEADER and len(g)>len(b),"header_layout")
    need(tuple(x.m_Name for x in g[:len(b)])==HEADER,"header_layout")
    names=[x.m_Name for x in g]
    need(len(names)==len(set(names)) and len(names)<=10000,"field_layout")
    need(all(x.m_Level==1 for x in b+g),"header_layout")
    return b,g[len(b):]

def corrected_node(builtin,generated):
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    b,g=header_suffix(builtin,generated)
    # Fresh root only. Reuse read-only children without modifying their flags.
    return TypeTreeNode(builtin.m_Level,builtin.m_Type,builtin.m_Name,
                        builtin.m_ByteSize,builtin.m_Version,b+g,
                        m_MetaFlag=builtin.m_MetaFlag)

def read_roundtrip(obj,node):
    from UnityPy.helpers import TypeTreeHelper
    from UnityPy.streams import EndianBinaryWriter
    raw=obj.get_raw_data()
    need(type(raw) is bytes and len(raw)==obj.byte_size,"raw_shape")
    tree=obj.read_typetree(nodes=node,check_read=True)
    if not isinstance(tree,dict):raise ValueError("tree_shape")
    writer=EndianBinaryWriter(endian=obj.reader.endian)
    # Never invoke ObjectReader.save_typetree/set_raw_data.
    TypeTreeHelper.write_typetree(tree,node,writer,obj.assets_file)
    return tree,writer.bytes==raw and obj.get_raw_data()==raw

def load_providers(generator,managed,records):
    safe(managed)
    paths=sorted(managed.glob("*.dll"))
    need(0<len(paths)<=200,"managed_population")
    pins={};total=0
    for p in paths:
        safe(p);key="Raft_Data/Managed/"+p.name
        need(key in records and p.is_file(),"managed_manifest")
        _,size,sha=records[key];total+=size
        need(0<size<=128*1024*1024 and total<=512*1024*1024 and fingerprint(p)==(size,sha),"managed_digest")
        data=p.read_bytes()
        import hashlib
        need(len(data)==size and hashlib.sha256(data).hexdigest()==sha,"managed_digest")
        generator.load_dll(data);pins[p]=(size,sha)
    return pins

def child(node,name):
    rows=[n for n in node.m_Children if n.m_Name==name]
    return rows[0] if len(rows)==1 else None

def gradient_layout(node,root_field,names):
    r=child(node,root_field)
    if r is None:return False
    for name in names:
        n=child(r,name)
        if n is None:return False
        a=child(n,"Array")
        if a is None or a.m_Type!="Array" or tuple(x.m_Name for x in a.m_Children)!=("size","data"):
            return False
        size,data=a.m_Children
        if size.m_Type not in ("int","SInt32") or size.m_Children or data.m_Type!="Gradient" or not data.m_Children:
            return False
    return True

def gradient_counts(tree,root_field,names):
    if type(tree) is not dict or type(tree.get(root_field)) is not dict:return None
    r=tree[root_field];out=[]
    for name in names:
        v=r.get(name)
        if type(v) is not list or len(v)>4096 or any(type(x) is not dict or not x for x in v):
            return None
        out.append(len(v))
    return out

# Exact, bounded key schema. Never guess an unrecognized encoding, reorder
# keys, clamp color values, or infer an active weather/palette selection.
COLOR_NAMES=("r","g","b","a")
TIME_NAMES=tuple(f"{k}time{i}" for k in ("c","a") for i in range(8))
KEY_NAMES=tuple(f"key{i}" for i in range(8))
KEY_FIELDS=set(KEY_NAMES+TIME_NAMES+("m_Mode","m_NumColorKeys","m_NumAlphaKeys"))
def integer(v,lo,hi):
    return type(v) is int and lo<=v<=hi

def rgba_kind(node,value):
    if type(value) is not dict:return 0
    names=tuple(x.m_Name for x in node.m_Children)
    kinds=tuple(x.m_Type for x in node.m_Children)
    if names==COLOR_NAMES and set(value)==set(COLOR_NAMES):
        if all(k=="float" for k in kinds) and all(type(value[k]) is float and math.isfinite(value[k]) for k in names):
            return 1
        if all(k in ("UInt8","unsigned char") for k in kinds) and all(integer(value[k],0,255) for k in names):
            return 2
    if names==("rgba",) and kinds[0] in ("UInt32","unsigned int") and set(value)=={"rgba"} and integer(value["rgba"],0,2**32-1):
        return 3
    return 0

def key_summary(node,value):
    if type(value) is not dict:return 0,None
    children=list(node.m_Children)
    names=[x.m_Name for x in children]
    if len(names)!=len(set(names)):return 0,None
    fields=set(names)
    if fields not in (KEY_FIELDS,KEY_FIELDS|{"m_ColorSpace"}) or set(value)!=fields:
        return 0,None
    kinds={n.m_Name:n for n in children}
    if any(kinds[k].m_Children or kinds[k].m_Type not in ("UInt16","unsigned short") for k in TIME_NAMES):
        return 0,None
    if any(kinds[k].m_Children or kinds[k].m_Type not in ("UInt8","unsigned char","UInt16","unsigned short","int","SInt32") for k in ("m_NumColorKeys","m_NumAlphaKeys")):
        return 0,None
    if any(kinds[k].m_Children or kinds[k].m_Type not in ("int","SInt32","UInt8","unsigned char") for k in ("m_Mode",)+(("m_ColorSpace",) if "m_ColorSpace" in fields else ())):
        return 0,None
    c,a=value["m_NumColorKeys"],value["m_NumAlphaKeys"]
    if not integer(c,0,8) or not integer(a,0,8) or not all(integer(value[k],0,65535) for k in TIME_NAMES):
        return 1,None
    if not integer(value["m_Mode"],-2147483648,2147483647) or ("m_ColorSpace" in fields and not integer(value["m_ColorSpace"],-2147483648,2147483647)):
        return 1,None
    color=[rgba_kind(kinds[k],value[k]) for k in KEY_NAMES]
    if 0 in color or len(set(color))!=1:return 1,None
    ct=[value[f"ctime{i}"] for i in range(c)]
    at=[value[f"atime{i}"] for i in range(a)]
    # Counts and ordering only; raw colors and times stay in runner memory.
    ordered=lambda xs:all(x<=y for x,y in zip(xs,xs[1:]))
    return 2,{"color_keys":c,"alpha_keys":a,"color_encoding":color[0],"color_times_nondecreasing":ordered(ct),"alpha_times_nondecreasing":ordered(at),"color_duplicate_times":len(ct)-len(set(ct)),"alpha_duplicate_times":len(at)-len(set(at)),"color_space_present":"m_ColorSpace" in fields,"mode_known":value["m_Mode"] in (0,1,2)}

def summarize_keys(node,tree,root,names):
    r=child(node,root)
    result=[]
    for name in names:
        data=child(child(child(r,name),"Array"),"data")
        row=[]
        for value in tree[root][name]:
            category,summary=key_summary(data,value)
            row.append({"category":category,"summary":summary})
        result.append(row)
    return result

LAYOUT_CATEGORIES=("generator_unavailable","gradient_layout_mismatch","read_failed","script_mismatch","roundtrip_failed","gradient_payload_shape_mismatch","exact_gradient_arrays")
def inspect_generated(ob,base,h,managed,known,key_rows,private_payload):
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    require(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    require(0<ob.byte_size<=8*1024*1024,"object_byte_budget")
    ver=ob.assets_file.unity_version
    require(type(ver) is str and 0<len(ver)<=32,"unity_version")
    counts=None
    gen=TypeTreeGenerator(ver,generator="AssetsTools")
    pins=load_providers(gen,managed,known)
    require(len(pins)==151,"managed_provider_population")
    try:
        try:
            fullname=h["namespace"]+"."+h["root_class"] if h["namespace"] else h["root_class"]
            generated=gen.get_nodes_up(h["assembly"],fullname)
            node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,ob.version),generated)
        except Exception:
            return 0,None,151
        if not gradient_layout(node,h["root_field"],h["gradient_fields"]):
            return 1,None,151
        try:
            tree,roundtrip=read_roundtrip(ob,node)
        except Exception:
            return 2,None,151
        p=tree.get("m_Script")
        if type(p) is not dict or (p.get("m_FileID"),p.get("m_PathID"))!=base:
            return 3,None,151
        if not roundtrip:return 4,None,151
        counts=gradient_counts(tree,h["root_field"],h["gradient_fields"])
        if counts is None:return 5,None,151
        key_rows.extend(summarize_keys(node,tree,h["root_field"],h["gradient_fields"]))
        require(all(k["category"]==2 for row in key_rows for k in row),"key_payload")
        private_payload["keys"]=[tree[h["root_field"]][n] for n in h["gradient_fields"]]
        return 6,counts,151
    finally:
        require(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")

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
    from types import SimpleNamespace as N
    def h(f,p):return N(m_Script=N(m_FileID=f,m_PathID=p))
    def fail():raise ValueError("fixture")
    require(script_tuple(h(1,42))==(1,42),"fixture")
    require(script_tuple(h(0,0))==(0,0),"fixture")
    require(read_pair(N(read=lambda:h(1,42),parse_monobehaviour_head=lambda:h(1,42)))==((1,42),(1,42)),"fixture")
    require(read_pair(N(read=fail,parse_monobehaviour_head=lambda:h(1,42)))==(None,(1,42)),"fixture")
    require(read_pair(N(read=lambda:h(0,42),parse_monobehaviour_head=fail))==((0,42),None),"fixture")
    require(read_pair(N(read=fail,parse_monobehaviour_head=fail))==(None,None),"fixture")
    for a,b in ((h(1,42),h(2,42)),(h(1,42),h(1,43))):
        try:
            read_pair(N(read=lambda:a,parse_monobehaviour_head=lambda:b))
        except ValueError as ex:
            require(str(ex)=="header_pointer_crosscheck_mismatch","fixture")
        else:raise AssertionError("mismatch admitted")
    print("GT_GRADIENT_HEADER_SELFTEST_PASS=8")
    def node(name,kind,children=()):return N(m_Name=name,m_Type=kind,m_Children=list(children))
    def vector(name,kind="Gradient"):
        return node(name,"vector",[node("Array","Array",[node("size","int"),node("data",kind,[node("key0","ColorRGBA")])])])
    names=["a","b","c"]
    def root(fields):return node("Base","MonoBehaviour",[node("r","Custom",fields)])
    require(gradient_layout(root([vector(k) for k in names]),"r",names),"fixture")
    require(not gradient_layout(root([vector("a"),vector("b"),vector("c","ColorRGBA")]),"r",names),"fixture")
    require(not gradient_layout(root([vector("a"),vector("a"),vector("b"),vector("c")]),"r",names),"fixture")
    require(not gradient_layout(root([vector("a"),vector("b")]),"r",names),"fixture")
    require(gradient_counts({"r":{"a":[{"k":1}],"b":[],"c":[{"k":1},{"k":2}]}},"r",names)==[1,0,2],"fixture")
    require(gradient_counts({"r":{"a":[1],"b":[],"c":[]}},"r",names) is None,"fixture")
    require(gradient_counts({"r":{"a":[{}],"b":[],"c":[]}},"r",names) is None,"fixture")
    require(gradient_counts({"r":{"a":[],"b":[]}},"r",names) is None,"fixture")
    print("GT_GRADIENT_GENERATED_SELFTEST_PASS=8")
    def fixture():
        fields=[node(k,"ColorRGBA",[node(n,"float") for n in COLOR_NAMES]) for k in KEY_NAMES]
        fields.extend(node(k,"UInt16") for k in TIME_NAMES)
        fields.extend([node("m_Mode","int"),node("m_NumColorKeys","UInt8"),node("m_NumAlphaKeys","UInt8"),node("m_ColorSpace","int")])
        d={k:{n:0.25 for n in COLOR_NAMES} for k in KEY_NAMES}
        d.update({k:0 for k in TIME_NAMES})
        d.update(m_Mode=0,m_NumColorKeys=2,m_NumAlphaKeys=2,m_ColorSpace=-1,ctime1=65535,atime1=65535)
        return node("data","Gradient",fields),d
    n,d=fixture()
    cat,s=key_summary(n,d)
    require(cat==2 and s["color_keys"]==2 and s["alpha_keys"]==2 and s["color_encoding"]==1 and s["color_times_nondecreasing"] and s["alpha_times_nondecreasing"],"fixture")
    n,d=fixture();d["m_NumColorKeys"]=9
    require(key_summary(n,d)==(1,None),"fixture")
    n,d=fixture();d["ctime1"]=65536
    require(key_summary(n,d)==(1,None),"fixture")
    n,d=fixture();d["key1"]["r"]=float("nan")
    require(key_summary(n,d)==(1,None),"fixture")
    n,d=fixture();d["key1"]["a"]=False
    require(key_summary(n,d)==(1,None),"fixture")
    n,d=fixture();d.pop("key0")
    require(key_summary(n,d)==(0,None),"fixture")
    n,d=fixture();n.m_Children.append(n.m_Children[0])
    require(key_summary(n,d)==(0,None),"fixture")
    n,d=fixture();d["ctime0"],d["ctime1"]=65535,0
    require(key_summary(n,d)[1]["color_times_nondecreasing"] is False,"fixture")
    n,d=fixture();d["atime1"]=0
    require(key_summary(n,d)[1]["alpha_duplicate_times"]==1,"fixture")
    n,d=fixture();d["m_Mode"]=999
    require(key_summary(n,d)[1]["mode_known"] is False,"fixture")
    require(rgba_kind(node("key0","ColorRGBA",[node("rgba","UInt32")]),{"rgba":4294967295})==3,"fixture")
    require(rgba_kind(node("key0","ColorRGBA",[node(n,"UInt8") for n in COLOR_NAMES]),{n:255 for n in COLOR_NAMES})==2,"fixture")
    print("GT_GRADIENT_KEYS_SELFTEST_PASS=12")

def inspect(zip2, scratch, handoff, managed, capture):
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
    baseline_rows=[]
    generated_counts=[0]*len(LAYOUT_CATEGORIES)
    exact_array_lengths=[]
    key_rows=[]
    private_payload={"identity":h}
    scripts_exact=[(n,p) for n,rows0 in scripts.items() for p,k in rows0.items() if k=="target"]
    require(len(scripts_exact)==1,"script_identity")
    private_payload["script"]={"owner":scripts_exact[0][0],"path_id":scripts_exact[0][1]}
    generated_providers=0
    # If multiple exact MonoScript objects exist, never silently select one.
    for n,row in zip(OWNERS,rows):
        env,o=load(n)
        ext=[getattr(x,"path",None) for x in o.externals]
        fullcount,basecount,comparison=Counter(),Counter(),Counter()
        keys=("behaviours","identity_unadmitted","header_unreadable","unknown","null","other","target","target_tree_unreadable","shape_0","shape_1","shape_2","shape_3")
        cmpkeys=("both_readable_equal","base_only","full_only","both_unreadable","identity_unadmitted")
        def classify(q,ptr,ob):
            q["behaviours"]+=1
            if exact!=1:
                q["identity_unadmitted"]+=1
                return
            kind="header_unreadable" if ptr is None else pointer(*ptr,n,ext,scripts)
            q[kind]+=1
            if kind=="target":
                try:
                    shape=arrays(ob.read_typetree(),h["root_field"],f)
                except Exception:
                    q["target_tree_unreadable"]+=1
                else:
                    q["shape_"+str(shape)]+=1
        for ob in o.objects.values():
            if ob.type.name!="MonoBehaviour":
                continue
            if exact!=1:
                full=base=None
                comparison["identity_unadmitted"]+=1
            else:
                full,base=read_pair(ob)
                comparison["both_readable_equal" if full is not None and base is not None else "base_only" if base is not None else "full_only" if full is not None else "both_unreadable"]+=1
            classify(fullcount,full,ob)
            classify(basecount,base,ob)
            if base is not None and pointer(*base,n,ext,scripts)=="target":
                require("asset" not in private_payload,"asset_identity")
                private_payload["asset"]={"owner":n,"path_id":ob.path_id}
                category,lengths,providers=inspect_generated(ob,base,h,managed,known,key_rows,private_payload)
                generated_counts[category]+=1
                generated_providers=providers
                if lengths is not None:exact_array_lengths.append(lengths)
        baseline_rows.append(dict(row,**{k:fullcount[k] for k in keys}))
        row.update({k:basecount[k] for k in keys})
        row["header_comparison"]={k:comparison[k] for k in cmpkeys}
        for r in (baseline_rows[-1],row):
            require(r["behaviours"]==sum(r[k] for k in ("identity_unadmitted","header_unreadable","unknown","null","other","target")),"pointer_partition")
            require(r["target"]==sum(r[k] for k in ("target_tree_unreadable","shape_0","shape_1","shape_2","shape_3")),"target_partition")
        require(row["behaviours"]==sum(comparison.values()),"comparison_partition")
        del o,env
        gc.collect()
    auth()
    require(sum(generated_counts)==sum(x["target"] for x in rows)==1,"generated_target_partition")
    require(len(exact_array_lengths)==generated_counts[-1],"exact_array_partition")
    require(len(key_rows)==3 and all(len(r)==3 for r in key_rows),"gradient_key_rows")
    require(set(private_payload)=={"identity","asset","script","keys"},"private_capture")
    safe(capture)
    with capture.open("x",encoding="utf-8") as stream:json.dump(private_payload,stream,allow_nan=False)
    return {"gradient_key_census":key_rows,"generated_layout":{"categories":generated_counts,"exact_array_lengths":exact_array_lengths,"managed_providers_rehashed":generated_providers},"owners_examined":3,"source_bytes":result["original_bytes_verified"],"source_unchanged":True,"mono_script_exact_matches":exact,"unique_script_admitted":exact==1,"rows":rows,"prior_full_reader_rows":baseline_rows,"full_original_coverage":False,"scene_association_verified":False,"gradient_values_verified":False,"runtime_reachability_verified":False,"device":False,"production":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--zip2",type=Path)
    p.add_argument("--scratch",type=Path)
    p.add_argument("--handoff",type=Path)
    p.add_argument("--report",type=Path)
    p.add_argument("--managed",type=Path)
    p.add_argument("--capture",type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest()
        return
    result=inspect(a.zip2,a.scratch,a.handoff,a.managed,a.capture)
    a.report.write_text(json.dumps(result,sort_keys=True)+"\n",encoding="utf-8")
    print("GT_GRADIENT_ORIGINAL_JOIN_CENSUS "+json.dumps(result,sort_keys=True))
if __name__=="__main__":
    main()
