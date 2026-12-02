"""Focused level9 skybox diagnosis after partial thirteen-scene CPU export.
No identifiers, raw values, native names or exception text in aggregate output.
A reduced provider scope is a distinct experiment, not a replay of the 35-provider context.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
from scripts.w1_stage_zip2_owners import ZIP2_SHA,safe,stage,fingerprint
from tools.gt_render_settings_thirteen_scene_export import audit as cohort
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_skybox_level38_exact_provider import resolve as r
from tools.gt_remaining_scene_lighting import audit as scene

OWNER="level9"
BASE=("globalgamemanagers","globalgamemanagers.assets","sharedassets6.assets","level9","sharedassets9.assets","sharedassets10.assets")
EXTRA=cohort.EXTRA
TOTAL=sum(cohort.prior.PINS[n][0] for n in BASE)+115978112
RECEIPT=Path("clients/GT/sessions/20261202-render-settings-thirteen-scene-export/actual-46860123709.json")
RECEIPT_BLOB="83fe94891f24b639e8f355cf2c291a8f55d3aa91"
PASS="PASS_LEVEL9_TYPED_SKYBOX_REDUCED_SCOPE"
CODES={
    "actual_pointer":{"export_pointer_schema","ambiguous_export_null"},
    "material_trace":{"skybox_material_trace_missing_or_duplicate","skybox_material_nonexportable","skybox_material_trace_collapsed",
                      "trace_pointer_schema","trace_pointer_not_external","export_pointer_schema","ambiguous_export_null"},
    "material_document":{"unsafe_export_meta","ambiguous_export_guid","missing_or_duplicate_actual_guid","unexpected_export_document",
                         "not_yaml","bad_yaml_anchors","actual_native_document_missing_or_wrong_class","duplicate_yaml_field","actual_native_document_schema"},
}
def reason(phase,exc):
    if isinstance(exc,a.Rejected) and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in CODES.get(phase,set()):
        return exc.args[0]
    return "unclassified_rejection" if isinstance(exc,a.Rejected) else "unclassified_error"

def plan():
    extra=cohort.plan()
    h=cohort.pinned(RECEIPT,RECEIPT_BLOB)
    src,exp,cmp=h["source"],h["actual_export"],h["same_export"]
    a.require(h["run"]==46860123709 and h["job"]==143386890020 and h["status"]=="PARTIAL_THIRTEEN_SCENE_RENDER_SETTINGS_FIELDS_MATCH_LEVEL9_SKYBOX_UNRESOLVED" and
              h["actual_job_conclusion"]=="failure" and h["controls_passed"]==17 and h["code_pins_verified"]==25 and
              src["verified_files"]==35 and src["verified_bytes"]==275270948 and src["typed_material_targets_by_scene"]==11 and
              exp["actual_export_completed"] is True and cmp["source_unchanged"] is True and cmp["same_export_mapping_proven"] is True and
              cmp["fields_equal"]==247 and cmp["fields_drift"]==cmp["fields_unknown"]==0 and
              cmp["skybox_states"]=={"MATCH_TYPED_ACTUAL_MATERIAL":10,"MATCH_NULL":2,"UNKNOWN":1} and
              cmp["scenes"][OWNER]["skybox"]=={"status":"UNKNOWN","reason":"Rejected"} and
              cmp["scenes"][OWNER]["fields"]["fields_equal"]==19 and cmp["scenes"][OWNER]["sun"]=={"status":"MATCH_NULL"},
              "partial_receipt_scope")
    a.require(set(BASE)<set(cohort.prior.PINS) and len(BASE)==6 and EXTRA not in BASE and TOTAL==138982540,
              "reduced_scope")
    return extra

def verify_staged(destination):
    extra=plan()
    root=destination/"Raft_Data";safe(root)
    a.require(root.is_dir() and {p.name for p in root.iterdir()}==set(BASE)|{EXTRA},"staged_provider_population")
    for name in BASE:
        size,digest,blob=cohort.prior.PINS[name]
        a.require(scene.hash_file(root/name,size,blob)==digest,"staged_base_digest")
    safe(root/EXTRA)
    a.require((root/EXTRA).is_file() and fingerprint(root/EXTRA)==(extra["bytes"],extra["sha256"]),"staged_extra_digest")

def model(destination):
    import UnityPy
    root=destination/"Raft_Data"
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        env=UnityPy.load(str(root/OWNER))
        providers={"sharedassets9.assets":UnityPy.load(str(root/"sharedassets9.assets"))}
        return cohort.read_settings(env,OWNER,providers)

def authenticate(source,destination):
    extra=plan();r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data";safe(root)
    a.require(root.is_dir() and {p.name for p in root.iterdir()}==set(BASE)|{EXTRA},"source_provider_population")
    pins={}
    for name in BASE:
        size,digest,blob=cohort.prior.PINS[name]
        r.check_tree(source,"Raft/Raft_Data/"+name,blob,"blob")
        a.require(scene.hash_file(root/name,size,blob)==digest,"source_base_digest")
        pins["Raft_Data/"+name]=(size,digest)
    r.verify_payload(source,{"pin":extra,"provider":EXTRA})
    pins["Raft_Data/"+EXTRA]=(extra["bytes"],extra["sha256"])
    result=stage(source,destination,pins)
    a.require(not result["lfs_used"] and len(result["owners"])==7 and result["verified_bytes"]==TOTAL,"source_stage")
    verify_staged(destination)
    _,_,t=model(destination)
    a.require(t is not None and t[0]=="sharedassets9.assets","level9_material_target")
    verify_staged(destination)
    return {"status":"PASS_LEVEL9_SOURCE_AUTHENTICATED","verified_files":7,"verified_bytes":TOTAL,"verified_split_parts":3,
            "typed_source_material":True,"reduced_provider_context":True,"same_35_provider_context":False}

def diagnose(src,actual,w1,material_doc):
    """No relaxation: same typed trace and actual YAML checks, only phase labels."""
    _,d,t=src
    a.require(t is not None and t[0]=="sharedassets9.assets","source_target_scope")
    phase="actual_pointer"
    try:
        pointer=a.export_pointer(actual.get("m_SkyboxMaterial"))
        phase="material_trace"
        expected=a.material_mapping(w1,*t)
        phase="material_document"
        material_doc(expected)
        return r.compare_pointers(expected,pointer,True)
    except Exception as exc:
        return {"status":"UNKNOWN","phase":phase,"reason":reason(phase,exc)}

def run(x):
    report={"status":"INCONCLUSIVE","source_commit":ZIP2_SHA,"scene":OWNER,
            "reduced_provider_context":True,"same_35_provider_context":False,
            "prior_failure_cause_proven":False,"same_export_mapping_proven":False,
            "full_scene_provider_closure_proven":False,"Unity_import_verified":False,
            "device_pixels_proven":False,"original_assets_published":False,"XAPK":False}
    phase="source"
    try:
        verify_staged(x.destination);src=model(x.destination)
        phase="trace"
        st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        a.same_instance(st,w1,b02)
        a.require(st.get("nonexportable_render_settings_skipped")==0 and len(st["objects"])==1,"settings_trace_population")
        row=st["objects"][0]
        a.require(row.get("class_id")==104 and row.get("source")=={"owner":OWNER,"path_id":src[0]},"settings_trace_identity")
        guid,fid,_=a.trace_pointer(row.get("export"))
        phase="scene_yaml"
        actual=a.doc_body(a.file_for_guid(x.project,guid,{".unity"}),104,fid,"RenderSettings")
        fields=a.field_report(src[1],actual);sun=a.null_sun(src[1],actual)
        def material_doc(p):
            a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
        sky=diagnose(src,actual,w1,material_doc)
        phase="source_recheck"
        verify_staged(x.destination)
        prior=cohort.pinned(RECEIPT,RECEIPT_BLOB)["same_export"]["scenes"][OWNER]
        reg=fields==prior["fields"] and sun==prior["sun"]
        ok=reg and fields["fields_equal"]==19 and sun=={"status":"MATCH_NULL"} and sky["status"]=="MATCH_TYPED_ACTUAL_MATERIAL"
        report.update(status=PASS if ok else "PARTIAL_LEVEL9_REDUCED_SCOPE",fields=fields,sun=sun,skybox=sky,
                      source_unchanged=True,same_export_mapping_proven=True,prior_fields_and_sun_match=reg)
    except Exception:
        report.update(phase=phase,reason="unclassified_error")
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report"):
        p.add_argument("--"+k,type=Path,required=k in ("destination","report"))
    x=p.parse_args()
    try:report=authenticate(x.source,x.destination) if x.mode=="stage" else run(x)
    except Exception:report={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_LEVEL9_SKYBOX_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_LEVEL9_SOURCE_AUTHENTICATED",PASS) else 2
if __name__=="__main__":raise SystemExit(main())
