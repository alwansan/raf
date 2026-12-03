"""Authenticated non-FFT original object/variant selector census (CPU only).

Never emit original names, key values, paths, binary digests, or metadata.
Exact typed-value comparison is diagnostic, not a runtime selection rule.
"""
import argparse, hashlib, json, math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify,classify_object,program_blob,CLASSES,GROUPS
from scripts.gt_zip2_payloads import fingerprint

KEY_SHAPES=("empty","scalar","sequence","mapping","bytes","unsupported")
PAIR_FIELDS=("variant_key","kernel_metadata","program_metadata","workgroup","binary")
SELECTOR_FIELDS=("variant_key","kernel_metadata")
OBJECT_CLASSES=("singleton","multi_distinct","multi_repeated")
def need(ok):
    if not ok:raise ValueError("assembly_gate")
def typed(v,depth=0):
    # Distinguish scalar types and container shape, without sharing any values.
    need(depth<=16)
    if v is None:return ("none",)
    if type(v) is bool:return ("bool",v)
    if type(v) is int:
        need(-(1<<64)<=v<(1<<64));return ("int",v)
    if type(v) is float:return ("float",v.hex())
    if type(v) is str:
        need(len(v)<=65536);return ("str",v)
    if type(v) in (bytes,bytearray):
        need(len(v)<=8*1024*1024);return ("bytes",bytes(v))
    if type(v) in (list,tuple):
        need(len(v)<=65536);return ("sequence",tuple(typed(x,depth+1) for x in v))
    if type(v) is dict:
        need(len(v)<=1024 and all(type(k) is str for k in v))
        return ("map",tuple((k,typed(v[k],depth+1)) for k in sorted(v)))
    raise ValueError("typed_metadata_unsupported")

def key_shape(v):
    if v is None or (type(v) in (str,list,tuple,dict,bytes,bytearray) and len(v)==0):return 0
    if type(v) in (str,bool,int,float):return 1
    if type(v) in (list,tuple):return 2
    if type(v) is dict:return 3
    if type(v) in (bytes,bytearray):return 4
    return 5

def keyword_fields(d):
    # Lexical presence only; no assumption that a field implements selection.
    need(type(d) is dict and all(type(k) is str for k in d))
    return sum("keyword" in k.casefold() or "define" in k.casefold() for k in d)

def metadata(k):
    c,g,d=classify(k)
    need(c==CLASSES[0] and g==GROUPS[0] and d is not None)
    key,v=k["variantMap"][0]
    group=[tuple(x) for x in v.values() if isinstance(x,(list,tuple)) and len(x)==3 and all(type(n) is int and 1<=n<=1024 for n in x) and math.prod(x)<=1024]
    need(len(group)==1)
    m={n:x for n,x in k.items() if n not in ("name","variantMap")}
    pm={n:x for n,x in v.items() if program_blob(x) is None}
    need(len(pm)==len(v)-1)
    return (typed(key),typed(m),typed(pm),group[0],d),key_shape(key),(keyword_fields(m),keyword_fields(v))

def repeated_metrics(rows):
    need(len(rows)>=2)
    pairs=0;diff=[0]*5;masks=[0]*4
    for a,b in combinations(rows,2):
        delta=[x!=y for x,y in zip(a,b)]
        need(len(delta)==5)
        pairs+=1
        diff=[x+int(y) for x,y in zip(diff,delta)]
        masks[int(delta[0])+2*int(delta[1])]+=1
    return pairs,diff,masks

def receipt_gate(r):
    need(r["actual_run"]==47218396285 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"] is True and r["independent_verifier_passed"] is True)
    o=r["observed"]
    need(o["all22_exact"] is True and all(o[k]==22 for k in ("imported","hasKernel","findIndexZero","workgroupReturned","workgroupExact")))
    need(o["directive_only_selected"]==2 and o["unmodified_entries"]==20 and o["repeated_groups"]==4 and o["repeatedAdmitted"]==12)
    need(o["source_rehash_verified_after_editor"] is True and o["private_inputs_unchanged"] is True)
    need(all(o[k] is False for k in ("multi_entry_object_assembly_verified","original_runtime_indices_verified","production","dispatch_executed","device","XAPK")))

def census(root):
    import UnityPy
    seen=set();obj_classes=[0]*3;entry_classes=[0]*3
    unique=0;repeated=0;groups=0;pairs=0;diff=[0]*5;masks=[0]*4;shapes=[[0]*6 for _ in range(2)]
    keyword_presence=[0]*4;group_sizes=Counter();noncontiguous=0;verified=0
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            k=(owner,int(obj.path_id));need(k in PINS and k not in seen);seen.add(k)
            digest,n=PINS[k];raw=obj.get_raw_data();need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,n);verified+=n
            if k==FFT:continue
            x=classify_object(tree,raw,n);need(x["joined"]==x["typed"]==x["raw_executable"]==n and x["typed_unmatched"]==x["raw_unmatched"]==0)
            freq=Counter(r["name"] for r in ks);cl=0 if n==1 else 1 if len(freq)==n else 2
            obj_classes[cl]+=1;entry_classes[cl]+=n
            keyword_presence[0]+=int(keyword_fields(tree)>0)
            keyword_presence[1]+=int(keyword_fields(tree["variants"][0])>0)
            byname=defaultdict(list);positions=defaultdict(list)
            for i,r in enumerate(ks):
                row,shape,kw=metadata(r);rep=freq[r["name"]]>1
                shapes[int(rep)][shape]+=1;keyword_presence[2]+=int(kw[0]>0);keyword_presence[3]+=int(kw[1]>0)
                byname[r["name"]].append(row);positions[r["name"]].append(i)
                if rep:repeated+=1
                else:unique+=1
            for name,rs in byname.items():
                if len(rs)==1:continue
                groups+=1;group_sizes[len(rs)]+=1
                pos=positions[name];noncontiguous+=int(pos[-1]-pos[0]+1!=len(pos))
                p,d,m=repeated_metrics(rs);pairs+=p
                diff=[a+b for a,b in zip(diff,d)];masks=[a+b for a,b in zip(masks,m)]
        del env
    need(seen==set(PINS) and verified==42 and sum(obj_classes)==8 and sum(entry_classes)==22)
    need(unique==10 and repeated==12 and groups==4 and sum(masks)==pairs)
    need(sum(shapes[0])==10 and sum(shapes[1])==12 and sum(group_sizes.values())==4 and sum(k*v for k,v in group_sizes.items())==12)
    need(all(0<=x<=pairs for x in diff) and diff[0]==masks[1]+masks[3] and diff[1]==masks[2]+masks[3])
    need(all(fingerprint(root/k)==v for k,v in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_ORIGINAL_SELECTOR_CENSUS",source_owners=3,original_objects=9,original_entries=42,nonfft_objects=8,nonfft_entries=22,
        object_category_order=list(OBJECT_CLASSES),object_counts=obj_classes,entry_counts=entry_classes,unique_entries=unique,repeated_entries=repeated,repeated_groups=groups,
        repeated_group_size_histogram=[group_sizes[i] for i in range(2,13)],noncontiguous_repeated_groups=noncontiguous,
        pair_count=pairs,pair_difference_order=list(PAIR_FIELDS),pair_difference_counts=diff,
        selector_mask_order=["same_key_same_kernel_metadata","different_key_only","different_kernel_metadata_only","both_different"],selector_mask_counts=masks,
        key_shape_order=list(KEY_SHAPES),key_shapes_unique_repeated=shapes,keyword_field_lexical_presence_order=["object","platform_variant","kernel_metadata","program_metadata"],keyword_field_lexical_presence=keyword_presence,
        source_rehash_verified=True,runtime_keyword_semantics_verified=False,original_runtime_indices_verified=False,multi_entry_object_assembly_verified=False,
        original_resource_bindings_verified=False,dispatch_executed=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("prior",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        need(not a.output.exists() and not a.output.is_relative_to(a.root))
        receipt_gate(json.loads(a.prior.read_text()))
        r=census(a.root);s=json.dumps(r,sort_keys=True);need(len(s)<=4096)
        a.output.write_text(s+"\n");print("GT_NONFFT_ORIGINAL_SELECTOR_CENSUS "+s,flush=True)
    except Exception as e:
        kind=type(e).__name__;print("GT_NONFFT_ORIGINAL_SELECTOR_INCONCLUSIVE "+(kind if kind in ("ValueError","TypeError","KeyError","OSError","RuntimeError") else "Other"),flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
