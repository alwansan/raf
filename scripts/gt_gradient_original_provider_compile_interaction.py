"""Isolate exact original 21-provider closure vs fixed Unity packages, no source asset or player.
Only count-only metadata and allowlisted compiler codes/categories leave runner.
A same-name match is a candidate, never compiler resolution or causality proof.
"""
import argparse,contextlib,io,json,re
from collections import Counter
from pathlib import Path
from scripts.gt_zip2_payloads import safe,manifest,fingerprint
from scripts.gt_gradient_original_editor_import import closure,copy,NAME
from scripts import gt_gradient_editor_package_baseline as baseline

def need(ok,code):
    if not ok:raise ValueError(code)

def target(handoff):
    safe(handoff);need(0<handoff.stat().st_size<=65536,"handoff_bound")
    h=json.loads(handoff.read_text(encoding="utf8"))
    need(type(h) is dict and set(h)=={"assembly","namespace","root_class","root_field","gradient_fields"},"handoff_schema")
    n=h["assembly"]
    need(type(n) is str and n.endswith(".dll") and NAME.fullmatch(n[:-4]),"assembly")
    return n[:-4]

def index(assemblies,managed,records):
    import dnfile
    out={}
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        for a in sorted(assemblies):
            p=managed/(a+".dll");safe(p)
            pin=records["Raft_Data/Managed/"+p.name][1:]
            need(fingerprint(p)==pin,"metadata_pin")
            pe=dnfile.dnPE(str(p))
            try:
                t=pe.net.mdtables
                need(t.Assembly is not None and len(t.Assembly.rows)==1 and str(t.Assembly.rows[0].Name)==a,"assembly_identity")
                ds=t.TypeDef.rows if t.TypeDef is not None else []
                need(len(ds)<=100000,"typedef_bound")
                for r in ds:
                    if not r.Flags.tdPublic:continue
                    ns,n=str(r.TypeNamespace),str(r.TypeName)
                    need(0<len(n)<=1024 and len(ns)<=1024,"typename_bound")
                    k=(a,ns,n);need(k not in out and len(out)<300000,"unique_public_top_level_type")
                    members=set()
                    for seq in (r.FieldList,r.MethodList):
                        need(len(seq)<=100000,"member_bound")
                        for i in seq:
                            row=i.row
                            if row is None:continue
                            name=str(row.Name);need(0<len(name)<=1024,"member_name_bound")
                            members.add(name)
                            # Property/event accessor names are only name evidence.
                            for prefix in ("get_","set_","add_","remove_"):
                                if name.startswith(prefix) and len(name)>len(prefix):members.add(name[len(prefix):])
                    out[k]=members
            finally:pe.close()
            need(fingerprint(p)==pin,"metadata_pin")
    return out

def collisions(plugins,external):
    p={k[1:] for k in plugins};e={k[1:] for k in external}
    return {"plugin_public_type_rows":len(plugins),"external_original_public_type_rows":len(external),
            "plugin_duplicate_full_names":sum(n>1 for n in Counter(k[1:] for k in plugins).values()),
            "plugin_external_original_full_name_overlap":len(p&e)}

# Parse only bounded exact package diagnostic lines. Never emit raw names.
RX=re.compile(r"^\s*(?P<path>[^\r\n(]{1,512})\((?P<line>[0-9]{1,6}),(?P<col>[0-9]{1,5})\):\s*error\s+CS0117:\s*'(?P<type>[A-Za-z_][A-Za-z0-9_.]{0,511})' does not contain a definition for '(?P<member>[A-Za-z_][A-Za-z0-9_]{0,255})'\s*$",re.M)
def pairs(text):
    out=set()
    for m in RX.finditer(text):
        cat=baseline.classify(m["path"])
        if cat<5:
            out.add((m["type"],m["member"]));need(len(out)<=256,"diagnostic_bound")
    return out

def matches(db,t,m):
    rows=[v for (_,ns,n),v in db.items() if (n if "." not in t else ns+"."+n)==t]
    return 0 if not rows else 1 if len(rows)>1 else 3 if m in rows[0] else 2

CATS=("no_matching_type_name","ambiguous_type_name","unique_type_name_member_not_found","unique_type_name_member_name_found")
def error_matrix(p,e,errors):
    result=[[0]*4 for _ in CATS]
    for t,m in errors:result[matches(p,t,m)][matches(e,t,m)]+=1
    return result

def selftest():
    p={("A","N","T"):{"X"},("B","M","T"):{"Y"},("B","M","U"):set()}
    e={("E","N","T"):{"Y"},("E","M","U"):{"Q"}}
    need(collisions(p,e)=={"plugin_public_type_rows":3,"external_original_public_type_rows":2,"plugin_duplicate_full_names":0,"plugin_external_original_full_name_overlap":2},"fixture")
    need(collisions({**p,("C","N","T"):set()},e)["plugin_duplicate_full_names"]==1,"fixture")
    need(matches(p,"T","X")==1,"fixture")
    need(matches(p,"N.T","X")==3,"fixture")
    need(matches(p,"N.T","Y")==2,"fixture")
    need(matches(p,"Missing","Y")==0,"fixture")
    row="Library/PackageCache/com.unity.ugui@1.0.0/X.cs(1,2): error CS0117: 'N.T' does not contain a definition for 'Y'"
    need(pairs(row)=={("N.T","Y")},"fixture")
    need(pairs(row+"\n"+row)=={("N.T","Y")},"fixture")
    need(not pairs(row.replace("Library/PackageCache/com.unity.ugui@1.0.0/","Assets/")),"fixture")
    need(not pairs(row.replace("CS0117","CS0118")),"fixture")
    need(error_matrix(p,e,pairs(row))[2][3]==1,"fixture")
    need(sum(map(sum,error_matrix(p,e,{("N.T","Y"),("U","Q"),("Missing","X")})))==3,"fixture")
    print("GT_GRADIENT_PROVIDER_INTERACTION_SELFTEST_PASS=12")

def inputs(a):
    for p in (a.manifest,a.managed,a.handoff,a.project,a.private,a.source):safe(p)
    records=manifest(a.manifest)
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        pins,external=closure(target(a.handoff),a.managed,records)
    need(len(pins)==21 and len(external)==33,"historical_closure_population")
    return records,pins,external

def stage(a):
    records,pins,external=inputs(a)
    baseline.stage(a)
    q=json.loads((a.private/"query.json").read_text())
    q["source_free"]=False
    (a.private/"query.json").write_text(json.dumps(q,sort_keys=True),encoding="utf8")
    root=a.project/"Assets/Plugins/GTOriginal"
    for k,pin in sorted(pins.items()):
        copy(a.managed/(k+".dll"),root/(k+".dll"),pin)
    baseline.write(a.private/"provider-state.json",{"run":a.run,"pins":{k:list(v) for k,v in pins.items()},"external":sorted(external)})
    need(len(list((a.project/"Assets").rglob("*.dll")))==21,"plugin_stage")
    print("GT_GRADIENT_ORIGINAL_PROVIDER_CLOSURE_STAGED=21")

def verify(a):
    records,pins,external=inputs(a)
    state=json.loads((a.private/"provider-state.json").read_text())
    need(state=={"run":a.run,"pins":{k:list(v) for k,v in pins.items()},"external":sorted(external)},"closure_replay")
    q=json.loads((a.private/"query.json").read_text());need(q["source_free"] is False and q["run"]==a.run,"query")
    root=a.project/"Assets/Plugins/GTOriginal"
    files=set((a.project/"Assets").rglob("*.dll"));need(files=={root/(k+".dll") for k in pins},"plugin_population")
    for k,pin in pins.items():
        f=root/(k+".dll");safe(f);need(fingerprint(f)==pin,"plugin_changed")
    manifest_expected,asmdef=baseline.literals(a.source)
    states=baseline.input_states(a.project,q["pins"])
    phase=baseline.phase_files(a,manifest_expected,q["pins"])
    guard=a.private/"editor-output-private";result=a.private/"package-smoke-result.txt"
    guarded=guard.is_file() and guard.read_text().strip()==a.run
    ran=result.is_file() and result.read_text().splitlines()==[a.run,"2021.3.45f2"]
    logs=[baseline.log(a.private/n) for n in ("editor.log","editor-stdout.log")]
    need(a.outcome in ("success","failure") and guarded and logs[0]["within_bound"],"editor_attempt")
    # Lock file has nested dependency objects, not manifest strings.
    lockfile=a.project/"Packages/packages-lock.json";safe(lockfile)
    deps={}
    if lockfile.is_file() and 0<lockfile.stat().st_size<=1048576:
        deps=json.loads(lockfile.read_text(),object_pairs_hook=baseline.unique_object).get("dependencies",{})
    versions=[type(deps.get(k)) is dict and deps[k].get("version")==manifest_expected["dependencies"][k] for k in baseline.PACKAGES]
    ext={k for k in external if (a.managed/(k+".dll")).is_file() and "Raft_Data/Managed/"+k+".dll" in records}
    plugins=index(pins,a.managed,records);original_externals=index(ext,a.managed,records)
    need(bool(plugins) and bool(original_externals),"metadata_population")
    errors=set()
    for name,info in zip(("editor.log","editor-stdout.log"),logs):
        if info["within_bound"]:errors.update(pairs((a.private/name).read_text(encoding="utf8",errors="replace")))
    need(len(errors)<=256,"diagnostic_bound")
    matrix=error_matrix(plugins,original_externals,errors)
    result={"scope":"exact_21_original_plugins_fixed_package_compile_only","original_plugins":21,"external_dependencies":33,"original_external_providers_present":len(ext),"original_plugins_rehashed_unchanged":True,"metadata":collisions(plugins,original_externals),"editor_outcome":a.outcome,"guard_verified":guarded,"smoke_executed":ran,"requested_package_versions_exact":versions,"input_pin_states":states,"phase_diagnostics":phase,"editor_log":logs[0],"editor_stdout":logs[1],"distinct_parsed_package_cs0117_name_pairs":len(errors),"type_member_name_categories":list(CATS),"plugin_vs_original_external_candidate_matrix":matrix,"candidate_only":True,"compiler_symbol_resolution_verified":False,"causal_conflict_verified":False,"strict_original_import_admitted":False,"actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}
    need(sum(map(sum,matrix))==len(errors),"matrix_partition")
    baseline.write(a.report,result)
    print("GT_GRADIENT_PROVIDER_INTERACTION_CENSUS "+json.dumps(result,sort_keys=True))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        if a.mode=="stage":stage(a)
        else:verify(a)
    except Exception:
        print("GT_GRADIENT_PROVIDER_INTERACTION_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
