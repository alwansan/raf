"""Distinct remaining fifteen later scenes, bounded CPU RenderSettings proof.
The adjacent-provider context is a fixed diagnostic selection, not a complete
dependency graph. Every non-null Skybox target must be resolved natively.
"""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
from scripts.w1_stage_zip2_owners import ZIP2_SHA,stage,fingerprint,safe
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_skybox_level38_exact_provider import resolve as r
from tools.gt_render_settings_thirteen_scene_export import audit as old
from tools.gt_remaining_scene_lighting import audit as scene

LEVELS=(7,11,13,14,15,16,17,18,19,20,21,22,23,29,30)
OWNERS=tuple("level"+str(n) for n in LEVELS)
NULLS={"level"+str(n) for n in (7,13,14,15,16,17)}
EXTRA="sharedassets0.assets"
TOTAL=345220901
COUNT=38
PARTS=5
PASS="PASS_REMAINING_FIFTEEN_LATER_SCENE_RENDER_SETTINGS_SAME_EXPORT"
LATEST=Path("clients/GT/sessions/20261202-render-settings-four-scene-export/actual-46867287777.json")
LATEST_BLOB="84040bb229b0141a751894dc8629e71ee52f93a7"
SCENES=Path("tools/gt_remaining_scene_lighting/pins.json")
SCENES_BLOB="5113b42905333c70e7ba2c1aa2cdfc4b0f7f39c1"
require=a.require

def selected_names():
    return {"globalgamemanagers","globalgamemanagers.assets","sharedassets6.assets",EXTRA,
            *OWNERS,*(f"sharedassets{i}.assets" for n in LEVELS for i in (n,n+1))}

def plan():
    old.plan()
    latest=old.pinned(LATEST,LATEST_BLOB)
    c=latest["same_export"];p=latest["independent"]
    require(latest["run"]==46867287777 and latest["status"]=="PASS_FOUR_DISTINCT_SCENE_RENDER_SETTINGS_SAME_EXPORT" and
            c["source_unchanged"] is True and c["fields_equal"]==76 and c["fields_drift"]==c["fields_unknown"]==0 and
            c["typed_material_identity_verified_all_external_scenes"] is True and
            p["distinct_completed_scoped_render_settings"]==19 and p["remaining_later"]==list(LEVELS) and
            p["remaining_early"]==list(range(6)) and len(set(p["completed_levels"]))==19 and
            sorted(p["completed_levels"]+p["remaining_later"]+p["remaining_early"])==list(range(40)),
            "prior_coverage_partition")
    census=old.pinned(old.OBS,old.OBS_BLOB)
    for owner in OWNERS:
        row=census["scenes"][owner[5:]]
        expected={"status":"null"} if owner in NULLS else {"status":"external_provider_identified_not_typed","provider":EXTRA}
        require(row["source_verified"] is True and row["source_unchanged"] is True and
                row["status"]=="OBSERVED" and row["known_fields"]==19 and
                row["fields"]=={k:"schema_known" for k in a.FIELDS} and row["sun"]=="null" and row["skybox"]==expected,
                "census_scene_scope")
    catalog=r.catalog()
    rows=old.pinned(SCENES,SCENES_BLOB)["levels"]
    require([x["level"] for x in rows]==list(range(6,40)),"all_later_scene_pins")
    size,digest,oid=old.prior.PINS["globalgamemanagers"]
    metadata={**catalog,**{"level"+str(x["level"]):x for x in rows},
              "globalgamemanagers":{"kind":"plain","bytes":size,"sha256":digest,"git_object":oid}}
    pins={k:metadata[k] for k in sorted(selected_names())}
    require(len(pins)==COUNT and sum(p["bytes"] for p in pins.values())==TOTAL and
            sum(len(p.get("parts",[])) for p in pins.values())==PARTS and
            sum(p["kind"]=="plain" for p in pins.values())==36 and
            {n for n in pins if n.startswith("level")}==set(OWNERS) and
            {n for n,p in pins.items() if p["kind"]=="split"}=={"level30",EXTRA},
            "provider_scope")
    return pins

def verify_staged(destination,pins):
    root=destination/"Raft_Data";safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(pins),"staged_provider_population")
    for name,p in pins.items():
        path=root/name;safe(path)
        require(path.is_file(),"staged_file")
        if p["kind"]=="plain":
            require(scene.hash_file(path,p["bytes"],p["git_object"])==p["sha256"],"staged_plain_digest")
        else:require(fingerprint(path)==(p["bytes"],p["sha256"]),"staged_split_digest")

def model(env,provider,owner):
    require(owner in OWNERS,"scene_owner")
    table=env.file.objects
    require(len(table)<=scene.MAX_OBJECTS,"scene_object_budget")
    rows=[o for o in table.values() if scene.kind(o)[0]=="RenderSettings" or scene.kind(o)[1]==104]
    require(len(rows)==1 and scene.kind(rows[0])==("RenderSettings",104),"source_settings_population")
    obj=rows[0];i=obj.path_id
    require(a.pid(i) and table.get(i) is obj,"source_settings_identity")
    d=scene.tree(obj)
    require(isinstance(d,dict),"source_settings_typetree")
    for k in a.FIELDS:
        require(k in d,"source_field_missing")
        a.scalar(k,d[k])
    require(a.source_pointer(d.get("m_Sun")) is None,"source_sun_not_null")
    target=a.source_pointer(d.get("m_SkyboxMaterial"))
    if owner in NULLS:
        require(target is None,"expected_null_skybox")
        return i,d,None
    require(target is not None and target[0]>0,"expected_external_skybox")
    slot,ident=target
    refs=getattr(env.file,"externals",None)
    require(isinstance(refs,(list,tuple)) and slot<=len(refs),"source_external_slot")
    raw=getattr(refs[slot-1],"path",None)
    require(isinstance(raw,str) and 0<len(raw)<=4096 and not any(ord(c)<32 or ord(c)==127 for c in raw),"external_path_schema")
    name=raw.replace("\\","/").rsplit("/",1)[-1]
    require(name==EXTRA,"census_provider_drift")
    targets=provider.file.objects
    require(ident in targets and scene.kind(targets[ident])==("Material",21) and
            targets[ident].path_id==ident and scene.tree(targets[ident]) is not None,"source_target_not_typed_material")
    return i,d,(name,ident)

def models(destination):
    import UnityPy
    root=destination/"Raft_Data"
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        provider=UnityPy.load(str(root/EXTRA))
        return {owner:model(UnityPy.load(str(root/owner)),provider,owner) for owner in OWNERS}

def authenticate(source,destination):
    pins=plan();r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data";safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(pins),"source_provider_population")
    for name,p in pins.items():r.verify_payload(source,{"provider":name,"pin":p})
    result=stage(source,destination,{"Raft_Data/"+name:(p["bytes"],p["sha256"]) for name,p in pins.items()})
    require(not result["lfs_used"] and len(result["owners"])==COUNT and result["verified_bytes"]==TOTAL,"source_stage")
    verify_staged(destination,pins)
    rows=models(destination)
    require(set(rows)==set(OWNERS) and all((row[2] is None if k in NULLS else row[2] is not None and row[2][0]==EXTRA) for k,row in rows.items()),"typed_source_population")
    verify_staged(destination,pins)
    return {"status":"PASS_REMAINING_LATER_SOURCE_AUTHENTICATED","source_commit":ZIP2_SHA,"manifest_blob":a.MANIFEST,
            "verified_files":COUNT,"verified_bytes":TOTAL,"verified_split_parts":PARTS,"typed_material_targets_by_scene":9,
            "null_sun_scenes":15,"null_skybox_scenes":6,"full_scene_provider_closure_proven":False}

def mappings(rows,st,w1,b02):
    require(set(rows)==set(OWNERS),"source_scene_population");a.same_instance(st,w1,b02)
    require(st.get("nonexportable_render_settings_skipped")==0 and len(st["objects"])==len(OWNERS),"settings_trace_population")
    out={};guids=set()
    for row in st["objects"]:
        require(isinstance(row,dict) and row.get("class_id")==104 and isinstance(row.get("source"),dict),"settings_trace_schema")
        source=row["source"];owner=source.get("owner")
        require(isinstance(owner,str) and owner in rows and owner not in out and source=={"owner":owner,"path_id":rows[owner][0]},"settings_trace_identity")
        p=a.trace_pointer(row.get("export"))
        require(p[0] not in guids,"cross_scene_guid_alias")
        guids.add(p[0]);out[owner]=p
    require(set(out)==set(OWNERS),"settings_trace_scene_population")
    return out

def summarize(reports):
    require(set(reports)==set(OWNERS),"report_population")
    equal=sum(x["fields"]["fields_equal"] for x in reports.values())
    drift=sum(len(x["fields"]["field_mismatches"]) for x in reports.values())
    unknown=sum(len(x["fields"]["field_unknown"]) for x in reports.values())
    require(equal+drift+unknown==285,"field_report_population")
    sun=Counter(x["sun"]["status"] for x in reports.values())
    sky=Counter(x["skybox"]["status"] for x in reports.values())
    expected=all(reports[k]["skybox"]["status"]==("MATCH_NULL" if k in NULLS else "MATCH_TYPED_ACTUAL_MATERIAL") for k in OWNERS)
    ok=(equal==285 and drift==unknown==0 and sun=={"MATCH_NULL":15} and sky=={"MATCH_NULL":6,"MATCH_TYPED_ACTUAL_MATERIAL":9} and expected)
    return {"status":PASS if ok else "PARTIAL_OR_DRIFT_REMAINING_LATER_RENDER_SETTINGS","scene_count":15,
            "fields_equal":equal,"fields_drift":drift,"fields_unknown":unknown,"sun_states":dict(sun),"skybox_states":dict(sky),
            "typed_material_identity_verified_all_external_scenes":ok}

# A scene document failure must never mask the remaining scene observations.
_SCENE_REASONS=frozenset({
    "unsafe_export_meta","ambiguous_export_guid","missing_or_duplicate_actual_guid",
    "unexpected_export_document","duplicate_yaml_field","not_yaml","bad_yaml_anchors",
    "actual_native_document_missing_or_wrong_class","actual_native_document_schema",
})

def scene_failure(exc):
    if isinstance(exc,a.Rejected):
        reason=str(exc)
        return reason if reason in _SCENE_REASONS else "unclassified_rejection"
    if isinstance(exc,UnicodeError):return "document_encoding"
    if isinstance(exc,OSError):return "document_io"
    import yaml
    if isinstance(exc,yaml.YAMLError):return "document_yaml_parse"
    return "unclassified_error"

def collect_scene_reports(rows,mapping,w1,project,material_doc):
    require(set(rows)==set(mapping)==set(OWNERS),"diagnostic_population")
    results={};failures={}
    for owner in OWNERS:
        phase="scene_guid_lookup"
        try:
            guid,fid,_=mapping[owner]
            path=a.file_for_guid(project,guid,{".unity"})
            phase="scene_yaml"
            actual=a.doc_body(path,104,fid,"RenderSettings")
            phase="scene_comparison"
            results[owner]=old.compare_one(rows[owner],actual,w1,material_doc)
        except Exception as exc:
            failures[owner]={"phase":phase,"reason":scene_failure(exc)}
    return results,failures

def diagnostic_summary(results,failures):
    require(not(set(results)&set(failures)) and (set(results)|set(failures))==set(OWNERS),"diagnostic_partition")
    if not failures:
        return {**summarize(results),"scene_documents_compared":15,"scene_documents_unresolved":0,
                "fields_unobserved":0,"scene_failure_categories":{}}
    equal=sum(x["fields"]["fields_equal"] for x in results.values())
    drift=sum(len(x["fields"]["field_mismatches"]) for x in results.values())
    unknown=sum(len(x["fields"]["field_unknown"]) for x in results.values())
    unobserved=19*len(failures)
    require(equal+drift+unknown+unobserved==285,"diagnostic_field_population")
    return {"status":"PARTIAL_SCENE_DOCUMENTS_UNRESOLVED","scene_count":15,
            "scene_documents_compared":len(results),"scene_documents_unresolved":len(failures),
            "fields_equal":equal,"fields_drift":drift,"fields_unknown":unknown,
            "fields_unobserved":unobserved,
            "sun_states":dict(Counter(x["sun"]["status"] for x in results.values())),
            "skybox_states":dict(Counter(x["skybox"]["status"] for x in results.values())),
            "scene_failure_categories":dict(Counter(v["phase"]+"/"+v["reason"] for v in failures.values())),
            "typed_material_identity_verified_all_external_scenes":False}


def compare(x):
    report={"status":"INCONCLUSIVE","source_commit":ZIP2_SHA,"same_export_mapping_proven":False,
            "full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,
            "original_assets_published":False,"production_integration":False,"XAPK":False}
    phase="source"
    try:
        pins=plan();verify_staged(x.destination,pins);rows=models(x.destination)
        phase="trace";st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        mapping=mappings(rows,st,w1,b02)
        phase="actual_yaml";docs={}
        def material_doc(p):
            if p not in docs:
                a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
                docs[p]=True
        results,failures=collect_scene_reports(rows,mapping,w1,x.project,material_doc)
        phase="source_recheck";verify_staged(x.destination,pins)
        report.update(diagnostic_summary(results,failures),scenes=results,scene_failures=failures,
                      source_unchanged=True,same_instance_trace_mapping_proven=True,
                      same_export_mapping_proven=not failures,distinct_scene_guids=True)
    except Exception:
        report.update(phase=phase,reason="unclassified_error")
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report"):
        p.add_argument("--"+k,type=Path,required=k in ("destination","report"))
    x=p.parse_args()
    try:report=authenticate(x.source,x.destination) if x.mode=="stage" else compare(x)
    except Exception:report={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_REMAINING_LATER_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_REMAINING_LATER_SOURCE_AUTHENTICATED",PASS) else 2
if __name__=="__main__":raise SystemExit(main())
