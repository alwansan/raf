"""Isolated Editor platform compatibility projection after proven auto-reference fix.
Edit only exact scalar flags on generated private PluginImporter metadata.
No source DLL edits, original asset import or production admission.
"""
import argparse,json,tempfile
from pathlib import Path
import yaml
from yaml.nodes import MappingNode,SequenceNode,ScalarNode
from scripts import gt_gradient_original_script_lookup_diagnostic as lookup
from scripts import gt_gradient_original_provider_reference_ablation as aba
from scripts import gt_gradient_original_provider_reference_import as proj
from scripts import gt_gradient_editor_package_baseline as baseline
from scripts.gt_zip2_payloads import safe,fingerprint
def need(v,code):
    if not v:raise ValueError(code)
def mapping(n):
    need(isinstance(n,MappingNode),"map")
    q={}
    for k,v in n.value:
        need(isinstance(k,ScalarNode) and k.tag=="tag:yaml.org,2002:str" and k.value not in q,"key")
        q[k.value]=v
    return q
def validate_tree(n,seen=None,depth=0):
    if seen is None:seen=set()
    need(depth<=16 and len(seen)<4096 and id(n) not in seen,"tree")
    seen.add(id(n))
    if isinstance(n,MappingNode):
        mapping(n)
        for k,v in n.value:validate_tree(k,seen,depth+1);validate_tree(v,seen,depth+1)
    elif isinstance(n,SequenceNode):
        for v in n.value:validate_tree(v,seen,depth+1)
    else:need(isinstance(n,ScalarNode),"scalar")
def bit(n,text):
    need(isinstance(n,ScalarNode) and n.tag=="tag:yaml.org,2002:int" and n.value in ("0","1"),"bit")
    start,end=n.start_mark.index,n.end_mark.index
    need(end==start+1 and text[start:end]==n.value,"literal_bit")
    return int(n.value),start
def platform_nodes(text):
    doc=yaml.compose(text,Loader=yaml.SafeLoader);validate_tree(doc)
    q=mapping(mapping(doc)["PluginImporter"])
    auto,_=bit(q["isExplicitlyReferenced"],text);need(auto==1,"auto_reference")
    rows=q["platformData"];need(isinstance(rows,SequenceNode) and 1<=len(rows.value)<=64,"platform_rows")
    platforms={}
    for row in rows.value:
        p=mapping(row);need(set(p)=={"first","second"},"row")
        first=mapping(p["first"]);need(len(first)==1,"platform_key")
        k=next(iter(first));need(k not in platforms,"duplicate_platform")
        platforms[k]=mapping(p["second"])
    need("Editor" in platforms and "Any" in platforms,"editor_any_rows")
    editor=platforms["Editor"];anyrow=platforms["Any"]
    e,ei=bit(editor["enabled"],text);a,_=bit(anyrow["enabled"],text)
    settings=mapping(anyrow["settings"])
    exclusion=bit(settings["Exclude Editor"],text) if "Exclude Editor" in settings else None
    need(a==1,"any_platform")
    return e,ei,exclusion
def project(raw):
    need(0<len(raw)<=1048576,"metadata_bound")
    text=raw.decode("utf8");e,ei,ex=platform_nodes(text)
    edits={}
    if e==0:edits[ei]="1"
    if ex is not None and ex[0]==1:edits[ex[1]]="0"
    need(1<=len(edits)<=2,"no_admitted_change")
    changed="".join(edits.get(i,c) for i,c in enumerate(text))
    a,b,ex2=platform_nodes(changed)
    need(a==1 and (ex2 is None or ex2[0]==0),"editor_projection")
    need(len(changed)==len(text) and sum(x!=y for x,y in zip(text,changed))==len(edits),"exact_delta")
    return changed.encode("utf8"),[int(e==0),int(ex is not None and ex[0]==1)]
def historical(a):
    p=aba.read(a.lookup_prior);q=p["observed"];t=q["target"]
    need(p["run"]==47959018491 and p["conclusion"]=="success" and p["cleanup_pass"] and q["candidate_is_target_assembly"] and q["exact_b_compile_and_meta_replay"],"prior")
    need(t["pluginEditorCompatible"] is False and t["pluginAnyPlatform"] is True and t["targetLoadedBytesExact"]==1 and t["reflectionScriptableMatches"]==1 and t["allAssets"]["monoScripts"]==t["allAssets"]["nullClasses"]==1230,"prior_population")
    return q
def expected(a,q):
    root=a.project/"Assets/Plugins/GTOriginal"
    k,metas=proj.expected_metas(a.state,root)
    need(k==q["assembly"] and len(metas)==21,"candidate_target")
    p,raw=metas[k];changed,delta=project(raw);metas[k]=(p,changed)
    return k,metas,delta
def stage(a):
    historical(a)
    lookup.stage(a)
    q=lookup.query(a);k,metas,delta=expected(a,q)
    target=metas[k][0];safe(target)
    before=aba.bounded(target,1048576)
    need(project(before)==(metas[k][1],delta),"exact_baseline_meta")
    target.write_bytes(metas[k][1])
    pins={}
    for n,(p,raw) in metas.items():
        need(aba.bounded(p,1048576)==raw,"stage_meta_exact");pins[n]=list(fingerprint(p))
    baseline.write(a.state/"editor-compatibility-pin.json",{"run":a.run,"meta_pins":pins,"delta":delta})
    print("GT_GRADIENT_EDITOR_COMPATIBILITY_STAGED")
def verify(a):
    prior=historical(a);lookup.prior(a)
    q=lookup.query(a);p=a.private/"lookup-query.json"
    need(aba.read(p)==q and aba.read(a.state/"lookup-query-pin.json")=={"run":a.run,"pin":list(fingerprint(p))},"query_pin")
    k,metas,delta=expected(a,q)
    pins=aba.read(a.state/"editor-compatibility-pin.json")
    need(pins["run"]==a.run and pins["delta"]==delta and set(pins["meta_pins"])==set(metas),"meta_pin_schema")
    for n,(p,raw) in metas.items():
        need(aba.bounded(p,1048576)==raw and list(fingerprint(p))==pins["meta_pins"][n],"post_meta_exact")
    final=a.report;a.report=a.state/"compatibility-provider-report.json"
    aba.original.verify(a);provider=aba.read(a.report)
    refs=aba.response_counts(a.project,k)
    need(provider["original_plugins_rehashed_unchanged"] and provider["requested_package_versions_exact"]==[True]*3 and provider["guard_verified"],"provider")
    result=None
    p=a.private/"lookup-result.json"
    if p.is_file():
        raw=aba.read(p);result=lookup.validate(raw,a.run)
    clean=a.outcome=="success" and provider["smoke_executed"] and not any(provider[n]["compilation_failed"] for n in ("editor_log","editor_stdout"))
    need(not clean or result is not None and result["completed"] and result["pluginBytesExact"],"actual_lookup")
    no_ref=refs[0]>0 and refs[1]==0
    exact_script=False
    if result is not None:
        row=result["allAssets"]
        exact_script=bool(clean and no_ref and result["pluginEditorCompatible"] and result["targetLoadedBytesExact"]==1 and result["reflectionScriptableMatches"]==1 and result["allAssetsState"]==1 and all(row[x]==1 for x in ("fullNameMatches","assemblyMatches","scriptableMatches","exactByteMatches","validTupleMatches","exactPluginPathMatches")))
    out={"scope":"isolated_original_target_editor_compatibility_projection","historical_lookup_replayed_by_pinned_receipt":True,"original_21_dlls_exact":True,"other_20_metadata_exact":True,"editor_flag_delta":delta,"auto_reference_disabled_unchanged":True,"requested_package_versions_exact":provider["requested_package_versions_exact"],"editor_outcome":a.outcome,"clean_compile":bool(clean),"inputsystem_response_reference_counts":refs,"candidate_reference_absence_observed":no_ref,"target":result,"exact_target_monoscript_lookup_observed":exact_script,"causal_editor_compatibility_verified":False,"actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}
    baseline.write(final,out);print("GT_GRADIENT_EDITOR_COMPATIBILITY_CENSUS "+json.dumps(out,sort_keys=True))
FIX=b"fileFormatVersion: 2\nPluginImporter:\n  isExplicitlyReferenced: 1\n  platformData:\n  - first:\n      Any: \n    second:\n      enabled: 1\n      settings:\n        Exclude Editor: 1\n  - first:\n      Editor: Editor\n    second:\n      enabled: 0\n      settings: {}\n"
def selftest():
    raw,d=project(FIX);need(d==[1,1] and len(raw)==len(FIX),"fixture")
    need(raw==FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: 0").replace(b"enabled: 0",b"enabled: 1"),"fixture")
    q,d=project(FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: 0"));need(d==[1,0],"fixture")
    q,d=project(FIX.replace(b"enabled: 0",b"enabled: 1"));need(d==[0,1],"fixture")
    q,d=project(FIX.replace(b"      settings:\n        Exclude Editor: 1",b"      settings: {}"));need(d==[1,0],"fixture")
    bad=(raw,FIX.replace(b"isExplicitlyReferenced: 1",b"isExplicitlyReferenced: 0"),FIX.replace(b"Editor: Editor",b"Android: Android"),FIX.replace(b"enabled: 0",b"enabled: 2"),FIX.replace(b"enabled: 0",b"enabled: 0\n      enabled: 0"),FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: '1'"))
    for v in bad:
        try:project(v)
        except (ValueError,KeyError,yaml.YAMLError):pass
        else:raise ValueError("fixture")
    print("GT_GRADIENT_EDITOR_COMPATIBILITY_SELFTEST_PASS=11")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report","interaction","causal","failed","state","lookup-prior"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception:
        print("GT_GRADIENT_EDITOR_COMPATIBILITY_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
