"""Private source-only join of exact scalar Gradient declarations to original serialized objects."""
import argparse,gc,json
from collections import defaultdict
from pathlib import Path
from scripts.gt_zip2_payloads import safe,manifest,fingerprint
from scripts.gt_stage_serialized_owners import OWNERS
from scripts.gt_gradient_original_asset_consumer_capture import route
from scripts.gt_gradient_original_script_join_export_capture import identity,script_tuple,corrected_node,read_roundtrip,load_providers,child,key_summary

CATS=("size_excluded","generated_layout_unavailable","read_failed","script_pointer_mismatch","roundtrip_failed","scalar_gradient_layout_missing","key_schema_or_value_unadmitted","exact_scalar_gradient_payload")
def need(ok,code):
    if not ok:raise ValueError(code)
def valid_text(x,empty=False):
    return type(x) is str and (empty or bool(x)) and len(x)<=512 and not any(ord(c)<32 for c in x)
def candidates(raw):
    need(type(raw) is list and len(raw)==3,"candidate_count")
    out=[]
    for i,row in enumerate(raw):
        need(type(row) is dict and set(row)=={"ordinal","assembly","namespace","class","field"} and type(row["ordinal"]) is int and row["ordinal"]==i,"candidate_schema")
        need(all(valid_text(row[k],k=="namespace") for k in ("assembly","namespace","class","field")),"candidate_text")
        need(row["assembly"].endswith(".dll") and "/" not in row["assembly"] and chr(92) not in row["assembly"],"assembly")
        need("/" not in row["class"] and "+" not in row["class"],"top_level")
        out.append(((row["assembly"],row["namespace"],row["class"]),row["field"]))
    need(len(set(out))==3,"duplicate_fields")
    return out
def match_header(tree,base):
    p=tree.get("m_Script") if type(tree) is dict else None
    return type(p) is dict and type(p.get("m_FileID")) is int and type(p.get("m_PathID")) is int and (p["m_FileID"],p["m_PathID"])==base
def scalar_node(node,name):
    n=child(node,name)
    return n if n is not None and n.m_Type=="Gradient" and bool(n.m_Children) else None
def assess(node,tree,name):
    n=scalar_node(node,name)
    if n is None or type(tree) is not dict or name not in tree:return 5
    k,_=key_summary(n,tree[name])
    return 7 if k==2 else 6
def selftest():
    from types import SimpleNamespace as N
    a=[{"ordinal":i,"assembly":"A.dll","namespace":"","class":"C","field":"F"+str(i)} for i in range(3)]
    need(len(candidates(a))==3,"fixture")
    def rejects(rows):
        try:candidates(rows)
        except ValueError:return True
        return False
    need(rejects(a[:2]),"fixture")
    need(rejects([a[0],a[1],dict(a[2],field="F1")]),"fixture")
    need(rejects([dict(a[0],assembly="../A.dll"),*a[1:]]),"fixture")
    need(rejects([dict(a[0],ordinal=True),*a[1:]]),"fixture")
    need(rejects([dict(a[0],**{"class":"Outer+Inner"}),*a[1:]]),"fixture")
    need(match_header({"m_Script":{"m_FileID":1,"m_PathID":5}},(1,5)),"fixture")
    need(not match_header({"m_Script":{"m_FileID":True,"m_PathID":5}},(1,5)),"fixture")
    need(not match_header({"m_Script":{"m_FileID":1,"m_PathID":6}},(1,5)),"fixture")
    f=N(m_Name="F",m_Type="Gradient",m_Children=[N(m_Name="key0")])
    need(scalar_node(N(m_Children=[f]),"F") is f,"fixture")
    need(scalar_node(N(m_Children=[f,f]),"F") is None,"fixture")
    need(assess(N(m_Children=[f]),{"F":{}},"F")==6,"fixture")
    print("GT_GRADIENT_SERIALIZED_JOIN_SELFTEST_PASS=12")
def run(a):
    import UnityPy
    from importlib.metadata import version
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.enums import ClassIDType
    need(version("UnityPy")=="1.25.4" and version("TypeTreeGeneratorAPI")=="0.0.10","generator_version")
    for p in (a.query,a.zip2,a.scratch,a.managed,a.report):safe(p)
    need(a.query.stat().st_size<=65536,"query_bound")
    rows=candidates(json.loads(a.query.read_text()))
    records=manifest(a.zip2); paths={n:a.scratch/"Raft"/"Raft_Data"/n for n in OWNERS}
    wanted=defaultdict(list)
    for i,(rec,f) in enumerate(rows):wanted[rec].append(i)
    need(all(rec[0] in {p.name for p in a.managed.glob("*.dll")} for rec in wanted),"provider")
    counts=[{"matching_scripts":0,"matching_objects":0,"categories":[0]*len(CATS)} for _ in rows]
    scripts={};script_unreadable=0;script_total=0;component_total=0;header_unreadable=0;unrouted=0
    def checked(n):
        p=paths[n];safe(p)
        need(fingerprint(p)==records["Raft_Data/"+n][1:],"owner_hash");return p
    # First pass: authenticate exact MonoScript identities only.
    for n in OWNERS:
        path=checked(n);env=UnityPy.load(str(path));o=env.file
        need(len(o.objects)<=500000 and len(o.externals)<=1024,"owner_bound")
        for ob in o.objects.values():
            if ob.type.name!="MonoScript":continue
            script_total+=1
            if not 0<ob.byte_size<=1048576:script_unreadable+=1;continue
            try:rec=identity(ob.read_typetree(check_read=True))
            except Exception:rec=None
            if rec is None:script_unreadable+=1;continue
            if rec not in wanted:continue
            k=(n,ob.path_id);need(k not in scripts and ob.path_id!=0 and len(scripts)<256,"script_bound")
            scripts[k]=rec
            for i in wanted[rec]:counts[i]["matching_scripts"]+=1
        del o,env;gc.collect();checked(n)
    generators={};pins={};objects=0;private=[]
    # Second pass: admit only exact script PPtr routes. The original
    # header, generated tree and byte-for-byte serialization must agree.
    for n in OWNERS:
        path=checked(n);env=UnityPy.load(str(path));o=env.file
        ext=[getattr(x,"path",None) for x in o.externals]
        for ob in o.objects.values():
            if ob.type.name!="MonoBehaviour":continue
            component_total+=1
            try:base=script_tuple(ob.parse_monobehaviour_head())
            except Exception:header_unreadable+=1;continue
            target=route(n,ext,base[0])
            if target is None or base[1]==0:unrouted+=1;continue
            rec=scripts.get((target,base[1]))
            if rec is None:continue
            objects+=1;need(objects<=256,"matching_object_bound")
            selected=wanted[rec]
            for i in selected:counts[i]["matching_objects"]+=1
            category=None;node=None;tree=None
            if not 0<ob.byte_size<=8*1024*1024:category=0
            else:
                ver=ob.assets_file.unity_version
                need(type(ver) is str and 0<len(ver)<=32,"unity_version")
                if ver not in generators:
                    need(len(generators)<8,"generator_bound")
                    gen=TypeTreeGenerator(ver,generator="AssetsTools")
                    pp=load_providers(gen,a.managed,records)
                    need(len(pp)==151 and (not pins or pins==pp),"provider_pins")
                    pins.update(pp);generators[ver]=gen
                gen=generators[ver];asm,ns,cls=rec
                try:node=corrected_node(get_typetree_node(ClassIDType.MonoBehaviour,ob.version),gen.get_nodes_up(asm,ns+"."+cls if ns else cls))
                except Exception:category=1
                if category is None:
                    try:tree,rt=read_roundtrip(ob,node)
                    except Exception:category=2
                    else:
                        if not match_header(tree,base):category=3
                        elif not rt:category=4
            captured=[]
            for i in selected:
                result=category if category is not None else assess(node,tree,rows[i][1])
                counts[i]["categories"][result]+=1
                if result==7:captured.append({"ordinal":i,"name":rows[i][1],"keys":tree[rows[i][1]]})
            if a.capture is not None and captured:private.append({"source":{"owner":n,"path_id":ob.path_id},"script":{"owner":target,"path_id":base[1]},"fields":captured})
            del tree,node
        del o,env;gc.collect();checked(n)
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"provider_rehash")
    need(all(sum(r["categories"])==r["matching_objects"] for r in counts),"partition")
    result={"scope":"three_direct_scalar_scriptableobject_fields_exact_source_payload_only","owners_examined":82,"original_bytes_verified":sum(records["Raft_Data/"+n][1] for n in OWNERS),"script_total":script_total,"script_unreadable":script_unreadable,"component_total":component_total,"header_unreadable":header_unreadable,"unrouted_or_null_script":unrouted,"unique_matching_scripts":len(scripts),"unique_matching_objects":objects,"generator_provider_rehash_count":len(pins),"candidate_categories":list(CATS),"candidate_rows":counts,"source_unchanged":True,"complete_occurrence_coverage":False,"unity_import_verified":False,"runtime_identity_verified":False,"production":False,"device":False,"XAPK":False}
    if a.capture is not None:
        safe(a.capture)
        need(len(private)==17 and all(len(r["fields"])==3 for r in private) and sum(len(r["fields"]) for r in private)==51,"exact_private_capture")
        need(len({(r["source"]["owner"],r["source"]["path_id"]) for r in private})==17,"unique_private_capture")
        with a.capture.open("x",encoding="utf-8") as f:json.dump(private,f,allow_nan=False)
    with a.report.open("x",encoding="utf-8") as f:json.dump(result,f,sort_keys=True)
    print("GT_GRADIENT_SERIALIZED_JOIN_CENSUS "+json.dumps(result,sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("query","zip2","scratch","managed","report","capture"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest()
    else:
        need(all(getattr(a,k) is not None for k in ("query","zip2","scratch","managed","report")),"args");run(a)
if __name__=="__main__":main()
