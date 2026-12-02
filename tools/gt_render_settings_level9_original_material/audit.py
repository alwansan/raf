"""One changed exporter experiment; strict Material21 same-export acceptance.
No native identity, material values, raw exception or private logs are published.
"""
import argparse
import json
import os
from pathlib import Path
from scripts.w1_stage_zip2_owners import safe
from tools.gt_render_settings_level9_pointer_shape import audit as shape
from tools.gt_render_settings_level9_skybox import audit as prior
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_render_settings_level9_original_material import patch

RECEIPT=Path("clients/GT/sessions/20261202-render-settings-thirteen-scene-export/actual-46863700302.json")
RECEIPT_BLOB="ccf5321968f28bec49f4a7f265aaecf2ed3abf41"
PASS="PASS_LEVEL9_EXACT_ORIGINAL_MATERIAL_EXPORT_EXPERIMENT"

def plan():
    extra=shape.plan()
    h=prior.cohort.pinned(RECEIPT,RECEIPT_BLOB)
    s,e,c=h["source"],h["actual_export"],h["same_export"];o=c["observation"]
    a.require(h["run"]==46863700302 and h["job"]==143399357215 and
              h["status"]=="PARTIAL_LEVEL9_TYPE_OUTSIDE_CONTRACT_AND_NONEXPORTABLE_MATERIAL" and
              h["actual_job_conclusion"]=="failure" and h["controls_passed"]==10 and h["code_pins_verified"]==32 and
              s["verified_files"]==7 and s["verified_bytes"]==prior.TOTAL and s["typed_source_material"] is True and
              e["actual_export_completed"] is True and c["status"]=="PARTIAL_LEVEL9_POINTER_SHAPE_DIAGNOSED" and
              c["source_unchanged"] is True and c["prior_fields_and_sun_match"] is True and
              c["same_export_mapping_proven"] is True and c["fields"]["fields_equal"]==19 and c["sun"]=={"status":"MATCH_NULL"} and
              o["first_pointer_shape_category"]=="type_outside_contract" and o["strict_pointer_parser_accepted"] is False and
              o["independent_material_trace"]=={"reason":"skybox_material_nonexportable","status":"UNKNOWN"} and
              o["independent_material_document"]=={"status":"NOT_REACHED"} and
              c["prior_35_provider_failure_cause_proven"] is False,"prior_nonexportable_receipt")
    return extra

def private_target(destination):
    prior.verify_staged(destination)
    _,_,target=prior.model(destination)
    a.require(isinstance(target,tuple) and len(target)==2 and target[0]=="sharedassets9.assets" and a.pid(target[1]),
              "exact_native_material_target")
    return target[1]

def write_target(path,ident):
    safe(path)
    a.require(a.pid(ident) and not path.exists(),"private_target_create")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="ascii") as f:f.write(str(ident)+"\n")

def verify_target(path,ident):
    safe(path)
    a.require(path.is_file() and 1<=path.stat().st_size<=22 and path.read_bytes()==(str(ident)+"\n").encode("ascii"),
              "private_target_pin")

def count_hits(log):
    safe(log)
    a.require(log.is_file() and 0<log.stat().st_size<=32*1024*1024,"private_export_log_budget")
    with log.open("r",encoding="utf8",errors="replace") as f:
        return sum(line.rstrip("\r\n")==patch.MARKER for line in f)

def assess(base,hits):
    a.require(type(hits) is int and hits>=0,"cache_match_count_schema")
    hit=hits>0
    ok=(hit and base.get("status")==prior.PASS and base.get("source_unchanged") is True and
        base.get("same_export_mapping_proven") is True and base.get("prior_fields_and_sun_match") is True and
        base.get("fields",{}).get("fields_equal")==19 and base.get("sun")=={"status":"MATCH_NULL"} and
        base.get("skybox",{}).get("status")=="MATCH_TYPED_ACTUAL_MATERIAL" and
        base.get("skybox",{}).get("typed_source_material") is True and
        base.get("skybox",{}).get("same_export_trace_matched") is True and
        base.get("skybox",{}).get("actual_material_document_verified") is True)
    return {"status":PASS if ok else "PARTIAL_LEVEL9_EXACT_CACHE_EXPERIMENT",
            "exact_native_target_cache_match_observed":hit,"target_cache_match_call_count":hits,
            "strict_typed_material_binding_verified":ok}

def run(x):
    plan()
    ident=private_target(x.destination)
    verify_target(x.target,ident)
    hits=count_hits(x.export_log)
    result=prior.run(x)
    decision=assess(result,hits)
    prior.verify_staged(x.destination)
    verify_target(x.target,ident)
    return {**result,**decision,"strict_comparator_status":result["status"],
            "native_target_reverified":True,"prior_35_provider_failure_cause_proven":False,
            "engine_cache_globally_disabled":False,"source_material_properties_fully_verified":False,
            "source_shader_program_equivalence_proven":False,"production_integration":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report","target","export-log"):
        p.add_argument("--"+k,type=Path,required=k in ("destination","report","target"))
    x=p.parse_args()
    try:
        plan()
        if x.mode=="stage":
            report=prior.authenticate(x.source,x.destination)
            write_target(x.target,private_target(x.destination))
            report["exact_native_target_staged_privately"]=True
        else:report=run(x)
    except Exception:report={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_LEVEL9_ORIGINAL_MATERIAL_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_LEVEL9_SOURCE_AUTHENTICATED",PASS) else 2
if __name__=="__main__":raise SystemExit(main())
