"""Isolated actual Editor explicit-reference diagnostic, without original asset import.

Reuse the exact previous 21-DLL Editor-compatibility projection. Add only the
tested authored Editor asmdef and marker. No compiler symbol binding claim:
the marker itself does not use a target type. Report response census separately
from the existing MonoScript/reflection observation.
"""
import argparse
import json
import os
import unittest
from pathlib import Path
import yaml
from scripts import gt_gradient_original_script_editor_compatibility as compat
from scripts import gt_gradient_editor_explicit_reference_controls as control
from scripts import gt_gradient_editor_package_baseline as baseline
from scripts.gt_zip2_payloads import fingerprint

aba=compat.aba
lookup=compat.lookup
need=compat.need
CONTAINER_PROJECT=Path("/github/workspace/gt-gradient-editor-project")
REASONS=("response_bound","response_lines","nested_response","malformed_switch",
         "argument_bound","quoted_argument","unquoted_argument","unsupported_argument",
         "unsupported_path","compiler_output_path","candidate_path_alias",
         "unidentified_reference_response","ambiguous_response","response_population_bound",
         "conflicting_response_identity","ambiguous_assembly_identity","assembly_case",
         "response_symlink_directory","response_file","child_path","project_path",
         "container_path_alias","encoding","other")
FALSE=("compiler_symbol_resolution_verified","causal_explicit_reference_verified",
       "actual_original_import_verified","production","device","XAPK")

def historical(a):
    p=aba.read(a.compatibility_prior);c=aba.read(a.control_receipt)
    need(p["run"]==47961857511 and p["conclusion"]=="success" and p["cleanup_pass"] is True
         and p["reviewed_selftest_cases"]==10 and p["reported_selftest_marker"]==11,"prior_receipt")
    need(c["run"]==47967281306 and c["job"]==147144156530 and c["conclusion"]=="success"
         and c["controls_passed"]==32 and c["source_free"] is True and c["private_source_absent"] is True,
         "control_receipt")
    q=p["observed"];t=q["target"]
    need(q["original_21_dlls_exact"] and q["other_20_metadata_exact"] and
         q["auto_reference_disabled_unchanged"] and q["clean_compile"] and q["candidate_reference_absence_observed"]
         and q["editor_flag_delta"]==[1,0] and t["pluginEditorCompatible"]
         and t["targetLoadedBytesExact"]==1 and t["reflectionScriptableMatches"]==1
         and t["allAssets"]["monoScripts"]==t["allAssets"]["nullClasses"]==1230
         and t["allAssets"]["validTupleMatches"]==0 and not q["exact_target_monoscript_lookup_observed"],
         "historical_population")
    return q

def project_response(raw,project):
    """Map only exact paths under the pinned container project mount.

    Preserve every other argument; never change the file itself. Path aliases
    remain rejected rather than normalized into a valid candidate reference.
    """
    need(0<len(raw)<=control.MAX_RSP,"response_bound")
    text=raw.decode("utf-8-sig",errors="strict")
    out=[]
    for line in text.splitlines():
        m=control.ARG.fullmatch(line.strip())
        if m is None:
            out.append(line);continue
        val=control.argument(m[2]);p=Path(val)
        if p.is_absolute() and p.is_relative_to(CONTAINER_PROJECT):
            need(".." not in p.parts,"container_path_alias")
            rel=p.relative_to(CONTAINER_PROJECT)
            need(bool(rel.parts) and p==CONTAINER_PROJECT/rel,"container_path_alias")
            dst=project/rel
            need(dst.resolve(strict=False)==dst,"container_path_alias")
            out.append("-"+m[1]+':"'+str(dst)+'"')
        else:out.append(line)
    return ("\n".join(out)+"\n").encode("utf8")

def response_census(project,assembly):
    p=control.safe_project(project)
    def rows():
        total=0;count=0
        for rel in ("Library/Bee","Temp"):
            root=control.checked_child(p,rel)
            if not root.is_dir():continue
            for d,dirs,files in os.walk(root,followlinks=False):
                need(all(not (Path(d)/n).is_symlink() for n in dirs),"response_symlink_directory")
                for n in sorted(files):
                    if not n.endswith(".rsp"):continue
                    f=Path(d)/n
                    need(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=control.MAX_RSP,"response_file")
                    raw=f.read_bytes();total+=len(raw);count+=1
                    need(total<=control.MAX_TOTAL and count<=control.MAX_FILES,"response_population_bound")
                    yield project_response(raw,p)
    try:
        q=control.census(p,assembly,rows())
    except UnicodeError:
        return {"state":"unsupported","reason":"encoding","counts":None}
    except (ValueError,OSError) as e:
        why=str(e)
        return {"state":"unsupported","reason":why if why in REASONS else "other","counts":None}
    return {"state":"classified","reason":"none","counts":q}

def validate_response(q):
    need(set(q)=={"state","reason","counts"},"response_schema")
    if q["state"]=="unsupported":
        need(q["reason"] in REASONS and q["counts"] is None,"response_unsupported")
        return False
    need(q["state"]=="classified" and q["reason"]=="none" and type(q["counts"]) is dict,"response_state")
    r=q["counts"]
    counts=("response_files","noncompiler_responses","duplicate_output_responses","unique_compiler_outputs",
            "probe_outputs","package_outputs","other_outputs","probe_candidate_references",
            "package_candidate_references","other_candidate_references")
    flags=("compiler_symbol_resolution_verified","monoscript_registration_verified",
           "actual_original_import_verified","production","device","XAPK")
    need(set(r)==set(counts+flags+("candidate_isolated_in_observed_responses",)),"response_counts_schema")
    need(all(type(r[k]) is int and 0<=r[k]<=control.MAX_FILES for k in counts) and
         all(r[k] is False for k in flags),"response_counts")
    need(r["response_files"]==r["noncompiler_responses"]+r["duplicate_output_responses"]+r["unique_compiler_outputs"]
         and r["unique_compiler_outputs"]==r["probe_outputs"]+r["package_outputs"]+r["other_outputs"]
         and r["probe_outputs"]<=1 and r["package_outputs"]<=1,"response_partition")
    need(all(r[k+"_candidate_references"]<=r[k+"_outputs"] for k in ("probe","package","other")),"reference_partition")
    isolated=bool(r["probe_outputs"]==r["package_outputs"]==r["probe_candidate_references"]==1
                  and r["package_candidate_references"]==r["other_candidate_references"]==0)
    need(r["candidate_isolated_in_observed_responses"] is isolated,"response_isolation")
    return isolated

def stage(a):
    historical(a)
    compat.stage(a)
    q=lookup.query(a);k=q["assembly"];p=a.project.resolve()
    control.stage_probe(p,k)
    baseline.write(a.state/"explicit-reference-probe-pin.json",{"run":a.run,
        "asmdef":list(fingerprint(p/control.ASMDEF)),"marker":list(fingerprint(p/control.SOURCE))})
    print("GT_GRADIENT_EXPLICIT_REFERENCE_STAGED")

def aggregate(previous,observed,responses,probe_present):
    isolated=validate_response(responses)
    need(type(probe_present) is bool,"probe_output")
    need(observed["original_21_dlls_exact"] and observed["other_20_metadata_exact"] and
         observed["auto_reference_disabled_unchanged"] and observed["editor_flag_delta"]==previous["editor_flag_delta"] and
         observed["requested_package_versions_exact"]==[True]*3,"projection_replay")
    t=observed["target"]
    if t is not None:
        need(lookup.validate(dict(t,run="validation"),"validation")==t,"lookup_schema")
    exact=bool(isolated and probe_present and observed["clean_compile"] and
               observed["candidate_reference_absence_observed"] and observed["exact_target_monoscript_lookup_observed"])
    result={"scope":"isolated_original_target_explicit_editor_precompiled_reference",
            "historical_editor_compatibility_receipt_pinned":True,
            "authored_probe_inputs_exact":True,"probe_compiled_file_present":probe_present,
            "compatibility_observation":observed,"response_census":responses,
            "isolated_candidate_reference_observed":isolated,
            "exact_target_monoscript_lookup_with_isolation_observed":exact,
            "target_lookup_counts_equal_historical":bool(t is not None and t["allAssets"]==previous["target"]["allAssets"])}
    result.update({k:False for k in FALSE})
    return result

def verify(a):
    previous=historical(a)
    q=lookup.query(a);k=q["assembly"];p=a.project.resolve()
    control.verify_probe(p,k)
    pins=aba.read(a.state/"explicit-reference-probe-pin.json")
    need(pins=={"run":a.run,"asmdef":list(fingerprint(p/control.ASMDEF)),
               "marker":list(fingerprint(p/control.SOURCE))},"probe_pin")
    final=a.report;a.report=a.state/"explicit-reference-compatibility-safe.json"
    compat.verify(a);observed=aba.read(a.state/"explicit-reference-compatibility-safe.json")
    response=response_census(p,k)
    compiled=control.checked_child(p,"Library/ScriptAssemblies/"+control.PROBE+".dll")
    present=False
    if compiled.is_file():
        need(2<=compiled.stat().st_size<=16*1024*1024,"probe_compiled_bound")
        with compiled.open("rb") as f:present=f.read(2)==b"MZ"
    out=aggregate(previous,observed,response,present)
    baseline.write(final,out)
    print("GT_GRADIENT_EXPLICIT_REFERENCE_CENSUS "+json.dumps(out,sort_keys=True))

class CompatibilityControls(unittest.TestCase):
    # Recount the exact prior four accepted and six rejected fixtures without
    # changing its immutable source or treating the old marker as proof.
    def test_both(self):
        raw,d=compat.project(compat.FIX)
        self.assertEqual(d,[1,1])
        self.assertEqual(raw,compat.FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: 0").replace(b"enabled: 0",b"enabled: 1"))
    def test_editor(self):self.assertEqual(compat.project(compat.FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: 0"))[1],[1,0])
    def test_exclusion(self):self.assertEqual(compat.project(compat.FIX.replace(b"enabled: 0",b"enabled: 1"))[1],[0,1])
    def test_absent_exclusion(self):self.assertEqual(compat.project(compat.FIX.replace(b"      settings:\n        Exclude Editor: 1",b"      settings: {}"))[1],[1,0])
    def reject(self,raw):
        with self.assertRaises((ValueError,KeyError,yaml.YAMLError)):compat.project(raw)
    def test_already_projected(self):self.reject(compat.project(compat.FIX)[0])
    def test_auto_reference(self):self.reject(compat.FIX.replace(b"isExplicitlyReferenced: 1",b"isExplicitlyReferenced: 0"))
    def test_platform(self):self.reject(compat.FIX.replace(b"Editor: Editor",b"Android: Android"))
    def test_invalid_bit(self):self.reject(compat.FIX.replace(b"enabled: 0",b"enabled: 2"))
    def test_duplicate(self):self.reject(compat.FIX.replace(b"enabled: 0",b"enabled: 0\n      enabled: 0"))
    def test_quoted(self):self.reject(compat.FIX.replace(b"Exclude Editor: 1",b"Exclude Editor: '1'"))

class AdapterControls(control.Controls):
    # Reuse fixture setup only; the inherited 32 controls run separately.
    def test_mount_projection(self):
        root=str(CONTAINER_PROJECT)
        raw=('-out:"'+root+'/Library/Bee/artifacts/test/'+control.PROBE+'.dll"\n-r:"'+root+'/'+self.plugin+'"\n').encode()
        self.assertTrue(self.check(project_response(raw,self.project),self.package)["candidate_isolated_in_observed_responses"])
    def test_mount_unchanged_relative(self):
        self.assertEqual(project_response(self.probe,self.project),self.probe)
    def test_mount_alias(self):
        raw=('-r:"'+str(CONTAINER_PROJECT)+'/Assets/../'+self.plugin+'"\n').encode()
        with self.assertRaises(ValueError):project_response(raw,self.project)
    def test_wrong_mount(self):
        raw=('-r:"/other/'+self.plugin+'"\n').encode()
        with self.assertRaises(ValueError):self.check(self.probe+project_response(raw,self.project),self.package)
    def test_response_schema(self):
        q=self.check(self.probe,self.package);r={"state":"classified","reason":"none","counts":q}
        self.assertTrue(validate_response(r))
        q["other_candidate_references"]=1
        with self.assertRaises(ValueError):validate_response(r)
    def test_unsupported(self):
        self.assertFalse(validate_response({"state":"unsupported","reason":"nested_response","counts":None}))
        with self.assertRaises(ValueError):validate_response({"state":"unsupported","reason":"raw_private_path","counts":None})
    def test_scan_unsupported(self):
        root=self.project/"Library/Bee";root.mkdir(parents=True)
        (root/"bad.rsp").write_bytes(b"@nested.rsp\n")
        self.assertEqual(response_census(self.project,self.assembly),{"state":"unsupported","reason":"nested_response","counts":None})

def selftest():
    for cls,marker,names in ((CompatibilityControls,"GT_GRADIENT_EDITOR_COMPATIBILITY_RECOUNT_PASS",None),
                             (AdapterControls,"GT_GRADIENT_EXPLICIT_REFERENCE_ADAPTER_PASS",
                              sorted(k for k in AdapterControls.__dict__ if k.startswith("test_")))):
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(cls) if names is None else unittest.TestSuite(cls(k) for k in names)
        r=unittest.TextTestRunner(verbosity=2).run(suite)
        if not r.wasSuccessful():raise SystemExit(2)
        print(marker+"="+str(r.testsRun))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report","interaction",
              "causal","failed","state","lookup-prior","compatibility-prior","control-receipt"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception:
        print("GT_GRADIENT_EXPLICIT_REFERENCE_INCONCLUSIVE="+a.mode,flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
