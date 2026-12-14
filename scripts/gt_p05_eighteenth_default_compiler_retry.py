#!/usr/bin/env python3
"""Rank18 one-variable compiler selection retry; exact failed stage replay.
Do not repeat the failed DXC compilation or infer a compiler implementation.
"""
import argparse,contextlib,json,re,traceback
from pathlib import Path
from scripts import gt_p05_eighteenth_weighted_residual_native_original_name as old
need=old.need
BASE=old.PROOF.parent
FAILED=BASE/"p05-eighteenth-weighted-residual-native-original-name-negative-49207295501.json"
CONTROL=BASE/"p05-sixteenth-compiler-differential-actual-49195715999.json"
PRAGMA=b"#pragma use_dxc vulkan\n"
ANCHOR=b"#pragma fragment gt_fs_main\n"

def previous():
    old.previous()
    r=json.loads(FAILED.read_text());q=r["observed"]
    need(r["run"]==49207295501 and r["head"]=="a81832c686e33e15c8247e06c868a64b69ab1b6c" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["compiler_failure_verified"] and r["compiler_error_class"]=="generated_spirv_coordinate_not_float_scalar_or_vector" and r["compiler_error_log_occurrences"]==3 and not r["compile_repair_verified"],"failed_receipt")
    need(len(q["arms"])==2 and all(not a["compiled"] and a["errors"]==1 and a["checkpoint"]=="check" for a in q["arms"]) and q["equal_debug_stripped_module_sets"]==0 and not q["all_two_native_passes_module_parity"] and q["source_stage"]["expected_routes"]==[8,13],"failed_scope")
    p=json.loads(CONTROL.read_text())
    need(p["run"]==49195715999 and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"],"control_receipt")
    return q

def remove(raw):
    need(raw.count(PRAGMA)==2 and raw.count(ANCHOR+PRAGMA)==2 and raw.count(ANCHOR)==2,"pragma_population")
    changed=raw.replace(PRAGMA,b"")
    need(changed.replace(ANCHOR,ANCHOR+PRAGMA)==raw and PRAGMA not in changed,"reversible_delta")
    return changed

def stage(a):
    q=previous();s=old.stage(a)
    need(s==q["source_stage"],"exact_failed_stage_replay")
    for i in (0,1):
        p=a.project/("Assets/GTNative%d.shader"%i);raw=p.read_bytes()
        need(old.sha(raw)==s["shader_sha256"][i],"failed_shader_sha")
        p.write_bytes(remove(raw))
    return dict(s,shader_sha256=[old.sha((a.project/("Assets/GTNative%d.shader"%i)).read_bytes()) for i in (0,1)],failed_shader_sha256=s["shader_sha256"],exact_failed_stage_replay=True,explicit_dxc_pragmas_removed_by_arm=[2,2],source_bodies_and_keyword_guards_unchanged=True,prior_failed_run=49207295501)

def verify(a):
    p=previous()["source_stage"];s=json.loads(a.staged.read_text())
    need(s["failed_shader_sha256"]==p["shader_sha256"] and s["explicit_dxc_pragmas_removed_by_arm"]==[2,2] and s["source_bodies_and_keyword_guards_unchanged"] and s["exact_failed_stage_replay"] and s["prior_failed_run"]==49207295501,"retry_stage")
    original={k:v for k,v in s.items() if k in p};original["shader_sha256"]=s["failed_shader_sha256"]
    need(original==p,"retry_stage")
    for i in (0,1):
        raw=(a.project/("Assets/GTNative%d.shader"%i)).read_bytes()
        need(PRAGMA not in raw and raw.count(ANCHOR)==2 and old.sha(raw.replace(ANCHOR,ANCHOR+PRAGMA))==p["shader_sha256"][i],"reverse_identity")
    q=old.verify(a)
    return dict(q,status="OBSERVED_P05_EIGHTEENTH_DEFAULT_COMPILER_RETRY",prior_failed_run=49207295501,explicit_dxc_pragma_only_delta_verified=True,compiler_implementation_independently_identified=False,isolated_compile_repair_verified=q["all_two_native_passes_module_parity"],actual_visual_repair_verified=False)

def selftest():
    old.selftest();previous()
    raw=(ANCHOR+PRAGMA+b"fixture\n")*2
    need(remove(raw)==(ANCHOR+b"fixture\n")*2,"fixture")
    for bad in (ANCHOR+PRAGMA,raw.replace(ANCHOR,b"#pragma vertex gt_vs_main\n",1),raw+PRAGMA):
        try:remove(bad)
        except ValueError:pass
        else:raise AssertionError("unscoped edit admitted")
    print("GT_P05_EIGHTEENTH_DEFAULT_COMPILER_RETRY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-eighteenth-default-compiler-retry-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_EIGHTEENTH_DEFAULT_COMPILER_RETRY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"failed_receipt","failed_scope","control_receipt","pragma_population","reversible_delta","exact_failed_stage_replay","failed_shader_sha","retry_stage","reverse_identity","paths"}
        print("GT_P05_EIGHTEENTH_DEFAULT_COMPILER_RETRY_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_eighteenth_default_compiler_retry.py","gt_p05_eighteenth_weighted_residual_native_original_name.py"}]
        print("GT_P05_EIGHTEENTH_DEFAULT_COMPILER_RETRY_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
