"""Authored assembly-name factor: two fresh source arms and two explicit plugin arms."""
import argparse,copy,json,re,unittest
from pathlib import Path
from scripts import gt_gradient_editor_registration_canary as old
from scripts import gt_gradient_editor_explicit_reference_controls as control
from scripts import gt_gradient_editor_package_baseline as baseline
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-target-reimport-actual-47998880244.json")
NAMES=("GTRegistrationCanary","Assembly-CSharp")
ARMS=("normal_source","reserved_source","normal_plugin","reserved_plugin")
need=old.need
def select(arm):
    need(arm in ARMS,"arm")
    return NAMES[int(arm.startswith("reserved"))],("source" if arm.endswith("source") else "explicit")
def history(a):
    old.history(a)
    q=old.read(PRIOR)
    need(q["run"]==47998880244 and q["conclusion"]=="success" and q["cleanup_pass"] and q["independent_aggregate_pass"],"prior")
    o=q["observed"]
    need(o["target_assembly_name_category"]==1 and o["before"]["all"]["nullClasses"]==1230 and o["after"]["all"]["nullClasses"]==1233 and not o["exact_target_monoscript_registration_observed"],"prior_name")
def inputs(p):
    return {x.relative_to(p).as_posix():old.sha(x) for x in (p/"Assets").rglob("*") if x.is_file() and x.suffix in (".cs",".asmdef",".dll",".meta") and (x.suffix!=".meta" or x.name.endswith(".dll.meta"))}
def stage(a):
    history(a);name,phase=select(a.arm);p=a.project.resolve();priv=a.private.resolve();state=a.state.resolve()
    need(not p.exists() and not priv.exists(),"fresh_project")
    if a.arm==ARMS[0]:need(not state.exists(),"fresh_state");state.mkdir(mode=0o700)
    else:need(state.is_dir() and (state/(ARMS[ARMS.index(a.arm)-1]+".json")).is_file(),"previous_arm")
    priv.mkdir(mode=0o700)
    manifest,asmdef=baseline.literals(a.source)
    old.write(p/"Packages/manifest.json",manifest)
    old.put(p/"ProjectSettings/ProjectVersion.txt",("m_EditorVersion: "+old.VERSION+"\n").encode())
    old.write(p/"Assets/Editor/GTGradientDiagnostic.asmdef",asmdef)
    old.put(p/"Assets/Editor/GTGradientPackageSmoke.cs",a.smoke.read_bytes())
    old.source_files(p,"SourceControl",old.SOURCE_CONTROL)
    dll=p/"Assets/Plugins/GTOriginal"/(name+".dll")
    if phase=="source":
        # Exact same class source/path; default compiler target in reserved arm.
        old.put(p/"Assets/Canary/GTRegistrationCanary.cs",old.source(old.CANARY))
        if name==NAMES[0]:old.write(p/"Assets/Canary/GTRegistrationCanary.asmdef",old.runtime_asmdef(name))
        expected=""
    else:
        prior=old.read(state/(a.arm.replace("_plugin","_source")+".json"))
        src=state/(name+".dll");expected=old.sha(src)
        need(prior["registered"] and prior["compiled_sha"]==expected,"source_pin")
        old.put(dll,src.read_bytes());old.put(Path(str(dll)+".meta"),old.metadata("explicit"))
        control.stage_probe(p,name)
    need({x for x in (p/"Assets").rglob("*.dll")}==({dll} if phase=="explicit" else set()),"plugin_population")
    old.write(priv/"query.json",{"run":a.run,"phase":phase,"assembly":name,"sha":expected,"pins":inputs(p)})
    print("GT_ASSEMBLY_NAME_STAGE="+a.arm)
def row_result(r,phase):
    refl=r["loadedCanaryAssemblies"]==r["loadedCanaryExactBytes"]==r["reflectionCanaryTypes"]==r["reflectionScriptableTypes"]==1
    registered=bool(refl and r["canaryTupleReplay"])
    if r["canaryTupleReplay"]:need(refl,"tuple_without_exact_reflection")
    need(r["sourceTupleReplay"],"source_control")
    if phase=="source":need(registered,"source_positive")
    else:need(r["pluginImporterPresent"] and r["pluginEditorCompatible"] and r["pluginAnyPlatform"] and not r["pluginAndroidCompatible"] and not r["pluginNative"] and r["pluginBytesExact"],"plugin_flags")
    return dict(registered=registered,exact_reflection=refl,canaryAll=r["canaryAll"],canaryRepresentations=r["canaryRepresentations"],runtimeIndex=r["runtimeIndex"],editorIndex=r["editorIndex"],source_control_registered=r["sourceTupleReplay"],loaded_counts=[r[k] for k in ("loadedCanaryAssemblies","loadedCanaryExactBytes","reflectionCanaryTypes","reflectionScriptableTypes")])
def observe(a):
    history(a);name,phase=select(a.arm);p=a.project.resolve();priv=a.private.resolve();state=a.state.resolve()
    q=old.read(priv/"query.json")
    need(q["run"]==a.run and q["assembly"]==name and q["phase"]==phase and q["pins"]==inputs(p),"inputs")
    need((priv/"editor-output-private").read_text().strip()==a.run,"guard")
    logs=[baseline.log(priv/n) for n in ("editor.log","editor-stdout.log")]
    need(logs[0]["within_bound"],"editor_log")
    dll=p/"Assets/Plugins/GTOriginal"/(name+".dll")
    if phase=="explicit":
        need(old.sha(dll)==q["sha"]==old.sha(state/(name+".dll")),"plugin_pin")
        old.meta_check(Path(str(dll)+".meta").read_bytes(),"explicit");control.verify_probe(p,name)
    if a.outcome!="success" or any(x["compilation_failed"] for x in logs):
        # Failure is not absence of registration: keep it separately classified.
        need(a.arm=="reserved_plugin","unexpected_editor_failure")
        row=dict(arm=a.arm,phase=phase,editor_completed=False,clean_compile=False,registered=None,exact_reflection=None,
                 compiler_error_lines=max(x["compiler_error_lines"] for x in logs),source_control_registered=None,
                 compiled_sha=q["sha"],plugin_bytes_exact=True)
    else:
        r=old.validate(old.read(priv/"registration-result.json"),a.run,phase)
        if phase=="source":
            src=p/"Library/ScriptAssemblies"/(name+".dll");need(old.sha(src)==r["compiledCanarySha"],"source_compile")
            old.put(state/(name+".dll"),src.read_bytes())
        else:need(r["compiledCanarySha"]==q["sha"],"observed_plugin_pin")
        _,_=baseline.literals(a.source);expected=baseline.literals(a.source)[0]["dependencies"]
        lock=old.read(p/"Packages/packages-lock.json")["dependencies"]
        need(all(type(lock.get(k)) is dict and lock[k].get("version")==expected[k] for k in baseline.PACKAGES),"packages")
        row=dict(arm=a.arm,phase=phase,editor_completed=True,clean_compile=True,compiled_sha=r["compiledCanarySha"],
                 plugin_bytes_exact=(phase=="explicit"),**row_result(r,phase))
    old.write(state/(a.arm+".json"),row)
    print("GT_ASSEMBLY_NAME_ARM "+json.dumps({k:v for k,v in row.items() if k!="compiled_sha"},sort_keys=True))
def aggregate(rows):
    need(len(rows)==4 and [r["arm"] for r in rows]==list(ARMS),"arms")
    for i in (0,1,2):need(rows[i]["editor_completed"] and rows[i]["clean_compile"] and rows[i]["registered"] and rows[i]["exact_reflection"],"positive_controls")
    need(rows[0]["compiled_sha"]==rows[2]["compiled_sha"] and rows[1]["compiled_sha"]==rows[3]["compiled_sha"] and rows[0]["compiled_sha"]!=rows[1]["compiled_sha"],"pair_bytes")
    r=rows[3]
    if not r["editor_completed"]:need(r["registered"] is None and r["exact_reflection"] is None,"failed_unknown");state="reserved_plugin_editor_failure"
    elif not r["exact_reflection"]:state="reserved_plugin_exact_reflection_not_observed"
    elif not r["registered"]:state="reserved_plugin_loaded_but_registration_absent"
    else:state="reserved_plugin_registered"
    return dict(scope="authored_normal_vs_reserved_assembly_name_source_and_explicit_plugin",identical_authored_class_source=True,
        paired_source_to_plugin_compiled_bytes_exact=True,normal_source_positive=True,reserved_source_positive=True,normal_plugin_positive=True,
        reserved_plugin_state=state,arms=[{k:v for k,v in r.items() if k!="compiled_sha"} for r in rows],
        compilation_context_also_differs=True,original_source_acquired=False,actual_original_import_verified=False,
        causal_original_registration_verified=False,production=False,device=False,XAPK=False)
def finish(a):
    history(a);rows=[old.read(a.state/(arm+".json")) for arm in ARMS]
    for i,n in enumerate(NAMES):need(old.sha(a.state/(n+".dll"))==rows[i]["compiled_sha"],"retained_bytes")
    q=aggregate(rows);old.write(a.report,q);print("GT_ASSEMBLY_NAME_CENSUS "+json.dumps(q,sort_keys=True))
class Controls(unittest.TestCase):
    def fixture(self):
        return [dict(arm=a,editor_completed=True,clean_compile=True,registered=True,exact_reflection=True,compiled_sha=("a" if i%2==0 else "b")*64) for i,a in enumerate(ARMS)]
    def test_select(self):
        self.assertEqual([select(a) for a in ARMS],[(NAMES[0],"source"),(NAMES[1],"source"),(NAMES[0],"explicit"),(NAMES[1],"explicit")])
    def test_positive(self):self.assertEqual(aggregate(self.fixture())["reserved_plugin_state"],"reserved_plugin_registered")
    def test_null(self):
        r=self.fixture();r[3]["registered"]=False;self.assertEqual(aggregate(r)["reserved_plugin_state"],"reserved_plugin_loaded_but_registration_absent")
    def test_reflection(self):
        r=self.fixture();r[3].update(registered=False,exact_reflection=False);self.assertEqual(aggregate(r)["reserved_plugin_state"],"reserved_plugin_exact_reflection_not_observed")
    def test_failure(self):
        r=self.fixture();r[3].update(editor_completed=False,clean_compile=False,registered=None,exact_reflection=None);self.assertEqual(aggregate(r)["reserved_plugin_state"],"reserved_plugin_editor_failure")
    def reject(self,i,k,v):
        r=self.fixture();r[i][k]=v
        with self.assertRaises(ValueError):aggregate(r)
    def test_control(self):self.reject(2,"registered",False)
    def test_pin(self):self.reject(3,"compiled_sha","c"*64)
    def test_order(self):self.reject(1,"arm","reserved_plugin")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","observe","finish"))
    p.add_argument("--arm",choices=ARMS);p.add_argument("--run");p.add_argument("--outcome")
    for k in ("source","smoke","prior","project","private","state","report"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ASSEMBLY_NAME_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"observe":observe,"finish":finish}[a.mode](a)
    except Exception as e:
        m=str(e);print("GT_ASSEMBLY_NAME_INCONCLUSIVE="+(m if re.fullmatch(r"[a-z0-9_]{1,80}",m) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
