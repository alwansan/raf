"""Stage and verify isolated original WavesRendererFFT factory invocation."""
import argparse
import json
import re
import shutil
from pathlib import Path
from tools.gt_fft_original_constructor import audit as prior

need=prior.need
sha=prior.sha
write=prior.write_json

def stage(dest,plan,stage_path,run_id):
    s=json.loads(stage_path.read_text())
    need(s["status"]=="STAGED_ORIGINAL_CONSTRUCTOR" and s["run_id"]==run_id,"constructor_stage")
    p=json.loads(plan.read_text())
    need(p["assembly_sha256"]==s["assembly_sha256"] and all(type(p[k]) is int and p[k]>0 for k in ("factory_token","shader_token","settings_token","resolution_token","precision_token","force_owner_token","force_candidate_token","resolution_getter_token","precision_getter_token")),"plan_identity")
    target=dest/"factory-plan-private.json";shutil.copyfile(plan,target)
    script=dest/"Assets/Editor/GTFFTOriginalConstructor.cs";shutil.copyfile(Path(__file__).with_name("GTFFTFactory.cs"),script)
    return dict(status="STAGED_ORIGINAL_FACTORY",run_id=run_id,prior_stage=s,private_plan_sha256=sha(target),editor_source_sha256=sha(script),
                fixture_without_original_object_constructors=True,planned_compute_cases=20,original_scene_loaded=False,water_rendering_verified=False,android_device=False,production=False,XAPK=False)

def verify(dest,s,outcome,run_id):
    r=dict(status="INCONCLUSIVE",run_id=run_id,editor_outcome=outcome,original_scene_loaded=False,water_rendering_verified=False,
           android_device=False,production=False,XAPK=False,original_factory_compute_cases_verified=0,original_pixel_fallback_verified=False)
    try:
        need(s["status"]=="STAGED_ORIGINAL_FACTORY" and s["run_id"]==run_id,"stage_identity")
        p=s["prior_stage"]
        need(sha(dest/"factory-plan-private.json")==s["private_plan_sha256"] and sha(dest/"Assets/Editor/GTFFTOriginalConstructor.cs")==s["editor_source_sha256"],"private_stage_changed")
        need(sha(dest/"original-managed-private.dll")==p["assembly_sha256"] and sha(dest/"Assets/Original.compute")==p["candidate_sha256"] and sha(dest/"Assets/Original.compute.meta")==p["candidate_meta_sha256"],"original_bytes_changed")
        expected=dest/"original-constructor-private.json";need(sha(expected)==p["expected_sha256"],"expected_changed")
        native=dest/"editor-exit-code";mark=dest/"editor-run-marker"
        r["native_editor_exit"]=int(native.read_text()) if native.is_file() else None
        r["native_run_marker_matched"]=mark.is_file() and mark.read_text().strip()==run_id
        j=json.loads((dest/"factory-receipt.json").read_text());need(j["run_id"]==run_id,"receipt_identity");r["editor_receipt"]=j
        rows=j["rows"];need(len(rows)<=20,"row_population")
        expected_cases=json.loads(expected.read_text())["cases"]
        passed=0
        for row,(n,prec,two) in zip(rows,[(n,p,t) for n in (32,64,128,256,512) for p in (False,True) for t in (False,True)]):
            need(row["resolution"]==n and row["requested_two_channels"]==two and row["requested_high_precision"]==prec,"case_identity")
            if not all(row[k] for k in ("original_factory_returned","compute_type","shader_identity","field_inputs_unchanged","ctor_contract_match","original_getter_values_match")):continue
            need(row["two_channels"]==two and row["high_precision"]==prec and row["first_workgroup"]==row["second_workgroup"]==2*n,"case_groups")
            need(any(c["resolution"]==n and c["fourth"]==two and c["third"]==row["high_precision"] and c["first"]==row["first"] and c["seed"]==row["seed"] and c["format"]==row["format"] for c in expected_cases),"case_constructor_contract")
            passed+=1
        r["original_factory_compute_cases_verified"]=passed
        need(j["status"]=="PASS" and passed==20 and all(j[k] for k in ("vulkan","original_assembly_loaded","same_export_reference_resolved","original_factory_il_nonempty","isolated_plain_receiver","factory_plan_fields_resolved","three_plain_managed_fixture_types")),"factory_result")
        need(r["native_editor_exit"]==0 and r["native_run_marker_matched"] and outcome=="success","editor_boundary")
        r["status"]="OBSERVED_ORIGINAL_FACTORY_COMPUTE_SELECTION"
        r["fixture_without_original_object_constructors"]=True
        r["four_requested_format_flags_verified"]=True
        r["actual_half_storage_or_dispatch_verified"]=False
    except Exception as ex:
        r["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"))
    for k in ("dest","plan","constructor-stage","stage-report","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome",default="")
    a=p.parse_args()
    try:
        r=stage(a.dest,a.plan,a.constructor_stage,a.run_id) if a.action=="stage" else verify(a.dest,json.loads(a.stage_report.read_text()),a.outcome,a.run_id)
    except Exception as ex:
        r=dict(status="INCONCLUSIVE",failure_type=type(ex).__name__)
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    write(a.out,r);print("GT_FFT_ORIGINAL_FACTORY_"+a.action.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in ("STAGED_ORIGINAL_FACTORY","OBSERVED_ORIGINAL_FACTORY_COMPUTE_SELECTION") else 2
if __name__=="__main__":raise SystemExit(main())
