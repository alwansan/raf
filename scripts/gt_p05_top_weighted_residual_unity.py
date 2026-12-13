#!/usr/bin/env python3
"""Replay authentic source recovery, then independently inspect isolated Unity bundle."""
import argparse,contextlib,hashlib,json,re,shutil
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_named_routes as named
from scripts import gt_verify_921_shader_bundle as bundle
need=named.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-named-routes-actual-49082132310.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopWeightedShaderValidation.cs")
COUNTS=(8,5,8)
MODES=["ForwardBase","ForwardAdd","Deferred"]
NEUTRAL="Hidden/GT/P05TopWeightedDiagnostic"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def previous():
    r=json.loads(RECEIPT.read_text())
    q=r["observed"]
    need(r["run"]==49082132310 and r["head"]=="ea93fa1662e180eb045ec66bd48ea6c2feee9bb2" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"named_source_receipt")
    need(q["completed_phases"]==list(named.PHASES) and q["blocked_phase"] is None and q["diagnostic_entrypoints_validated"]==42 and q["source_pass_modes"]==MODES and q["exact_pairs_by_pass"]==list(COUNTS) and q["unmatched_vertex_by_pass"]==[8,0,0] and not q["runtime_keyword_mapping_verified"] and not q["unity_executed"],"named_source_scope")
    return q
def anonymize(raw):
    # A declaration-only rename is diagnostic, not an installable source shader.
    text=raw.decode("utf-8")
    matches=list(re.finditer(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',text))
    need(len(matches)==1,"shader_declaration")
    m=matches[0]
    replacement='Shader "'+NEUTRAL+'" {'
    out=text[:m.start()]+replacement+text[m.end():]
    need(out[:m.start()]==text[:m.start()] and out[m.start()+len(replacement):]==text[m.end():],"declaration_only_change")
    need(out!=text,"already_diagnostic_name")
    return out.encode("utf-8")
def stage(a):
    prior=previous();saved=[]
    original=named.extend
    def wrapped(tree,private,report):
        observed=original(tree,private,report)
        need(observed["completed_phases"]==list(named.PHASES),"named_recovery_incomplete")
        src=private/"top-weighted-private.shader"
        need(src.is_file() and not src.is_symlink(),"private_shader_missing")
        data=src.read_bytes();need(0<len(data)<=32*1024*1024,"private_shader_size")
        saved.append(data)
        return observed
    with patch.object(named,"extend",side_effect=wrapped):
        actual=named.actual(a)
    need(actual==prior and len(saved)==1,"exact_named_replay")
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"unsafe_project")
    candidate=anonymize(saved[0])
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    (a.project/"Assets/GTTopWeighted.shader").write_bytes(candidate)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05TopWeightedShaderValidation.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="P05_TOP_WEIGHTED_UNITY_PRIVATE_CANDIDATE_STAGED",prior_run=49082132310,exact_named_replay=True,source_shader_sha256=sha(saved[0]),diagnostic_candidate_sha256=sha(candidate),diagnostic_name_only_changed=True,source_pass_modes=MODES,expected_routes=list(COUNTS),entrypoints_source_validated=42,source_stage_slots=50,source_unique_programs=36,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)
def verify(a):
    staged=json.loads(a.staged.read_text())
    need(staged["status"]=="P05_TOP_WEIGHTED_UNITY_PRIVATE_CANDIDATE_STAGED" and staged["exact_named_replay"] and staged["diagnostic_name_only_changed"] and staged["expected_routes"]==list(COUNTS),"stage_receipt")
    src=a.project/"Assets/GTTopWeighted.shader";r=a.project/"ProbeResults/gt-top-weighted-unity-safe.json";p=a.project/"ProbeResults/Private/gt-top-weighted"
    need(src.is_file() and not src.is_symlink() and sha(src.read_bytes())==staged["diagnostic_candidate_sha256"],"candidate_sha")
    need(r.is_file() and not r.is_symlink() and r.stat().st_size<=16384,"unity_receipt_missing")
    u=json.loads(r.read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["errors"]==0 and u["passCount"]==3 and u["registeredRoutes"]==21 and u["androidVulkanOnly"] and u["privateBundleCompiled"] and u["candidateSha256"]==staged["diagnostic_candidate_sha256"],"unity_receipt_incomplete")
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=64*1024*1024 and a.decoder.is_file(),"private_bundle_missing")
    def expected(name):
        need(name==NEUTRAL,"diagnostic_shader_identity")
        return COUNTS
    with patch.object(bundle,"expected_routes_for_shader",side_effect=expected):
        report=bundle.inspect(p,src,r,smolv_decoder=a.decoder)
    need(report["vertex_routes_by_pass"]==report["fragment_routes_by_pass"]==list(COUNTS) and report["vulkan_platform_only"] and report["compiled_program_table_verified"] and report["vertex_and_fragment_entrypoints_verified"] and not report["engine_keywords_verified"],"compiled_route_coverage")
    need(report["candidate_sha256"]==staged["diagnostic_candidate_sha256"],"compiled_candidate_identity")
    return dict(status="OBSERVED_P05_TOP_WEIGHTED_UNITY_DIAGNOSTIC_BUNDLE",prior_run=49082132310,unity_version=u["unityVersion"],unity_android_vulkan_only=True,unity_errors=0,registered_routes=21,source_pass_modes=MODES,source_shader_sha256=staged["source_shader_sha256"],diagnostic_name_only_changed=True,bundle_sha256=sha(p.read_bytes()),**report,original_runtime_keyword_mapping_verified=False,orphan_fragment_synthesized=False,same_export_guid_verified=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous()
    original=b'// fixture\nShader "Example" {\nSubShader { Pass {} }\n}\n'
    assert anonymize(original)==original.replace(b'Shader "Example" {',b'Shader "Hidden/GT/P05TopWeightedDiagnostic" {')
    for bad in (b'not a shader',original+original,b'Shader "Hidden/GT/P05TopWeightedDiagnostic" {\n}'):
        try:anonymize(bad)
        except ValueError:pass
        else:raise AssertionError("invalid diagnostic rename accepted")
    print("GT_P05_TOP_UNITY_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","out","project","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"output_paths")
        with (a.out.parent/("gt-p05-top-unity-"+a.mode+"-private.log")).open("x") as private,contextlib.redirect_stdout(private),contextlib.redirect_stderr(private):
            q=stage(a) if a.mode=="stage" else verify(a)
        named.write_json(a.out,q)
        print("GT_P05_TOP_UNITY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as exc:
        print("GT_P05_TOP_UNITY_BLOCKED phase="+a.mode+" type="+type(exc).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
