"""Original same-export source cohort projection; no original serialized instance import."""
import argparse,json,re,tempfile,unittest
from pathlib import Path
from scripts import gt_gradient_original_editor_import as original
from scripts.gt_zip2_payloads import safe,fingerprint
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-assembly-name-factor-actual-48009425674.json")
ROOT="Assets/Scripts/Assembly-CSharp"
TARGET="Assets/Plugins/GTOriginal/Assembly-CSharp.dll"
FLAGS=("guardVerified","sourceBytesExact","sourceMetaExact","monoImporter","scriptFound","scriptGuidExact","scriptLocalIdExact","scriptClassExact","compiledAssemblyExact","scriptableConcrete","rootFieldFound","sourceAssetUnchanged","completed")
need=original.need
def read(p,limit=32*1024*1024):
    safe(p);need(p.is_file() and 0<p.stat().st_size<=limit,"json_bound");return json.loads(p.read_bytes())
def atomic(p,q):
    tmp=p.with_suffix(".new");original.write(tmp,q);tmp.replace(p)
def history():
    p=read(PRIOR)
    need(p["run"]==48009425674 and p["conclusion"]=="success" and p["cleanup_pass"] and p["independent_aggregate_pass"],"prior")
    q=p["observed"];need(q["reserved_plugin_state"]=="reserved_plugin_loaded_but_registration_absent" and [r["registered"] for r in q["arms"]]==[True,True,True,False] and all(r["exact_reflection"] for r in q["arms"]) and q["paired_source_to_plugin_compiled_bytes_exact"],"prior_reserved")
def cohort(project):
    root=project/ROOT;safe(root);need(root.is_dir(),"source_root")
    files={}
    for p in root.rglob("*"):
        safe(p)
        if p.suffix==".asmdef":raise ValueError("unexpected_predefined_asmdef")
        if not p.is_file() or not p.name.endswith((".cs",".cs.meta")):continue
        rel=p.relative_to(project).as_posix()
        need(len(rel)<=1024 and 0<p.stat().st_size<=8*1024*1024,"source_bound")
        files[rel]=list(fingerprint(p))
    sources={k for k in files if k.endswith(".cs")}
    metas={k[:-5] for k in files if k.endswith(".cs.meta")}
    need(1<=len(sources)<=10000 and metas<=sources and len(files)<=20000 and sum(v[0] for v in files.values())<=256*1024*1024,"source_population")
    return files
def stage(a):
    history()
    # Reuse exact source asset, script redirect, all nine key payloads and authenticated DLL closure.
    original.prepare(a)
    s=read(a.private/"stage-state.json");q=read(a.private/"query.json")
    need(s["destination"]==1 and s["plugin_meta_exact"] is False and q["assembly"]=="Assembly-CSharp" and q["plugin"]==TARGET and q["scriptId"]==11500000 and q["scriptType"]==3 and len(s["managed_pins"])==21,"original_source_route")
    project=a.project.resolve();stage=a.stage.resolve()
    candidates=[Path(k) for k in s["export_pins"] if k.endswith(".cs")]
    need(len(candidates)==1,"target_source")
    src=candidates[0].resolve();rel=src.relative_to(project).as_posix();files=cohort(project)
    need(rel.startswith(ROOT+"/") and rel in files and rel+".meta" in files and original.meta_guid(Path(str(src)+".meta"))==q["scriptGuid"],"target_tuple")
    for k,pin in sorted(files.items()):original.copy(project/k,stage/k,pin)
    # Keep the original binary authenticated in the private catalog, remove only its staging copy.
    target=stage/TARGET;need(list(fingerprint(target))==s["managed_pins"]["Assembly-CSharp"] and TARGET in s["inputs"] and not Path(str(target)+".meta").exists(),"staged_original_target")
    target.unlink();del s["inputs"][TARGET]
    s["inputs"].update(files)
    rsp=stage/"Assets/csc.rsp";need(not rsp.exists(),"rsp_fresh");rsp.write_text("-unsafe\n",encoding="utf8");s["inputs"]["Assets/csc.rsp"]=list(fingerprint(rsp))
    # The default source compilation consumes the original dependencies; the editor probe is isolated.
    q.update(scriptPath=rel,scriptSha=files[rel][1],scriptMetaSha=files[rel+".meta"][1])
    atomic(a.private/"query.json",q);s["private_pins"]["query.json"]=list(fingerprint(a.private/"query.json"))
    s.update(export_root=str(project),source_cohort=files,source_target=rel)
    atomic(a.private/"stage-state.json",s)
    need(cohort(project)==files and not target.exists(),"source_stage_recheck")
    print("GT_GRADIENT_SOURCE_PROJECTION_STAGED "+json.dumps({"source_files":sum(k.endswith(".cs") for k in files),"source_metas":sum(k.endswith(".cs.meta") for k in files),"dependency_dlls":20,"original_target_dll_in_stage":False},sort_keys=True))
def validate_result(r,run):
    need(set(r)=={"runId","unityVersion","phase","exactGradientArrayFields",*FLAGS} and r["runId"]==run and r["unityVersion"]=="2021.3.45f2","result_schema")
    need(all(type(r[k]) is bool for k in FLAGS) and type(r["phase"]) is int and 0<=r["phase"]<=6 and type(r["exactGradientArrayFields"]) is int and 0<=r["exactGradientArrayFields"]<=3,"result_partition")
    need(r["completed"]==(r["phase"]==0),"completion")
    if r["completed"]:need(all(r[k] for k in FLAGS) and r["exactGradientArrayFields"]==3,"complete_flags")
    return r
def verify(a):
    history();s=read(a.private/"stage-state.json");need(s["run"]==a.run,"run")
    need(cohort(Path(s["export_root"]))==s["source_cohort"] and all(fingerprint(Path(k))==tuple(v) for k,v in s["export_pins"].items()),"original_export_drift")
    need(len(s["managed_pins"])==21 and all(fingerprint(a.managed/(k+".dll"))==tuple(v) for k,v in s["managed_pins"].items()),"original_managed_drift")
    need(all(fingerprint(a.private/k)==tuple(v) for k,v in s["private_pins"].items()),"original_private_drift")
    need(not (a.stage/TARGET).exists() and {p.relative_to(a.stage).as_posix() for p in (a.stage/"Assets").rglob("*.dll")}=={k for k in s["inputs"] if k.endswith(".dll")},"project_dll_population")
    drift=sum(not (a.stage/k).is_file() or fingerprint(a.stage/k)!=tuple(v) for k,v in s["inputs"].items())
    need(drift==0,"project_input_drift")
    marker=a.private/"editor-output-private"
    guard=marker.is_file() and marker.stat().st_size<=256 and marker.read_text().strip()==a.run
    logs=[original.diagnostic_log(a.private/n) for n in ("editor.log","editor-stdout.log")]
    result=a.private/"source-projection-result.json";r=validate_result(read(result,16384),a.run) if result.is_file() else None
    flags={k:r[k] if r else False for k in FLAGS}
    exact=bool(r and r["completed"] and guard and a.outcome=="success" and not any(x["compilation_failed"] for x in logs))
    state="source_registration_and_gradient_schema_pass" if exact else "source_compilation_blocked" if any(x["compilation_failed"] for x in logs) else "source_registration_or_editor_inconclusive"
    q=dict(scope="authenticated_original_same_export_source_cohort_projection",state=state,source_files=sum(k.endswith(".cs") for k in s["source_cohort"]),
        source_metas=sum(k.endswith(".cs.meta") for k in s["source_cohort"]),original_managed_dlls_rehashed=21,dependency_dlls=20,
        original_target_dll_in_stage=False,source_cohort_and_original_metas_exact=True,original_export_and_private_asset_unchanged=True,
        project_input_drift=drift,editor_outcome=a.outcome,editor_guard=guard,editor_result_present=r is not None,
        failure_phase=r["phase"] if r else -1,flags=flags,exact_gradient_array_fields=r["exactGradientArrayFields"] if r else 0,
        compiler_codes=sorted(set(code for x in logs for code in x["compiler_codes"])),compiler_error_lines=max(x["compiler_error_lines"] for x in logs),
        source_script_registration_verified=exact,original_serialized_asset_import_verified=False,original_managed_method_equivalence_verified=False,
        runtime_reachability_verified=False,production=False,device=False,XAPK=False)
    original.write(a.report,q);print("GT_GRADIENT_SOURCE_PROJECTION_CENSUS "+json.dumps(q,sort_keys=True))
class Controls(unittest.TestCase):
    def test_cohort(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);r=p/ROOT;r.mkdir(parents=True);(r/"A.cs").write_text("class A{}");(r/"A.cs.meta").write_text("guid: 1")
            self.assertEqual(len(cohort(p)),2)
    def test_asmdef(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);r=p/ROOT;r.mkdir(parents=True);(r/"A.cs").write_text("class A{}");(r/"A.asmdef").write_text("{}")
            with self.assertRaises(ValueError):cohort(p)
    def test_orphan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);r=p/ROOT;r.mkdir(parents=True);(r/"A.cs").write_text("class A{}");(r/"B.cs.meta").write_text("guid: 1")
            with self.assertRaises(ValueError):cohort(p)
    def fixture(self):
        return dict(runId="run",unityVersion="2021.3.45f2",phase=0,exactGradientArrayFields=3,**dict.fromkeys(FLAGS,True))
    def test_exact(self):self.assertTrue(validate_result(self.fixture(),"run")["completed"])
    def test_missing_guid(self):
        r=self.fixture();r["scriptGuidExact"]=False
        with self.assertRaises(ValueError):validate_result(r,"run")
    def test_wrong_field(self):
        r=self.fixture();r["exactGradientArrayFields"]=2
        with self.assertRaises(ValueError):validate_result(r,"run")
    def test_false_completion(self):
        r=self.fixture();r["phase"]=4
        with self.assertRaises(ValueError):validate_result(r,"run")
    def test_private_extra(self):
        r=self.fixture();r["secret"]="name"
        with self.assertRaises(ValueError):validate_result(r,"run")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("capture","trace","project","zip2","managed","stage","private","probe","report"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_SOURCE_PROJECTION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception as e:
        m=str(e);print("GT_GRADIENT_SOURCE_PROJECTION_INCONCLUSIVE="+(m if re.fullmatch(r"[a-z0-9_]{1,80}",m) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
