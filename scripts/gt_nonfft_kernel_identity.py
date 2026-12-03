"""Private non-FFT kernel-name and serialized selector census; aggregate only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from scripts.gt_compute_typed_program_census import (
    OWNERS, PINS, FFT, CLASSES, GROUPS, entries, classify, classify_object,
)
from scripts.gt_zip2_payloads import fingerprint, safe

def selector(v, depth=0):
    if depth > 4:
        raise ValueError("selector_depth")
    t = type(v)
    if v is None:
        return ("null",)
    if t is bool:
        return ("bool", v)
    if t is int and -(1 << 63) <= v < (1 << 64):
        return ("int", v)
    if t is str and len(v) <= 1024:
        return ("str", v)
    if t in (bytes, bytearray) and len(v) <= 1024:
        return (t.__name__, bytes(v))
    if t in (list, tuple) and len(v) <= 64:
        return (t.__name__, tuple(selector(x, depth+1) for x in v))
    if t is dict and len(v) <= 64:
        return ("dict", tuple((selector(k, depth+1), selector(x, depth+1)) for k,x in v.items()))
    raise ValueError("selector_shape")

def entry_row(k):
    c,g,d = classify(k)
    if (c,g) != (CLASSES[0],GROUPS[0]) or d is None:
        raise ValueError("entry_contract")
    pair = k["variantMap"][0]
    groups = [tuple(v) for v in pair[1].values() if isinstance(v,(tuple,list)) and len(v)==3
              and all(type(x) is int and 1<=x<=1024 for x in v) and v[0]*v[1]*v[2]<=1024]
    if len(groups)!=1:
        raise ValueError("workgroup_contract")
    try:
        key = selector(pair[0])
    except ValueError:
        key = None
    return k["name"],d,groups[0],key

def partition(rows):
    names = defaultdict(list)
    for n,d,g,k in rows:
        names[n].append((d,g,k))
    programs, selectors = [0]*5, [0]*4
    repeated = unsupported = conflicts = 0
    for rs in names.values():
        unsupported += sum(k is None for _,_,k in rs)
        if len(rs)==1:
            programs[0]+=1
            continue
        repeated+=len(rs)
        programs[1+int(len({d for d,_,_ in rs})>1)+2*int(len({g for _,g,_ in rs})>1)]+=1
        keys=[k for _,_,k in rs]
        selectors[3 if None in keys else 0 if len(set(keys))==1 else 1 if len(set(keys))==len(keys) else 2]+=1
        known=defaultdict(set)
        for d,g,k in rs:
            if k is not None:
                known[k].add((d,g))
        conflicts+=any(len(v)>1 for v in known.values())
    return dict(entries=len(rows),distinct_name_groups=len(names),program_group_counts=programs,
                repeated_selector_group_counts=selectors,repeated_name_entries=repeated,
                unsupported_selector_entries=unsupported,same_selector_conflict_groups=conflicts)

def census(root):
    import UnityPy
    if set(p.name for p in root.iterdir())!=set(OWNERS):
        raise ValueError("owner_population")
    seen=set()
    total=Counter()
    programs,keys=[0]*5,[0]*4
    for owner,pin in OWNERS.items():
        path=root/owner
        if fingerprint(path)!=pin:
            raise ValueError("owner_digest")
        env=UnityPy.load(str(path))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":
                continue
            k=(owner,int(obj.path_id))
            if k not in PINS or k in seen:
                raise ValueError("object_population")
            digest,count=PINS[k]
            raw=obj.get_raw_data()
            if hashlib.sha256(raw).hexdigest()!=digest:
                raise ValueError("object_digest")
            seen.add(k)
            tree=obj.read_typetree()
            ks=entries(tree,count)
            if k==FFT:
                continue
            prior=classify_object(tree,raw,count)
            if tuple(prior[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))!=(count,count,count,0,0):
                raise ValueError("prior_multiset")
            r=partition([entry_row(x) for x in ks])
            if r["distinct_name_groups"]!=prior["unique_names"]:
                raise ValueError("name_partition")
            programs=[a+b for a,b in zip(programs,r.pop("program_group_counts"))]
            keys=[a+b for a,b in zip(keys,r.pop("repeated_selector_group_counts"))]
            total.update(r)
            total["nonfft_objects"]+=1
        del env
    if seen!=set(PINS) or tuple(total[x] for x in ("nonfft_objects","entries","distinct_name_groups"))!=(8,22,14):
        raise ValueError("population")
    if sum(programs)!=14 or sum(keys)!=sum(programs[1:]) or total["repeated_name_entries"]+programs[0]!=22:
        raise ValueError("partition")
    if total["same_selector_conflict_groups"]>sum(programs[2:]):
        raise ValueError("conflict_partition")
    if any(fingerprint(root/o)!=p for o,p in OWNERS.items()):
        raise ValueError("source_rehash")
    return dict(status="COMPLETE_NONFFT_KERNEL_NAME_SELECTOR_CENSUS",source_owners=3,source_bytes=236709884,
                historical_objects_verified=9,fft_entries_retained_not_replayed=20,**total,
                program_group_counts=programs,repeated_selector_group_counts=keys,
                source_rehash_verified=True,selector_semantics_verified=False,runtime_kernel_indices_verified=False,
                semantic_or_numeric_parity=False,same_export_install_verified=False,production=False,
                unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        safe(a.root)
        safe(a.output)
        if a.output.exists() or a.output.resolve().is_relative_to(a.root.resolve()):
            raise ValueError("output_scope")
        s=json.dumps(census(a.root),sort_keys=True)
        if len(s)>4096:
            raise ValueError("output_bound")
        with a.output.open("x",encoding="utf-8") as f:
            f.write(s+"\n")
        print("GT_NONFFT_KERNEL_IDENTITY "+s,flush=True)
    except Exception:
        print("GT_NONFFT_KERNEL_IDENTITY_INCONCLUSIVE",flush=True)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
