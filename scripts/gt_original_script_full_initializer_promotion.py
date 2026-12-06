"""Reusable authenticated original-IL initializer promotion to a private staging copy.
Require prior strict prefix proof, deterministic double generation and exact idempotent installation.
"""
import argparse,contextlib,io,json,shutil,subprocess
from pathlib import Path
from scripts import gt_original_script_base_forward as forward
from scripts import gt_original_script_editor_projection as proj
from scripts.gt_install_original_initializer_candidate import install_candidate
from scripts.gt_original_script_base_forward import cast,old,shape,read_json,metadata_owner_index,rows,safe,fingerprint,need
BASE=forward.BASE
ACTUAL=BASE/"original-script-base-forward-actual-47563844589.json"
CONTROLS=BASE/"original-script-base-forward-surgical-controls-actual-47565954094.json"
FULL_ACTUAL=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-full-initializer-forwarding-actual-47589069017.json")
def priors():
    r=read_json(ACTUAL);c=read_json(CONTROLS)
    need(r["run"]==47563844589 and r["conclusion"]=="success" and r["actual"]["observed"]["admitted_forwarding_sites"]==2,"actual_forward")
    need(c["run"]==47565954094 and c["conclusion"]=="success" and c["new_controls_passed"]==12 and c["source_free"] is True and c["prior_run"]==47563844589,"actual_surgical_controls")
    f=read_json(FULL_ACTUAL,128*1024);o=f["observed"]
    need(f["run"]==47589069017 and f["conclusion"]=="success" and f["controls_passed"]==[9,12] and
         o["same_run_loaded_assembly_pin_verified"] is True and o["original_compiled_prefix_parity_verified"] is True and
         o["exact_prefix_and_base_call_sites"]==2 and o["whole_method_equivalence_verified"] is False and
         o["original_runtime_binding_verified"] is False and o["original_export_unchanged"] is True and
         f["trial"]["cs0246_distinct_location_rows"]==0,"full_initializer_prior")
    return r,c

def preserve_originals(source,project,baseline,s):
    need(proj.digest(proj.snapshot(project))==s["export_digest"] and s["export_files"]==41177,"export_drift")
    need(all(fingerprint(source/"Managed"/(k+".dll"))==tuple(v) for k,v in s["managed_pins"].items()),"managed_drift")
    for n,pin in s["inputs"].items():
        if n.startswith(("Packages/","ProjectSettings/")):continue
        need(fingerprint(baseline/n)==tuple(pin),"baseline_drift")

def stage_trial(source,project,stage,private,backup,s,path,token,source_pin,candidate,run):
    safe(backup);need(not backup.exists() and stage.is_dir() and private.is_dir(),"backup_destination")
    preserve_originals(source,project,stage,s)
    need(path.endswith(".cs") and path in s["inputs"] and fingerprint(project/path)==source_pin,"trial_source")
    pin=fingerprint(candidate)
    backup.mkdir(mode=0o700)
    shutil.move(str(stage),str(backup/"stage"))
    shutil.move(str(private),str(backup/"private"))
    stage.mkdir(mode=0o700);private.mkdir(mode=0o700)
    base=backup/"stage";priv=backup/"private"
    for n,v in s["inputs"].items():
        if n=="Packages/manifest.json":
            d=stage/n;d.parent.mkdir(parents=True,exist_ok=True)
            deps={**{("com.unity.modules."+m):"1.0.0" for m in proj.MODULES},**proj.VERSIONS}
            proj.write_json(d,{"dependencies":deps})
        elif n=="ProjectSettings/ProjectVersion.txt":
            d=stage/n;d.parent.mkdir(parents=True,exist_ok=True)
            d.write_text("m_EditorVersion: 2021.3.45f2\n",encoding="utf-8")
        else:
            proj.copy_exact(base/n,stage/n,v)
        need(fingerprint(stage/n)==tuple(v),"fresh_stage_pin")
    # Only the one exact file with two validated non-overlapping span edits.
    candidate=priv/"surgical-candidate.cs"
    need(fingerprint(candidate)==pin and fingerprint(stage/path)==source_pin,"candidate_pin")
    need(path+".meta" in s["inputs"],"initializer_meta_pin")
    kwargs=dict(original_root=project,stage_root=stage,candidate=candidate,relative=path,
                original_pin=source_pin,candidate_pin=pin,meta_pin=tuple(s["inputs"][path+".meta"]))
    need(install_candidate(**kwargs)=="applied","initializer_first_apply")
    need(install_candidate(**kwargs)=="already_applied","initializer_idempotence")
    need(fingerprint(stage/path)==pin,"trial_copy")
    q=read_json(priv/"query.json")
    need(fingerprint(priv/"query.json")==tuple(s["query_pin"]),"baseline_query")
    if q["path"]==path:q["sha"]=pin[1]
    proj.write_json(private/"query.json",q)
    proj.write_json(private/"trial-state.json",dict(run=run,path=path,token=token,original_pin=list(source_pin),trial_pin=list(pin),
        trial_query_pin=list(fingerprint(private/"query.json")),edits=2,baseline_query_unchanged=True))
    need(all(fingerprint(stage/n)==(pin if n==path else tuple(v)) for n,v in s["inputs"].items()),"trial_input_partition")
    preserve_originals(source,project,base,s)
    return dict(status="PREPARED_PRIVATE_PINNED_INITIALIZER_PROMOTION",authenticated_sites=2,edited_files=1,edited_spans=2,
        deterministic_double_generation=True,atomic_install_observed=True,idempotent_install_observed=True,source_meta_pin_verified=True,
        all_other_inputs_exact=True,original_export_unchanged=True,baseline_projection_unchanged=True,semantic_binding_verified=False,
        original_destination_script_identity_verified=False,production=False,device=False,XAPK=False)

def prepare(source, project, stage, private, run, prior, old_tool, shape_tool, cast_tool, backup):
    receipt,controls=priors()
    previous, expected = forward.authenticate_receipts()
    historical = cast.authenticate(read_json(cast.PRIOR), read_json(cast.CONTROLS))
    current = shape.analyze(source, project, stage, private, run, prior, old_tool, shape_tool)
    need(current == historical, "prior_shape_aggregate_drift")
    need(prior["status"]=="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY" and prior["compilation_failed_observed"] is True and prior["projected_code_drift_files"]==0 and prior["cs0246_distinct_location_rows"]==2,"current_editor_block")
    s = read_json(private/"stage-state.json", 16*1024*1024)
    need(s["run"] == run, "current_run")
    log = ""
    for name in ("editor.log", "editor-stdout.log"):
        p = private/name
        if p.exists():
            safe(p)
            need(p.is_file() and p.stat().st_size <= 64*1024*1024, "log_bound")
            log += p.read_text(errors="replace")
    groups = old.authenticated_sites(log, stage, project, s)
    need(len(groups) == 1 and sum(map(len, groups.values())) == 2, "current_group")
    name = s["target_assembly"]
    dll = source/"Managed"/(name+".dll")
    safe(dll); safe(cast_tool)
    pin = tuple(s["managed_pins"][name])
    need(dll.is_file() and fingerprint(dll) == pin and
         0 < pin[0] <= 128*1024*1024 and cast_tool.is_file(), "assembly_tool_pin")
    import dnfile
    pe = None
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            pe = dnfile.dnPE(str(dll))
            t = pe.net.mdtables if pe.net is not None else None
            need(t is not None and len(rows(t, "Assembly", 1)) == 1 and
                 str(rows(t, "Assembly", 1)[0].Name) == name, "assembly_identity")
            owners = metadata_owner_index(t, name)
            ids = {id(row):i+1 for i,row in enumerate(rows(t, "TypeDef", 50000))}
        (path, token), positions = next(iter(groups.items()))
        candidates = owners.get(path, [])
        need(len(candidates) == 1, "exact_owner")
        rids = sorted(ids[id(row)] for row in candidates[0])
        need(0 < len(rids) <= 512, "family_rids")
        p = stage/path; q = project/path
        source_pin = tuple(s["inputs"][path])
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_pin")
        req = dict(token=token, source_sha256=source_pin[1], assembly_sha256=pin[1],
                   assembly=name, type_rids=rids, positions=positions)
        candidate=private/"surgical-candidate.cs"
        safe(candidate);need(not candidate.exists(), "candidate_destination")
        proc = subprocess.run(["dotnet", str(cast_tool), str(p), str(dll), str(candidate)],
            input=json.dumps(req), text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=90, check=False)
        need(proc.returncode == 0 and len(proc.stdout) <= 16384, "cast_tool")
        result = forward.validate(json.loads(proc.stdout),previous,expected)
        need(result==receipt["actual"]["observed"] and result["admitted_forwarding_sites"]==2,"forward_actual_replay")
        need(candidate.is_file() and 0<candidate.stat().st_size<=8*1024*1024 and fingerprint(candidate)!=source_pin,"candidate_payload")
        replay=private/"surgical-candidate-independent-replay.cs"
        safe(replay);need(not replay.exists(),"candidate_replay_destination")
        second=subprocess.run(["dotnet",str(cast_tool),str(p),str(dll),str(replay)],
            input=json.dumps(req),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
        need(second.returncode==0 and len(second.stdout)<=16384,"candidate_replay_tool")
        need(forward.validate(json.loads(second.stdout),previous,expected)==result and
             fingerprint(replay)==fingerprint(candidate),"candidate_replay_drift")
        replay.unlink()
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_drift")
    finally:
        if pe is not None:
            pe.close()
        need(fingerprint(dll) == pin, "assembly_drift")
    return stage_trial(source,project,stage,private,backup,s,path,token,source_pin,candidate,run)

def verify(source,project,stage,private,backup,run,outcome):
    need(outcome in ("success","failure","cancelled","skipped"),"outcome")
    s=read_json(backup/"private/stage-state.json",16*1024*1024);t=read_json(private/"trial-state.json")
    need(s["run"]==t["run"]==run and t["edits"]==2,"trial_run")
    preserve_originals(source,project,backup/"stage",s)
    path=t["path"];pin=tuple(t["trial_pin"])
    need(fingerprint(project/path)==tuple(t["original_pin"])==tuple(s["inputs"][path]),"original_source_drift")
    need(fingerprint(backup/"private/query.json")==tuple(s["query_pin"]) and fingerprint(private/"query.json")==tuple(t["trial_query_pin"]),"query_drift")
    need(fingerprint(backup/"private/surgical-candidate.cs")==pin and all(fingerprint(stage/n)==(pin if n==path else tuple(v)) for n,v in s["inputs"].items() if not n.startswith(("Packages/","ProjectSettings/"))),"trial_code_drift")
    guard=private/"editor-output-private";guard_ok=guard.is_file() and guard.stat().st_size<=256 and guard.read_text().strip()==run
    log=""
    for name in ("editor.log","editor-stdout.log"):
        p=private/name
        if p.exists():
            safe(p);need(p.is_file() and p.stat().st_size<=64*1024*1024,"log_bound")
            log+=p.read_text(errors="replace")
    diag=proj.classify(log);sites,parsed,unlocated=proj.error_locations(log)
    names,lines,unparsed=proj.missing_symbols(log)
    original_name_lines=sum(x[3]==t["token"] for x in sites)
    same_name=t["token"] in names
    observed=private/"script-identity-result.json";q=None
    if observed.exists():
        q=read_json(observed,16384)
        need(set(q)=={"runId","unityVersion","phase",*proj.FLAGS,*proj.COUNTS} and q["runId"]==run and q["unityVersion"]=="2021.3.45f2" and q["phase"] in proj.PHASES,"trial_result")
        need(all(type(q[k]) is bool for k in proj.FLAGS) and all(type(q[k]) is int and 0<=q[k]<=9 for k in proj.COUNTS),"trial_result")
    trial_identity=bool(outcome=="success" and guard_ok and q is not None and q["phase"]=="complete" and all(q[k] for k in proj.FLAGS) and all(q[k]==9 for k in proj.COUNTS))
    compiler_observed=guard_ok and (trial_identity or diag["compiler_error_observed"] or diag["compilation_failed_observed"])
    return dict(status="OBSERVED_PRIVATE_SURGICAL_FORWARDING_EDITOR_TRIAL" if compiler_observed else "INCONCLUSIVE_PRIVATE_SURGICAL_FORWARDING_EDITOR_TRIAL",
        authenticated_sites=2,edited_files=1,edited_spans=2,original_export_unchanged=True,baseline_projection_unchanged=True,trial_code_and_meta_pins_exact=True,
        editor_action_outcome=outcome,editor_guard_observed=guard_ok,editor_result_present=q is not None,editor_phase=q["phase"] if q else "not_reached",
        editor_flags=[q[k] for k in proj.FLAGS] if q else [False]*len(proj.FLAGS),editor_counts=[q[k] for k in proj.COUNTS] if q else [0]*len(proj.COUNTS),
        trial_script_identity_observed=trial_identity,compiler_observed=compiler_observed,cs0246_distinct_location_rows=len(sites),cs0246_distinct_names=len(names),
        cs0246_log_lines=lines,cs0246_unparsed_lines=unparsed,cs0246_unlocated_lines=unlocated,prior_missing_name_observed=same_name,prior_missing_name_location_rows=original_name_lines,
        prior_missing_name_no_longer_observed=bool(compiler_observed and not same_name and unparsed==0 and unlocated==0),
        semantic_binding_verified=False,original_destination_script_identity_verified=False,original_runtime_binding_verified=False,production=False,device=False,XAPK=False,**diag)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("prepare","verify"))
    for k in ("source","project","stage","private","backup","output"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("prior","old-tool","shape-tool","cast-tool"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.phase=="prepare":
            r=prepare(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),a.old_tool,a.shape_tool,a.cast_tool,a.backup)
        else:r=verify(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)
    except Exception:
        r=dict(status="INCONCLUSIVE_PRIVATE_SURGICAL_FORWARDING_"+a.phase.upper(),production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_PRIVATE_INITIALIZER_PROMOTION_"+a.phase.upper()+" "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"] in ("PREPARED_PRIVATE_PINNED_INITIALIZER_PROMOTION","OBSERVED_PRIVATE_SURGICAL_FORWARDING_EDITOR_TRIAL") else 2
if __name__=="__main__":raise SystemExit(main())
