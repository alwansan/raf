"""Restore uniquely authenticated non-FFT resource layout in a private full export.
No source names, keys, GUIDs, paths or assets are emitted. Not shader execution proof.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path,PurePosixPath
import shutil
import tempfile
from scripts.gt_compute_resource_layout import (
    ALL,EXTRA,OWNERS,PINS,exact_slots,table_rows,summarize,source_names,
    target,metas,text_file,CATEGORIES,KINDS,portable,table_candidates,classify,
)
from scripts.gt_compute_same_export_identity import raw_guid,document
from scripts.gt_compute_resource_relocation import plan_moves
from scripts.gt_zip2_payloads import fingerprint,safe

def need(ok,code="contract"):
    if not ok:raise ValueError(code)

# Fixed diagnostic categories only; do not expose arbitrary exception messages.
SAFE_CODES=frozenset(("contract","snapshot_root","snapshot_population","snapshot_bytes","snapshot_kind",
    "layout_conflict","folder_meta_collision","pair_population","candidate_population","unsafe_key",
    "resource_shape","destination_or_source","planned_collision","parent_collision","planned_parent_collision",
    "pair_collision","symlinked_original_or_stage","hardlinked_original_or_stage","unexpected_source_or_stage_kind"))

def failure_code(e):
    if isinstance(e,ValueError) and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in SAFE_CODES:
        return e.args[0]
    for cls,code in ((FileNotFoundError,"file_missing"),(PermissionError,"permission"),
                     (OSError,"os_error"),(UnicodeError,"decode"),(TypeError,"type_error"),
                     (KeyError,"key_error"),(ValueError,"other_value_error")):
        if isinstance(e,cls):return code
    return "other_error"

def phase(name):
    print("GT_FULL_COMPUTE_RESOURCE_PHASE "+name,flush=True)

def source_candidates(core,extra):
    import UnityPy
    names=source_names(core)
    need(set(p.name for p in extra.iterdir())==set(EXTRA))
    need(all(fingerprint(extra/n)==pin for n,pin in EXTRA.items()))
    records=[];objects=managers=0
    for owner in ALL:
        env=UnityPy.load(str((core if owner in OWNERS else extra)/owner))
        f=env.file
        mapping=exact_slots(owner,[getattr(e,"path",None) for e in f.externals])
        for obj in f.objects.values():
            objects+=1
            need(objects<=100000)
            if obj.type.name!="ResourceManager":continue
            managers+=1
            need(managers==1 and 0<=obj.byte_size<=16*1024*1024)
            rows=table_rows(obj.read_typetree(check_read=True))
            need(rows is not None)
            records.extend((row,mapping) for row in rows)
        del env
    summary=summarize(records)
    need((objects,managers,summary["rows"],summary["row_counts"],summary["distinct_nonfft_targets_with_unique_table_key"])==(43309,1,2157,[0,17,0,2133,0,7],6))
    candidates,rejected=table_candidates(records)
    need(len(candidates)==6 and rejected==1)
    return names,candidates

def full_trace(trace,names):
    import re
    need(type(trace) is dict and trace.get("schema_version")==1 and re.fullmatch(r"[0-9a-f]{32}",trace.get("export_instance","")))
    rows=trace.get("objects")
    need(type(rows) is list and 0<len(rows)<=500000)
    known=defaultdict(list);guid_counts=Counter();foreign=0;total72=0
    for row in rows:
        need(type(row) is dict)
        g=raw_guid(row)
        if g is not None:guid_counts[g]+=1
        if row.get("class_id")!=72:continue
        total72+=1
        s=row.get("source")
        need(type(s) is dict and set(s)=={"owner","path_id"} and type(s["owner"]) is str and type(s["path_id"]) is int)
        k=(PurePosixPath(s["owner"].replace("\\","/")).name,s["path_id"])
        if k in names:known[k].append(row)
        else:foreign+=1
    need(set(known)==set(names))
    gids={}
    for k,rr in known.items():
        need(len(rr)==1 and rr[0].get("exportable") is True)
        g=target(rr[0]);need(g is not None and guid_counts[g]==1)
        gids[k]=g
    need(len(set(gids.values()))==len(names))
    return gids,len(rows),total72,foreign

def identify(assets,names,gids):
    ix=metas(assets,set(gids.values()))
    result={}
    for k,g in gids.items():
        need(len(ix[g])==1)
        path=ix[g][0].with_suffix("")
        need(document(path,names[k])==CATEGORIES[10])
        result[k]=path.relative_to(assets).as_posix()
    need(len(set(result.values()))==len(names))
    return result

def layout_index(files):
    index=defaultdict(list)
    for rel in files:
        p=PurePosixPath(rel)
        if p.parts[0]!="Assets" or p.suffix.lower()==".meta":continue
        parts=p.parts[1:]
        hits=[i for i,v in enumerate(parts[:-1]) if v.casefold()=="resources"]
        for i in hits:
            key="/".join(parts[i+1:-1]+(p.stem,))
            index[key.casefold()].append(("/".join(parts),key,len(hits)!=1 or parts[i]!="Resources"))
    return index

def snapshot(project):
    safe(project);need(project.is_dir(),"snapshot_root")
    files,dirs={},set();total=0
    for i,p in enumerate(project.rglob("*"),1):
        need(i<=200000,"snapshot_population");safe(p)
        rel=p.relative_to(project).as_posix()
        if p.is_dir():dirs.add(rel)
        elif p.is_file():
            total+=p.stat().st_size;need(total<=32*1024**3,"snapshot_bytes")
            files[rel]=fingerprint(p)
        else:raise ValueError("snapshot_kind")
    return files,dirs

def select_plan(candidates,paths,before,observe=None):
    idx=layout_index(before[0])
    counts=Counter(classify(n,paths[k],idx) for k,n in candidates.items())
    # Emit bounded counts before any reject, not private keys or paths.
    category_counts=[counts[k] for k in KINDS]
    if observe is not None:observe(category_counts)
    # Never replace or normalize an existing path; retain exact matches only.
    need(counts[KINDS[3]]+counts[KINDS[5]]==len(candidates),"layout_conflict")
    missing={k:n for k,n in candidates.items() if classify(n,paths[k],idx)==KINDS[5]}
    pairs,dirs=plan_moves(missing,{k:paths[k] for k in missing},before)
    occupied={p.casefold() for p in set(before[0])|before[1]}
    need(all((d+".meta").casefold() not in occupied for d in dirs),"folder_meta_collision")
    need(len(pairs)==2*len(missing),"pair_population")
    return pairs,dirs,category_counts

def install(project,before,pairs,dirs,verify):
    files,old_dirs=before
    expected=dict(files)
    for src,dst in pairs.items():
        need(src in expected and dst not in expected)
        expected[dst]=expected.pop(src)
    need(snapshot(project)==before)
    created=[];moved=[];committed=False
    try:
        for rel in sorted(dirs,key=lambda x:(x.count("/"),x)):
            p=project/rel;safe(p);p.mkdir(exist_ok=False);created.append(p)
        for src,dst in pairs.items():
            a,b=project/src,project/dst
            safe(a);safe(b);need(not b.exists() and fingerprint(a)==files[src])
            a.rename(b);moved.append((a,b))
        need(snapshot(project)==(expected,old_dirs|dirs))
        verify(expected)
        need(snapshot(project)==(expected,old_dirs|dirs))
        committed=True
    finally:
        if not committed:
            for a,b in reversed(moved):
                safe(a);safe(b)
                need(not a.exists() and fingerprint(b)==files[a.relative_to(project).as_posix()])
                b.rename(a)
            for p in reversed(created):p.rmdir()
            need(snapshot(project)==before)
    return len(files)-len(pairs)

def report(source,project,trace_path,prior,output):
    r=json.loads(text_file(prior,65536));a=r["aggregate"]
    need(r["actual_run"]==47139467627 and r["conclusion"]=="success" and r["independent_verifier_passed"])
    need(a["fresh_editor_cleanup_counts"]==[6]*5 and a["same_session_cleanup_counts"]==[0,6,6,6,6])
    need(a["isolated_editor_resource_resolution_verified"] and a["asset_meta_pairs_unchanged"]==6 and a["exact_key_loads"]==6)
    safe(source);safe(project);safe(output)
    need(not output.exists() and not output.is_relative_to(project) and not output.is_relative_to(source))
    need(not source.is_relative_to(project) and not project.is_relative_to(source))
    with tempfile.TemporaryDirectory(prefix="gt-resource-auth-",dir=output.parent) as temp:
        tmp=Path(temp);core=tmp/"core";extra=tmp/"extra";core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            p=source/n;need(fingerprint(p)==pin)
            dst=(core if n in OWNERS else extra)/n
            shutil.copyfile(p,dst);need(fingerprint(dst)==pin)
        names,candidates=source_candidates(core,extra)
        print("GT_FULL_COMPUTE_RESOURCE_SOURCE_PASS",flush=True)
        trace=json.loads(text_file(trace_path,256*1024*1024))
        gids,trace_rows,total72,foreign=full_trace(trace,names)
        paths=identify(project/"Assets",names,gids)
        print("GT_FULL_COMPUTE_RESOURCE_IDENTITY_PASS",flush=True)
        phase("snapshot_begin")
        before=snapshot(project)
        print("GT_FULL_COMPUTE_RESOURCE_SNAPSHOT "+json.dumps({
            "files":len(before[0]),"directories":len(before[1]),
            "bytes":sum(n for n,_ in before[0].values())},sort_keys=True),flush=True)
        phase("layout_plan_begin")
        def observe(counts):
            print("GT_FULL_COMPUTE_RESOURCE_LAYOUT "+json.dumps({
                "layout_category_counts":counts},sort_keys=True),flush=True)
        pairs,dirs,counts=select_plan(candidates,paths,before,observe)
        phase("layout_plan_pass")
        print("GT_FULL_COMPUTE_RESOURCE_BASELINE "+json.dumps({"layout_category_counts":counts,"project_files":len(before[0]),"class72_rows":total72,"unadmitted_class72_rows":foreign},sort_keys=True),flush=True)
        def verify(expected):
            final=identify(project/"Assets",names,gids)
            idx=layout_index(expected)
            need(all(classify(n,final[k],idx)==KINDS[3] for k,n in candidates.items()))
            need(all(final[k]==paths[k] for k in names if k not in candidates))
            need(all(fingerprint(source/n)==pin for n,pin in ALL.items()))
            need(all(fingerprint((core if n in OWNERS else extra)/n)==pin for n,pin in ALL.items()))
        phase("transaction_begin")
        protected=install(project,before,pairs,dirs,verify)
        phase("transaction_pass")
    row={"status":"PASS_FULL_EXPORT_COMPUTE_RESOURCE_LAYOUT_INSTALL","source_files":5,"source_bytes":239382652,
         "same_export_exact_identities":9,"trace_rows":trace_rows,"class72_rows":total72,"unadmitted_class72_rows":foreign,
         "unique_nonfft_table_candidates":6,"duplicate_table_target_rejected":1,
         "baseline_layout_category_counts":counts,"installed_layout_category_counts":[0,0,0,6,0,0],
         "moved_asset_meta_pairs":len(pairs)//2,"already_exact_pairs":counts[3],"created_directories":len(dirs),
         "protected_project_files":protected,"project_files":len(before[0]),"asset_meta_bytes_preserved":True,
         "source_rehash_verified":True,"full_export_private_install":True,"strict_trace_population_pass":foreign==0,
         "isolated_editor_resource_resolution_prior_verified":True,"full_export_editor_import_verified":False,
         "managed_candidate_subset_verified":False,"original_game_resource_resolution_verified":False,
         "full_dependency_closure":False,"dispatch_executed":False,"production":False,"unity":False,"device":False,"XAPK":False}
    with output.open("x",encoding="utf-8") as f:f.write(json.dumps(row,sort_keys=True)+"\n")
    print("GT_FULL_COMPUTE_RESOURCE_INSTALL "+json.dumps(row,sort_keys=True),flush=True)
def main():
    p=argparse.ArgumentParser()
    for n in ("source","project","trace","prior","output"):p.add_argument(n,type=Path)
    a=p.parse_args()
    try:report(a.source,a.project,a.trace,a.prior,a.output)
    except Exception as e:
        print("GT_FULL_COMPUTE_RESOURCE_INSTALL_INCONCLUSIVE "+failure_code(e),flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
