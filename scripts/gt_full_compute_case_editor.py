"""Full-export case-only Resources candidates; staged isolated Unity test, no mutations."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from scripts.gt_install_original_compute_resources import (
    ALL, OWNERS, source_candidates, full_trace, identify, snapshot, layout_index, classify,
    KINDS, portable, fingerprint, safe, text_file,
)
from scripts.gt_compute_resource_editor import (
    RUN, need, load, write, jsonwrite, verify_row, verify_restart,
)

def case_rows(candidates, paths, before):
    need(len(candidates)==len(set(candidates.values())))
    idx=layout_index(before[0])
    rows=[]
    for k,key in sorted(candidates.items()):
        need(portable(key) and classify(key,paths[k],idx)==KINDS[4])
        rel,spelling,ambiguous=idx[key.lower()][0]
        need(not ambiguous and rel==paths[k] and portable(spelling))
        need(spelling.lower()==key.lower() and spelling!=key)
        need(not any(p.lower()=="resources" for p in spelling.split("/")))
        src="Assets/"+rel
        need(src in before[0] and src+".meta" in before[0])
        rows.append((k,key,spelling,src))
    need(len({r[2].lower() for r in rows})==len(rows))
    return rows

def prepare(source,project,trace,prior,private,state,run):
    need(RUN.fullmatch(run) and not private.exists() and not state.exists())
    r=load(prior,65536)
    need(r["actual_run"]==47145616425 and r["layout_category_counts"]==[0,0,0,0,6,0])
    need(r["full_export_source_and_identity_pass"] and r["private_cleanup_success"])
    for p in (source,project,trace,private,state):safe(p)
    with tempfile.TemporaryDirectory(prefix="gt-full-case-source-",dir=state.parent) as tmp:
        core=Path(tmp)/"core";extra=Path(tmp)/"extra"
        core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            p=source/n;need(fingerprint(p)==pin)
            d=(core if n in OWNERS else extra)/n
            shutil.copyfile(p,d);need(fingerprint(d)==pin)
        names,candidates=source_candidates(core,extra)
        gids,_,_,_=full_trace(json.loads(text_file(trace,256*1024*1024)),names)
        paths=identify(project/"Assets",names,gids)
        before=snapshot(project)
        rows=case_rows(candidates,paths,before)
        need(len(rows)==6 and len(before[0])>29000 and len(gids)==9)
        private.mkdir(mode=0o700)
        query=[]
        for i,(k,key,spelling,src) in enumerate(rows):
            file=str(i)+".asset"
            for old,new in ((src,file),(src+".meta",file+".meta")):
                p=project/old;fp=fingerprint(p)
                need(fp==before[0][old] and 0<fp[0]<=32*1024*1024)
                write(private/new,p.read_bytes())
                need(fingerprint(private/new)==fp)
            query.append(dict(key=spelling,sourceKey=key,file=file,guid=gids[k],
                              assetSha=before[0][src][1],metaSha=before[0][src+".meta"][1]))
        need(len({x["guid"] for x in query})==6)
        jsonwrite(private/"query.json",{"rows":query})
        jsonwrite(state,dict(run=run,files=before[0],dirs=sorted(before[1]),
                             inputs={p.name:list(fingerprint(p)) for p in private.iterdir()}))
        need(snapshot(project)==before)
        need(all(fingerprint(source/n)==pin for n,pin in ALL.items()))
    print("GT_FULL_CASE_EDITOR_STAGE_PASS pairs=6 exact_source_key_queries=6 export_unchanged=true",flush=True)

def verify(source,project,private,state,editor,run,outcome,restart_outcome,output):
    saved=load(state,32*1024*1024)
    need(saved["run"]==run and RUN.fullmatch(run))
    files,dirs=snapshot(project)
    need({k:list(v) for k,v in files.items()}==saved["files"] and sorted(dirs)==saved["dirs"])
    need(all(fingerprint(source/n)==p for n,p in ALL.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run)
    need(outcome=="success" and restart_outcome=="success")
    verify_row(load(private/"result.json",8192),run)
    verify_restart(load(private/"cleanup-result.json",8192),run)
    need(not (editor/"Assets/Resources").exists() and not (editor/"Assets/Resources.meta").exists())
    need(not any((editor/"Assets").rglob("*.asset")) and not any((editor/"Assets").rglob("*.asset.meta")))
    r=dict(status="PASS_FULL_EXPORT_CASE_SPELLING_ISOLATED_EDITOR_ABA",
           same_export_exact_identities=9,original_pairs=6,exact_source_key_loads=6,
           exported_spelling_loads=6,source_and_export_spelling_same_object=6,
           same_export_guid_matches=6,local_file_id_matches=6,asset_meta_bytes_unchanged=6,
           fresh_editor_cleanup_counts=[6]*5,full_export_protected_files=len(files),
           full_export_protected_directories=len(dirs),full_export_unchanged=True,
           full_export_resource_pairs_relocated=0,source_rehash_verified=True,
           private_inputs_unchanged=True,isolated_editor_resource_resolution_verified=True,
           full_export_editor_import_verified=False,managed_candidate_subset_verified=False,
           original_game_resource_resolution_verified=False,full_dependency_closure=False,
           dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    jsonwrite(output,r)
    print("GT_FULL_CASE_EDITOR "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","verify"))
    for n in ("source","project","private","state"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("trace","prior","editor","output"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");p.add_argument("--restart-outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.source,a.project,a.trace,a.prior,a.private,a.state,a.run)
        else:verify(a.source,a.project,a.private,a.state,a.editor,a.run,a.outcome,a.restart_outcome,a.output)
    except Exception:
        print("GT_FULL_CASE_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
