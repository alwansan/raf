"""Private ResourceManager key versus reduced-context export layout census.
No paths, keys, identifiers, generated asset data or relocation operations published.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path, PurePosixPath
import re
from scripts.gt_compute_resource_manager import ALL, EXTRA, OWNERS, PINS, FFT, exact_slots, table_rows, row_kind, summarize, source_names
from scripts.gt_compute_same_export_identity import audit, trace_index, target, metas, text_file, CATEGORIES
from scripts.gt_zip2_payloads import fingerprint, safe

KINDS=("unsafe_key","ambiguous_export_resource_path","conflicting_export_resource_path","same_exact_resource_path","same_case_candidate_path","no_export_resource_path")
def portable(key):
    if not isinstance(key,str) or not key or len(key)>512 or not key.isascii():
        return False
    for part in key.split("/"):
        if not part or part in (".","..") or part[-1] in " ." or part[0]==" ":
            return False
        if not re.fullmatch(r"[A-Za-z0-9_. ()+-]+",part):
            return False
        stem=part.split(".")[0].upper()
        if stem in {"CON","PRN","AUX","NUL"} or re.fullmatch(r"(COM|LPT)[1-9]",stem):
            return False
    return True

def resource_keys(rel):
    p=PurePosixPath(rel)
    if p.suffix.lower()==".meta" or not p.suffix:
        return []
    # Multiple Resources ancestors are intentionally ambiguous, not resolved.
    parts=p.parts
    return ["/".join(parts[i+1:-1]+(p.stem,)) for i,v in enumerate(parts[:-1]) if v=="Resources"]

def table_candidates(records):
    groups=defaultdict(list)
    folded=defaultdict(set)
    for row,mapping in records:
        kind,name,key=row_kind(row,mapping)
        if name is None or kind=="invalid_shape":
            raise ValueError("invalid_table")
        groups[name].append((kind,key))
        # Only ASCII keys can enter a portable relocation candidate.
        folded[name.lower()].add(name)
    candidates={}
    rejected=0
    for name,rows in groups.items():
        targets={key for kind,key in rows if kind=="nonfft"}
        if not targets:
            continue
        if len(rows)!=1 or len(folded[name.lower()])!=1:
            rejected+=1
            continue
        key=next(iter(targets))
        if key in candidates:
            raise ValueError("multiple_resource_paths_for_target")
        candidates[key]=name
    return candidates,rejected

def classify(name,expected,index):
    if not portable(name):
        return KINDS[0]
    matches=index.get(name.lower(),[])
    if len(matches)>1:
        return KINDS[1]
    if not matches:
        return KINDS[5]
    path,spelling,ambiguous=matches[0]
    if ambiguous:
        return KINDS[1]
    if path!=expected:
        return KINDS[2]
    return KINDS[3] if spelling==name else KINDS[4]

def report(core,extra,project,trace_path):
    import UnityPy
    names=source_names(core)
    if set(p.name for p in extra.iterdir())!=set(EXTRA) or any(fingerprint(extra/n)!=pin for n,pin in EXTRA.items()):
        raise ValueError("extra")
    records=[]
    objects=managers=0
    for owner in ALL:
        env=UnityPy.load(str((core if owner in OWNERS else extra)/owner))
        f=env.file
        mapping=exact_slots(owner,[getattr(e,"path",None) for e in f.externals])
        for obj in f.objects.values():
            objects+=1
            if objects>100000:
                raise ValueError("object_bound")
            if obj.type.name!="ResourceManager":
                continue
            managers+=1
            if managers!=1 or not 0<=obj.byte_size<=16*1024*1024:
                raise ValueError("manager")
            rows=table_rows(obj.read_typetree(check_read=True))
            if rows is None:
                raise ValueError("table")
            records.extend((row,mapping) for row in rows)
        del env
    summary=summarize(records)
    if (objects,managers,summary["rows"],summary["row_counts"],summary["distinct_nonfft_targets_with_unique_table_key"])!=(43309,1,2157,[0,17,0,2133,0,7],6):
        raise ValueError("table_regression")
    candidates,rejected=table_candidates(records)
    if len(candidates)!=6 or rejected!=1:
        raise ValueError("candidate_regression")
    assets=project/"Assets"
    trace=json.loads(text_file(trace_path,128*1024*1024))
    identities,extra_trace=audit(assets,trace,names,diagnostic=True)
    if not all(v==CATEGORIES[10] for v in identities.values()) or extra_trace["trace_unadmitted_rows"]!=4 or extra_trace["candidate_guids_shared_with_unadmitted_rows"]!=0:
        raise ValueError("identity_regression")
    indexed,_,_=trace_index(trace,names,diagnostic=True)
    guids={k:target(indexed[k][0]) for k in candidates}
    meta=metas(assets,set(guids.values()))
    paths={k:meta[g][0].with_suffix("").relative_to(assets).as_posix() for k,g in guids.items()}
    index=defaultdict(list)
    files=0
    # Inspect all file names for conservative collisions, not merely class72.
    for p in assets.rglob("*"):
        safe(p)
        if not p.is_file():
            continue
        files+=1
        if files>100000:
            raise ValueError("file_bound")
        rel=p.relative_to(assets).as_posix()
        keys=resource_keys(rel)
        for key in keys:
            index[key.lower()].append((rel,key,len(keys)!=1))
    counts=Counter(classify(name,paths[k],index) for k,name in candidates.items())
    if sum(counts.values())!=6:
        raise ValueError("partition")
    if any(fingerprint((core if n in OWNERS else extra)/n)!=pin for n,pin in ALL.items()):
        raise ValueError("source_rehash")
    return {"status":"COMPLETE_BOUNDED_COMPUTE_RESOURCE_EXPORT_LAYOUT",
            "source_files":5,"source_bytes":239382652,"authenticated_compute_targets":9,
            "same_export_exact_identities":9,"unadmitted_trace_rows":4,"strict_trace_population_pass":False,
            "table_rows":2157,"unique_nonfft_table_candidates":6,"duplicate_target_keys_rejected":1,
            "export_files_examined":files,"resource_path_groups":len(index),
            "layout_category_counts":[counts[k] for k in KINDS],
            "source_rehash_verified":True,"reduced_context_export_only":True,
            "portable_ascii_layout_diagnostic_only":True,"managed_candidate_subset_verified":False,
            "resource_path_resolution_verified":False,"consumer_export_pointer_verified":False,
            "full_dependency_closure":False,"relocation_performed":False,"migration_authorized":False,
            "production":False,"unity":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    for n in ("core","extra","project","trace","output"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or any(a.output.is_relative_to(x) for x in (a.core,a.extra,a.project)):
            raise ValueError("output")
        r=report(a.core,a.extra,a.project,a.trace)
        text=json.dumps(r,sort_keys=True)
        with a.output.open("x",encoding="utf-8") as f:
            f.write(text+"\n")
        print("GT_COMPUTE_RESOURCE_LAYOUT "+text,flush=True)
    except Exception:
        print("GT_COMPUTE_RESOURCE_LAYOUT_INCONCLUSIVE",flush=True)
        return 2
    return 0
if __name__=="__main__":
    raise SystemExit(main())
