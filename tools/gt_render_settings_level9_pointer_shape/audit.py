"""Classify the exact first level9 exported pointer schema predicate.
No raw pointer components, IDs, paths, arbitrary keys or exceptions in reports.
Independent Material21 trace/document checks do not relax pointer acceptance.
"""
import argparse
import json
from pathlib import Path
from tools.gt_render_settings_level9_skybox import audit as prior
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_skybox_level38_exact_provider import resolve as r

RECEIPT=Path("clients/GT/sessions/20261202-render-settings-thirteen-scene-export/actual-46862084441.json")
RECEIPT_BLOB="1a96480b7a14b86c13b62503f1a374c64bb78736"
PASS="PASS_LEVEL9_TYPED_SKYBOX_POINTER_SHAPE"

def plan():
    extra=prior.plan()
    h=prior.cohort.pinned(RECEIPT,RECEIPT_BLOB)
    source,export,compare=h["source"],h["actual_export"],h["same_export"]
    a.require(h["run"]==46862084441 and h["job"]==143393711727 and
              h["status"]=="PARTIAL_LEVEL9_ACTUAL_POINTER_SCHEMA_REJECTED_REDUCED_SCOPE" and
              h["actual_job_conclusion"]=="failure" and h["controls_passed"]==11 and h["code_pins_verified"]==29 and
              source["verified_files"]==7 and source["verified_bytes"]==prior.TOTAL and
              source["typed_source_material"] is True and export["actual_export_completed"] is True and
              compare["status"]=="PARTIAL_LEVEL9_REDUCED_SCOPE" and compare["scene"]==prior.OWNER and
              compare["source_unchanged"] is True and compare["prior_fields_and_sun_match"] is True and
              compare["same_export_mapping_proven"] is True and compare["fields"]["fields_equal"]==19 and
              compare["sun"]=={"status":"MATCH_NULL"} and
              compare["skybox"]=={"phase":"actual_pointer","reason":"export_pointer_schema","status":"UNKNOWN"} and
              compare["same_35_provider_context"] is False and compare["prior_failure_cause_proven"] is False,
              "pointer_shape_prior_receipt")
    return extra

def shape(actual):
    """Mirror the existing strict predicate order. Return only fixed categories."""
    if "m_SkyboxMaterial" not in actual:return "field_missing"
    raw=actual["m_SkyboxMaterial"]
    if not isinstance(raw,dict):return "not_mapping"
    if "fileID" not in raw:return "file_id_missing"
    fid=raw["fileID"]
    if type(fid) is not int:return "file_id_not_integer"
    if not a.int64(fid):return "file_id_outside_int64"
    if fid==0:return "valid_null" if set(raw)=={"fileID"} else "null_with_extra_keys"
    if set(raw)=={"fileID"}:return "valid_local"
    if set(raw)!={"fileID","guid","type"}:return "external_key_set"
    guid=raw["guid"]
    if not isinstance(guid,str):return "guid_not_string"
    if not a.GUID.fullmatch(guid.lower()):return "guid_not_32_hex"
    if guid=="0"*32:return "guid_all_zero"
    ty=raw["type"]
    if type(ty) is not int:return "type_not_integer"
    if ty not in (2,3):return "type_outside_contract"
    return "valid_external"

def component_checks(raw,expected):
    """Compare each typed component in private; never serialize its value."""
    if not isinstance(raw,dict) or expected is None:return {}
    guid=raw.get("guid")
    fid=raw.get("fileID")
    ty=raw.get("type")
    return {"guid_equal":isinstance(guid,str) and guid.lower()==expected[0],
            "file_id_equal":a.int64(fid) and fid==expected[1],
            "type_equal":type(ty) is int and ty==expected[2]}

def inspect(src,actual,w1,material_doc):
    _,_,t=src
    a.require(t is not None and t[0]=="sharedassets9.assets","source_target_scope")
    first=shape(actual)
    strict=prior.diagnose(src,actual,w1,material_doc)
    valid=first in ("valid_null","valid_local","valid_external")
    # Cross-check the diagnostic against the actual unchanged parser.
    try:
        a.export_pointer(actual.get("m_SkyboxMaterial"))
        accepted=True
    except a.Rejected:
        accepted=False
    a.require(valid==accepted,"diagnostic_parser_disagreement")
    expected=None
    try:
        expected=a.material_mapping(w1,*t)
        trace={"status":"VERIFIED_UNIQUE_TYPED_MATERIAL_TRACE"}
    except Exception as e:
        trace={"status":"UNKNOWN","reason":prior.reason("material_trace",e)}
    doc={"status":"NOT_REACHED"}
    if expected is not None:
        try:
            material_doc(expected)
            doc={"status":"VERIFIED_ACTUAL_MATERIAL21_DOCUMENT"}
        except Exception as e:
            doc={"status":"UNKNOWN","reason":prior.reason("material_document",e)}
    return {"strict_skybox":strict,"first_pointer_shape_category":first,"strict_pointer_parser_accepted":accepted,
            "independent_material_trace":trace,"independent_material_document":doc,
            "typed_pointer_component_equalities":component_checks(actual.get("m_SkyboxMaterial"),expected)}

def run(x):
    report={"status":"INCONCLUSIVE","source_commit":prior.ZIP2_SHA,"scene":prior.OWNER,
            "reduced_provider_context":True,"same_35_provider_context":False,"prior_35_provider_failure_cause_proven":False,
            "same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,
            "device_pixels_proven":False,"original_assets_published":False,"XAPK":False}
    phase="receipt"
    try:
        plan()
        phase="source";prior.verify_staged(x.destination);src=prior.model(x.destination)
        phase="trace"
        st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        a.same_instance(st,w1,b02)
        a.require(st.get("nonexportable_render_settings_skipped")==0 and len(st["objects"])==1,"settings_trace_population")
        row=st["objects"][0]
        a.require(row.get("class_id")==104 and row.get("source")=={"owner":prior.OWNER,"path_id":src[0]},"settings_trace_identity")
        guid,fid,_=a.trace_pointer(row.get("export"))
        phase="scene_yaml"
        actual=a.doc_body(a.file_for_guid(x.project,guid,{".unity"}),104,fid,"RenderSettings")
        fields=a.field_report(src[1],actual);sun=a.null_sun(src[1],actual)
        def material_doc(p):
            a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
        phase="pointer_shape"
        observed=inspect(src,actual,w1,material_doc)
        phase="source_recheck";prior.verify_staged(x.destination)
        before=prior.cohort.pinned(RECEIPT,RECEIPT_BLOB)["same_export"]
        reg=fields==before["fields"] and sun==before["sun"]
        ok=(reg and fields["fields_equal"]==19 and sun=={"status":"MATCH_NULL"} and
            observed["strict_skybox"]["status"]=="MATCH_TYPED_ACTUAL_MATERIAL" and
            observed["strict_pointer_parser_accepted"] and
            observed["independent_material_trace"]["status"]=="VERIFIED_UNIQUE_TYPED_MATERIAL_TRACE" and
            observed["independent_material_document"]["status"]=="VERIFIED_ACTUAL_MATERIAL21_DOCUMENT")
        report.update(status=PASS if ok else "PARTIAL_LEVEL9_POINTER_SHAPE_DIAGNOSED",fields=fields,sun=sun,
                      observation=observed,source_unchanged=True,same_export_mapping_proven=True,prior_fields_and_sun_match=reg)
    except Exception:
        report.update(phase=phase,reason="unclassified_error")
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report"):
        p.add_argument("--"+k,type=Path,required=k in ("destination","report"))
    x=p.parse_args()
    try:
        plan()
        report=prior.authenticate(x.source,x.destination) if x.mode=="stage" else run(x)
    except Exception:report={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_LEVEL9_POINTER_SHAPE_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_LEVEL9_SOURCE_AUTHENTICATED",PASS) else 2
if __name__=="__main__":raise SystemExit(main())
