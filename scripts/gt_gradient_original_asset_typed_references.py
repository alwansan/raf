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
from scripts.gt_gradient_original_script_join_export_capture import identity,script_tuple,corrected_node,read_roundtrip,load_providers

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

# Categories are disjoint; a raw occurrence alone is never admitted.
CATS=("base_header_unreadable","script_route_unresolved","script_object_or_metadata_unresolved","provider_unresolved","generated_layout_unavailable","read_failed","script_header_mismatch","roundtrip_failed","typed_node_unresolved","exact_roundtrip_no_typed_target","exact_named_typed_target")

def route(local,ext,f):
    if type(f) is not int or f<0:return None
    if f==0:return local
    if f>len(ext):return None
    raw=ext[f-1]
    return next((n for n in OWNERS if raw in (n,"archive:/"+n+"/"+n)),None)

def typed_node_matches(node,value,ids,pid):
    stack=[(node,value,(),0)];seen=0;paths=[]
    while stack:
        n,v,path,depth=stack.pop();seen+=1
        need(seen<=200000 and depth<=64,"node_bound")
        if type(v) is dict:
            if set(v)=={"m_FileID","m_PathID"}:
                f,p=v["m_FileID"],v["m_PathID"]
                if type(f) is int and type(p) is int and f in ids and p==pid:
                    names=tuple(x.m_Name for x in n.m_Children)
                    need(type(n.m_Type) is str and n.m_Type.startswith("PPtr<") and n.m_Type.endswith(">") and names==("m_FileID","m_PathID") and all(not x.m_Children for x in n.m_Children),"typed_pointer_node")
                    need(path and type(path[0]) is str and path[0] not in ("m_Script","m_GameObject","m_Enabled","m_Name"),"custom_field_path")
                    paths.append(path)
                continue
            children={x.m_Name:x for x in n.m_Children}
            for k,w in v.items():
                if type(w) in (dict,list,tuple):
                    if k not in children:
                        need(typed_matches(w,ids,pid)==0,"typed_node_unknown_child")
                        continue
                    need(sum(x.m_Name==k for x in n.m_Children)==1,"typed_node_ambiguous_child")
                    stack.append((children[k],w,path+(k,),depth+1))
        elif type(v) in (list,tuple):
            # UnityPy's vector/list values correspond to the Array.data node.
            a=[x for x in n.m_Children if x.m_Name=="Array"]
            if len(a)!=1 or tuple(x.m_Name for x in a[0].m_Children)!=("size","data"):
                need(typed_matches(v,ids,pid)==0,"typed_node_array")
                continue
            data=a[0].m_Children[1]
            stack.extend((data,w,path+(i,),depth+1) for i,w in enumerate(v) if type(w) in (dict,list,tuple))
    need(len(paths)==typed_matches(value,ids,pid),"typed_node_partition")
    return paths

def inspect_candidate(ob,local,ext,ids,pid,scratch,records,managed,generators,pins,script_cache):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    try:base=script_tuple(ob.parse_monobehaviour_head())
    except Exception:return 0,0,0
    owner=route(local,ext,base[0])
    if owner is None or base[1]==0:return 1,0,0
    k=(owner,base[1])
    if k not in script_cache:
        p=scratch/"Raft"/"Raft_Data"/owner
        pin=records["Raft_Data/"+owner][1:]
        need(fingerprint(p)==pin,"script_source_hash")
        env=UnityPy.load(str(p));o=env.file
        script=o.objects.get(base[1])
        rec=None
        if script is not None and script.type.name=="MonoScript" and 0<script.byte_size<=1048576:
            try:rec=identity(script.read_typetree(check_read=True))
            except Exception:pass
        script_cache[k]=rec
        del o,env
        need(fingerprint(p)==pin,"script_source_hash")
    rec=script_cache[k]
    if rec is None:return 2,0,0
    asm,ns,cls=rec
    if "/" in asm or "\\" in asm or asm not in {p.name for p in managed.glob("*.dll")}:return 3,0,0
    ver=ob.assets_file.unity_version
    need(type(ver) is str and 0<len(ver)<=32,"unity_version")
    if ver not in generators:
        gen=TypeTreeGenerator(ver,generator="AssetsTools")
        pp=load_providers(gen,managed,records)
        need(len(pp)==151 and (not pins or pp==pins),"provider_population")
        pins.update(pp);generators[ver]=gen
    gen=generators[ver]
    try:
        generated=gen.get_nodes_up(asm,ns+"."+cls if ns else cls)
        node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,ob.version),generated)
    except Exception:return 4,0,0
    try:tree,rt=read_roundtrip(ob,node)
    except Exception:return 5,0,0
    p=tree.get("m_Script")
    if type(p) is not dict or (p.get("m_FileID"),p.get("m_PathID"))!=base:return 6,0,0
    if not rt:return 7,0,0
    try:paths=typed_node_matches(node,tree,ids,pid)
    except Exception:return 8,0,0
    if not paths:return 9,0,0
    return 10,len(paths),sum(len(p)==1 for p in paths)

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
    from types import SimpleNamespace as N
    def node(name,kind,children=()):return N(m_Name=name,m_Type=kind,m_Children=list(children))
    ptr=node("target","PPtr<MonoBehaviour>",[node("m_FileID","int"),node("m_PathID","SInt64")])
    val={"m_FileID":2,"m_PathID":p}
    root=node("Base","MonoBehaviour",[ptr])
    need(typed_node_matches(root,{"target":val},[2],p)==[("target",)],"fixture")
    need(typed_node_matches(root,{"target":val},[1],p)==[],"fixture")
    arr=node("values","vector",[node("Array","Array",[node("size","int"),node("data","PPtr<MonoBehaviour>",ptr.m_Children)])])
    need(typed_node_matches(node("Base","MonoBehaviour",[arr]),{"values":[val,val]},[2],p)==[("values",1),("values",0)],"fixture")
    nest=node("nested","Custom",[ptr])
    need(typed_node_matches(node("Base","MonoBehaviour",[nest]),{"nested":{"target":val}},[2],p)==[("nested","target")],"fixture")
    for bad,tree in [(node("Base","MonoBehaviour",[node("target","Fake",ptr.m_Children)]),{"target":val}),(node("Base","MonoBehaviour",[]),{"target":val}),(node("Base","MonoBehaviour",[node("m_Script","PPtr<MonoScript>",ptr.m_Children)]),{"m_Script":val}),(node("Base","MonoBehaviour",[ptr,ptr]),{"target":val})]:
        try:typed_node_matches(bad,tree,[2],p)
        except ValueError:pass
        else:raise AssertionError("invalid fixture accepted")
    need(route("level0",[],0)=="level0","fixture")
    need(route("level0",["globalgamemanagers.assets"],1)=="globalgamemanagers.assets","fixture")
    need(route("level0",["wrong/globalgamemanagers.assets"],1) is None,"fixture")
    need(route("level0",[],1) is None,"fixture")
    print("GT_GRADIENT_TYPED_REFERENCE_SELFTEST_PASS=12")

def run(zip2,scratch,capture,managed):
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
    generated_rows=[]
    generators={};pins={};script_cache={}
    for name in OWNERS:
        path=scratch/"Raft"/"Raft_Data"/name
        pin=records["Raft_Data/"+name][1:]
        need(fingerprint(path)==pin,"source_hash")
        env=UnityPy.load(str(path));o=env.file
        need(hasattr(o,"objects") and hasattr(o,"externals") and len(o.objects)<=500000 and len(o.externals)<=1024,"owner_bound")
        ext=[getattr(x,"path",None) for x in o.externals]
        ids=ids_for(name,ext,n)
        count=Counter()
        decoded=[0]*len(CATS);typed=direct=0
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
                count["candidate_opaque"]+=1
                category,matches,direct_matches=inspect_candidate(ob,name,ext,ids,pid,scratch,records,managed,generators,pins,script_cache)
                decoded[category]+=1;typed+=matches;direct+=direct_matches
                continue
            if k:
                count["candidate_typed_match"]+=1
                count["typed_references"]+=k
            else:count["candidate_typed_no_match"]+=1
        keys=("components","no_exact_owner_route","self_excluded","size_excluded","raw_unreadable","raw_no_candidate","raw_candidate","candidate_opaque","candidate_typed_match","candidate_typed_no_match","typed_references")
        r={k:count[k] for k in keys}
        need(r["components"]==sum(r[k] for k in ("no_exact_owner_route","self_excluded","size_excluded","raw_unreadable","raw_no_candidate","raw_candidate")),"component_partition")
        need(r["raw_candidate"]==sum(r[k] for k in ("candidate_opaque","candidate_typed_match","candidate_typed_no_match")),"candidate_partition")
        rows.append({"scene_owner":name.startswith("level"),"exact_route":bool(ids),"counts":r})
        need(sum(decoded)==r["candidate_opaque"] and 0<=direct<=typed,"decoded_partition")
        generated_rows.append({"categories":decoded,"typed_references":typed,"direct_fields":direct,"scene_owner":name.startswith("level")})
        del env,o
        gc.collect()
        need(fingerprint(path)==pin,"source_hash")
    need(len(rows)==82 and sum(x["counts"]["self_excluded"] for x in rows)==1,"source_coverage")
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"managed_digest")
    return {"generated_candidates":{"categories":list(CATS),"rows":generated_rows,"managed_providers_rehashed":len(pins),"unique_script_sources":len(script_cache),"version_groups":len(generators)},"owners_examined":82,"scene_owners_examined":40,"original_bytes_verified":819595355,"rows":rows,"source_unchanged":True,"raw_candidates_are_not_proof":True,"complete_reference_coverage":False,"scene_association_verified":False,"runtime_reachability_verified":False,"production":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("zip2","scratch","capture","report","managed"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    q=run(a.zip2,a.scratch,a.capture,a.managed)
    a.report.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("GT_GRADIENT_SOURCE_REFERENCE_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
