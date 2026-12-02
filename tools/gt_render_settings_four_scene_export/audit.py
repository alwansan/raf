"""Distinct levels6/34/35/36: authenticated original RenderSettings104.
Only bounded CPU source/export identity and scoped field comparisons.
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
from tools.gt_light_level6_same_export import audit as l6
from tools.gt_light_level34_export import audit as l34
from tools.gt_light_two_scene_export import audit as l35
from tools.gt_remaining_scene_lighting import audit as scene

OWNERS=("level6","level34","level35","level36")
EXTRA="sharedassets0.assets"
TOTAL=350268421
COUNT=13
PARTS=8
PASS="PASS_FOUR_DISTINCT_SCENE_RENDER_SETTINGS_SAME_EXPORT"
RECEIPTS=(
    ("clients/GT/sessions/20261202-light-level6-extended-export/actual-46842073351.json","be34e67ce6e70dca2cfbb642cabae3486115ef22",46842073351,"PASS_LEVEL6_EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT",("level6",),l6.PINS,11953117),
    ("clients/GT/sessions/20261202-light-level34-extended-export/actual-46837545696.json","b906a13d72b5b414549b279cdde793125991ab3f",46837545696,"PASS_LEVEL34_EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT",("level34",),l34.PINS,102089584),
    ("clients/GT/sessions/20261202-light-extended-export/actual-46836066982.json","ebe21a7a14c0f576de390a77d6368de0f8944b9b",46836066982,"PASS_EXTENDED_LIGHT_REQUIRED_SOURCE_EXPORT",("level35","level36"),l35.PINS,165652924),
)
LATEST=Path("clients/GT/sessions/20261202-render-settings-thirteen-scene-export/actual-46865454610.json")
LATEST_BLOB="cd885d4f68717dff24090518a7eca00ae2b836ec"
SCENES=Path("tools/gt_remaining_scene_lighting/pins.json")
SCENES_BLOB="5113b42905333c70e7ba2c1aa2cdfc4b0f7f39c1"
require=a.require

def merge_pins(groups):
    out={}
    for group in groups:
        for name,pin in group.items():
            require(name not in out or out[name]==pin,"conflicting_prior_provider_pin")
            out[name]=pin
    return out

def plan():
    old.plan()
    latest=old.pinned(LATEST,LATEST_BLOB)
    require(latest["run"]==46865454610 and latest["status"]=="PASS_LEVEL9_EXACT_ORIGINAL_MATERIAL_EXPORT_EXPERIMENT" and
            latest["same_export"]["strict_typed_material_binding_verified"] is True and
            latest["independent"]["unique_scene_coverage"]["distinct_completed_scoped_render_settings"]==15,"level9_prior_receipt")
    census=old.pinned(old.OBS,old.OBS_BLOB)
    for owner in OWNERS:
        row=census["scenes"][owner[5:]]
        require(row["source_verified"] is True and row["source_unchanged"] is True and
                row["status"]=="OBSERVED" and row["known_fields"]==19 and
                row["fields"]=={k:"schema_known" for k in a.FIELDS} and row["sun"]=="null" and
                row["skybox"]=={"status":"external_provider_identified_not_typed","provider":EXTRA},"census_scene_scope")
    for path,digest,run,status,owners,pins,total in RECEIPTS:
        h=old.pinned(Path(path),digest)
        s=h["official_source"];c=h["official_extended"]
        require(h["run"]==run and h["status"]==status and s["source_commit"]==ZIP2_SHA and
                s["manifest_blob"]==a.MANIFEST and s["verified_files"]==len(pins) and
                s["verified_bytes"]==total==sum(v[0] for v in pins.values()) and
                h["official_export"]["actual_export_completed"] is True and c["source_unchanged"] is True and
                set(c["levels"])==set(owners),"historical_provider_scope")
    known=merge_pins(x[5] for x in RECEIPTS)
    catalog=r.catalog()
    scene_rows=old.pinned(SCENES,SCENES_BLOB)["levels"]
    all_metadata={**catalog,**{"level"+str(p["level"]):p for p in scene_rows}}
    pins={}
    for name,record in known.items():
        if name=="globalgamemanagers":
            pins[name]={"kind":"plain","bytes":record[0],"sha256":record[1],"git_object":record[2]}
            continue
        p=all_metadata[name]
        require((p["bytes"],p["sha256"],p["git_object"] if p["kind"]=="plain" else None)==record,"provider_metadata_drift")
        pins[name]=p
    require(EXTRA not in pins,"unexpected_base_extra")
    pins[EXTRA]=catalog[EXTRA]
    require(len(pins)==COUNT and sum(p["bytes"] for p in pins.values())==TOTAL and
            sum(len(p.get("parts",[])) for p in pins.values())==PARTS and
            {n for n in pins if n.startswith("level")}==set(OWNERS),"provider_scope")
    for name,prior in ((l34.SPLIT,l34),(l35.SPLIT,l35)):
        p=pins[name]
        require(p["kind"]=="split" and p["git_object"]==prior.SPLIT_TREE and
                {x["name"]:(x["bytes"],x["blob"]) for x in p["parts"]}==prior.PARTS,"historical_split_scope")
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

def model(env,provider):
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
        return {owner:model(UnityPy.load(str(root/owner)),provider) for owner in OWNERS}

def authenticate(source,destination):
    pins=plan();r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data";safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(pins),"source_provider_population")
    for name,p in pins.items():r.verify_payload(source,{"provider":name,"pin":p})
    result=stage(source,destination,{"Raft_Data/"+name:(p["bytes"],p["sha256"]) for name,p in pins.items()})
    require(not result["lfs_used"] and len(result["owners"])==COUNT and result["verified_bytes"]==TOTAL,"source_stage")
    verify_staged(destination,pins)
    rows=models(destination)
    require(set(rows)==set(OWNERS) and all(row[2][0]==EXTRA for row in rows.values()),"typed_source_population")
    verify_staged(destination,pins)
    return {"status":"PASS_FOUR_SCENE_SOURCE_AUTHENTICATED","source_commit":ZIP2_SHA,"manifest_blob":a.MANIFEST,
            "verified_files":COUNT,"verified_bytes":TOTAL,"verified_split_parts":PARTS,"typed_material_targets_by_scene":4,
            "null_sun_scenes":4,"full_scene_provider_closure_proven":False}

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
    require(equal+drift+unknown==76,"field_report_population")
    sun=Counter(x["sun"]["status"] for x in reports.values())
    sky=Counter(x["skybox"]["status"] for x in reports.values())
    ok=(equal==76 and drift==unknown==0 and sun=={"MATCH_NULL":4} and sky=={"MATCH_TYPED_ACTUAL_MATERIAL":4})
    return {"status":PASS if ok else "PARTIAL_OR_DRIFT_FOUR_SCENE_RENDER_SETTINGS","scene_count":4,
            "fields_equal":equal,"fields_drift":drift,"fields_unknown":unknown,"sun_states":dict(sun),"skybox_states":dict(sky),
            "typed_material_identity_verified_all_external_scenes":ok}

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
        results={}
        for owner in OWNERS:
            guid,fid,_=mapping[owner]
            actual=a.doc_body(a.file_for_guid(x.project,guid,{".unity"}),104,fid,"RenderSettings")
            results[owner]=old.compare_one(rows[owner],actual,w1,material_doc)
        phase="source_recheck";verify_staged(x.destination,pins)
        report.update(summarize(results),scenes=results,source_unchanged=True,
                      same_export_mapping_proven=True,distinct_scene_guids=True)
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
    print("GT_RENDER_SETTINGS_FOUR_"+x.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in ("PASS_FOUR_SCENE_SOURCE_AUTHENTICATED",PASS) else 2
if __name__=="__main__":raise SystemExit(main())
