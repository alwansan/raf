#!/usr/bin/env python3
"""Verify exact admitted compiler differential, then remove only baseline
DXC pragma and compare both original and neutral names on Android Vulkan.
Do not infer visual or original runtime equivalence.
"""
import argparse,contextlib,json,tempfile
from pathlib import Path
from scripts import gt_p05_sixteenth_compiler_differential as diff
from scripts import gt_p05_sixteenth_weighted_residual_native_original_name as native
from scripts.restore_builtin_shaders import exported_shader_identity

need=native.need
sha=native.sha
PROOF=native.PROOF.parent/"p05-sixteenth-compiler-differential-actual-49195715999.json"

def previous():
    diff.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49195715999 and r["head"]=="ed6e466b10126ef0df92e637d2dae13a49cd666d" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["repair_gate_pass"],"differential_receipt")
    need(q["baseline_coordinate_failure_reproduced"] and q["alternate_compiled_full_exact"] and q["explicit_dxc_pragma_removal_isolated_success"] and not q["actual_original_name_alternate_compile_verified"],"differential_scope")
    need(s["exact_failed_stage_replay"] and s["baseline_shader_unchanged"] and s["alternate_only_removed_use_dxc_pragma"] and s["host_shader_bodies_byte_identical"] and s["host_modules_pragma_invariant"] and s["host_coordinate_audit"]["frag"]["image_coordinate_operations"]=={"OpImageSampleImplicitLod:float32x2":4,"OpImageSampleImplicitLod:float32x3":2} and s["host_coordinate_audit"]["vert"]["image_coordinate_operations"]=={} and s["source_stage"]["source_properties"]==0,"differential_host")
    return s

def stage(a):
    expected=previous();q=diff.stage(a);need(q==expected,"exact_differential_stage_replay")
    paths=[a.project/"Assets"/f"GTNative{i}.shader" for i in (0,1)]
    baseline,control=[p.read_text() for p in paths]
    alternative=diff.remove_pragma(baseline);name=exported_shader_identity(baseline)
    need(name and name!=native.CONTROL and exported_shader_identity(control)==native.CONTROL and exported_shader_identity(alternative)==name,"source_name")
    need(alternative.replace('Shader "'+name+'" {','Shader "'+native.CONTROL+'" {',1)==control,"name_only")
    need(diff.host_audit(alternative,a.work)==expected["host_coordinate_audit"],"host_invariance")
    paths[0].write_text(alternative)
    need(sha(paths[1].read_bytes())==expected["shader_sha256"][1] and sha((a.project/"GTNativeRequests.json").read_bytes())==expected["request_sha256"],"control_identity")
    return dict(status="STAGED_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME",prior_differential_run=49195715999,exact_differential_stage_replay=True,original_name_only_removed_use_dxc_pragma=True,successful_neutral_control_unchanged=True,body_identity_except_name=True,host_coordinate_audit_replayed=True,source_stage=expected,source_properties=0,source_stage_slots=2,shader_sha256=[sha(p.read_bytes()) for p in paths],request_sha256=expected["request_sha256"],production=False,game=False,device=False,XAPK=False)

def verify(a):
    expected=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME" and s["source_stage"]==expected and s["exact_differential_stage_replay"] and s["body_identity_except_name"] and s["successful_neutral_control_unchanged"] and s["original_name_only_removed_use_dxc_pragma"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();req=json.loads(raw)
    need(sha(raw)==s["request_sha256"] and req==dict(counts=[1],modes=["Untagged"],keys=[[[]]]),"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    paths=[a.project/"Assets"/f"GTNative{i}.shader" for i in (0,1)]
    names=[exported_shader_identity(p.read_text()) for p in paths]
    need(names[0] and names[0]!=native.CONTROL and names[1]==native.CONTROL,"source_name")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="rank16-default-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()) and type(r["coordinateErrors"]) is int and 0<=r["coordinateErrors"]<=r["errors"],"shader_receipt")
            arm=dict(arm=i,compiled=r["compiled"],errors=r["errors"],coordinate_errors=r["coordinateErrors"])
            if not r["compiled"]:
                arm["checkpoint"]=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"
                arms.append(arm);maps.append({});continue
            data=(a.project/"ProbeResults"/f"Private{i}"/f"gt-native{i}").read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=native.inspect(data,i,req,a.decoder,Path(td),names)
            arm["passes"]=rows;arms.append(arm);maps.append(by)
    def full(arm):
        return bool(arm["compiled"] and len(arm["passes"])==1 and arm["passes"][0]["both_stages"]==1 and arm["passes"][0]["extra_vs"]==arm["passes"][0]["extra_fs"]==0 and arm["passes"][0]["rows_without_execution_model"]==[0,0])
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    both=all(full(r) for r in arms)
    return dict(status="OBSERVED_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=both,actual_original_name_alternate_compile_verified=full(arms[0]),neutral_control_recompiled_full_exact=full(arms[1]),common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,single_untagged_pass_module_parity=bool(both and len(common)==equal==2),original_numeric_or_visual_equivalence_verified=False,original_runtime_keyword_mapping_verified=False,original_materials_staged=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    diff.selftest();previous()
    print("GT_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-sixteenth-default-compiler-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"differential_receipt","differential_scope","differential_host","exact_differential_stage_replay","source_name","name_only","host_invariance","control_identity","stage_receipt","request_scope","editor_receipt","shader_receipt","bundle_sha","paths"}
        print("GT_P05_SIXTEENTH_DEFAULT_COMPILER_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
