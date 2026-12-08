"""Private same-run A/B/A of a single original plugin's auto-reference metadata.
All 21 DLLs are preserved. Independent clean projects, no asset/player import.
A candidate name match is not symbol binding; response-file evidence is optional.
"""
import argparse,json,re,shutil,tempfile
from pathlib import Path
from scripts import gt_gradient_original_provider_compile_interaction as original
from scripts import gt_gradient_editor_package_baseline as baseline
from scripts.gt_zip2_payloads import safe,fingerprint
from scripts.gt_gradient_original_editor_import import copy
ARMS=("A1","B","A2")
def need(v,code):
    if not v:raise ValueError(code)
def bounded(p,n):
    safe(p);need(p.is_file() and 0<p.stat().st_size<=n,"bounded_file");return p.read_bytes()
def read(p):
    return json.loads(bounded(p,32*1024*1024))
def select(db,errors):
    need(len(errors)==1,"error_pair")
    t,m=next(iter(errors))
    candidates=[k for k,v in db.items() if (k[2] if "." not in t else k[1]+"."+k[2])==t]
    need(len(candidates)==1 and m not in db[candidates[0]],"unique_missing_member_candidate")
    return candidates[0][0]
META=re.compile(rb"(?m)^(  isExplicitlyReferenced: )([01])(\r?)$")
def meta_flag(raw):
    m=list(META.finditer(raw))
    need(len(m)==1 and re.search(rb"(?m)^PluginImporter:\r?$",raw) is not None,"plugin_meta_shape")
    return int(m[0].group(2))
def toggle(raw):
    need(meta_flag(raw)==0,"auto_reference_original")
    changed=META.sub(lambda m:m.group(1)+b"1"+m.group(3),raw)
    need(meta_flag(changed)==1 and len(changed)==len(raw),"one_bit_toggle")
    return changed
def all_errors(private):
    out=set()
    for n in ("editor.log","editor-stdout.log"):
        p=private/n
        if p.is_file() and 0<p.stat().st_size<=32*1024*1024:out.update(original.pairs(bounded(p,32*1024*1024).decode("utf8",errors="replace")))
    return out
def reference_class(text,assembly):
    # Only an exact response argument targeting the package assembly is admitted.
    out=re.findall(r'(?m)^\s*[-/](?:out):"?([^"\r\n]+?)"?\s*$',text)
    if len(out)!=1 or out[0].replace(chr(92),"/").rsplit("/",1)[-1]!="Unity.InputSystem.dll":return None
    refs=re.findall(r'(?m)^\s*[-/](?:r|reference):"?([^"\r\n]+?)"?\s*$',text)
    return int(any(x.replace(chr(92),"/").endswith("/Assets/Plugins/GTOriginal/"+assembly+".dll") or x.replace(chr(92),"/")=="Assets/Plugins/GTOriginal/"+assembly+".dll" for x in refs))
def response_counts(project,assembly):
    roots=(project/"Library/Bee",project/"Temp")
    counts=[0,0];total=0
    for root in roots:
        if not root.is_dir():continue
        for p in root.rglob("*.rsp"):
            total+=1;need(total<=30000,"response_bound")
            if not p.is_file() or not 0<p.stat().st_size<=8*1024*1024:continue
            c=reference_class(bounded(p,8*1024*1024).decode("utf8",errors="replace"),assembly)
            if c is not None:counts[c]+=1
    return counts
def selftest():
    m=b"fileFormatVersion: 2\nPluginImporter:\n  isExplicitlyReferenced: 0\n  validateReferences: 1\n"
    need(meta_flag(m)==0 and meta_flag(toggle(m))==1,"fixture")
    need(toggle(m)==m.replace(b"Referenced: 0",b"Referenced: 1"),"fixture")
    for x in (m+m,m.replace(b": 0",b": 2"),m.replace(b"PluginImporter:",b"Other:")):
        try:meta_flag(x)
        except ValueError:pass
        else:raise ValueError("fixture")
    p={("A","N","T"):{"X"},("B","M","U"):set()}
    need(select(p,{("T","Y")})=="A","fixture")
    need(select(p,{("N.T","Y")})=="A","fixture")
    for e in (set(),{("T","X")},{("V","X")}):
        try:select(p,e)
        except ValueError:pass
        else:raise ValueError("fixture")
    text='-out:"Library/Bee/Unity.InputSystem.dll"\n-r:"Assets/Plugins/GTOriginal/A.dll"\n'
    need(reference_class(text,"A")==1,"fixture")
    need(reference_class(text,"B")==0,"fixture")
    need(reference_class(text.replace("Unity.InputSystem.dll","Other.dll"),"A") is None,"fixture")
    need(reference_class(text.replace("GTOriginal/A.dll","Other/A.dll"),"A")==0,"fixture")
    need(reference_class(text+text,"A") is None,"fixture")
    print("GT_PROVIDER_REFERENCE_ABLATION_SELFTEST_PASS=15")
def stage(a):
    need(a.arm in ARMS,"arm")
    original.stage(a)
    if a.arm=="A1":return
    state=read(a.state/"candidate.json")
    _,pins,_=original.inputs(a)
    need(state["assembly"] in pins and set(state["metas"])==set(pins),"state")
    root=a.project/"Assets/Plugins/GTOriginal"
    for k in sorted(pins):
        src=a.state/"metas"/(k+".dll.meta")
        raw=bounded(src,1048576)
        need(list(fingerprint(src))==state["metas"][k],"meta_pin")
        dst=root/src.name;safe(dst);need(not dst.exists(),"fresh_meta")
        if a.arm=="B" and k==state["assembly"]:
            dst.write_bytes(toggle(raw))
        else:copy(src,dst,fingerprint(src))
    print("GT_PROVIDER_REFERENCE_ABLATION_ARM_STAGED="+a.arm)
def observe(a):
    need(a.arm in ARMS,"arm")
    original.verify(a)
    q=read(a.report)
    records,pins,external=original.inputs(a)
    root=a.project/"Assets/Plugins/GTOriginal"
    errors=all_errors(a.private)
    metas={k:root/(k+".dll.meta") for k in pins}
    need(all(p.is_file() for p in metas.values()),"all_plugin_meta")
    if a.arm=="A1":
        prev=read(a.prior)
        need(prev["run"]==47953050922 and prev["conclusion"]=="success" and q==prev["observed"],"exact_prior_replay")
        k=select(original.index(pins,a.managed,records),errors)
        need(meta_flag(bounded(metas[k],1048576))==0,"original_auto_reference")
        safe(a.state);need(not a.state.exists(),"fresh_state")
        a.state.mkdir(mode=0o700);(a.state/"metas").mkdir(mode=0o700)
        for n,p in metas.items():copy(p,a.state/"metas"/p.name,fingerprint(p))
        state={"assembly":k,"errors":[list(x) for x in sorted(errors)],"metas":{n:list(fingerprint(p)) for n,p in metas.items()}}
        baseline.write(a.state/"candidate.json",state)
    else:
        state=read(a.state/"candidate.json");k=state["assembly"]
        need(k in pins and set(state["metas"])==set(pins),"state")
    pins_equal=0;noncandidate_exact=0
    for n,p in metas.items():
        src=a.state/"metas"/p.name;raw=bounded(src,1048576)
        need(list(fingerprint(src))==state["metas"][n],"saved_meta_pin")
        expected=toggle(raw) if a.arm=="B" and n==k else raw
        actual=bounded(p,1048576)
        pins_equal+=int(actual==expected)
        if n!=k:noncandidate_exact+=int(actual==raw)
    flag=meta_flag(bounded(metas[k],1048576))
    need(flag==int(a.arm=="B") and pins_equal==21 and noncandidate_exact==20,"exact_meta_arm")
    counts=response_counts(a.project,k)
    prior_errors={tuple(x) for x in state["errors"]}
    row={"arm":a.arm,"provider_report":q,"candidate_auto_reference_disabled":bool(flag),"all_21_metadata_expected_exact":True,"other_20_metadata_exact":True,"original_21_dlls_exact":True,"historical_error_pairs_reproduced":len(prior_errors&errors),"distinct_error_pairs":len(errors),"inputsystem_response_reference_counts":counts}
    baseline.write(a.state/("safe-"+a.arm+".json"),row)
    print("GT_PROVIDER_REFERENCE_ABLATION_ARM_OBSERVED="+a.arm)
def final(a):
    rows=[read(a.state/("safe-"+x+".json")) for x in ARMS]
    need([r["arm"] for r in rows]==list(ARMS),"arm_order")
    need(all(r["all_21_metadata_expected_exact"] and r["other_20_metadata_exact"] and r["original_21_dlls_exact"] for r in rows),"exact_inputs")
    need([r["candidate_auto_reference_disabled"] for r in rows]==[False,True,False],"toggle_order")
    q=[r["provider_report"] for r in rows]
    exact_package=all(x["requested_package_versions_exact"]==[True]*3 and x["guard_verified"] and x["original_plugins_rehashed_unchanged"] for x in q)
    outcomes=[x["editor_outcome"] for x in q]
    old_errors=[r["historical_error_pairs_reproduced"] for r in rows]
    smoke=[x["smoke_executed"] for x in q]
    # A2 must also reproduce the exact A1 aggregate; compiler reference counts
    # are separate observational evidence, not required or invented.
    a_replay=q[0]==q[2]
    delta=exact_package and a_replay and outcomes==["failure","success","failure"] and old_errors==[1,0,1] and smoke==[False,True,False] and not any(q[1][n]["compilation_failed"] for n in ("editor_log","editor_stdout"))
    refs=[r["inputsystem_response_reference_counts"] for r in rows]
    response_delta=all(sum(r)>0 for r in refs) and refs[0][0]==0 and refs[0][1]>0 and refs[1][0]>0 and refs[1][1]==0 and refs[2][0]==0 and refs[2][1]>0
    result={"scope":"same_run_single_original_plugin_auto_reference_aba_compile_only","arms":rows,"exact_package_versions_all_arms":exact_package,"a2_exact_a1_aggregate":a_replay,"editor_outcomes":outcomes,"historical_error_pairs":old_errors,"smoke_executed":smoke,"candidate_reference_response_delta_observed":response_delta,"isolated_auto_reference_compile_effect_verified":delta,"compiler_symbol_resolution_verified":False,"strict_original_import_admitted":False,"actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}
    baseline.write(a.report,result)
    print("GT_PROVIDER_REFERENCE_ABLATION_CENSUS "+json.dumps(result,sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","observe","final"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report","prior","state"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");p.add_argument("--arm");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:{"stage":stage,"observe":observe,"final":final}[a.mode](a)
    except Exception:
        print("GT_PROVIDER_REFERENCE_ABLATION_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
