"""Private exact-pair admission and editor result verification. No private values in output."""
import argparse
import json
import re
from pathlib import Path
from scripts.gt_compute_resource_relocation import collect,snapshot,plan_moves,KINDS,ALL,OWNERS
from scripts.gt_compute_resource_layout import portable
from scripts.gt_zip2_payloads import fingerprint,safe

RUN=re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}")
def need(ok):
    if not ok: raise ValueError("contract")
def load(p,bound):
    safe(p)
    need(p.is_file() and 0<p.stat().st_size<=bound)
    return json.loads(p.read_text(encoding="utf-8"))
def write(p,data):
    safe(p)
    with p.open("xb") as f: f.write(data)
def jsonwrite(p,data):
    write(p,(json.dumps(data,sort_keys=True)+"\n").encode())
FIRST_DIAGNOSTIC=("postRemovalGuidMissing","postRemovalExistingGuidMissing","postRemovalAssetDatabaseNull","postRemovalNullLoads","postRemovalCaseNullLoads")
FIRST_COUNTS=("pairsAdmitted","baselineNullLoads","importedComputeAssets","guidMatches","localFileIdMatches","exactPathLoads","caseVariantLoads","sameAssetLoads","pairBytesUnchanged")
FIRST_FLAGS=("guardVerified","folderMetasGenerated","targetsRemoved","gamePlayerBuilt","deviceTested","dispatchExecuted")
SECOND_COUNTS=("guidMissing","existingGuidMissing","assetDatabaseNull","exactNullLoads","caseNullLoads")
SECOND_FLAGS=("guardVerified","targetsAbsent","gamePlayerBuilt","deviceTested","dispatchExecuted")
def fixed_row(row,run,counters,flags,phases):
    need(type(row) is dict and set(row)=={"runId","unityVersion","phase",*counters,*flags})
    need(row["runId"]==run and row["unityVersion"]=="2021.3.45f2" and row["phase"] in phases)
    need(all(type(row[k]) is int and 0<=row[k]<=6 for k in counters))
    need(all(type(row[k]) is bool for k in flags))
    return {"phase":row["phase"],**{k:row[k] for k in counters+flags}}
def verify_row(row,run):
    r=fixed_row(row,run,FIRST_COUNTS+FIRST_DIAGNOSTIC,FIRST_FLAGS,{"awaiting_restart"})
    need(all(r[k]==6 for k in FIRST_COUNTS) and r["postRemovalExistingGuidMissing"]==6)
    need(all(r[k] is True for k in FIRST_FLAGS[:3]) and all(r[k] is False for k in FIRST_FLAGS[3:]))
def verify_restart(row,run):
    r=fixed_row(row,run,SECOND_COUNTS,SECOND_FLAGS,{"complete"})
    need(all(r[k]==6 for k in SECOND_COUNTS))
    need(all(r[k] is True for k in SECOND_FLAGS[:2]) and all(r[k] is False for k in SECOND_FLAGS[2:]))

def prepare(core,extra,project,trace,prior,private,state,run):
    need(RUN.fullmatch(run) and not private.exists() and not state.exists())
    r=load(prior,65536); a=r["aggregate"]
    need(r["actual_run"]==47133593411 and r["conclusion"]=="success" and
         a["relocated_layout_counts"]==[0,0,0,6,0,0] and a["whole_project_snapshot_restored"] and
         a["asset_meta_bytes_preserved"] and a["protected_project_files"]==13020)
    candidates,paths,counts,files,groups=collect(core,extra,project,trace)
    need(([counts[k] for k in KINDS],files,groups)==([0,0,0,0,0,6],13029,0))
    before=snapshot(project)
    pairs,needed=plan_moves(candidates,paths,before)
    need(len(pairs)==12 and len(needed)==4 and len(before[0])-12==13020)
    private.mkdir(mode=0o700)
    rows=[]
    for i,(k,name) in enumerate(sorted(candidates.items())):
        need(portable(name) and any(c.isalpha() for c in name))
        src="Assets/"+paths[k]
        dst="Assets/Resources/"+name+".asset"
        need(pairs[src]==dst and pairs[src+".meta"]==dst+".meta")
        names=[str(i)+".asset",str(i)+".asset.meta"]
        inputs=[]
        for rel,n in zip((src,src+".meta"),names):
            p=project/rel; fp=fingerprint(p)
            need(fp==before[0][rel] and 0<fp[0]<=32*1024*1024)
            write(private/n,p.read_bytes())
            need(fingerprint(private/n)==fp)
            inputs.append(list(fp))
        lines=(private/names[1]).read_text(encoding="utf-8-sig").splitlines()
        gids=[l.split(":",1)[1].strip().lower() for l in lines if l.startswith("guid:")]
        need(len(gids)==1 and re.fullmatch(r"[0-9a-f]{32}",gids[0]) and int(gids[0],16)!=0)
        rows.append({"key":name,"file":names[0],"guid":gids[0],"assetSha":inputs[0][1],"metaSha":inputs[1][1]})
    need(len({r["guid"] for r in rows})==6)
    jsonwrite(private/"query.json",{"rows":rows})
    jsonwrite(state,{"run":run,"files":before[0],"dirs":sorted(before[1]),
                     "inputs":{p.name:list(fingerprint(p)) for p in private.iterdir()}})
    need(snapshot(project)==before)
    print("GT_COMPUTE_RESOURCE_EDITOR_STAGE_PASS pairs=6",flush=True)

def verify(core,extra,project,private,state,editor,run,outcome,restart_outcome,output):
    saved=load(state,16*1024*1024)
    need(saved["run"]==run and RUN.fullmatch(run))
    now,dirs=snapshot(project)
    need({k:list(v) for k,v in now.items()}==saved["files"] and sorted(dirs)==saved["dirs"])
    need(all(fingerprint((core if n in OWNERS else extra)/n)==p for n,p in ALL.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run)
    row=load(private/"result.json",8192)
    first=fixed_row(row,run,FIRST_COUNTS+FIRST_DIAGNOSTIC,FIRST_FLAGS,{"guard","admission","import","load","cleanup","awaiting_restart"})
    restart_file=private/"cleanup-result.json"
    restart=load(restart_file,8192) if restart_file.is_file() else None
    second=fixed_row(restart,run,SECOND_COUNTS,SECOND_FLAGS,{"guard","restart","complete"}) if restart is not None else None
    try:
        need(outcome=="success" and restart_outcome=="success")
        verify_row(row,run)
        verify_restart(restart,run)
        need(not (editor/"Assets/Resources").exists() and not (editor/"Assets/Resources.meta").exists())
        need(not any((editor/"Assets").rglob("*.asset")) and not any((editor/"Assets").rglob("*.asset.meta")))
    except ValueError:
        diagnostic={"status":"INCONCLUSIVE_ISOLATED_COMPUTE_RESOURCE_RESTART_ABA",
                    "first":first,"restart":second,"editor_outcome_success":outcome=="success",
                    "restart_outcome_success":restart_outcome=="success",
                    "source_rehash_verified":True,"private_export_unchanged":True,"private_inputs_unchanged":True,
                    "production":False,"device":False,"XAPK":False}
        jsonwrite(output,diagnostic)
        print("GT_COMPUTE_RESOURCE_EDITOR_RESTART_PARTIAL "+json.dumps(diagnostic,sort_keys=True),flush=True)
        raise
    row={"status":"PASS_ISOLATED_COMPUTE_RESOURCE_RESTART_ABA","original_pairs":6,
         "baseline_null_loads":6,"imported_compute_assets":6,"same_export_guid_matches":6,
         "local_file_id_matches":6,"exact_key_loads":6,"case_variant_loads":6,
         "same_object_loads":6,"asset_meta_pairs_unchanged":6,"folder_metas_generated":True,
         "same_session_cleanup_counts":[first[k] for k in FIRST_DIAGNOSTIC],
         "fresh_editor_cleanup_counts":[second[k] for k in SECOND_COUNTS],
         "post_removal_null_loads":6,"fresh_editor_process":True,"editor_cleanup":True,"private_inputs_unchanged":True,
         "source_rehash_verified":True,"private_export_unchanged":True,
         "isolated_editor_resource_resolution_verified":True,"managed_candidate_subset_verified":False,
         "original_game_resource_resolution_verified":False,"full_dependency_closure":False,
         "migration_authorized":False,"dispatch_executed":False,"production":False,"unity":True,"device":False,"XAPK":False}
    jsonwrite(output,row)
    print("GT_COMPUTE_RESOURCE_EDITOR "+json.dumps(row,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","verify"))
    for n in ("core","extra","project","private","state"): p.add_argument("--"+n,type=Path,required=True)
    for n in ("trace","prior","editor","output"): p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");p.add_argument("--restart-outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.core,a.extra,a.project,a.trace,a.prior,a.private,a.state,a.run)
        else:verify(a.core,a.extra,a.project,a.private,a.state,a.editor,a.run,a.outcome,a.restart_outcome,a.output)
    except Exception:
        print("GT_COMPUTE_RESOURCE_EDITOR_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
