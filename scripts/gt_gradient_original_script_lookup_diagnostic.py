"""Private, count-only Unity target assembly/MonoScript lookup diagnostic.
Exact historical 21-DLL projection, no serialized asset or player acquisition.
"""
import argparse,json,tempfile,contextlib,io
from pathlib import Path
from scripts import gt_gradient_original_provider_reference_ablation as aba
from scripts import gt_gradient_original_provider_reference_import as proj
from scripts import gt_gradient_editor_package_baseline as baseline
from scripts.gt_zip2_payloads import safe,fingerprint
def need(v,code):
    if not v:raise ValueError(code)
BOOL=("completed","pluginBytesExact","pluginImporterPresent","pluginEditorCompatible","pluginAnyPlatform","pluginAndroidCompatible","pluginNative","mainAssetPresent")
INT=("failureStage","loadedAssemblyCount","closureLoadedNames","targetLoadedAssemblies","targetLoadedBytesExact","targetLoadedLocationsReadable","reflectionTypeMatches","reflectionScriptableMatches","reflectionAbstractMatches","reflectionGenericMatches","reflectionErrors","runtimeIndexState","editorIndexState","representationState","allAssetsState")
ROWS=("allAssets","representations","runtimeIndex","editorIndex")
FIELDS=("objects","monoScripts","nullClasses","getClassErrors","fullNameMatches","assemblyMatches","scriptableMatches","exactByteMatches","validTupleMatches","exactPluginPathMatches")
def validate(q,run):
    need(set(q)==set(BOOL+INT+ROWS+("run","version")) and q["run"]==run and q["version"]=="2021.3.45f2","schema")
    need(all(type(q[k]) is bool for k in BOOL) and all(type(q[k]) is int and 0<=q[k]<=4096 for k in INT),"scalar")
    need(q["completed"]==(q["failureStage"]==0) and q["failureStage"]<=4,"phase")
    need(q["closureLoadedNames"]<=21 and q["targetLoadedAssemblies"]<=q["loadedAssemblyCount"],"assembly_population")
    need(q["targetLoadedBytesExact"]<=q["targetLoadedLocationsReadable"]<=q["targetLoadedAssemblies"] and q["reflectionTypeMatches"]+q["reflectionErrors"]<=q["targetLoadedAssemblies"],"reflection_partition")
    need(all(q[k]<=q["reflectionTypeMatches"] for k in ("reflectionScriptableMatches","reflectionAbstractMatches","reflectionGenericMatches")),"reflection_type")
    for name,flag in zip(ROWS,("allAssetsState","representationState","runtimeIndexState","editorIndexState")):
        r=q[name];need(q[flag]<=2 and set(r)==set(FIELDS) and all(type(n) is int and 0<=n<=200000 for n in r.values()),"script_schema")
        need(r["monoScripts"]<=r["objects"] and r["fullNameMatches"]+r["nullClasses"]+r["getClassErrors"]<=r["monoScripts"] and r["scriptableMatches"]<=r["assemblyMatches"]<=r["fullNameMatches"],"script_partition")
        need(all(r[k]<=r["scriptableMatches"] for k in ("exactByteMatches","validTupleMatches","exactPluginPathMatches")),"script_matches")
        if q[flag]!=1:need(not any(r.values()),"unobserved_script_rows")
    return {k:v for k,v in q.items() if k!="run"}
def query(a):
    records,pins,external=aba.original.inputs(a)
    h=aba.read(a.handoff);name=aba.original.target(a.handoff);ns,cls=h["namespace"],h["root_class"]
    need(name in pins and type(ns) is str and type(cls) is str and len(ns)<=512 and 0<len(cls)<=512,"identity")
    need(all(aba.original.NAME.fullmatch(n) for n in pins),"closure")
    return {"run":a.run,"assembly":name,"fullName":ns+"."+cls if ns else cls,"plugin":"Assets/Plugins/GTOriginal/"+name+".dll","sha":pins[name][1],"closure":sorted(pins)}
def prior(a):
    proj.prior_check(aba.read(a.causal),aba.read(a.state/"safe-A1.json"))
    p=aba.read(a.failed)
    need(p["run"]==47956006965 and p["conclusion"]=="failure" and p["cleanup_pass"] and p["observed"]["editor_failure_stage"]=="script_lookup","prior_failure")
    need(p["observed"]["input_drift"]==0 and p["observed"]["flags"]["originalPluginBytes"] and p["diagnostic"]["editor_log"]["compiler_error_lines"]==0 and p["metadata_observed"]["candidate_reference_absence_observed"],"prior_clean_compile")
def stage(a):
    prior(a)
    a.arm="B";a.prior=a.interaction
    aba.stage(a)
    q=query(a);p=a.private/"lookup-query.json";baseline.write(p,q)
    baseline.write(a.state/"lookup-query-pin.json",{"run":a.run,"pin":list(fingerprint(p))})
    print("GT_GRADIENT_SCRIPT_LOOKUP_QUERY_STAGED")
def verify(a):
    prior(a)
    q=query(a);p=a.private/"lookup-query.json"
    need(aba.read(p)==q and aba.read(a.state/"lookup-query-pin.json")=={"run":a.run,"pin":list(fingerprint(p))},"query_pin")
    a.arm="B";a.prior=a.interaction;final_report=a.report;a.report=a.state/"lookup-provider-report.json"
    aba.observe(a)
    b=aba.read(a.state/"safe-B.json");expected=aba.read(a.causal)["observed"]["arms"][1]
    # Require exact same compiler/provider report and metadata/response delta.
    need(b==expected,"exact_b_replay")
    raw=aba.read(a.private/"lookup-result.json")
    result=validate(raw,a.run)
    need(a.outcome=="success" and raw["completed"] and raw["pluginBytesExact"],"actual_lookup")
    state=aba.read(a.state/"candidate.json")
    out={"scope":"isolated_original_target_assembly_and_monoscript_lookup","original_21_dlls_exact":True,"exact_b_compile_and_meta_replay":True,"candidate_is_target_assembly":state["assembly"]==q["assembly"],"target":result,"actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}
    baseline.write(final_report,out);print("GT_GRADIENT_SCRIPT_LOOKUP_CENSUS "+json.dumps(out,sort_keys=True))
def selftest():
    q={k:False for k in BOOL};q.update({k:0 for k in INT});q.update({k:{x:0 for x in FIELDS} for k in ROWS});q.update(run="test",version="2021.3.45f2",failureStage=1)
    need(validate(q,"test")["failureStage"]==1,"fixture")
    def bad(row):
        try:validate(row,"test")
        except ValueError:return
        raise ValueError("fixture")
    bad(dict(q,run="other"))
    bad(dict(q,completed=True))
    bad(dict(q,closureLoadedNames=22))
    bad(dict(q,targetLoadedBytesExact=1))
    bad(dict(q,reflectionTypeMatches=1))
    bad(dict(q,allAssets={**q["allAssets"],"monoScripts":1}))
    bad(dict(q,allAssets={**q["allAssets"],"objects":1}))
    need(validate(dict(q,allAssetsState=1,allAssets={**q["allAssets"],"objects":1}),"test")["allAssets"]["objects"]==1,"fixture")
    bad(dict(q,allAssetsState=3))
    print("GT_GRADIENT_SCRIPT_LOOKUP_SELFTEST_PASS=10")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report","interaction","causal","failed","state"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception:
        print("GT_GRADIENT_SCRIPT_LOOKUP_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
