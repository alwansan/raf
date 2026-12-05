"""Compare exact original constructor IL and freshly rebuilt Unity DLL.
Private inputs only. No full-method, game-runtime or original scene claim.
"""
import argparse,contextlib,io,json,subprocess
from pathlib import Path
from scripts import gt_original_script_base_forward_surgical_trial as trial
from scripts import gt_original_script_compiled_forwarding_compare as legacy
from scripts.gt_original_script_base_forward import old,read_json,metadata_owner_index,rows,safe,fingerprint,need
BASE=trial.BASE
PRIOR=BASE/"original-script-base-forward-surgical-trial-actual-47566882508.json"
CONTROLS=BASE/"original-script-compiled-forwarding-controls-actual-47568684228.json"
def priors():
    r=read_json(PRIOR);c=read_json(CONTROLS)
    q=r["observed"]
    need(r["run"]==47566882508 and r["conclusion"]=="success" and r["baseline"]["cs0246_distinct_location_rows"]==2 and q["trial_script_identity_observed"] is True and q["editor_flags"]==[True]*13 and q["editor_counts"]==[9]*4,"prior_trial")
    need(c["run"]==47568684228 and c["conclusion"]=="success" and c["new_controls_passed"]==11 and c["source_free"] is True,"prior_controls")
    c=read_json(BASE/"original-script-compiled-prefix-diagnostic-controls-actual-47573539226.json")
    need(c["run"]==47573539226 and c["conclusion"]=="success" and c["new_controls_passed"]==9 and c["source_free"] is True and c["code_blob"]=="22f0d10e5c134a4d1a7164f266d159093a693387","diagnostic_controls")
    v=read_json(BASE/"original-script-compiled-forwarding-compare-actual-47569860234.json")
    need(v["run"]==47569860234 and v["conclusion"]=="success" and v["exact_signature_sites"]==v["original_direct_prefix_sites"]==2 and v["rebuilt_direct_prefix_sites"]==v["exact_prefix_and_base_call_sites"]==0 and v["same_run_loaded_assembly_pin_verified"] is True,"prior_mismatch")
    return q

def validate(raw):
    need(type(raw) is dict and set(raw)=={"sites","rows","diagnostics","whole_method_equivalence_verified"},"diagnostic_schema")
    reports=legacy.validate({k:v for k,v in raw.items() if k!="diagnostics"})
    prior=read_json(BASE/"original-script-compiled-forwarding-compare-actual-47569860234.json")["observed"]["rows"]
    need(reports==sorted(prior,key=lambda r:json.dumps(r,sort_keys=True)),"prior_mismatch_drift")
    ds=raw["diagnostics"]
    need(type(ds) is list and len(ds)==2,"diagnostic_population")
    ints={"ConstructorCalls":200000,"ExactBaseCalls":200000,"PrefixLength":200000,"SuffixArgumentCount":200000}
    flags=("SuffixOrderExact","SuffixTypesExact","CallShapeExact","IncomingPrefixBranch","HasExceptionHandlers","StrictDirectPrefix")
    for d in ds:
        need(type(d) is dict and set(d)=={"original","rebuilt","declared_base_type_exact","base_call_signature_exact"},"paired_diagnostic_schema")
        need(all(type(d[k]) is bool for k in ("declared_base_type_exact","base_call_signature_exact")),"paired_diagnostic_flags")
        for k in ("original","rebuilt"):
            r=d[k]
            need(type(r) is dict and set(r)==set(ints)|set(flags)|{"Categories"},"diagnostic_row_schema")
            need(all(type(r[n]) is int and 0<=r[n]<=limit for n,limit in ints.items()) and all(type(r[n]) is bool for n in flags),"diagnostic_fields")
            c=r["Categories"]
            need(type(c) is list and len(c)==9 and all(type(n) is int and 0<=n<=200000 for n in c) and sum(c)==r["PrefixLength"],"diagnostic_categories")
            need(r["ExactBaseCalls"]<=r["ConstructorCalls"] and r["SuffixArgumentCount"]<=c[1],"diagnostic_partition")
            if r["ExactBaseCalls"]!=1:
                need(r["PrefixLength"]==r["SuffixArgumentCount"]==0 and not any(r[n] for n in ("SuffixOrderExact","SuffixTypesExact","CallShapeExact","IncomingPrefixBranch","StrictDirectPrefix")),"diagnostic_nonunique")
            if r["StrictDirectPrefix"]:
                need(r["ExactBaseCalls"]==1 and r["CallShapeExact"] and r["SuffixTypesExact"] and not r["IncomingPrefixBranch"] and not r["HasExceptionHandlers"] and not any(c[2:]),"diagnostic_strict_partition")
        need(d["original"]["StrictDirectPrefix"] and not d["rebuilt"]["StrictDirectPrefix"],"diagnostic_mismatch")
        need(not d["base_call_signature_exact"] or d["rebuilt"]["ExactBaseCalls"]==1,"diagnostic_base_call_partition")
    return reports,sorted(ds,key=lambda r:json.dumps(r,sort_keys=True))

def actual(a):
    q=priors()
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
        reports,diagnostics=validate(json.loads(result.stdout))
    finally:
        if pe is not None:pe.close()
        need(fingerprint(dll)==original_pin and fingerprint(compiled)==compiled_pin and fingerprint(p)==source_pin,"comparison_drift")
    need(trial.verify(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)==current,"post_comparison_trial_drift")
    return dict(status="OBSERVED_AUTHENTICATED_ORIGINAL_REBUILT_CONSTRUCTOR_PREFIX_DIAGNOSTIC",authenticated_sites=2,
        same_run_loaded_assembly_pin_verified=True,prior_trial_reproduced=True,original_export_unchanged=True,trial_inputs_unchanged=True,rows=reports,diagnostics=diagnostics,prior_mismatch_reproduced=True,
        exact_prefix_and_base_call_sites=sum(r["base_call_and_prefix_exact"] for r in reports),whole_method_equivalence_verified=False,
        original_destination_script_identity_verified=False,original_runtime_binding_verified=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","backup","tool","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);p.add_argument("--outcome",required=True);a=p.parse_args()
    try:r=actual(a)
    except Exception:r=dict(status="INCONCLUSIVE_AUTHENTICATED_ORIGINAL_REBUILT_CONSTRUCTOR_PREFIX_DIAGNOSTIC",production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_PREFIX_DIAGNOSTIC "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
