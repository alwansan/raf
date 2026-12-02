"""Only unresolved level30, exact source and strict original document reader."""
import argparse,contextlib,hashlib,io,json,os,stat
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
PREDICATE_RECEIPT=Path("clients/GT/sessions/20261202-render-settings-remaining-later-export/actual-46873518338.json")
PREDICATE_BLOB="92461c3fc1eb5fce02cc05d41cef78857135bff7"
MAX_STREAM_BYTES=1024*1024*1024
MAX_LINE_CHARS=8*1024*1024
MAX_TARGET_CHARS=1024*1024
MAX_ANCHORS=2000000

def plan():
    evidence=b.old.pinned(PREDICATE_RECEIPT,PREDICATE_BLOB)
    c=evidence["same_export"];s=evidence["source"]
    require(evidence["run"]==46873518338 and evidence["job"]==143433621983 and evidence["actual_export"]["actual_export_completed"] is True and c["status"]=="PARTIAL_LEVEL30_DOCUMENT_PREDICATE" and c["first_failed_predicate"]=="document_over_128mib" and c["strict_reader_accepted"] is False and c["same_instance_trace_mapping_proven"] is True and c["source_unchanged"] is True and s["verified_files"]==7 and s["verified_bytes"]==TOTAL and s["typed_native_material"] is True,"large_scene_evidence")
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

def locate_document(project,guid):
    # Independent exact GUID lookup only for a rejected original document.
    hits=[]
    for meta in a.safe_root(project/"Assets").rglob("*.meta"):
        require(meta.is_file() and not meta.is_symlink() and meta.stat().st_size<=1024*1024,"unsafe_export_meta")
        gids=a.META_GUID.findall(meta.read_text(encoding="utf-8-sig"))
        if guid in [x.lower() for x in gids]:
            require(len(gids)==1,"ambiguous_export_guid")
            hits.append(Path(str(meta)[:-5]))
    require(len(hits)==1,"missing_or_duplicate_actual_guid")
    return hits[0]

def diagnose(project,guid):
    return document_predicate(locate_document(project,guid))

def stream_document(path,fid):
    """Scan every anchor; retain only the complete selected class104 body.
    Separate bounded reader for an observed large level30 export, not a
    relaxation of the shared material/scene reader or the original asset gate.
    """
    import yaml
    class StrictLoader(yaml.SafeLoader):pass
    def mapping(loader,node):
        d={}
        for k,v in node.value:
            key=loader.construct_object(k,deep=True)
            require(key not in d,"duplicate_yaml_field")
            d[key]=loader.construct_object(v,deep=True)
        return d
    StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    require(path.suffix==".unity" and path.is_file() and not any(p.is_symlink() for p in (path,*path.parents)),"unsafe_stream_document")
    def stamp(s):
        return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    before=path.stat()
    require(0<before.st_size<=MAX_STREAM_BYTES,"stream_document_budget")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    ids=set();body=[];body_chars=0;active=False;found=False;total_chars=0
    with os.fdopen(fd,"rb") as raw:
        opened=os.fstat(raw.fileno())
        require(stat.S_ISREG(opened.st_mode) and stamp(opened)==stamp(before),"stream_document_changed")
        with io.TextIOWrapper(raw,encoding="utf-8-sig",errors="strict",newline=None) as reader:
            first=True
            while True:
                line=reader.readline(MAX_LINE_CHARS+1)
                if not line:break
                require(len(line)<=MAX_LINE_CHARS,"stream_line_budget")
                total_chars+=len(line)
                require(total_chars<=MAX_STREAM_BYTES,"stream_document_budget")
                if first:
                    require(line.startswith("%YAML"),"not_yaml")
                    first=False
                h=a.DOC.fullmatch(line.removesuffix("\n"))
                if h:
                    ident=int(h[2])
                    require(a.pid(ident) and ident not in ids and len(ids)<MAX_ANCHORS,"bad_yaml_anchors")
                    ids.add(ident)
                    active=ident==fid
                    if active:
                        require(int(h[1])==104 and "stripped" not in h.group(0),"actual_native_document_missing_or_wrong_class")
                        found=True
                    continue
                require(not line.startswith("--- !u!"),"malformed_unity_anchor")
                if active:
                    body_chars+=len(line)
                    require(body_chars<=MAX_TARGET_CHARS,"stream_target_budget")
                    body.append(line)
            require(not first and stamp(os.fstat(raw.fileno()))==stamp(before) and stamp(path.stat())==stamp(before) and not path.is_symlink(),"stream_document_changed")
    require(found,"actual_native_document_missing_or_wrong_class")
    d=yaml.load("\n"+"".join(body),Loader=StrictLoader)
    require(isinstance(d,dict) and set(d)=={"RenderSettings"} and isinstance(d["RenderSettings"],dict),"actual_native_document_schema")
    return d["RenderSettings"]

def compare(x):
    report={"status":"INCONCLUSIVE","source_commit":b.ZIP2_SHA,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,"XAPK":False}
    phase="source"
    try:
        pins=plan();b.verify_staged(x.destination,pins);row=source_model(x.destination)
        phase="trace";st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)]
        guid,fid,_=mapping(row,st,w1,b02)
        phase="scene_guid_lookup"
        streamed=False
        try:path=a.file_for_guid(x.project,guid,{".unity"})
        except a.Rejected as exc:
            if str(exc)!="unexpected_export_document":raise
            path=locate_document(x.project,guid)
            predicate=document_predicate(path)
            require(predicate!="all_predicates_pass","predicate_disagreement")
            report.update(first_failed_predicate=predicate,strict_reader_accepted=False,same_instance_trace_mapping_proven=True)
            if predicate!="document_over_128mib":
                b.verify_staged(x.destination,pins)
                report.update(status="PARTIAL_LEVEL30_DOCUMENT_PREDICATE",phase=phase,source_unchanged=True)
                return report
            streamed=True
        phase="scene_stream" if streamed else "scene_yaml"
        actual=stream_document(path,fid) if streamed else a.doc_body(path,104,fid,"RenderSettings")
        def material_doc(p):
            a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
        result=b.old.compare_one(row,actual,w1,material_doc)
        phase="source_recheck";b.verify_staged(x.destination,pins)
        f=result["fields"]
        ok=f["fields_equal"]==19 and not f["field_mismatches"] and not f["field_unknown"] and result["sun"]["status"]=="MATCH_NULL" and result["skybox"]["status"]=="MATCH_TYPED_ACTUAL_MATERIAL"
        report.update(status=PASS if ok else "PARTIAL_LEVEL30_FIELDS_OR_BINDINGS",strict_reader_accepted=not streamed,streamed_document=streamed,source_unchanged=True,same_instance_trace_mapping_proven=True,same_export_mapping_proven=True,result=result)
    except Exception as exc:
        reason=str(exc) if isinstance(exc,a.Rejected) and str(exc) in {"unsafe_stream_document","stream_document_budget","stream_document_changed","stream_line_budget","stream_target_budget","malformed_unity_anchor"} else b.scene_failure(exc)
        report.update(phase=phase,reason=reason)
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
