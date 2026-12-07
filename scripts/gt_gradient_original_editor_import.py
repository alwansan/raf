"""Private diagnostic original Gradient asset import against original managed DLL.
No game/player build. A changed script pointer is projection-only, not proof of
the original export's script redirect. No original asset, value or name is uploaded.
"""
import argparse,contextlib,io,json,re,shutil
from pathlib import Path
from scripts.gt_zip2_payloads import safe,fingerprint,manifest
from scripts.gt_gradient_export_join import report as asset_report,lookup,meta_guid

def need(ok,code):
    if not ok:raise ValueError(code)
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}\Z")
MODULES=("ai","androidjni","animation","assetbundle","audio","cloth","director","imageconversion","imgui","jsonserialize","particlesystem","physics","physics2d","screencapture","terrain","terrainphysics","tilemap","ui","uielements","umbra","unityanalytics","unitywebrequest","unitywebrequestassetbundle","unitywebrequestaudio","unitywebrequesttexture","unitywebrequestwww","vehicles","video","vr","wind","xr")
PACKAGES={"UnityEngine.UI":"com.unity.ugui","Unity.TextMeshPro":"com.unity.textmeshpro","Unity.InputSystem":"com.unity.inputsystem","Unity.InputSystem.ForUI":"com.unity.inputsystem"}
VERSIONS={"com.unity.ugui":"1.0.0","com.unity.textmeshpro":"3.0.6","com.unity.inputsystem":"1.7.0"}
def provided(name):
    return name in PACKAGES or name in ("mscorlib","netstandard","System","Mono.Security","UnityEngine","UnityEditor") or name.startswith(("System.","UnityEditor.")) or name.startswith("UnityEngine.") and name.endswith("Module")

def copy(src,dst,pin):
    safe(src);safe(dst);need(not dst.exists() and fingerprint(src)==tuple(pin),"copy_source")
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    need(fingerprint(dst)==tuple(pin),"copy_destination")
def write(p,q):
    safe(p)
    with p.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True,allow_nan=False)
def closure(target,managed,records):
    import dnfile
    queue=[target];seen=set();pins={};external=set()
    while queue:
        a=queue.pop(0);need(NAME.fullmatch(a) and a!="PlayFab_o","assembly_name")
        if a in seen:continue
        seen.add(a);need(len(seen)<=200,"dependency_bound")
        if a!=target and provided(a):external.add(a);continue
        p=managed/(a+".dll");safe(p);key="Raft_Data/Managed/"+p.name
        need(key in records and p.is_file(),"provider_absent")
        pin=records[key][1:];need(0<pin[0]<=128*1024*1024 and fingerprint(p)==pin,"provider_digest");pins[a]=pin
        pe=dnfile.dnPE(str(p))
        try:
            t=pe.net.mdtables if pe.net else None
            need(t is not None and t.Assembly is not None and len(t.Assembly.rows)==1 and str(t.Assembly.rows[0].Name)==a,"assembly_identity")
            refs=sorted({str(r.Name) for r in t.AssemblyRef.rows}) if t.AssemblyRef else []
            need(len(refs)<=200 and all(NAME.fullmatch(r) for r in refs),"assembly_refs")
            queue.extend(refs)
        finally:pe.close()
    need(sum(v[0] for v in pins.values())<=512*1024*1024,"dependency_bytes")
    return pins,external

def entry(k):
    c,a=k["m_NumColorKeys"],k["m_NumAlphaKeys"]
    need(type(c) is int and type(a) is int and 0<=c<=8 and 0<=a<=8,"key_counts")
    return dict(mode=k["m_Mode"],rgb=[k["key"+str(i)][v] for i in range(c) for v in ("r","g","b")],alpha=[k["key"+str(i)]["a"] for i in range(a)],ct=[k["ctime"+str(i)] for i in range(c)],at=[k["atime"+str(i)] for i in range(a)])

def editor_asmdef():
    # Reflection-only diagnostic: no compile-time dependency on original plugins.
    # They remain intact in Assets/Plugins for actual Unity import and reflection.
    return {"name":"GTGradientDiagnostic","includePlatforms":["Editor"],"autoReferenced":False,"overrideReferences":True,"precompiledReferences":[],"noEngineReferences":False}

def prepare(a):
    for p in (a.capture,a.trace,a.project,a.zip2,a.managed,a.stage,a.private,a.probe):safe(p)
    need(not a.stage.exists() and not a.private.exists(),"stage_exists")
    c=json.loads(a.capture.read_text());t=json.loads(a.trace.read_text());known=manifest(a.zip2)
    proof=asset_report(a.capture,a.trace,a.project,a.zip2)
    need(proof["exact_document"] and proof["exact_script_tuple"] and proof["key_categories"]==[[2,2,2]]*3,"prior_asset")
    n,ap,ae=lookup(t["objects"],c["asset"],114,known)
    sn,sp,se=lookup(t["objects"],c["script"],115,known)
    need(n==sn==1 and ae and ap and sp,"source_tuples")
    h=c["identity"];asm=h["assembly"];need(asm.endswith(".dll") and NAME.fullmatch(asm[:-4]),"assembly")
    target=asm[:-4]
    assets=a.project/"Assets";metas=[];script_metas=[]
    for p in assets.rglob("*.meta"):
        g=meta_guid(p)
        if g==ap[0]:metas.append(p)
        if g==sp[0]:script_metas.append(p)
    need(len(metas)==1 and len(script_metas)==1,"meta_unique")
    am,sm=metas[0],script_metas[0];asset=am.with_suffix("");script=sm.with_suffix("")
    need(asset.suffix==".asset" and script.is_file(),"export_files")
    dest=0
    if script.suffix==".cs" and sp[1:]==(11500000,3) and re.search(rb"(?m)^MonoImporter:",sm.read_bytes()):
        expected=assets/("Plugins" if target=="Assembly-CSharp-firstpass" else "Scripts")/target
        expected=expected.joinpath(*h["namespace"].split(".")) if h["namespace"] else expected
        need(script==expected/(h["root_class"]+".cs"),"source_script_identity")
        dest=1
    elif script.suffix==".dll" and sp[2]==3 and re.search(rb"(?m)^PluginImporter:",sm.read_bytes()):
        need(script.name==asm,"plugin_identity");dest=2
    else:raise ValueError("unsupported_script_destination")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        pins,external=closure(target,a.managed,known)
    a.private.mkdir(mode=0o700);a.stage.mkdir(mode=0o700)
    (a.stage/"Assets/Editor").mkdir(parents=True);(a.stage/"Packages").mkdir();(a.stage/"ProjectSettings").mkdir()
    inputs={}
    for name,pin in sorted(pins.items()):
        rel="Assets/Plugins/GTOriginal/"+name+".dll"
        copy(a.managed/(name+".dll"),a.stage/rel,pin);inputs[rel]=list(pin)
    dllrel="Assets/Plugins/GTOriginal/"+asm
    # Only copy an actual exported PluginImporter meta if the underlying DLL
    # exactly matches the original managed provider. Otherwise let Unity assign
    # the diagnostic plugin GUID and record the projection explicitly.
    plugin_meta_exact=dest==2 and fingerprint(script)==pins[target]
    if plugin_meta_exact:
        copy(sm,a.stage/(dllrel+".meta"),fingerprint(sm));inputs[dllrel+".meta"]=list(fingerprint(sm))
    for name,p in (("source.asset",asset),("source.asset.meta",am)):
        copy(p,a.private/name,fingerprint(p))
    code="Assets/Editor/GradientOriginalImportValidation.cs"
    copy(a.probe,a.stage/code,fingerprint(a.probe));inputs[code]=list(fingerprint(a.probe))
    write(a.stage/"Packages/manifest.json",{"dependencies":{**{("com.unity.modules."+n):"1.0.0" for n in MODULES},**VERSIONS}})
    (a.stage/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    # Named editor assembly avoids a generated gameplay Assembly-CSharp DLL.
    write(a.stage/"Assets/Editor/GTGradientDiagnostic.asmdef",editor_asmdef())
    inputs["Assets/Editor/GTGradientDiagnostic.asmdef"]=list(fingerprint(a.stage/"Assets/Editor/GTGradientDiagnostic.asmdef"))
    q=dict(runId=a.run,plugin=dllrel,pluginSha=pins[target][1],assembly=target,fullName=(h["namespace"]+"." if h["namespace"] else "")+h["root_class"],root=h["root_field"],fields=h["gradient_fields"],entries=[entry(k) for row in c["keys"] for k in row],assetGuid=ap[0],assetId=ap[1],scriptGuid=sp[0],scriptId=sp[1],scriptType=sp[2],assetSha=fingerprint(asset)[1],metaSha=fingerprint(am)[1])
    write(a.private/"query.json",q)
    state=dict(run=a.run,inputs=inputs,managed_pins={k:list(v) for k,v in pins.items()},export_pins={str(p):list(fingerprint(p)) for p in (asset,am,script,sm)},private_pins={k:list(fingerprint(a.private/k)) for k in ("query.json","source.asset","source.asset.meta")},destination=dest,plugin_meta_exact=plugin_meta_exact,external=len(external))
    write(a.private/"stage-state.json",state)
    print("GT_GRADIENT_EDITOR_PREPARED "+json.dumps({"destination_kind":dest,"original_plugin_meta_exact":plugin_meta_exact,"managed_dlls":len(pins),"external_dependencies":len(external),"private_asset_verified":True},sort_keys=True))
# Only fixed categories and compiler diagnostic codes leave the private runner.
# Never print paths, source text, assembly/class names or exception messages.
VERIFY_FAILURES=("none","permission","missing_input","invalid_json","run","export_drift","managed_drift","private_drift","result_bound","result_schema","result_partition","other")
EDITOR_FAILURES=("none","argument_or_guard","plugin_digest","script_lookup","script_tuple","source_digest","projection_pointer","asset_import","asset_identity","root_field","gradient_array","source_recheck","other")
def compiler_locations(text):
    # Only exact authored path, fixed public package category, or other.
    # Never publish arbitrary file names, source, type names or diagnostic text.
    rows=set();counts=[0,0,0]
    rx=re.compile(r"^\s*(?P<path>[^\r\n(]{1,512})\((?P<line>[0-9]{1,6}),(?P<col>[0-9]{1,5})\):\s*error\s+(?P<code>CS[0-9]{4})\b",re.M)
    for m in rx.finditer(text):
        path=m["path"].replace("\\","/").strip()
        if path in ("Assets/Editor/GradientOriginalImportValidation.cs","/github/workspace/gt-gradient-editor-project/Assets/Editor/GradientOriginalImportValidation.cs"):
            counts[0]+=1
            if 1<=int(m["line"])<=1024 and 1<=int(m["col"])<=1024:
                rows.add((m["code"],int(m["line"]),int(m["col"])))
        elif path.startswith(("Packages/","Library/PackageCache/","/github/workspace/gt-gradient-editor-project/Library/PackageCache/","/github/workspace/gt-gradient-editor-project/Packages/")):
            counts[1]+=1
        else:counts[2]+=1
    return {"authored_locations":[list(x) for x in sorted(rows)[:64]],"location_categories":["authored_probe","package","other"],"location_counts":[min(n,100000) for n in counts]}

def diagnostic_log(path):
    safe(path)
    if not path.is_file():return {"present":False,"within_bound":False,"compiler_codes":[],"compiler_error_lines":0,"method_missing":False,"compilation_failed":False,"assembly_load_failure":False,**compiler_locations("")}
    if not 0<path.stat().st_size<=32*1024*1024:return {"present":True,"within_bound":False,"compiler_codes":[],"compiler_error_lines":0,"method_missing":False,"compilation_failed":False,"assembly_load_failure":False,**compiler_locations("")}
    text=path.read_text(encoding="utf-8",errors="replace")
    codes=re.findall(r"\berror\s+(CS[0-9]{4})\b",text)
    return {**compiler_locations(text),"present":True,"within_bound":True,"compiler_codes":sorted(set(codes))[:64],"compiler_error_lines":min(len(codes),100000),"method_missing":bool(re.search(r"(?:executeMethod.*(?:not found|could not be found)|(?:class|method).*could not be found)",text,re.I)),"compilation_failed":bool(codes or "Scripts have compiler errors" in text or "Compilation failed" in text),"assembly_load_failure":bool(re.search(r"(?:could not load file or assembly|assembly.*(?:failed to load|could not be loaded)|will not be loaded due to errors)",text,re.I))}
def failure_category(e):
    if isinstance(e,PermissionError):return "permission"
    if isinstance(e,FileNotFoundError):return "missing_input"
    if isinstance(e,json.JSONDecodeError):return "invalid_json"
    if type(e) is ValueError and len(e.args)==1 and e.args[0] in VERIFY_FAILURES:return e.args[0]
    return "other"
def diagnostic(a):
    failure="none";result=None
    try:
        result=verify(a)
    except Exception as e:
        failure=failure_category(e)
    info={"scope":"bounded_editor_failure_diagnostic_no_private_payload","verification_failure":failure,"editor_outcome":a.outcome if a.outcome in ("success","failure","cancelled","skipped") else "unknown","editor_log":diagnostic_log(a.private/"editor.log"),"editor_stdout":diagnostic_log(a.private/"editor-stdout.log"),"private_stage_marker_present":(a.private/"editor-output-private").is_file(),"editor_result_file_present":(a.private/"gradient-editor-result.json").is_file(),"verification_report_present":result is not None,"production":False,"device":False,"XAPK":False}
    write(a.diagnostic,info)
    print("GT_GRADIENT_EDITOR_FAILURE_DIAGNOSTIC "+json.dumps(info,sort_keys=True))
    return 0 if failure=="none" and result and result["active_gradient_import_verified"] else 2
FLAGS=("guardVerified","originalPluginBytes","scriptClassExact","scriptTupleKnown","originalPointerUnchanged","projectionPointerChanged","assetMetaExact","assetGuidExact","assetLocalIdExact","assetClassExact","assetScriptExact","sourcePrivateUnchanged","completed")
COUNTS=("arrays","gradients","colorCountExact","alphaCountExact","modeExact","colorValuesExact","alphaValuesExact","colorTimesQuantizedExact","alphaTimesQuantizedExact")
def verify(a):
    s=json.loads((a.private/"stage-state.json").read_text());need(s["run"]==a.run,"run")
    need(all(fingerprint(Path(p))==tuple(pin) for p,pin in s["export_pins"].items()),"export_drift")
    need(all(fingerprint(a.managed/(k+".dll"))==tuple(pin) for k,pin in s["managed_pins"].items()),"managed_drift")
    need(all(fingerprint(a.private/k)==tuple(pin) for k,pin in s["private_pins"].items()),"private_drift")
    drift=sum(not (a.stage/p).is_file() or fingerprint(a.stage/p)!=tuple(pin) for p,pin in s["inputs"].items())
    marker=a.private/"editor-output-private";guard_ok=marker.is_file() and marker.read_text().strip()==a.run
    p=a.private/"gradient-editor-result.json";r=None
    if p.is_file():
        need(p.stat().st_size<=16384,"result_bound");r=json.loads(p.read_text())
        need(set(r)=={"runId","unityVersion","failureStage",*FLAGS,*COUNTS} and r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and type(r["failureStage"]) is int and 0<=r["failureStage"]<len(EDITOR_FAILURES),"result_schema")
        need(all(type(r[k]) is bool for k in FLAGS) and all(type(r[k]) is int and 0<=r[k]<=9 for k in COUNTS),"result_schema")
        need(not (r["originalPointerUnchanged"] and r["projectionPointerChanged"]) and r["arrays"]<=3 and all(r[k]<=r["gradients"] for k in COUNTS[2:]),"result_partition")
    flags={k:r[k] if r else False for k in FLAGS};counts={k:r[k] if r else 0 for k in COUNTS}
    required=[k for k in FLAGS if k not in ("originalPointerUnchanged","projectionPointerChanged")]
    exact=bool(r is not None and r["failureStage"]==0 and a.outcome=="success" and guard_ok and drift==0 and all(flags[k] for k in required) and (flags["originalPointerUnchanged"] or flags["projectionPointerChanged"]) and counts["arrays"]==3 and all(counts[k]==9 for k in COUNTS[1:]))
    q={"editor_failure_stage":EDITOR_FAILURES[r["failureStage"]] if r else "other","editor_outcome":a.outcome,"editor_guard":guard_ok,"editor_result_present":r is not None,"flags":flags,"counts":counts,"destination_kind":s["destination"],"original_plugin_meta_exact":s["plugin_meta_exact"],"managed_dlls_rehashed":len(s["managed_pins"]),"external_dependencies":s["external"],"input_drift":drift,"original_export_unchanged":True,"original_private_unchanged":True,"active_gradient_import_verified":exact,"unchanged_export_script_binding_verified":exact and flags["originalPointerUnchanged"],"diagnostic_remap_only":exact and flags["projectionPointerChanged"],"full_scene_import_verified":False,"runtime_reachability_verified":False,"production":False,"device":False,"XAPK":False}
    write(a.report,q);print("GT_GRADIENT_EDITOR_IMPORT_CENSUS "+json.dumps(q,sort_keys=True));return q
def selftest():
    k={"m_NumColorKeys":1,"m_NumAlphaKeys":1,"m_Mode":0,"key0":{"r":.1,"g":.2,"b":.3,"a":.4},"ctime0":0,"atime0":65535}
    need(entry(k)=={"mode":0,"rgb":[.1,.2,.3],"alpha":[.4],"ct":[0],"at":[65535]},"fixture")
    need(provided("UnityEngine.CoreModule") and provided("Unity.TextMeshPro") and not provided("Assembly-CSharp"),"fixture")
    need(NAME.fullmatch("Assembly-CSharp") is not None and NAME.fullmatch("../bad") is None,"fixture")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"editor.log"
        need(not diagnostic_log(f)["present"],"fixture")
        f.write_text("PrivateName.cs(1,2): error CS0246: PrivateSecret\nerror CS0246: another\nerror CS0103: other\n")
        d=diagnostic_log(f);need(d["compiler_codes"]==["CS0103","CS0246"] and d["compiler_error_lines"]==3 and d["compilation_failed"] and "PrivateSecret" not in json.dumps(d),"fixture")
        need(failure_category(PermissionError("private"))=="permission" and failure_category(ValueError("export_drift"))=="export_drift" and failure_category(ValueError("private text"))=="other","fixture")
        f.write_text("Could not load file or assembly PrivateName")
        need(diagnostic_log(f)["assembly_load_failure"] and not diagnostic_log(f)["compiler_codes"],"fixture")
        f.write_text("executeMethod class could not be found")
        need(diagnostic_log(f)["method_missing"],"fixture")
        a=compiler_locations("Assets/Editor/GradientOriginalImportValidation.cs(35,9): error CS0117: private\nLibrary/PackageCache/hidden/Hidden.cs(9,1): error CS0117: private\nAssets/Other.cs(2,1): error CS0117: private\n")
        need(a["authored_locations"]==[["CS0117",35,9]] and a["location_counts"]==[1,1,1] and "Hidden" not in json.dumps(a),"fixture")
        need(compiler_locations("Assets/Secret/GradientOriginalImportValidation.cs(35,9): error CS0117: private")["authored_locations"]==[],"fixture")
        need(compiler_locations("Assets/Editor/GradientOriginalImportValidation.cs(100000,9): error CS0117: private")["authored_locations"]==[],"fixture")
        need(editor_asmdef()["overrideReferences"] is True and editor_asmdef()["precompiledReferences"]==[] and editor_asmdef()["noEngineReferences"] is False,"fixture")
    print("GT_GRADIENT_EDITOR_SELFTEST_PASS=12")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--verify",action="store_true")
    for k in ("capture","trace","project","zip2","managed","stage","private","probe","report","diagnostic"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    if a.verify:
        if a.diagnostic is not None:raise SystemExit(diagnostic(a))
        verify(a)
    else:prepare(a)
if __name__=="__main__":main()
