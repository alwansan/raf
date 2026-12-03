"""Private reduced-export relocation A/B/A; never publish names, paths or data."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path, PurePosixPath
from scripts.gt_compute_resource_layout import (
    ALL,EXTRA,OWNERS,PINS,FFT,exact_slots,table_rows,row_kind,summarize,source_names,
    audit,trace_index,target,metas,text_file,CATEGORIES,KINDS,portable,resource_keys,
    table_candidates,classify,report as layout_report,
)
from scripts.gt_zip2_payloads import fingerprint,safe

def collect(core,extra,project,trace_path):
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
    return candidates,paths,counts,files,len(index)

def snapshot(project):
    safe(project)
    if not project.is_dir():
        raise ValueError("project")
    files,dirs={},set()
    total=0
    for i,p in enumerate(project.rglob("*"),1):
        if i>150000:
            raise ValueError("snapshot_population")
        safe(p)
        rel=p.relative_to(project).as_posix()
        if p.is_dir():
            dirs.add(rel)
        elif p.is_file():
            total+=p.stat().st_size
            if total>16*1024**3:
                raise ValueError("snapshot_bytes")
            files[rel]=fingerprint(p)
        else:
            raise ValueError("snapshot_kind")
    return files,dirs

def plan_moves(candidates,paths,before):
    files,dirs=before
    if set(candidates)!=set(paths):
        raise ValueError("candidate_population")
    occupied=defaultdict(set)
    for rel in set(files)|dirs:
        occupied[rel.casefold()].add(rel)
    pairs={}
    needed=set()
    planned={}
    for k,name in candidates.items():
        if not portable(name):
            raise ValueError("unsafe_key")
        dst="Assets/Resources/"+name+".asset"
        src="Assets/"+paths[k]
        if resource_keys(dst)!=[name] or PurePosixPath(src).suffix!=".asset":
            raise ValueError("resource_shape")
        for old,new in ((src,dst),(src+".meta",dst+".meta")):
            if old not in files or old in pairs or new in occupied[new.casefold()] or occupied[new.casefold()]:
                raise ValueError("destination_or_source")
            fold=new.casefold()
            if fold in planned:
                raise ValueError("planned_collision")
            planned[fold]=new
            pairs[old]=new
        for parent in PurePosixPath(dst).parents:
            rel=parent.as_posix()
            if rel==".":
                continue
            if rel in files or occupied[rel.casefold()]-{rel}:
                raise ValueError("parent_collision")
            if rel not in dirs:
                needed.add(rel)
    for rel in needed:
        fold=rel.casefold()
        if fold in planned:
            raise ValueError("planned_parent_collision")
        planned[fold]=rel
    if len(set(pairs.values()))!=len(pairs):
        raise ValueError("pair_collision")
    return pairs,needed

def transaction(project,before,pairs,needed,verify_mid):
    files,dirs=before
    expected=dict(files)
    for src,dst in pairs.items():
        if dst in expected or src not in expected:
            raise ValueError("transaction_scope")
        expected[dst]=expected.pop(src)
    if snapshot(project)!=before:
        raise ValueError("baseline_changed")
    created,moved=[],[]
    try:
        for rel in sorted(needed,key=lambda s:(s.count("/"),s)):
            p=project/rel
            safe(p)
            p.mkdir(exist_ok=False)
            created.append(p)
        for src,dst in pairs.items():
            a,b=project/src,project/dst
            safe(a);safe(b)
            if b.exists() or fingerprint(a)!=files[src]:
                raise ValueError("pair_precondition")
            a.rename(b)
            moved.append((a,b))
        if snapshot(project)!=(expected,dirs|needed):
            raise ValueError("mid_snapshot")
        verify_mid()
        if snapshot(project)!=(expected,dirs|needed):
            raise ValueError("mid_verifier_changed_files")
    finally:
        for a,b in reversed(moved):
            safe(a);safe(b)
            if a.exists() or fingerprint(b)!=files[a.relative_to(project).as_posix()]:
                raise ValueError("rollback_precondition")
            b.rename(a)
        for p in reversed(created):
            p.rmdir()
        if snapshot(project)!=before:
            raise ValueError("rollback_snapshot")
    return len(files)-len(pairs),len(dirs),len(needed)

def report(core,extra,project,trace_path,prior):
    r=json.loads(prior.read_text())
    a=r["aggregate"]
    if (r["actual_run"]!=47131704263 or r["conclusion"]!="success" or
        a["layout_category_counts"]!=[0,0,0,0,0,6] or a["resource_path_groups"]!=0 or
        not r["aggregate_partition_gate_passed"] or not r["private_cleanup_success"]):
        raise ValueError("prior")
    candidates,paths,counts,files,groups=collect(core,extra,project,trace_path)
    if ([counts[k] for k in KINDS],files,groups)!=([0,0,0,0,0,6],13029,0):
        raise ValueError("baseline_regression")
    before=snapshot(project)
    pairs,needed=plan_moves(candidates,paths,before)
    if len(pairs)!=12:
        raise ValueError("pair_population")
    def verify_mid():
        b=layout_report(core,extra,project,trace_path)
        if (b["layout_category_counts"],b["same_export_exact_identities"],
            b["unadmitted_trace_rows"],b["export_files_examined"],b["resource_path_groups"])!=([0,0,0,6,0,0],9,4,13029,6):
            raise ValueError("mid_identity_or_layout")
    protected,original_dirs,new_dirs=transaction(project,before,pairs,needed,verify_mid)
    if any(fingerprint((core if n in OWNERS else extra)/n)!=pin for n,pin in ALL.items()):
        raise ValueError("source_rehash")
    return {"status":"COMPLETE_PRIVATE_COMPUTE_RESOURCE_RELOCATION_ABA",
        "source_files":5,"source_bytes":239382652,"source_rehash_verified":True,
        "unique_nonfft_table_candidates":6,"duplicate_target_keys_rejected":1,
        "baseline_layout_counts":[0,0,0,0,0,6],"relocated_layout_counts":[0,0,0,6,0,0],
        "baseline_export_files":13029,"relocated_asset_meta_pairs":6,
        "protected_project_files":protected,"original_project_directories":original_dirs,"temporary_directories":new_dirs,
        "same_export_exact_identities_after_relocation":9,"unadmitted_trace_rows":4,
        "strict_trace_population_pass":False,"asset_meta_bytes_preserved":True,
        "whole_project_snapshot_restored":True,"private_relocation_performed":True,
        "folder_meta_generation_tested":False,"managed_candidate_subset_verified":False,
        "resource_path_resolution_verified":False,"consumer_export_pointer_verified":False,
        "full_dependency_closure":False,"migration_authorized":False,
        "production":False,"unity":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    for n in ("core","extra","project","trace","prior","output"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or any(a.output.is_relative_to(x) for x in (a.core,a.extra,a.project)):
            raise ValueError("output")
        r=report(a.core,a.extra,a.project,a.trace,a.prior)
        t=json.dumps(r,sort_keys=True)
        with a.output.open("x",encoding="utf-8") as f:
            f.write(t+"\n")
        print("GT_COMPUTE_RESOURCE_RELOCATION "+t,flush=True)
    except Exception:
        print("GT_COMPUTE_RESOURCE_RELOCATION_INCONCLUSIVE",flush=True)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
