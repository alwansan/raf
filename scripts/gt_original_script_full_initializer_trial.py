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
from scripts import gt_original_script_compiled_prefix_diagnostic as diag
from scripts import gt_original_script_compiled_prefix_slots as slot_prior
FULL_PRIOR=Path("clients/GT/sessions/20261206-g4-sh-g6-observed-validator-fix.json")
SLOT_PRIOR=BASE/"original-script-compiled-prefix-diagnostic-actual-47574478237.json"
SLOT_CONTROLS=BASE/"original-script-compiled-prefix-slot-controls-actual-47580087599.json"

def priors():
    q=diag.priors()
    c=read_json(SLOT_CONTROLS);p=read_json(SLOT_PRIOR);r=p["observed"]
    need(c["run"]==47580087599 and c["conclusion"]=="success" and c["source_free"] is True and c["new_controls_passed"]==14 and c["code_blob"]=="796b3866229dc7e4398f2198f4a81e014fe86123","slot_controls")
    need(p["run"]==47574478237 and p["conclusion"]=="success" and r["same_run_loaded_assembly_pin_verified"] is True and r["exact_prefix_and_base_call_sites"]==0 and len(r["diagnostics"])==2,"slot_prior")
    f=read_json(FULL_PRIOR,128*1024);g=f["g4"];o=g["observed"]
    need(g["run"]==47580993901 and g["conclusion"]=="success" and o["exact_prefix_and_base_call_sites"]==0 and o["classified_rebuilt_sites"]==2,"actual_full_prior")
    return q

def validate_slots(items,original):
    if items is None:
        need(not original,"original_slots_unproved")
        return None
    need(type(items) is list and len(items)==4,"slot_population")
    for j,s in enumerate(items):
        need(type(s) is dict and set(s)=={"Kind","ArgRelation","LiteralClass","ExpectedTypeCategory","ArgumentTypeExact"},"slot_schema")
        k,a,l,t,e=(s[x] for x in ("Kind","ArgRelation","LiteralClass","ExpectedTypeCategory","ArgumentTypeExact"))
        need(all(type(x) is int for x in (k,a,l,t)) and type(e) is bool,"slot_types")
        if j==0:need((k,a,l,t,e)==(0,1,0,0,False),"slot_receiver")
        else:
            need(3<=t<=12 and 1<=k<=6,"slot_category")
            if k==1:need(a in (1,2) and l==0,"slot_argument")
            elif k==6:need(a==l==0 and e is False,"slot_null")
            else:need(a==0 and l in ((1,2) if k in (2,3) else (1,2,3)) and e is False,"slot_literal")
            if original:need(k==1 and a==1 and e is True,"slot_original_forward")
    if not original:need(sum(s["Kind"] in (0,1) for s in items)==2 and sum(s["Kind"]>=2 for s in items)==2,"slot_rebuilt_prior_counts")
    return items

def validate(raw):
    need(type(raw) is dict and set(raw)=={"sites","rows","diagnostics","slots","whole_method_equivalence_verified"},"full_envelope")
    need(raw["sites"]==2 and raw["whole_method_equivalence_verified"] is False,"full_scope")
    old=read_json(FULL_PRIOR,128*1024)["g4"]["observed"]
    reports=raw["rows"];diagnostics=raw["diagnostics"];slots=raw["slots"]
    need(all(type(x) is list and len(x)==2 for x in (reports,diagnostics,slots)),"full_population")
    def ordered(xs):return sorted(xs,key=lambda x:json.dumps(x,sort_keys=True))
    need(ordered([x["original"] for x in diagnostics])==ordered([x["original"] for x in old["diagnostics"]]),"original_prefix_drift")
    need(ordered([x["original"] for x in slots])==ordered([x["original"] for x in old["slots"]]),"original_slots_drift")
    for r,d,s in zip(reports,diagnostics,slots):
        need(type(r) is dict and set(r)==set(old["rows"][0]),"full_row_schema")
        need(all(type(r[k]) is int and r[k]==1 for k in ("rebuilt_type_matches","rebuilt_constructor_shape_candidates","exact_signature_matches")),"unique_signature")
        need(all(type(r[k]) is bool for k in ("unique_rebuilt_method","original_direct_prefix","rebuilt_direct_prefix","argument_order_exact","base_call_and_prefix_exact")),"full_row_types")
        need(r["unique_rebuilt_method"] and r["original_direct_prefix"],"full_original")
        need(type(d) is dict and set(d)==set(old["diagnostics"][0]) and d["declared_base_type_exact"] is True and d["base_call_signature_exact"] is True,"full_diagnostic")
        a=d["original"];b=d["rebuilt"]
        need(type(b) is dict and set(b)==set(a),"full_diagnostic_shape")
        for k,v in a.items():
            need(type(b[k]) is type(v),"full_diagnostic_type")
            if type(v) is int:need(0<=b[k]<=256,"full_diagnostic_range")
            if type(v) is list:need(len(b[k])==len(v) and all(type(x) is int and 0<=x<=256 for x in b[k]),"full_diagnostic_vector")
        need(type(s) is dict and set(s)=={"original","rebuilt"},"full_slot_schema")
        slot_prior.validate_slots(s["original"],True)
        if r["base_call_and_prefix_exact"]:
            need(r["rebuilt_direct_prefix"] and r["argument_order_exact"] and b["StrictDirectPrefix"] is True,"strict_prefix")
            need(slot_prior.validate_slots(s["rebuilt"],True)==s["original"],"strict_slots")
        else:
            # Only the previous bounded mismatch form is publishable; other shapes fail closed.
            if s["rebuilt"] is not None:
                slot_prior.validate_slots(s["rebuilt"],False)
        need(r["rebuilt_direct_prefix"]==b["StrictDirectPrefix"],"direct_prefix_consistency")
    return ordered(reports),ordered(diagnostics),ordered(slots)

def selftest():
    import copy
    from unittest import TestCase
    t=TestCase()
    old=read_json(FULL_PRIOR,128*1024)["g4"]["observed"]
    baseline=dict(sites=2,rows=old["rows"],diagnostics=old["diagnostics"],slots=old["slots"],whole_method_equivalence_verified=False)
    validate(baseline)
    good=copy.deepcopy(baseline)
    # Prior aggregate arrays may be independently sorted; pair by the distinct type category, not names.
    for i in range(2):
        good["rows"][i].update(rebuilt_direct_prefix=True,argument_order_exact=True,base_call_and_prefix_exact=True)
        good["diagnostics"][i]["rebuilt"]=copy.deepcopy(good["diagnostics"][i]["original"])
        good["slots"][i]["rebuilt"]=copy.deepcopy(good["slots"][i]["original"])
    validate(good)
    for mutant in (dict(good,sites=1),dict(good,whole_method_equivalence_verified=True),dict(good,rows=good["rows"][:1])):
        with t.assertRaises(ValueError):validate(mutant)
    for field,value in (("base_call_and_prefix_exact",False),("argument_order_exact",False),("unique_rebuilt_method",False)):
        mutant=copy.deepcopy(good);mutant["rows"][0][field]=value
        with t.assertRaises(ValueError):validate(mutant)
    mutant=copy.deepcopy(good);mutant["slots"][0]["original"][1]["Kind"]=2
    with t.assertRaises(ValueError):validate(mutant)
    print("GT_FULL_INITIALIZER_SCHEMA_CONTROLS_PASS=9")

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
        reports,diagnostics,slots=validate(json.loads(result.stdout))
    finally:
        if pe is not None:pe.close()
        need(fingerprint(dll)==original_pin and fingerprint(compiled)==compiled_pin and fingerprint(p)==source_pin,"comparison_drift")
    need(trial.verify(a.source,a.project,a.stage,a.private,a.backup,a.run,a.outcome)==current,"post_comparison_trial_drift")
    return dict(status="OBSERVED_AUTHENTICATED_FULL_INITIALIZER_FORWARDING_TRIAL",authenticated_sites=2,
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
    print("GT_FULL_INITIALIZER_FORWARDING "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
