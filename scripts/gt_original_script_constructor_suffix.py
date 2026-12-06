"""Count-only constructor suffix adapter with exact previous prefix replay."""
import argparse,contextlib,io,json,subprocess
from pathlib import Path
from scripts import gt_original_script_full_initializer_trial as full
from scripts import gt_original_script_base_forward_surgical_trial as trial
from scripts.gt_original_script_base_forward import old,read_json,metadata_owner_index,rows,safe,fingerprint,need
PRIOR=Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-full-initializer-promotion-actual-47591825688.json")
def validate_suffix(values):
    fields={"OriginalInstructions","RebuiltInstructions","OriginalNonNops","RebuiltNonNops","OriginalLocals","RebuiltLocals","OriginalInitLocals","RebuiltInitLocals","Outcome"}
    need(type(values) is list and len(values)==2,"suffix_population")
    for v in values:
        need(type(v) is dict and set(v)==fields,"suffix_schema")
        for name in ("Original","Rebuilt"):
            need(type(v[name+"Instructions"]) is int and 0<=v[name+"Instructions"]<=200000,"suffix_bound")
            need(type(v[name+"NonNops"]) is int and 0<=v[name+"NonNops"]<=v[name+"Instructions"],"suffix_non_nops")
            need(type(v[name+"Locals"]) is int and 0<=v[name+"Locals"]<=4096 and type(v[name+"InitLocals"]) is bool,"suffix_locals")
        k=v["Outcome"];need(type(k) is int and 0<=k<=5,"suffix_outcome")
        if k==1:need(v["OriginalNonNops"]!=v["RebuiltNonNops"],"suffix_length")
        if k>=2:need(v["OriginalNonNops"]==v["RebuiltNonNops"]>0,"suffix_equal_length")
        if k==5:
            need(v["OriginalLocals"]==v["RebuiltLocals"],"suffix_equal_locals")
            if v["OriginalLocals"]:need(v["OriginalInitLocals"]==v["RebuiltInitLocals"],"suffix_init_locals")
    return sorted(values,key=lambda x:json.dumps(x,sort_keys=True))
def prior():
    p=read_json(PRIOR);q=p["compiled_parity"]
    need(p["run"]==47591825688 and p["conclusion"]=="success" and p["installer_controls_passed"]==15 and q["exact_prefix_and_base_call_sites"]==2 and q["same_run_loaded_assembly_pin_verified"] is True and q["whole_method_equivalence_verified"] is False,"suffix_prior")
    return q
def selftest():
    from unittest import TestCase
    from copy import deepcopy
    t=TestCase();good={"OriginalInstructions":1,"RebuiltInstructions":2,"OriginalNonNops":1,"RebuiltNonNops":1,"OriginalLocals":0,"RebuiltLocals":0,"OriginalInitLocals":False,"RebuiltInitLocals":True,"Outcome":5}
    validate_suffix([good,good])
    for k,v in (("Outcome",6),("OriginalNonNops",2),("RebuiltLocals",1),("OriginalInstructions",True),("Outcome",1)):
        bad=deepcopy(good);bad[k]=v
        with t.assertRaises(ValueError):validate_suffix([good,bad])
    with t.assertRaises(ValueError):validate_suffix([good])
    prior()
    print("GT_CONSTRUCTOR_SUFFIX_SCHEMA_CONTROLS_PASS=7")
def actual(a):
    q=full.priors();previous=prior()
    current=trial.verify(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)
    need(current==q,"trial_observation_drift")
    s=read_json(a.backup/"private/stage-state.json",16*1024*1024)
    t=read_json(a.private/"trial-state.json")
    baseline=a.backup/"stage";priv=a.backup/"private"
    need(s["run"]==t["run"]==a.run and t["edits"]==2,"trial_run")
    log=""
    for name in ("editor.log","editor-stdout.log"):
        p=priv/name
        if p.exists():
            safe(p);need(p.is_file() and p.stat().st_size<=64*1024*1024,"baseline_log_bound")
            log+=p.read_text(errors="replace")
    groups=old.authenticated_sites(log,baseline,a.project,s)
    need(len(groups)==1 and sum(map(len,groups.values()))==2,"baseline_group")
    (path,token),positions=next(iter(groups.items()))
    need(path==t["path"] and token==t["token"],"same_current_sites")
    name=s["target_assembly"];dll=a.source/"Managed"/(name+".dll")
    compiled=a.stage/"Library/ScriptAssemblies"/(name+".dll")
    p=baseline/path
    for f in (dll,compiled,p,a.tool):safe(f);need(f.is_file(),"private_inputs")
    original_pin=tuple(s["managed_pins"][name]);source_pin=tuple(s["inputs"][path])
    need(fingerprint(dll)==original_pin and fingerprint(p)==fingerprint(a.project/path)==source_pin,"original_pins")
    pin=read_json(a.private/"compiled-assembly-pin.json",2048)
    need(set(pin)=={"runId","sha256","bytes"} and pin["runId"]==a.run and type(pin["bytes"]) is int and 0<pin["bytes"]<=128*1024*1024,"loaded_assembly_pin")
    compiled_pin=(pin["bytes"],pin["sha256"])
    need(fingerprint(compiled)==compiled_pin,"loaded_assembly_digest")
    import dnfile
    pe=None
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            pe=dnfile.dnPE(str(dll))
            table=pe.net.mdtables if pe.net is not None else None
            need(table is not None and len(rows(table,"Assembly",1))==1 and str(rows(table,"Assembly",1)[0].Name)==name,"original_assembly")
            owners=metadata_owner_index(table,name)
            ids={id(r):i+1 for i,r in enumerate(rows(table,"TypeDef",50000))}
            matches=owners.get(path,[])
            need(len(matches)==1,"exact_owner")
            rids=sorted(ids[id(r)] for r in matches[0])
            need(0<len(rids)<=512,"family_rids")
        req=dict(token=token,source_sha256=source_pin[1],assembly_sha256=original_pin[1],rebuilt_sha256=compiled_pin[1],assembly=name,type_rids=rids,positions=positions)
        result=subprocess.run(["dotnet",str(a.tool),"--compare",str(p),str(dll),str(compiled)],input=json.dumps(req),text=True,capture_output=True,timeout=90)
        need(result.returncode==0 and len(result.stdout)<=16384,"compare_tool")
        raw=json.loads(result.stdout);suffix=validate_suffix(raw.pop('suffix'))
        reports,diagnostics,slots=full.validate(raw)
        need(reports==previous['rows'] and diagnostics==previous['diagnostics'] and slots==previous['slots'],'suffix_prefix_replay')
    finally:
        if pe is not None:pe.close()
        need(fingerprint(dll)==original_pin and fingerprint(compiled)==compiled_pin and fingerprint(p)==source_pin,"comparison_drift")
    need(trial.verify(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)==current,"post_comparison_trial_drift")
    return dict(status="OBSERVED_AUTHENTICATED_CONSTRUCTOR_SUFFIX_DIAGNOSTIC",suffix=suffix,suffix_outcome_counts=[sum(v["Outcome"]==i for v in suffix) for i in range(6)],strict_prefix_replayed=True,authenticated_sites=2,
        same_run_loaded_assembly_pin_verified=True,prior_trial_reproduced=True,original_export_unchanged=True,trial_inputs_unchanged=True,rows=reports,diagnostics=diagnostics,slots=slots,classified_rebuilt_sites=sum(r["rebuilt"] is not None for r in slots),prior_mismatch_authenticated=True,literal_compatibility_verified=False,
        exact_prefix_and_base_call_sites=sum(r["base_call_and_prefix_exact"] for r in reports),original_compiled_prefix_parity_verified=all(r["base_call_and_prefix_exact"] for r in reports),whole_method_equivalence_verified=False,
        original_destination_script_identity_verified=False,original_runtime_binding_verified=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","backup","tool","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--outcome",required=True);a=p.parse_args()
    try:r=actual(a)
    except Exception:r=dict(status="INCONCLUSIVE_AUTHENTICATED_FULL_INITIALIZER_FORWARDING_TRIAL",production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_CONSTRUCTOR_SUFFIX_DIAGNOSTIC "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
