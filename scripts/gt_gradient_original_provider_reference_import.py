"""Apply proven one-bit PluginImporter projection to an isolated actual asset import.
Reacquire the private candidate via exact A1 replay. Preserve DLL/source bytes,
pin all 21 metadata files. No production binding or runtime claims.
"""
import argparse,json,tempfile
from pathlib import Path
from scripts import gt_gradient_original_provider_reference_ablation as aba
from scripts import gt_gradient_editor_package_baseline as baseline
from scripts.gt_zip2_payloads import safe,fingerprint
from scripts.gt_gradient_original_editor_import import copy
def need(ok,code):
    if not ok:raise ValueError(code)
def prior_check(prior,a1):
    q=prior["observed"]
    need(prior["run"]==47954581758 and prior["conclusion"]=="success" and prior["cleanup_pass"] is True,"prior_receipt")
    need(q["isolated_auto_reference_compile_effect_verified"] and q["candidate_reference_response_delta_observed"] and q["a2_exact_a1_aggregate"] and q["editor_outcomes"]==["failure","success","failure"] and q["historical_error_pairs"]==[1,0,1],"prior_causal_delta")
    need(a1==q["arms"][0] and a1["inputsystem_response_reference_counts"]==[0,1],"exact_a1_replay")
def expected_metas(state,root):
    c=aba.read(state/"candidate.json");k=c["assembly"]
    need(k in c["metas"] and len(c["metas"])==21,"candidate")
    out={}
    for n,pin in c["metas"].items():
        need(aba.original.NAME.fullmatch(n),"assembly")
        p=state/"metas"/(n+".dll.meta")
        raw=aba.bounded(p,1048576)
        need(list(fingerprint(p))==pin,"meta_pin")
        out[n]=(root/(n+".dll.meta"),aba.toggle(raw) if n==k else raw)
    return k,out
def stage(a):
    prior_check(aba.read(a.prior),aba.read(a.state/"safe-A1.json"))
    root=a.stage/"Assets/Plugins/GTOriginal"
    s=aba.read(a.private/"stage-state.json")
    need(s["run"]==a.run and s["destination"]==1 and s["plugin_meta_exact"] is False and s["external"]==33 and len(s["managed_pins"])==21,"original_stage")
    k,metas=expected_metas(a.state,root)
    need(set(metas)==set(s["managed_pins"]),"closure_exact")
    need(set(root.glob("*.dll"))=={root/(n+".dll") for n in metas},"dll_population")
    for n,(p,raw) in metas.items():
        safe(p);need(not p.exists(),"fresh_meta")
        dll=root/(n+".dll");need(list(fingerprint(dll))==s["managed_pins"][n],"dll_pin")
        with p.open("xb") as f:f.write(raw)
        rel=p.relative_to(a.stage).as_posix();need(rel not in s["inputs"],"new_meta_pin")
        s["inputs"][rel]=list(fingerprint(p))
    need(aba.meta_flag(aba.bounded(metas[k][0],1048576))==1,"candidate_disabled")
    # Original verifier must authenticate every introduced meta as input.
    p=a.private/"stage-state.json"
    p.write_text(json.dumps(s,sort_keys=True),encoding="utf8")
    baseline.write(a.state/"import-stage-pin.json",{"run":a.run,"stage_state_pin":list(fingerprint(p))})
    print("GT_GRADIENT_REFERENCE_IMPORT_META_STAGED=21")
def verify(a):
    prior_check(aba.read(a.prior),aba.read(a.state/"safe-A1.json"))
    root=a.stage/"Assets/Plugins/GTOriginal"
    k,metas=expected_metas(a.state,root)
    p=a.private/"stage-state.json";s=aba.read(p)
    need(aba.read(a.state/"import-stage-pin.json")=={"run":a.run,"stage_state_pin":list(fingerprint(p))},"stage_state_pin")
    need(set(s["managed_pins"])==set(metas) and len(metas)==21,"closure")
    need(set(root.glob("*.dll"))=={root/(n+".dll") for n in metas} and set(root.glob("*.dll.meta"))=={p for p,_ in metas.values()},"population")
    for n,(p,raw) in metas.items():
        need(aba.bounded(p,1048576)==raw and list(fingerprint(p))==s["inputs"][p.relative_to(a.stage).as_posix()],"meta_exact")
        need(list(fingerprint(root/(n+".dll")))==s["managed_pins"][n],"dll_exact")
    need(aba.meta_flag(aba.bounded(metas[k][0],1048576))==1,"candidate_disabled")
    counts=aba.response_counts(a.stage,k)
    m=baseline.bounded_manifest(a.stage/"Packages/manifest.json")
    expected,_=baseline.literals(a.source)
    delta=baseline.manifest_delta(expected,m)
    lock=a.stage/"Packages/packages-lock.json";deps={}
    if lock.is_file() and 0<lock.stat().st_size<=1048576:
        deps=json.loads(aba.bounded(lock,1048576),object_pairs_hook=baseline.unique_object).get("dependencies",{})
    versions=[type(deps.get(n)) is dict and deps[n].get("version")==expected["dependencies"][n] for n in baseline.PACKAGES]
    q={"scope":"isolated_original_asset_import_proven_auto_reference_meta_projection","prior_causal_compile_effect_replayed":True,"original_dlls_exact":21,"noncandidate_metas_exact":20,"candidate_meta_exact_one_bit_projection":True,"all_21_metadata_inputs_pinned":True,"inputsystem_response_reference_counts":counts,"candidate_reference_absence_observed":counts[0]>0 and counts[1]==0,"requested_package_versions_exact":versions,"manifest_delta":delta,"strict_package_byte_gate_unchanged":True,"production":False,"device":False,"XAPK":False}
    baseline.write(a.report,q);print("GT_GRADIENT_REFERENCE_IMPORT_META_CENSUS "+json.dumps(q,sort_keys=True))
def selftest():
    a={"inputsystem_response_reference_counts":[0,1]}
    p={"run":47954581758,"conclusion":"success","cleanup_pass":True,"observed":{"isolated_auto_reference_compile_effect_verified":True,"candidate_reference_response_delta_observed":True,"a2_exact_a1_aggregate":True,"editor_outcomes":["failure","success","failure"],"historical_error_pairs":[1,0,1],"arms":[a]}}
    prior_check(p,a)
    for v in ({**a,"other":True},{"inputsystem_response_reference_counts":[1,0]}):
        try:prior_check(p,v)
        except ValueError:pass
        else:raise ValueError("fixture")
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);state=root/"state";(state/"metas").mkdir(parents=True)
        raw=b"fileFormatVersion: 2\nPluginImporter:\n  isExplicitlyReferenced: 0\n"
        names=["A"+str(i) for i in range(21)]
        c={"assembly":names[0],"metas":{}}
        for n in names:
            f=state/"metas"/(n+".dll.meta");f.write_bytes(raw);c["metas"][n]=list(fingerprint(f))
        baseline.write(state/"candidate.json",c)
        k,rows=expected_metas(state,root)
        need(k==names[0] and len(rows)==21,"fixture")
        need(rows[k][1]==aba.toggle(raw) and sum(v[1]==raw for v in rows.values())==20,"fixture")
        (state/"metas"/(names[1]+".dll.meta")).write_bytes(raw+b"X")
        try:expected_metas(state,root)
        except ValueError:pass
        else:raise ValueError("fixture")
    print("GT_GRADIENT_REFERENCE_IMPORT_SELFTEST_PASS=6")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("prior","state","stage","private","source","report"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception:
        print("GT_GRADIENT_REFERENCE_IMPORT_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
