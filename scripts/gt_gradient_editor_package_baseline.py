"""Source-free Unity package baseline: exact previous manifest, no original DLLs."""
import argparse,ast,hashlib,json,re,shutil,tempfile
from pathlib import Path
PACKAGES=("com.unity.ugui","com.unity.textmeshpro","com.unity.inputsystem")
CATS=PACKAGES+("builtin_module","other_package","authored_probe","other")
INPUTS=("Packages/manifest.json","Assets/Editor/GTGradientDiagnostic.asmdef","ProjectSettings/ProjectVersion.txt","Assets/Editor/GradientOriginalImportValidation.cs","Assets/Editor/GTGradientPackageSmoke.cs")
PIN_NAMES=("manifest","editor_asmdef","project_version","authored_probe","authored_smoke")
def need(v,code):
    if not v:raise ValueError(code)
def write(p,q):
    with p.open("x",encoding="utf8") as f:json.dump(q,f,sort_keys=True)
def literals(p):
    tree=ast.parse(p.read_text(encoding="utf8"))
    vals={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ("MODULES","VERSIONS"):
            k=n.targets[0].id;need(k not in vals,"literal_unique");vals[k]=ast.literal_eval(n.value)
        if isinstance(n,ast.FunctionDef) and n.name=="editor_asmdef":
            returns=[x for x in n.body if isinstance(x,ast.Return)]
            need(len(returns)==1 and "asmdef" not in vals,"asmdef_literal");vals["asmdef"]=ast.literal_eval(returns[0].value)
    need(set(vals)=={"MODULES","VERSIONS","asmdef"},"literal_population")
    mods=vals["MODULES"];vers=vals["VERSIONS"]
    need(type(mods) is tuple and 1<=len(mods)<=64 and len(set(mods))==len(mods) and all(re.fullmatch(r"[a-z0-9]+",v) for v in mods),"modules")
    need(set(vers)==set(PACKAGES) and all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v) for v in vers.values()),"packages")
    need(vals["asmdef"]=={"name":"GTGradientDiagnostic","includePlatforms":["Editor"],"autoReferenced":False,"overrideReferences":True,"precompiledReferences":[],"noEngineReferences":False},"asmdef")
    return {"dependencies":{**{"com.unity.modules."+n:"1.0.0" for n in mods},**vers}},vals["asmdef"]
def classify(path):
    path=path.strip().replace(chr(92),"/")
    prefix="/github/workspace/gt-gradient-editor-project/"
    if path.startswith(prefix):path=path[len(prefix):]
    if path in ("Assets/Editor/GradientOriginalImportValidation.cs","Assets/Editor/GTGradientPackageSmoke.cs"):return 5
    for p in ("Library/PackageCache/","Packages/"):
        if path.startswith(p):
            pkg=path[len(p):].split("/",1)[0].split("@",1)[0]
            if pkg in PACKAGES:return PACKAGES.index(pkg)
            if re.fullmatch(r"com\.unity\.modules\.[a-z0-9]+",pkg):return 3
            return 4
    return 6
def parse(text):
    rows=set();counts=[0]*len(CATS)
    rx=re.compile(r"^\s*(?P<path>[^\r\n(]{1,512})\((?P<line>[0-9]{1,6}),(?P<col>[0-9]{1,5})\):\s*error\s+(?P<code>CS[0-9]{4})\b",re.M)
    for m in rx.finditer(text):
        cat=classify(m["path"]);counts[cat]+=1
        if cat<3 and 1<=int(m["line"])<=100000 and 1<=int(m["col"])<=10000:
            rows.add((CATS[cat],m["code"],int(m["line"]),int(m["col"])))
    codes=re.findall(r"\berror\s+(CS[0-9]{4})\b",text)
    return {"compiler_codes":sorted(set(codes))[:64],"compiler_error_lines":min(len(codes),100000),"location_categories":list(CATS),"location_counts":[min(v,100000) for v in counts],"allowlisted_package_locations":[list(x) for x in sorted(rows)[:64]],"compilation_failed":bool(codes or "Scripts have compiler errors" in text or "Compilation failed" in text)}
def log(p):
    if not p.is_file():return dict(present=False,within_bound=False,**parse(""))
    if not 0<p.stat().st_size<=32*1024*1024:return dict(present=True,within_bound=False,**parse(""))
    return dict(present=True,within_bound=True,**parse(p.read_text(encoding="utf8",errors="replace")))
def pin(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def input_states(project,pins):
    need(type(pins) is dict and set(pins)==set(INPUTS) and all(type(v) is str and re.fullmatch(r"[0-9a-f]{64}",v) for v in pins.values()),"pin_schema")
    return [2 if not (project/f).is_file() else int(pin(project/f)!=pins[f]) for f in INPUTS]
def json_matches(path,expected):
    try:
        return path.is_file() and path.stat().st_size<=1024*1024 and json.loads(path.read_text(encoding="utf8"))==expected
    except (OSError,UnicodeError,ValueError):
        return False
def version_matches(path):
    try:
        if not path.is_file() or path.stat().st_size>4096:return False
        return [s for s in path.read_text(encoding="utf8").splitlines() if s.startswith("m_EditorVersion:")]==["m_EditorVersion: 2021.3.45f2"]
    except (OSError,UnicodeError):
        return False
def semantic_checks(project,manifest,asmdef,states):
    # Diagnostic only: the original exact-byte admission gate remains unchanged.
    return [json_matches(project/INPUTS[0],manifest),json_matches(project/INPUTS[1],asmdef),version_matches(project/INPUTS[2]),states[3]==0,states[4]==0]
def unique_object(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate_json_key")
        out[k]=v
    return out
def bounded_manifest(path):
    try:
        if not path.is_file() or not 0<path.stat().st_size<=1024*1024:return None
        m=json.loads(path.read_text(encoding="utf8"),object_pairs_hook=unique_object)
        if type(m) is not dict or len(m)>64:return None
        d=m.get("dependencies")
        if type(d) is not dict or len(d)>256:return None
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}",k) and type(v) is str and 0<len(v)<=1024 for k,v in d.items()):return None
        return m
    except (OSError,UnicodeError,ValueError):return None
def manifest_delta(expected,actual):
    # Only count and allowlisted state output: never publish arbitrary package names or values.
    if actual is None:return {"valid":False,"requested_package_states":[3]*3,"requested_module_counts":[0]*3,"added_dependency_counts":[0]*2,"extra_top_level_keys":0}
    a=expected["dependencies"];b=actual["dependencies"]
    state=lambda k:2 if k not in b else int(a[k]!=b[k])
    modules=[k for k in a if k.startswith("com.unity.modules.")]
    extras=set(b)-set(a)
    return {"valid":True,"requested_package_states":[state(k) for k in PACKAGES],"requested_module_counts":[sum(state(k)==i for k in modules) for i in range(3)],"added_dependency_counts":[sum(k.startswith("com.unity.modules.") for k in extras),sum(not k.startswith("com.unity.modules.") for k in extras)],"extra_top_level_keys":len(set(actual)-set(expected))}
def phase_files(a,manifest,pins):
    pre=a.private/"pre-editor"
    paths=[(pre/"manifest.json",pre/"ProjectVersion.txt"),(a.project/INPUTS[0],a.project/INPUTS[2])]
    # Compare both observations against the original staged inputs and report only safe aggregates.
    def state(p,f):
        if not p.is_file():return 2
        if not 0<p.stat().st_size<=1024*1024:return 3
        return int(pin(p)!=pins[f])
    return {"phase_names":["before_target_editor","after_target_editor"],"byte_states":[[state(m,INPUTS[0]),state(v,INPUTS[2])] for m,v in paths],"manifest_deltas":[manifest_delta(manifest,bounded_manifest(m)) for m,v in paths],"version_line_exact":[version_matches(v) for m,v in paths]}
def stage(a):
    manifest,asmdef=literals(a.source)
    need(not a.project.exists() and not a.private.exists(),"fresh")
    (a.project/"Assets/Editor").mkdir(parents=True);(a.project/"Packages").mkdir();(a.project/"ProjectSettings").mkdir()
    a.private.mkdir(mode=0o700)
    write(a.project/"Packages/manifest.json",manifest)
    write(a.project/"Assets/Editor/GTGradientDiagnostic.asmdef",asmdef)
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    for p in (a.probe,a.smoke):shutil.copyfile(p,a.project/"Assets/Editor"/p.name)
    need((a.probe.name,a.smoke.name)==("GradientOriginalImportValidation.cs","GTGradientPackageSmoke.cs"),"authored_input_names")
    files=INPUTS
    write(a.private/"query.json",{"source_free":True,"run":a.run,"pins":{f:pin(a.project/f) for f in files}})
    need(not list((a.project/"Assets").rglob("*.dll")),"no_game_plugins")
    print("GT_GRADIENT_PACKAGE_BASELINE_PREPARED=true")
def verify(a):
    manifest,asmdef=literals(a.source)
    q=json.loads((a.private/"query.json").read_text())
    need(q["source_free"] is True and q["run"]==a.run and len(q["pins"])==5,"query")
    states=input_states(a.project,q["pins"])
    drift=sum(x!=0 for x in states)
    semantics=semantic_checks(a.project,manifest,asmdef,states)
    phases=phase_files(a,manifest,q["pins"])
    guard=a.private/"editor-output-private";result=a.private/"package-smoke-result.txt"
    guarded=guard.is_file() and guard.read_text().strip()==a.run
    ran=result.is_file() and result.read_text().splitlines()==[a.run,"2021.3.45f2"]
    logs=[log(a.private/n) for n in ("editor.log","editor-stdout.log")]
    no_game_plugins=not any((a.project/"Assets").rglob("*.dll"))
    lock=a.project/"Packages/packages-lock.json";deps={}
    if lock.is_file() and lock.stat().st_size<=1024*1024:deps=json.loads(lock.read_text()).get("dependencies",{})
    package_versions=[type(deps.get(k)) is dict and deps[k].get("version")==manifest["dependencies"][k] for k in PACKAGES]
    exact=bool(a.outcome=="success" and guarded and ran and no_game_plugins and drift==0 and all(package_versions) and logs[0]["within_bound"] and all(not x["compilation_failed"] for x in logs))
    report={"scope":"source_free_exact_prior_package_manifest_and_authored_probe","source_free":True,"original_game_plugins_absent":no_game_plugins,"input_drift":drift,"input_pin_names":list(PIN_NAMES),"input_pin_states":states,"input_semantic_checks":semantics,"phase_diagnostics":phases,"editor_outcome":a.outcome,"guard_verified":guarded,"smoke_executed":ran,"package_names":list(PACKAGES),"requested_package_versions_exact":package_versions,"editor_log":logs[0],"editor_stdout":logs[1],"package_baseline_pass":exact,"actual_original_import_verified":False,"production":False,"device":False,"XAPK":False}
    write(a.report,report);print("GT_GRADIENT_PACKAGE_BASELINE_CENSUS "+json.dumps(report,sort_keys=True))
    return 0 if exact else 2
def selftest(a):
    m,x=literals(a.source)
    need(set(PACKAGES)<=set(m["dependencies"]) and x["overrideReferences"] and not x["precompiledReferences"],"fixture")
    cases=[("Library/PackageCache/com.unity.inputsystem@1.7.0/Foo.cs",2),("Packages/com.unity.textmeshpro/F.cs",1),("/github/workspace/gt-gradient-editor-project/Library/PackageCache/com.unity.ugui@1.0.0/F.cs",0),("Packages/com.unity.modules.physics/F.cs",3),("Packages/private/F.cs",4),("Assets/Editor/GradientOriginalImportValidation.cs",5),("Assets/Private.cs",6),("Packages/com.unity.inputsystem.evil/F.cs",4)]
    for p,i in cases:need(classify(p)==i,"fixture")
    text="Library/PackageCache/com.unity.inputsystem@1.7.0/Secret.cs(31,2): error CS0117: Hidden\nPackages/private/Secret.cs(3,4): error CS0246: Hidden\n"
    z=parse(text);need(z["compiler_codes"]==["CS0117","CS0246"] and z["allowlisted_package_locations"]==[["com.unity.inputsystem","CS0117",31,2]] and z["location_counts"]==[0,0,1,0,1,0,0] and "Hidden" not in json.dumps(z) and "Secret" not in json.dumps(z),"fixture")
    with tempfile.TemporaryDirectory() as t:need(not log(Path(t)/"missing")["present"],"fixture")
    need(not parse("")["compilation_failed"],"fixture")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)
        for f,content in zip(INPUTS,(json.dumps(m),json.dumps(x),"m_EditorVersion: 2021.3.45f2\n","probe","smoke")):
            (p/f).parent.mkdir(parents=True,exist_ok=True)
            (p/f).write_text(content,encoding="utf8")
        pins={f:pin(p/f) for f in INPUTS}
        z=input_states(p,pins)
        need(z==[0,0,0,0,0] and semantic_checks(p,m,x,z)==[True]*5,"pin_exact_fixture")
        (p/INPUTS[0]).write_text(json.dumps(m,indent=2),encoding="utf8")
        (p/INPUTS[2]).write_text("m_EditorVersion: 2021.3.45f2\nm_EditorVersionWithRevision: authored-control\n",encoding="utf8")
        z=input_states(p,pins)
        need(z==[1,0,1,0,0] and semantic_checks(p,m,x,z)==[True]*5,"pin_diagnostic_only_fixture")
        (p/INPUTS[1]).write_text("{}",encoding="utf8")
        (p/INPUTS[3]).unlink()
        z=input_states(p,pins)
        need(z==[1,1,1,2,0] and semantic_checks(p,m,x,z)==[True,False,True,False,True],"pin_changed_missing_fixture")
        try:input_states(p,{**pins,"unexpected":"0"*64})
        except ValueError as e:need(str(e)=="pin_schema","pin_rejection_fixture")
        else:raise ValueError("pin_rejection_fixture")
    q=manifest_delta(m,m)
    need(q["valid"] and q["requested_package_states"]==[0,0,0] and sum(q["requested_module_counts"])==len(m["dependencies"])-3 and q["added_dependency_counts"]==[0,0],"phase_exact_fixture")
    altered=json.loads(json.dumps(m));altered["dependencies"][PACKAGES[0]]="9.9.9";del altered["dependencies"][PACKAGES[1]]
    module=next(k for k in m["dependencies"] if k.startswith("com.unity.modules."));del altered["dependencies"][module]
    altered["dependencies"]["com.unity.modules.gtcontrol"]="1.0.0";altered["dependencies"]["com.example.gtcontrol"]="private-value";altered["other"]=True
    q=manifest_delta(m,altered)
    need(q["requested_package_states"]==[1,2,0] and q["requested_module_counts"][2]==1 and q["added_dependency_counts"]==[1,1] and q["extra_top_level_keys"]==1 and "private-value" not in json.dumps(q) and "gtcontrol" not in json.dumps(q),"phase_delta_fixture")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"m.json";p.write_text('{"dependencies":{"a":"1","a":"2"}}',encoding="utf8");need(bounded_manifest(p) is None,"duplicate_key_fixture")
        p.write_text('{"dependencies":{"a":42}}',encoding="utf8");need(bounded_manifest(p) is None,"invalid_dependency_fixture")
        p.write_text(json.dumps(m),encoding="utf8");need(bounded_manifest(p)==m,"bounded_manifest_fixture")
    need(manifest_delta(m,None)["requested_package_states"]==[3]*3 and not manifest_delta(m,None)["valid"],"missing_phase_fixture")
    print("GT_GRADIENT_PACKAGE_BASELINE_SELFTEST_PASS=22")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","report"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":selftest(a)
    elif a.mode=="stage":stage(a)
    else:raise SystemExit(verify(a))
if __name__=="__main__":main()
