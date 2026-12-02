"""Only unresolved level30, exact source and strict original document reader."""
import argparse,contextlib,hashlib,json,os
from pathlib import Path
from tools.gt_render_settings_remaining_later_export import audit as b
from tools.gt_ambient_level38_same_export import stage_trace as trace
a=b.a
require=a.require
OWNER="level30"
NAMES={"globalgamemanagers","globalgamemanagers.assets","sharedassets6.assets","sharedassets0.assets",OWNER,"sharedassets30.assets","sharedassets31.assets"}
TOTAL=219386868
RECEIPT=Path("clients/GT/sessions/20261202-render-settings-remaining-later-export/actual-46870724368.json")
RECEIPT_BLOB="e79c8d406ae6cb0ab800f143e282d2f41ef18457"
PASS="PASS_LEVEL30_RENDER_SETTINGS_SAME_EXPORT"
STAGE="PASS_LEVEL30_SOURCE_AUTHENTICATED"

def plan():
    p=b.plan()
    prior=b.old.pinned(RECEIPT,RECEIPT_BLOB)
    c=prior["same_export"];i=prior["independent"]
    require(prior["run"]==46870724368 and c["status"]=="PARTIAL_SCENE_DOCUMENTS_UNRESOLVED" and c["source_unchanged"] is True and c["same_instance_trace_mapping_proven"] is True and c["distinct_scene_guids"] is True and c["fields_equal"]==266 and c["fields_drift"]==c["fields_unknown"]==0 and c["fields_unobserved"]==19 and c["scene_failures"]=={OWNER:{"phase":"scene_guid_lookup","reason":"unexpected_export_document"}} and i["remaining_later"]==[30] and i["remaining_early"]==list(range(6)) and len(set(i["distinct_completed_levels"]))==33 and sorted(i["distinct_completed_levels"]+[30]+list(range(6)))==list(range(40)),"prior_partition")
    require(set(c["scenes"])==set(b.OWNERS)-{OWNER},"prior_scene_partition")
    for owner,x in c["scenes"].items():
        require(x["fields"]["fields_equal"]==19 and not x["fields"]["field_unknown"] and not x["fields"]["field_mismatches"] and x["sun"]["status"]=="MATCH_NULL" and x["skybox"]["status"]==("MATCH_NULL" if owner in b.NULLS else "MATCH_TYPED_ACTUAL_MATERIAL"),"prior_scene_result")
    p={k:p[k] for k in sorted(NAMES)}
    require(len(p)==7 and sum(x["bytes"] for x in p.values())==TOTAL and sum(len(x.get("parts",[])) for x in p.values())==5,"provider_scope")
    return p

def source_model(destination):
    import UnityPy
    root=destination/"Raft_Data"
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        return b.model(UnityPy.load(str(root/OWNER)),UnityPy.load(str(root/b.EXTRA)),OWNER)

def authenticate(source,destination):
    pins=plan();b.r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data";b.safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(pins),"source_provider_population")
    for name,p in pins.items():b.r.verify_payload(source,{"provider":name,"pin":p})
    result=b.stage(source,destination,{"Raft_Data/"+name:(p["bytes"],p["sha256"]) for name,p in pins.items()})
    require(not result["lfs_used"] and len(result["owners"])==7 and result["verified_bytes"]==TOTAL,"source_stage")
    b.verify_staged(destination,pins)
    row=source_model(destination);require(row[2] is not None and row[2][0]==b.EXTRA,"typed_source_target")
    b.verify_staged(destination,pins)
    return {"status":STAGE,"source_commit":b.ZIP2_SHA,"verified_files":7,"verified_bytes":TOTAL,"verified_split_parts":5,"typed_native_material":True}

def mapping(row,st,w1,b02):
    a.same_instance(st,w1,b02)
    require(st.get("nonexportable_render_settings_skipped")==0 and len(st["objects"])==1,"settings_trace_population")
    x=st["objects"][0]
    require(x.get("class_id")==104 and x.get("source")=={"owner":OWNER,"path_id":row[0]},"settings_trace_identity")
    return a.trace_pointer(x.get("export"))

def document_predicate(path):
    # Same predicate order and budget as the pinned reader, no path or size emitted.
    if path.suffix!=".unity":return "extension_outside_contract"
    if not path.is_file():return "not_regular_file"
    if path.is_symlink():return "symlink"
    if path.stat().st_size>128*1024*1024:return "document_over_128mib"
    return "all_predicates_pass"

def diagnose(project,guid):
    # Independent exact GUID lookup only for a rejected original document.
    hits=[]
    for meta in a.safe_root(project/"Assets").rglob("*.meta"):
        require(meta.is_file() and not meta.is_symlink() and meta.stat().st_size<=1024*1024,"unsafe_export_meta")
        gids=a.META_GUID.findall(meta.read_text(encoding="utf-8-sig"))
        if guid in [x.lower() for x in gids]:
            require(len(gids)==1,"ambiguous_export_guid")
            hits.append(Path(str(meta)[:-5]))
    require(len(hits)==1,"missing_or_duplicate_actual_guid")
    return document_predicate(hits[0])

def compare(x):
    report={"status":"INCONCLUSIVE","source_commit":b.ZIP2_SHA,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,"XAPK":False}
    phase="source"
    try:
        pins=plan();b.verify_staged(x.destination,pins);row=source_model(x.destination)
        phase="trace";st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        guid,fid,_=mapping(row,st,w1,b02)
        phase="scene_guid_lookup"
        try:path=a.file_for_guid(x.project,guid,{".unity"})
        except a.Rejected as exc:
            if str(exc)!="unexpected_export_document":raise
            predicate=diagnose(x.project,guid)
            require(predicate!="all_predicates_pass","predicate_disagreement")
            b.verify_staged(x.destination,pins)
            report.update(status="PARTIAL_LEVEL30_DOCUMENT_PREDICATE",phase=phase,first_failed_predicate=predicate,source_unchanged=True,strict_reader_accepted=False,same_instance_trace_mapping_proven=True)
            return report
        phase="scene_yaml";actual=a.doc_body(path,104,fid,"RenderSettings")
        def material_doc(p):
            a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
        result=b.old.compare_one(row,actual,w1,material_doc)
        phase="source_recheck";b.verify_staged(x.destination,pins)
        f=result["fields"]
        ok=f["fields_equal"]==19 and not f["field_mismatches"] and not f["field_unknown"] and result["sun"]["status"]=="MATCH_NULL" and result["skybox"]["status"]=="MATCH_TYPED_ACTUAL_MATERIAL"
        report.update(status=PASS if ok else "PARTIAL_LEVEL30_FIELDS_OR_BINDINGS",strict_reader_accepted=True,source_unchanged=True,same_export_mapping_proven=True,result=result)
    except Exception as exc:report.update(phase=phase,reason=b.scene_failure(exc))
    return report

def render(raw):
    s=trace.render(raw).decode("utf8")
    s=trace.once(s,'if (asset.ClassID != 104 || asset.Collection.Name != "level38") // Exact RenderSettings only.','if (asset.ClassID != 104 || asset.Collection.Name != "level30") // Exact RenderSettings only.')
    require(s.count('json.WriteString("export_instance", exportInstance);')==3 and s.count("FileMode.CreateNew")==3,"trace_preservation")
    return s.encode("utf8")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","compare","trace"))
    for k in ("source","destination","project","trace","w1","b02","report","base-helper"):p.add_argument("--"+k,type=Path)
    x=p.parse_args()
    if x.mode=="trace":
        require(not x.base_helper.is_symlink() and not x.destination.exists() and not x.destination.is_symlink() and not x.destination.parent.is_symlink(),"unsafe_private_destination")
        raw=render(x.base_helper.read_bytes())
        with x.destination.open("xb") as out:out.write(raw)
        print("GT_LEVEL30_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:r=authenticate(x.source,x.destination) if x.mode=="stage" else compare(x)
    except Exception:r={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_LEVEL30_"+x.mode.upper()+" "+json.dumps(r,sort_keys=True,separators=(",",":")))
    return 0 if r["status"] in (STAGE,PASS) else 2
if __name__=="__main__":raise SystemExit(main())
