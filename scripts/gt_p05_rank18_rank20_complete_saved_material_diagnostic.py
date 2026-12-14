#!/usr/bin/env python3
"""Reproduce exact failed rank18/20 source stage with bounded editor diagnostics.
No relaxation of numerical, texture, keyword or independent YAML predicates.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_complete_saved_material as old
BASE,need,dump=old.BASE,old.need,old.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20CompleteSavedMaterialDiagnostic.cs")
BLOCKED=BASE/"p05-rank18-rank20-complete-saved-material-blocked-49312388078.json"

def previous():
    old.previous()
    r=json.loads(BLOCKED.read_text())
    need(r["run"]==49312388078 and r["job"]==151733149775
         and r["head"]=="49d9504789d102dd5a3bad19e81c6872c5419dd5"
         and r["conclusion"]=="failure" and r["source_stage_pass"] and r["authored_controls_pass"]
         and r["unity_step_failed"] and r["unity_exit_code"]==2 and r["cleanup_pass"]
         and r["artifact_count"]==0 and not r["editor_phase_receipt_retained"]
         and not r["independent_aggregate_pass"] and not r["strict_material_gate_pass"],"blocked_receipt")
    need(r["source_stage"]["saved_numeric_binary32_lanes"]==65 and
         r["source_stage"]["same_source_material_numeric_texenv_join"],"blocked_scope")
    return r

def stage(a):
    r=previous()
    with patch.object(old,"EDITOR",EDITOR):q=old.stage(a)
    need(q==r["source_stage"],"exact_failed_stage_replay")
    return q

def verify(a):
    previous()
    with patch.object(old,"EDITOR",EDITOR):q=old.verify(a)
    return q

def selftest():
    previous();old.selftest();need(EDITOR.is_file(),"editor")
    print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_DIAGNOSTIC_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_DIAGNOSTIC_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"blocked_receipt","blocked_scope","exact_failed_stage_replay","paths","numeric_yaml_population","numeric_yaml_float","numeric_yaml_color","numeric_yaml_keywords","numeric_editor","numeric_receipt","texenv_result_replay"}
        print("GT_P05_RANK18_RANK20_COMPLETE_SAVED_DIAGNOSTIC_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
