"""Bounded original repeated-kernel metadata discriminator census; fixed counts only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import struct

from scripts.gt_compute_typed_program_census import (
    OWNERS,PINS,FFT,entries,classify_object,program_blob,
)
from scripts.gt_nonfft_kernel_identity import entry_row,partition
from scripts.gt_zip2_payloads import fingerprint,safe

RESOURCE_FIELDS=frozenset(("cbs","inBuffers","builtinSamplers","textures","outBuffers"))
NAMESPACES=("kernel","variant","keyword_label","resource_fields")

def signature(value):
    # Type-tagged structural equality, bounded; no selector or semantic interpretation.
    budget=20000
    def walk(v,depth):
        nonlocal budget
        budget-=1
        if budget<0 or depth>8:raise ValueError("metadata_bound")
        t=type(v)
        if v is None:return ("null",)
        if t is bool:return ("bool",v)
        if t is int and -(1<<63)<=v<(1<<64):return ("int",v)
        if t is float and math.isfinite(v):return ("float",struct.pack(">d",v))
        if t is str and len(v)<=4096:return ("str",v)
        if t in (bytes,bytearray) and len(v)<=65536:return (t.__name__,bytes(v))
        if t in (list,tuple) and len(v)<=4096:
            return (t.__name__,tuple(walk(x,depth+1) for x in v))
        if t is dict and len(v)<=256 and all(type(k) is str and len(k)<=256 for k in v):
            return ("dict",tuple((k,walk(x,depth+1)) for k,x in v.items()))
        raise ValueError("metadata_shape")
    return walk(value,0)

def fields(k):
    _,digest,group,_=entry_row(k)
    payload=k["variantMap"][0][1]
    binaries=[key for key,value in payload.items() if program_blob(value) is not None]
    if len(binaries)!=1 or tuple(payload.get("threadGroupSize",()))!=group:
        raise ValueError("typed_workgroup_or_binary")
    outer={("kernel",n):v for n,v in k.items() if n not in ("name","variantMap")}
    inner={("variant",n):v for n,v in payload.items() if n not in (binaries[0],"threadGroupSize")}
    data={**outer,**inner}
    if len(data)>256 or any(type(n) is not str or len(n)>256 for _,n in data):
        raise ValueError("field_bound")
    return data

def group_profile(rows):
    # Five outcomes: absent, incomplete/unsupported, all equal, partial
    # variation, every entry distinct. Missing fields never count as differences.
    keys=sorted(set().union(*(set(x) for x in rows)))
    field_values={}
    for key in keys:
        try:
            field_values[key]=[signature(r[key]) for r in rows]
        except (KeyError,ValueError):
            field_values[key]=None
    spaces=[
        [k for k in keys if k[0]=="kernel"],
        [k for k in keys if k[0]=="variant"],
        [k for k in keys if "keyword" in k[1].casefold()],
        [k for k in keys if k[0]=="variant" and k[1] in RESOURCE_FIELDS],
    ]
    out=[]
    for selected in spaces:
        valid=[k for k in selected if field_values[k] is not None]
        distinct=sum(len(set(field_values[k]))==len(rows) for k in valid)
        if not selected:kind=0
        elif len(valid)!=len(selected):kind=1
        else:
            n=len(set(zip(*(field_values[k] for k in valid))))
            kind=2 if n==1 else 4 if n==len(rows) else 3
        out.append((kind,len(selected),len(selected)-len(valid),distinct))
    return out

def census(root):
    import UnityPy
    if set(p.name for p in root.iterdir())!=set(OWNERS):raise ValueError("owner_population")
    seen=set();counts=Counter();vectors=[[0]*5 for _ in NAMESPACES]
    field_counts=[[0]*3 for _ in NAMESPACES]
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_digest")
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id))
            if key not in PINS or key in seen:raise ValueError("object_population")
            sha,num=PINS[key];raw=obj.get_raw_data()
            if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("object_digest")
            seen.add(key);tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT:continue
            prior=classify_object(tree,raw,num)
            if tuple(prior[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))!=(num,num,num,0,0):
                raise ValueError("prior_multiset")
            rs=[entry_row(k) for k in ks];p=partition(rs)
            counts["entries"]+=len(rs)
            counts["name_groups"]+=p["distinct_name_groups"]
            counts["conflicts"]+=p["same_selector_conflict_groups"]
            counts["objects"]+=1
            by_name=defaultdict(list)
            for k,r in zip(ks,rs):by_name[r[0]].append((k,r))
            for group in by_name.values():
                if len(group)==1:continue
                raw_rows=[r for _,r in group]
                part=partition(raw_rows)
                if part["program_group_counts"]!=[0,0,0,0,1] or part["repeated_selector_group_counts"]!=[1,0,0,0]:
                    raise ValueError("repeated_group_regression")
                counts["groups"]+=1;counts["repeated_entries"]+=len(group)
                counts["all_distinct_binaries"]+=len({r[1] for r in raw_rows})==len(group)
                counts["all_distinct_workgroups"]+=len({r[2] for r in raw_rows})==len(group)
                for i,(kind,all_fields,unsupported,distinct) in enumerate(group_profile([fields(k) for k,_ in group])):
                    vectors[i][kind]+=1
                    for j,v in enumerate((all_fields,unsupported,distinct)):field_counts[i][j]+=v
        del env
    if seen!=set(PINS) or tuple(counts[k] for k in ("objects","entries","name_groups","groups","repeated_entries","conflicts"))!=(8,22,14,4,12,4):
        raise ValueError("population")
    if any(sum(v)!=4 for v in vectors):raise ValueError("partition")
    if any(fingerprint(root/o)!=p for o,p in OWNERS.items()):raise ValueError("source_rehash")
    return dict(status="COMPLETE_NONFFT_REPEATED_KERNEL_METADATA_CENSUS",
                source_owners=3,source_bytes=236709884,historical_objects_verified=9,fft_entries_not_replayed=20,
                **counts,metadata_namespace_group_counts=vectors,metadata_namespace_field_counts=field_counts,
                source_rehash_verified=True,selector_semantics_verified=False,runtime_kernel_indices_verified=False,
                semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        safe(a.root);safe(a.output)
        if a.output.exists() or a.output.resolve().is_relative_to(a.root.resolve()):raise ValueError("output_scope")
        s=json.dumps(census(a.root),sort_keys=True)
        if len(s)>4096:raise ValueError("report_bound")
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_KERNEL_METADATA "+s,flush=True)
    except Exception:
        print("GT_NONFFT_KERNEL_METADATA_INCONCLUSIVE",flush=True);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
