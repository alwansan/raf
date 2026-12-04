"""Full private seven-compute installation A/B/A; no Unity or player.
Only fixed aggregate counts leave the runner. Large YAML is mapped read-only;
the only writes to consumer files are independently verified type-byte edits.
"""
import argparse,hashlib,json,mmap,shutil,tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_full_nonfft_consumer_census import (
    ALL,OWNERS,source_candidates,target_classes,full_trace,identify,snapshot,
    layout_index,classify,KINDS,project_plan,census,patterns,fingerprint,safe,text_file,
)
from scripts.gt_nonfft_same_export_importer import (
    plan,source_rows,admit,admit_diagnostic,stage,
)

def need(ok,code="contract"):
    if not ok:raise ValueError(code)

def admit_full(r):
    need(r["actual_run"]==47231511243 and r["conclusions"]["actual"]=="success"
         and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"prior")
    o=r["observed"]
    need(o["static_reference_and_path_admission"] is True and o["transaction_preflight_compatible"] is False
         and o["yaml_reference_categories"]==[[9,0,0,0],[1,0,0,0],[2,0,0,0]]
         and o["meta_reference_categories"]==[[0,0,7,0],[0,0,1,0],[0,0,1,0]]
         and o["transaction_eligible_yaml_over_64mib"]==2 and o["transaction_protected_admitted_type2"]==0
         and o["transaction_removed_admitted_type2"]==o["transaction_removed_admitted_type3"]==0
         and o["full_export_unchanged"] is True and o["source_rehash_verified"] is True,"prior")
    return o

def offsets(path,pats):
    """Exact original canonical PPtr grammar, without a whole-file bytes read."""
    safe(path);raw,ptr,_=pats
    with path.open("rb") as f:
        if not f.read(16).lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):return None
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
            hits=Counter()
            for m in raw.finditer(data):
                hits[m.group(1).lower()]+=1
                need(sum(hits.values())<=10000,"reference_bound")
            rows=Counter();positions=[];already=0
            for m in ptr.finditer(data):
                rows[m.group(1).lower()]+=1
                need(sum(rows.values())<=10000,"reference_bound")
                if m.group(2)==b"2":positions.append(m.start(2))
                else:already+=1
            need(hits==rows and positions==sorted(set(positions)),"reference_shape")
            return positions,already

def projected_hash(path,positions):
    h=hashlib.sha256();i=0;off=0
    with path.open("rb") as f:
        while block:=f.read(1024*1024):
            b=bytearray(block)
            while i<len(positions) and positions[i]<off+len(b):
                pos=positions[i]-off
                need(0<=pos<len(b) and b[pos]==50,"reference_byte")
                b[pos]=51;i+=1
            h.update(b);off+=len(b)
    need(i==len(positions),"reference_byte")
    return off,h.hexdigest()

def transaction(project,before,pairs,guids,backup,protected):
    files,dirs=before;need(backup.is_dir() and not backup.is_relative_to(project) and not any(backup.iterdir()))
    occupied={p.casefold() for p in set(files)|dirs};remove=set();add={};edits={}
    for old,new,code,meta in pairs:
        for a,b,payload in ((old,new,code),(old.with_suffix(".asset.meta"),new.with_suffix(".compute.meta"),meta)):
            safe(a);safe(b);src=a.relative_to(project).as_posix();dst=b.relative_to(project).as_posix()
            need(src in files and src not in remove and dst.casefold() not in occupied,"collision")
            occupied.add(dst.casefold());remove.add(src);add[dst]=payload
    need(len(remove)==len(add)==2*len(pairs),"pair_population")
    pats=patterns(guids);converted=already=oversized=oversized_edits=oversized_already=0
    for rel in files:
        if rel in remove or rel.endswith(".meta"):continue
        p=project/rel
        obs=offsets(p,pats)
        if obs is None:continue
        positions,n=obs;already+=n
        big=files[rel][0]>64*1024*1024
        oversized+=int(big);oversized_edits+=len(positions) if big else 0
        oversized_already+=n if big else 0
        if positions:
            need(rel not in protected,"protected")
            edits[rel]=positions;converted+=len(positions)
    need(set(protected)<=set(files) and not set(protected)&(remove|set(edits)|set(add)),"protected")
    original=remove|set(edits)
    for rel in original:
        p=backup/rel;safe(p);p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(project/rel,p);need(fingerprint(p)==files[rel],"backup")
    expected=dict(files)
    for rel in remove:del expected[rel]
    for rel,data in add.items():expected[rel]=(len(data),hashlib.sha256(data).hexdigest())
    for rel,pos in edits.items():expected[rel]=projected_hash(backup/rel,pos)
    need(snapshot(project)==before,"baseline")
    created=[];changed=[]
    try:
        for rel,data in add.items():
            p=project/rel;safe(p)
            with p.open("xb") as f:
                created.append(rel);f.write(data)
        for rel,pos in edits.items():
            changed.append(rel)
            with (project/rel).open("r+b") as f:
                for offset in pos:
                    f.seek(offset);need(f.read(1)==b"2","reference_byte")
                    f.seek(offset);need(f.write(b"3")==1,"reference_byte")
        for rel in remove:
            changed.append(rel);(project/rel).unlink()
        need(snapshot(project)==(expected,dirs),"B_snapshot")
        for rel,pos in edits.items():
            after=offsets(project/rel,pats);old=offsets(backup/rel,pats)
            need(after==( [],len(pos)+old[1]) and old[0]==pos,"B_reference")
        for old,new,code,meta in pairs:
            need(not old.exists() and not old.with_suffix(".asset.meta").exists(),"B_pair")
            need(new.read_bytes()==code and new.with_suffix(".compute.meta").read_bytes()==meta,"B_pair")
    finally:
        for rel in reversed(changed):
            shutil.copyfile(backup/rel,project/rel)
        for rel in reversed(created):(project/rel).unlink()
        need(snapshot(project)==before,"A_rollback")
    return dict(original_pairs=len(pairs),converted_type2=converted,already_type3=already,
                reference_files=len(edits),oversized_yaml_mapped=oversized,
                oversized_converted_type2=oversized_edits,oversized_already_type3=oversized_already,
                protected_project_files=len(files)-len(original),protected_pairs_unchanged=len(protected)//2,
                private_transaction_rollback_exact=True,byte_exact_B_snapshot=True)

def run(a):
    old=admit_full(json.loads(text_file(a.actual,65536)))
    admit(json.loads(text_file(a.managed,65536)))
    admit_diagnostic(json.loads(text_file(a.diagnostic,65536)))
    for p in (a.source,a.project,a.trace,a.scratch,a.output):safe(p)
    need(not a.output.exists() and not a.scratch.is_relative_to(a.project)
         and not a.output.is_relative_to(a.project) and not a.scratch.is_relative_to(a.source),"scope")
    with tempfile.TemporaryDirectory(prefix="gt-full-install-",dir=a.scratch) as td:
        tmp=Path(td);core=tmp/"core";extra=tmp/"extra";core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            src=a.source/n;need(fingerprint(src)==pin,"source")
            dst=(core if n in OWNERS else extra)/n;shutil.copyfile(src,dst)
            need(fingerprint(dst)==pin,"source")
        names,candidates=source_candidates(core,extra);groups=target_classes(core)
        gids,_,_,foreign=full_trace(json.loads(text_file(a.trace,256*1024*1024)),names)
        paths=identify(a.project/"Assets",names,gids);before=snapshot(a.project)
        need(foreign==4 and len(gids)==9 and len(before[0])==old["project_files"],"identity")
        idx=layout_index(before[0]);layouts=[[0]*len(KINDS) for _ in range(3)]
        for k,key in candidates.items():layouts[groups[k]][KINDS.index(classify(key,paths[k],idx))]+=1
        need(layouts==old["layout_category_counts"] and project_plan(paths,groups,before)==(0,7,7),"layout")
        current=census(a.project,before,gids,paths,groups)
        for k in ("yaml_reference_categories","meta_reference_categories","yaml_reference_scope_counts",
                  "target_reference_file_counts","transaction_eligible_yaml_over_64mib",
                  "transaction_protected_admitted_type2","transaction_removed_admitted_type2",
                  "transaction_removed_admitted_type3","long_lines_without_target_guid"):
            need(current[k]==old[k],"fresh_census")
        need(snapshot(a.project)==before,"baseline")
        print("GT_FULL_NONFFT_INSTALL_PHASE fresh_census_pass",flush=True)
        private=tmp/"private";state=tmp/"state.json";stage_scratch=tmp/"stage";stage_scratch.mkdir()
        stage(SimpleNamespace(root=core,private=private,state=state,prior=a.prior,helper=a.helper,
                              compiler=a.compiler,scratch=stage_scratch,run=a.run))
        pairs,rows,_,protected=plan(a.project,source_rows(core),a.trace,private)
        expected_guids={gids[k] for k in groups if groups[k]==0}
        need({r["guid"] for r in rows}==expected_guids and len(pairs)==7
             and sum(len(r["kernels"]) for r in rows)==10,"assembly")
        need(protected=={rel for k in groups if groups[k]!=0 for rel in
                        ("Assets/"+paths[k],"Assets/"+paths[k]+".meta")},"protected")
        print("GT_FULL_NONFFT_INSTALL_PHASE transaction",flush=True)
        backup=tmp/"backup";backup.mkdir()
        r=transaction(a.project,before,pairs,expected_guids,backup,protected)
        need(r["converted_type2"]==9 and r["already_type3"]==0 and r["reference_files"]==3
             and r["oversized_yaml_mapped"]==2,"actual_reference_counts")
        need(all(fingerprint(a.source/n)==pin and fingerprint((core if n in OWNERS else extra)/n)==pin
                 for n,pin in ALL.items()),"source")
        need(snapshot(a.project)==before,"A_rollback")
        return dict(r,status="COMPLETE_FULL_NONFFT_PRIVATE_INSTALL_ABA",source_owners_rehashed=5,
                    project_files=len(before[0]),project_dirs=len(before[1]),original_objects=9,
                    candidate_entries=10,source_rehash_verified=True,full_export_unchanged_after_rollback=True,
                    original_runtime_indices_verified=False,original_resource_bindings_verified=False,
                    full_dependency_closure=False,full_export_editor_import_verified=False,
                    dispatch_executed=False,unity=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for n in ("source","project","trace","scratch","output","actual","managed","diagnostic","prior","helper","compiler"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        r=run(a);data=json.dumps(r,sort_keys=True)
        with a.output.open("x",encoding="utf-8") as f:f.write(data+"\n")
        print("GT_FULL_NONFFT_PRIVATE_INSTALL "+data,flush=True)
    except Exception as e:
        allowed={"contract","prior","scope","source","identity","layout","fresh_census","baseline","assembly","protected",
                 "collision","pair_population","reference_bound","reference_shape","reference_byte","backup",
                 "B_snapshot","B_reference","B_pair","A_rollback","actual_reference_counts"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed else type(e).__name__
        print("GT_FULL_NONFFT_PRIVATE_INSTALL_INCONCLUSIVE "+code,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
