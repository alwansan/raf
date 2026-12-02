"""G6: thirteen distinct RenderSettings104 records, bounded CPU same-export proof.
Source values and native IDs stay in the disposable private export.
"""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path

from scripts.w1_stage_zip2_owners import ZIP2_SHA, fingerprint, safe, stage
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_light_thirteen_scene_export import audit as prior
from tools.gt_remaining_scene_lighting import audit as scene
from tools.gt_skybox_level38_exact_provider import resolve as r

LEVELS=(8,9,10,12,25,26,27,28,31,32,33,37,39)
OWNERS=tuple("level"+str(n) for n in LEVELS)
GROUPS={"null":(10,12),"sharedassets9.assets":(9,),
        "sharedassets0.assets":(8,25,26,27,28,31,32,33,37,39)}
EXPECTED={"level"+str(n):k for k,ns in GROUPS.items() for n in ns}
EXTRA="sharedassets0.assets"
CENSUS=Path("clients/GT/sessions/20261202-render-settings-source-census/actual-46853716157.json")
CENSUS_BLOB="8cc45d6ed792bac6daa9e9d01335cd7888c5dcd9"
OBS=Path("clients/GT/sessions/20261202-render-settings-source-census/observed-46853716157.json")
OBS_BLOB="28fdbbab204c72717f22628b8332621f076609d1"
PREVIOUS=Path("clients/GT/sessions/20261202-light-thirteen-scene-export/actual-46829206776.json")
PREVIOUS_BLOB="8188b16a607d13553e10fd17ea179a08cfd69262"
PASS="PASS_THIRTEEN_SCENE_RENDER_SETTINGS_SAME_EXPORT"
require=a.require

def pinned(path,digest):
    safe(path)
    raw=path.read_bytes()
    require(r.blob(raw)==digest,"receipt_blob_pin")
    return json.loads(raw)

def plan():
    h=pinned(CENSUS,CENSUS_BLOB)
    o=pinned(OBS,OBS_BLOB)
    p=pinned(PREVIOUS,PREVIOUS_BLOB)
    c=r.catalog()
    n=h["independent"]["next"]
    require(h["run"]==46853716157 and h["job"]==143364713385 and
            h["status"]=="PASS_SELECTED_SOURCE_SETTINGS_SCHEMA_AND_PROVIDER_PLANNING" and
            h["observed_blob"]==OBS_BLOB and h["independent"]["negative_controls_passed"]==15 and
            o["source_commit"]==ZIP2_SHA and o["external_material_identity_verified"] is False and
            o["same_export_mapping_proven"] is False and o["known_fields"]==608 and o["unknown_fields"]==0,
            "census_identity")
    require(n["levels"]==list(LEVELS) and n["prior_run"]==46829206776 and n["actual_export"] is False and
            n["planned_fields"]==247 and n["planned_null_sun"]==13 and n["planned_null_skybox"]==2 and
            n["planned_typed_material"]==11 and n["planned_providers"]==35 and n["planned_bytes"]==275270948,
            "planned_scope")
    for level in LEVELS:
        row=o["scenes"][str(level)]
        owner="level"+str(level);expected=EXPECTED[owner]
        sky={"status":"null"} if expected=="null" else {"status":"external_provider_identified_not_typed","provider":expected}
        require(row["source_verified"] is True and row["source_unchanged"] is True and
                row["status"]=="OBSERVED" and row["known_fields"]==len(a.FIELDS)==19 and
                row["fields"]=={k:"schema_known" for k in a.FIELDS} and row["sun"]=="null" and row["skybox"]==sky,
                "census_scene_scope")
    require(p["run"]==46829206776 and p["status"]=="PASS_THIRTEEN_SCENE_LIGHT_SAME_EXPORT" and
            p["official_source"]["source_commit"]==ZIP2_SHA and p["official_source"]["manifest_blob"]==a.MANIFEST and
            p["official_source"]["verified_files"]==len(prior.PINS)==34 and
            p["official_source"]["verified_bytes"]==sum(v[0] for v in prior.PINS.values())==159292836 and
            p["official_export"]["actual_export_completed"] is True and
            p["official_same_export"]["source_unchanged"] is True and
            set(p["official_same_export"]["levels"])==set(OWNERS),
            "historical_provider_scope")
    extra=c[EXTRA]
    require(EXTRA not in prior.PINS and extra["kind"]=="split" and extra["bytes"]==115978112 and
            len(extra["parts"])==3 and sum(x["bytes"] for x in extra["parts"])==extra["bytes"],
            "extra_provider_scope")
    q=c["sharedassets9.assets"]
    require(q["kind"]=="plain" and list(prior.PINS["sharedassets9.assets"])==[q["bytes"],q["sha256"],q["git_object"]],
            "existing_provider_scope")
    return extra

def verify_staged(destination):
    extra=plan()
    root=destination/"Raft_Data"
    safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(prior.PINS)|{EXTRA},"staged_provider_population")
    for name,(size,digest,blob) in prior.PINS.items():
        require(scene.hash_file(root/name,size,blob)==digest,"staged_base_digest")
    safe(root/EXTRA)
    require((root/EXTRA).is_file() and fingerprint(root/EXTRA)==(extra["bytes"],extra["sha256"]),"staged_extra_digest")

def target(env,data,owner,providers):
    require(owner in EXPECTED,"scene_owner")
    pointer=a.source_pointer(data.get("m_SkyboxMaterial"))
    expected=EXPECTED[owner]
    if expected=="null":
        require(pointer is None,"expected_null_skybox")
        return None
    require(pointer is not None and pointer[0]>0,"expected_external_skybox")
    slot,ident=pointer
    refs=getattr(env.file,"externals",None)
    require(isinstance(refs,(list,tuple)) and slot<=len(refs),"source_external_slot")
    raw=getattr(refs[slot-1],"path",None)
    require(isinstance(raw,str) and 0<len(raw)<=4096 and not any(ord(x)<32 or ord(x)==127 for x in raw),"external_path_schema")
    name=raw.replace("\\","/").rsplit("/",1)[-1]
    require(name==expected and name in providers,"census_provider_drift")
    table=providers[name].file.objects
    require(ident in table and scene.kind(table[ident])==("Material",21) and
            table[ident].path_id==ident and scene.tree(table[ident]) is not None,"source_target_not_typed_material")
    return name,ident

def read_settings(env,owner,providers):
    table=env.file.objects
    require(len(table)<=scene.MAX_OBJECTS,"scene_object_budget")
    rs=[o for o in table.values() if scene.kind(o)[0]=="RenderSettings" or scene.kind(o)[1]==104]
    require(len(rs)==1 and scene.kind(rs[0])==("RenderSettings",104),"source_settings_population")
    obj=rs[0];i=obj.path_id
    require(a.pid(i) and table.get(i) is obj,"source_settings_identity")
    d=scene.tree(obj)
    require(isinstance(d,dict),"source_settings_typetree")
    for k in a.FIELDS:
        require(k in d,"source_field_missing")
        a.scalar(k,d[k])
    require(a.source_pointer(d.get("m_Sun")) is None,"source_sun_not_null")
    return i,d,target(env,d,owner,providers)

def source_models(destination):
    import UnityPy
    root=destination/"Raft_Data"
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        providers={k:UnityPy.load(str(root/k)) for k in (EXTRA,"sharedassets9.assets")}
        result={}
        for owner in OWNERS:
            env=UnityPy.load(str(root/owner))
            result[owner]=read_settings(env,owner,providers)
    return result

def authenticate(source,destination):
    extra=plan()
    r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data"
    safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(prior.PINS)|{EXTRA},"source_provider_population")
    for name,(size,digest,blob) in prior.PINS.items():
        r.check_tree(source,"Raft/Raft_Data/"+name,blob,"blob")
        require(scene.hash_file(root/name,size,blob)==digest,"source_base_digest")
    r.verify_payload(source,{"pin":extra,"provider":EXTRA})
    pins=prior.stage_pins(prior.PINS)
    pins["Raft_Data/"+EXTRA]=(extra["bytes"],extra["sha256"])
    result=stage(source,destination,pins)
    require(not result["lfs_used"] and len(result["owners"])==35 and result["verified_bytes"]==275270948,"source_stage")
    verify_staged(destination)
    models=source_models(destination)
    require(sum(row[2] is not None for row in models.values())==11,"typed_source_population")
    verify_staged(destination)
    return {"source_commit":ZIP2_SHA,"manifest_blob":a.MANIFEST,"verified_files":35,"verified_bytes":275270948,
            "verified_split_parts":3,"typed_material_targets_by_scene":11,"null_skybox_scenes":2,"null_sun_scenes":13,
            "full_scene_provider_closure_proven":False}

def mappings(models,st,w1,b02):
    require(set(models)==set(OWNERS),"source_scene_population")
    a.same_instance(st,w1,b02)
    require(st.get("nonexportable_render_settings_skipped")==0 and len(st["objects"])==len(OWNERS),"settings_trace_population")
    out={};guids=set()
    for row in st["objects"]:
        require(isinstance(row,dict) and row.get("class_id")==104 and isinstance(row.get("source"),dict),"settings_trace_schema")
        s=row["source"];owner=s.get("owner")
        require(isinstance(owner,str) and owner in models and owner not in out and s=={"owner":owner,"path_id":models[owner][0]},
                "settings_trace_identity")
        p=a.trace_pointer(row.get("export"))
        require(p[0] not in guids,"cross_scene_guid_alias")
        guids.add(p[0]);out[owner]=p
    require(set(out)==set(OWNERS),"settings_trace_scene_population")
    return out

def compare_one(src,actual,w1,material_doc):
    _,d,target_identity=src
    report={"fields":a.field_report(d,actual),"sun":a.null_sun(d,actual)}
    try:
        actual_pointer=a.export_pointer(actual.get("m_SkyboxMaterial"))
        if target_identity is None:
            sky={"status":"MATCH_NULL" if actual_pointer is None else "DRIFT_NULL_TO_NON_NULL"}
        else:
            expected=a.material_mapping(w1,*target_identity)
            material_doc(expected)
            sky=r.compare_pointers(expected,actual_pointer,True)
    except Exception as e:
        sky={"status":"UNKNOWN","reason":type(e).__name__}
    report["skybox"]=sky
    return report

def summarize(reports):
    require(set(reports)==set(OWNERS),"report_population")
    equal=sum(x["fields"]["fields_equal"] for x in reports.values())
    drift=sum(len(x["fields"]["field_mismatches"]) for x in reports.values())
    unknown=sum(len(x["fields"]["field_unknown"]) for x in reports.values())
    require(equal+drift+unknown==247,"field_report_population")
    sun=Counter(x["sun"]["status"] for x in reports.values())
    sky=Counter(x["skybox"]["status"] for x in reports.values())
    expected=all(reports[k]["skybox"]["status"]==("MATCH_NULL" if EXPECTED[k]=="null" else "MATCH_TYPED_ACTUAL_MATERIAL") for k in OWNERS)
    ok=equal==247 and drift==unknown==0 and sun=={"MATCH_NULL":13} and sky=={"MATCH_NULL":2,"MATCH_TYPED_ACTUAL_MATERIAL":11} and expected
    return {"status":PASS if ok else "PARTIAL_OR_DRIFT_RENDER_SETTINGS","fields_equal":equal,"fields_drift":drift,"fields_unknown":unknown,
            "sun_states":dict(sun),"skybox_states":dict(sky),"scene_count":13,
            "typed_material_identity_verified_all_external_scenes":ok}

def compare(x):
    report={"status":"INCONCLUSIVE","source_commit":ZIP2_SHA,"same_export_mapping_proven":False,
            "full_scene_provider_closure_proven":False,"Unity_import_verified":False,
            "device_pixels_proven":False,"original_assets_published":False,"XAPK":False}
    phase="source"
    try:
        verify_staged(x.destination)
        models=source_models(x.destination)
        phase="trace"
        st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        mapping=mappings(models,st,w1,b02)
        phase="actual_yaml"
        docs={}
        def material_doc(p):
            if p not in docs:
                mat=a.file_for_guid(x.project,p[0],{".mat",".asset"})
                a.doc_body(mat,21,p[1],"Material")
                docs[p]=True
        results={}
        for owner in OWNERS:
            guid,fid,_=mapping[owner]
            path=a.file_for_guid(x.project,guid,{".unity"})
            actual=a.doc_body(path,104,fid,"RenderSettings")
            results[owner]=compare_one(models[owner],actual,w1,material_doc)
        phase="source_recheck"
        verify_staged(x.destination)
        report.update(summarize(results),scenes=results,source_unchanged=True,
                      same_export_mapping_proven=True,distinct_scene_guids=True)
    except Exception as e:
        report.update(status="INCONCLUSIVE",phase=phase,reason=type(e).__name__)
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","destination","project","trace","w1","b02","report"):
        p.add_argument("--"+k,type=Path,required=k in ("destination","report"))
    x=p.parse_args()
    try:
        report=authenticate(x.source,x.destination) if x.mode=="stage" else compare(x)
        if x.mode=="stage":report["status"]="PASS_SOURCE_AUTHENTICATED"
    except Exception as e:
        report={"status":"INCONCLUSIVE","phase":x.mode,"reason":type(e).__name__}
    x.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_THIRTEEN_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_SOURCE_AUTHENTICATED",PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
