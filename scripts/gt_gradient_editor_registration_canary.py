"""Authored-only Unity 2021.3 importer registration experiment.

Three fresh projects: source baseline, byte-identical authored DLL with
automatic reference disabled, same DLL with automatic reference enabled.
Both DLL arms include the same isolated explicit-reference marker. No
original resources, type substitution, serialized object creation or player.
"""
import argparse
import hashlib
import json
import re
import shutil
import unittest
from pathlib import Path
from scripts import gt_gradient_editor_explicit_reference_controls as control
from scripts import gt_gradient_editor_package_baseline as baseline

PHASES=("source","explicit","automatic")
CANARY="GTRegistrationCanary"
SOURCE_CONTROL="GTRegistrationSourceControl"
PLUGIN="Assets/Plugins/GTOriginal/"+CANARY+".dll"
GUID="b7cf66f7922247f4b10963009e3b7f21"
VERSION="2021.3.45f2"
SHA=re.compile(r"[0-9a-f]{64}")
FIELDS=("objects","monoScripts","nullClasses","getClassErrors","exactTypes","scriptableTypes","exactBytes","validTuples","pathMatches")
GROUPS=("canaryAll","canaryRepresentations","runtimeIndex","editorIndex","sourceControl")
STATES=("canaryAllState","canaryRepresentationsState","runtimeIndexState","editorIndexState","sourceControlState")
BOOL=("completed","pluginImporterPresent","pluginEditorCompatible","pluginAnyPlatform","pluginAndroidCompatible",
      "pluginNative","pluginBytesExact","canaryTupleReplay","sourceTupleReplay")
COUNT=("failureStage","loadedCanaryAssemblies","loadedCanaryExactBytes","reflectionCanaryTypes","reflectionScriptableTypes")
STR=("run","phase","version","compiledCanarySha","canaryTupleFingerprint")
def need(v,why):
    if not v:raise ValueError(why)
def read(p,limit=1048576):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"file_bound")
    return json.loads(p.read_text(),object_pairs_hook=baseline.unique_object)
def write(p,q):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x",encoding="utf8") as f:json.dump(q,f,sort_keys=True)
def sha(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=16*1024*1024,"hash_bound")
    return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:f.write(data)
def source(name):
    need(name in (CANARY,SOURCE_CONTROL),"source_name")
    return ("namespace GTRegistrationFixtures { public sealed class "+name+
            " : UnityEngine.ScriptableObject { public int Marker; } }\n").encode("ascii")
def runtime_asmdef(name):
    return {"name":name,"references":[],"includePlatforms":[],"excludePlatforms":[],
            "allowUnsafeCode":False,"overrideReferences":True,"precompiledReferences":[],
            "autoReferenced":True,"noEngineReferences":False}
def metadata(phase):
    need(phase in PHASES[1:],"plugin_phase")
    return ("""fileFormatVersion: 2
guid: """+GUID+"""
PluginImporter:
  externalObjects: {}
  serializedVersion: 2
  iconMap: {}
  executionOrder: {}
  defineConstraints: []
  isPreloaded: 0
  isOverridable: 0
  isExplicitlyReferenced: """+("1" if phase=="explicit" else "0")+"""
  validateReferences: 1
  platformData:
  - first:
      Any:
    second:
      enabled: 1
      settings:
        Exclude Android: 1
        Exclude Editor: 0
  - first:
      Editor: Editor
    second:
      enabled: 1
      settings:
        DefaultValueInitialized: true
  - first:
      Android: Android
    second:
      enabled: 0
      settings: {}
  userData:
  assetBundleName:
  assetBundleVariant:
""").encode("ascii")
def meta_check(raw,phase):
    need(len(raw)<=1048576,"meta_bound")
    guid=re.findall(rb"(?m)^guid: ([0-9a-f]{32})\r?$",raw)
    flags=re.findall(rb"(?m)^  isExplicitlyReferenced: ([01])\r?$",raw)
    need(guid==[GUID.encode()] and flags==[b"1" if phase=="explicit" else b"0"]
         and len(re.findall(rb"(?m)^PluginImporter:\r?$",raw))==1,"meta_identity")
    return True
def history(a):
    p=read(a.prior);q=p["observed"];o=q["compatibility_observation"]
    need(p["run"]==47968867857 and p["conclusion"]=="success" and p["cleanup_pass"] is True and
         q["isolated_candidate_reference_observed"] and o["clean_compile"] and
         o["target"]["allAssets"]["monoScripts"]==o["target"]["allAssets"]["nullClasses"]==1230 and
         not q["exact_target_monoscript_lookup_with_isolation_observed"],"historical_registration")
def source_files(project,folder,name):
    write(project/"Assets"/folder/(name+".asmdef"),runtime_asmdef(name))
    put(project/"Assets"/folder/(name+".cs"),source(name))
def stage(a):
    history(a);p=a.project.resolve();priv=a.private.resolve();state=a.state.resolve()
    need(not p.exists() and not priv.exists(),"fresh_project")
    if a.phase=="source":need(not state.exists(),"fresh_state");state.mkdir(mode=0o700)
    else:
        s=read(state/"source.json");need(s["canary_registration_observed"] and s["source_control_registration_observed"],"source_positive_required")
        if a.phase=="automatic":need((state/"explicit.json").is_file(),"prior_arm_missing")
        need(sha(state/"canary.dll")==s["compiled_sha"],"canary_pin")
    priv.mkdir(mode=0o700)
    manifest,asmdef=baseline.literals(a.source)
    write(p/"Packages/manifest.json",manifest)
    put(p/"ProjectSettings/ProjectVersion.txt",("m_EditorVersion: "+VERSION+"\n").encode())
    write(p/"Assets/Editor/GTGradientDiagnostic.asmdef",asmdef)
    put(p/"Assets/Editor/GTGradientPackageSmoke.cs",a.smoke.read_bytes())
    source_files(p,"SourceControl",SOURCE_CONTROL)
    if a.phase=="source":
        source_files(p,"Canary",CANARY);expected=""
    else:
        expected=sha(state/"canary.dll")
        put(p/PLUGIN,(state/"canary.dll").read_bytes());put(p/(PLUGIN+".meta"),metadata(a.phase))
        control.stage_probe(p,CANARY)
    dlls={x.relative_to(p).as_posix() for x in (p/"Assets").rglob("*.dll")}
    need(dlls==(set() if a.phase=="source" else {PLUGIN}),"staged_dll_population")
    pins={x.relative_to(p).as_posix():sha(x) for x in (p/"Assets").rglob("*")
          if x.is_file() and x.suffix in (".cs",".asmdef",".dll")}
    write(priv/"query.json",{"run":a.run,"phase":a.phase,"sha":expected,"pins":pins})
    print("GT_REGISTRATION_CANARY_STAGED="+a.phase)

def exact(c):return all(c[k]==1 for k in ("exactTypes","scriptableTypes","exactBytes","validTuples","pathMatches"))
def counts(c):
    need(set(c)==set(FIELDS) and all(type(c[k]) is int and 0<=c[k]<=200000 for k in FIELDS),"count_schema")
    need(c["objects"]>=c["monoScripts"]>=c["nullClasses"]+c["getClassErrors"]+c["exactTypes"]>=0 and
         c["exactTypes"]>=c["scriptableTypes"]>=c["exactBytes"]>=c["pathMatches"]>=c["validTuples"],"count_partition")
def validate(r,run,phase):
    need(set(r)==set(BOOL+COUNT+STR+GROUPS+STATES),"result_schema")
    need(r["run"]==run and r["phase"]==phase and r["version"]==VERSION and
         type(r["compiledCanarySha"]) is str and SHA.fullmatch(r["compiledCanarySha"]),"result_identity")
    need(all(type(r[k]) is bool for k in BOOL) and all(type(r[k]) is int and 0<=r[k]<=4096 for k in COUNT),"result_types")
    need(r["completed"] is True and r["failureStage"]==0,"editor_completed")
    need(r["loadedCanaryAssemblies"]>=r["loadedCanaryExactBytes"] and
         r["loadedCanaryAssemblies"]>=r["reflectionCanaryTypes"]>=r["reflectionScriptableTypes"],"reflection_partition")
    for k,g in zip(STATES,GROUPS):
        need(type(r[k]) is int and r[k] in (0,1,2),"api_state")
        counts(r[g])
        if r[k]!=1:need(not any(r[g].values()),"unobserved_api_counts")
    need(not r["sourceTupleReplay"] or r["sourceControlState"]==1 and exact(r["sourceControl"]),"source_tuple")
    need(not r["canaryTupleReplay"] or r["canaryAllState"]==1 and exact(r["canaryAll"]) and
         (phase=="source" or r["canaryRepresentationsState"]==1 and exact(r["canaryRepresentations"])),"canary_tuple")
    f=r["canaryTupleFingerprint"]
    need((type(f) is str and SHA.fullmatch(f) is not None) if r["canaryTupleReplay"] else f in ("",None),"tuple_fingerprint")
    if phase=="source":need(all(not r[k] for k in BOOL if k.startswith("plugin")),"source_plugin_absent")
    else:need(r["pluginBytesExact"],"plugin_bytes")
    return r

def observe(a):
    history(a);p=a.project.resolve();priv=a.private.resolve();state=a.state.resolve()
    q=read(priv/"query.json");need(q["run"]==a.run and q["phase"]==a.phase,"query")
    need((priv/"editor-output-private").read_text().strip()==a.run,"guard")
    logs=[baseline.log(priv/n) for n in ("editor.log","editor-stdout.log")]
    need(a.outcome=="success" and logs[0]["within_bound"] and not any(x["compilation_failed"] for x in logs),"compile")
    r=validate(read(priv/"registration-result.json"),a.run,a.phase)
    actual={x.relative_to(p).as_posix():sha(x) for x in (p/"Assets").rglob("*")
            if x.is_file() and x.suffix in (".cs",".asmdef",".dll")}
    need(actual==q["pins"],"authored_inputs")
    _,_=baseline.literals(a.source);expected=baseline.literals(a.source)[0]["dependencies"]
    lock=read(p/"Packages/packages-lock.json")["dependencies"]
    versions=[type(lock.get(k)) is dict and lock[k].get("version")==expected[k] for k in baseline.PACKAGES]
    need(versions==[True]*3,"package_versions")
    meta=False
    if a.phase=="source":
        dll=p/"Library/ScriptAssemblies"/(CANARY+".dll")
        need(sha(dll)==r["compiledCanarySha"],"source_compile_bytes")
        put(state/"canary.dll",dll.read_bytes())
    else:
        need(sha(p/PLUGIN)==q["sha"]==sha(state/"canary.dll")==r["compiledCanarySha"],"same_canary_bytes")
        meta=meta_check((p/(PLUGIN+".meta")).read_bytes(),a.phase)
        control.verify_probe(p,CANARY)
    refl=r["loadedCanaryAssemblies"]==r["loadedCanaryExactBytes"]==r["reflectionCanaryTypes"]==r["reflectionScriptableTypes"]==1
    reg=bool(refl and r["canaryTupleReplay"])
    src=bool(r["sourceTupleReplay"])
    flags=bool(a.phase!="source" and r["pluginImporterPresent"] and r["pluginEditorCompatible"] and
               r["pluginAnyPlatform"] and not r["pluginAndroidCompatible"] and not r["pluginNative"])
    safe={k:v for k,v in r.items() if k not in STR}
    safe.update(phase=a.phase,version=VERSION,clean_compile=True,authored_inputs_exact=True,requested_package_versions_exact=versions,
                plugin_metadata_identity_exact=meta,plugin_platform_flags_as_requested=flags,
                canary_registration_observed=reg,source_control_registration_observed=src,
                actual_original_import_verified=False,production=False,device=False,XAPK=False)
    write(state/(a.phase+".json"),dict(safe,compiled_sha=r["compiledCanarySha"],tuple_fingerprint=r["canaryTupleFingerprint"]))
    print("GT_REGISTRATION_CANARY_ARM "+json.dumps(safe,sort_keys=True))

def finish(a):
    history(a);s=[read(a.state/(k+".json")) for k in PHASES]
    need([r["phase"] for r in s]==list(PHASES) and len({r["compiled_sha"] for r in s})==1
         and s[0]["compiled_sha"]==sha(a.state/"canary.dll"),"identical_compiled_canary")
    need(s[0]["canary_registration_observed"] and s[0]["source_control_registration_observed"],"source_control_positive")
    both=all(r["plugin_metadata_identity_exact"] and r["plugin_platform_flags_as_requested"] and
             r["source_control_registration_observed"] for r in s[1:])
    same=bool(both and s[1]["canary_registration_observed"] and s[2]["canary_registration_observed"] and
              s[1]["tuple_fingerprint"]==s[2]["tuple_fingerprint"])
    safe={"scope":"authored_source_vs_identical_precompiled_dll_registration",
          "source_free":True,"original_source_acquired":False,"compiled_canary_bytes_identical":True,
          "both_dll_arm_flags_and_source_controls_verified":both,"dll_tuple_replay_across_arms":same,
          "arms":[{k:v for k,v in r.items() if k not in ("compiled_sha","tuple_fingerprint")} for r in s],
          "actual_original_import_verified":False,"causal_original_registration_verified":False,
          "production":False,"device":False,"XAPK":False}
    write(a.report,safe);print("GT_REGISTRATION_CANARY_CENSUS "+json.dumps(safe,sort_keys=True))

class Controls(unittest.TestCase):
    def test_one_bit_metadata(self):self.assertEqual(metadata("explicit").replace(b"isExplicitlyReferenced: 1",b"isExplicitlyReferenced: 0"),metadata("automatic"))
    def test_meta_both(self):
        for p in PHASES[1:]:self.assertTrue(meta_check(metadata(p),p))
    def test_wrong_bit(self):
        with self.assertRaises(ValueError):meta_check(metadata("explicit"),"automatic")
    def test_duplicate(self):
        with self.assertRaises(ValueError):meta_check(metadata("explicit")*2,"explicit")
    def test_wrong_guid(self):
        with self.assertRaises(ValueError):meta_check(metadata("explicit").replace(GUID.encode(),b"0"*32),"explicit")
    def test_distinct_source_assembly(self):
        self.assertNotEqual(source(CANARY),source(SOURCE_CONTROL));self.assertEqual(runtime_asmdef(CANARY)["name"],CANARY)
    def test_invalid_counts(self):
        q={k:0 for k in FIELDS};q["validTuples"]=1
        with self.assertRaises(ValueError):counts(q)
    def test_counts(self):
        q={k:1 for k in FIELDS};q["nullClasses"]=q["getClassErrors"]=0
        counts(q);self.assertTrue(exact(q))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","observe","finish"));p.add_argument("--phase",choices=PHASES)
    for k in ("project","private","state","prior","source","smoke","report"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_REGISTRATION_CANARY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"observe":observe,"finish":finish}[a.mode](a)
    except Exception:
        print("GT_REGISTRATION_CANARY_INCONCLUSIVE="+a.mode,flush=True);raise SystemExit(2) from None
if __name__=="__main__":main()
