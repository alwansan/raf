"""Final six early RenderSettings: same-export bounded native identity."""
import argparse,contextlib,hashlib,json,os
from pathlib import Path
from collections import Counter
from tools.gt_render_settings_remaining_later_export import audit as b
from tools.gt_render_settings_early_source import audit as e
from tools.gt_ambient_level38_same_export import stage_trace as trace
a=b.a
require=a.require
OWNERS=tuple(f"level{i}" for i in range(6))
NULLS=set(OWNERS[2:])
NAMES={"globalgamemanagers","globalgamemanagers.assets",*OWNERS,*(f"sharedassets{i}.assets" for i in range(7))}
TOTAL=167041702
COUNT=15
RECEIPT=Path("clients/GT/sessions/20261202-render-settings-early-source/actual-46876959354.json")
RECEIPT_BLOB="4c5c867602695a20f235d2a7ef215a69eca6c537"
PASS="PASS_EARLY_SIX_RENDER_SETTINGS_SAME_EXPORT"
STAGE="PASS_EARLY_SIX_SOURCE_AUTHENTICATED"
def plan():
    p=e.pins();q=b.old.pinned(RECEIPT,RECEIPT_BLOB);c=q["observed"]
    require(q["run"]==46876959354 and c["status"]=="PASS_EARLY_SOURCE_SETTINGS_SCHEMA_AND_PROVIDER_PLANNING" and c["known_fields"]==114 and c["unknown_fields"]==c["unobserved_fields"]==0 and c["verified_scenes"]==c["source_unchanged_scenes"]==6 and set(c["scenes"])==set(OWNERS),"early_census_identity")
    for owner,row in c["scenes"].items():
        expected={"status":"null"} if owner in NULLS else {"status":"external_provider_identified_not_typed","provider":b.EXTRA}
        require(row["source_verified"] is True and row["source_unchanged"] is True and row["status"]=="OBSERVED" and row["fields"]=={k:"schema_known" for k in a.FIELDS} and row["sun_binding"]=="null" and row["skybox"]==expected,"early_scene_scope")
    size,digest,oid=b.old.prior.PINS["globalgamemanagers"]
    metadata={**b.r.catalog(),**p,"globalgamemanagers":{"kind":"plain","bytes":size,"sha256":digest,"git_object":oid}}
    pins={k:metadata[k] for k in sorted(NAMES)}
    require(len(pins)==COUNT and sum(v["bytes"] for v in pins.values())==TOTAL and {k for k,v in pins.items() if v["kind"]=="split"}=={b.EXTRA} and len(pins[b.EXTRA]["parts"])==3,"provider_scope")
    return pins
def model(env,provider,owner):
    require(owner in OWNERS,"scene_owner")
    table=env.file.objects
    require(len(table)<=b.scene.MAX_OBJECTS,"scene_object_budget")
    candidates=[o for o in table.values() if b.scene.kind(o)[0]=="RenderSettings" or b.scene.kind(o)[1]==104]
    require(len(candidates)==1 and b.scene.kind(candidates[0])==("RenderSettings",104),"source_settings_population")
    obj=candidates[0];i=obj.path_id
    require(a.pid(i) and table.get(i) is obj,"source_settings_identity")
    d=b.scene.tree(obj)
    require(isinstance(d,dict),"source_settings_typetree")
    for k in a.FIELDS:
        require(k in d,"source_field_missing");a.scalar(k,d[k])
    require(a.source_pointer(d.get("m_Sun")) is None,"source_sun_not_null")
    target=a.source_pointer(d.get("m_SkyboxMaterial"))
    if owner in NULLS:
        require(target is None,"expected_null_skybox");return i,d,None
    require(target is not None and target[0]>0,"expected_external_skybox")
    slot,ident=target;refs=getattr(env.file,"externals",None)
    require(isinstance(refs,(list,tuple)) and slot<=len(refs),"source_external_slot")
    raw=getattr(refs[slot-1],"path",None)
    require(isinstance(raw,str) and 0<len(raw)<=4096 and not any(ord(c)<32 or ord(c)==127 for c in raw),"external_path_schema")
    name=raw.replace("\\","/").rsplit("/",1)[-1]
    require(name==b.EXTRA,"census_provider_drift")
    targets=provider.file.objects
    require(ident in targets and b.scene.kind(targets[ident])==("Material",21) and targets[ident].path_id==ident and b.scene.tree(targets[ident]) is not None,"source_target_not_typed_material")
    return i,d,(name,ident)
def models(destination):
    import UnityPy
    root=destination/"Raft_Data"
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        provider=UnityPy.load(str(root/b.EXTRA))
        return {owner:model(UnityPy.load(str(root/owner)),provider,owner) for owner in OWNERS}
def authenticate(source,destination):
    pins=plan();b.r.authenticate_manifest(source)
    root=source/"Raft/Raft_Data";b.safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()}==set(pins),"source_provider_population")
    for name,p in pins.items():b.r.verify_payload(source,{"provider":name,"pin":p})
    result=b.stage(source,destination,{"Raft_Data/"+name:(p["bytes"],p["sha256"]) for name,p in pins.items()})
    require(not result["lfs_used"] and len(result["owners"])==COUNT and result["verified_bytes"]==TOTAL,"source_stage")
    b.verify_staged(destination,pins);rows=models(destination)
    require(set(rows)==set(OWNERS) and all((row[2] is None if k in NULLS else row[2] is not None and row[2][0]==b.EXTRA) for k,row in rows.items()),"typed_source_population")
    b.verify_staged(destination,pins)
    return {"status":STAGE,"source_commit":b.ZIP2_SHA,"verified_files":COUNT,"verified_bytes":TOTAL,"verified_split_parts":3,"typed_material_targets_by_scene":2,"null_sun_scenes":6,"null_skybox_scenes":4}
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
def summarize(results,failures):
    require(not(set(results)&set(failures)) and (set(results)|set(failures))==set(OWNERS),"diagnostic_partition")
    equal=sum(x["fields"]["fields_equal"] for x in results.values())
    drift=sum(len(x["fields"]["field_mismatches"]) for x in results.values())
    unknown=sum(len(x["fields"]["field_unknown"]) for x in results.values())
    unobserved=19*len(failures)
    require(equal+drift+unknown+unobserved==114,"diagnostic_field_population")
    sun=Counter(x["sun"]["status"] for x in results.values());sky=Counter(x["skybox"]["status"] for x in results.values())
    ok=not failures and equal==114 and drift==unknown==0 and sun=={"MATCH_NULL":6} and sky=={"MATCH_NULL":4,"MATCH_TYPED_ACTUAL_MATERIAL":2} and all(results[k]["skybox"]["status"]==("MATCH_NULL" if k in NULLS else "MATCH_TYPED_ACTUAL_MATERIAL") for k in OWNERS)
    return {"status":PASS if ok else "PARTIAL_EARLY_SCENE_SETTINGS","scene_count":6,"scene_documents_compared":len(results),"scene_documents_unresolved":len(failures),"fields_equal":equal,"fields_drift":drift,"fields_unknown":unknown,"fields_unobserved":unobserved,"sun_states":dict(sun),"skybox_states":dict(sky),"typed_material_identity_verified_all_external_scenes":ok}
def compare(x):
    report={"status":"INCONCLUSIVE","source_commit":b.ZIP2_SHA,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"original_assets_published":False,"production_integration":False,"XAPK":False}
    phase="source"
    try:
        pins=plan();b.verify_staged(x.destination,pins);rows=models(x.destination)
        phase="trace";st,w1,b02=[a.read_trace(p) for p in (x.trace,x.w1,x.b02)];mapping=mappings(rows,st,w1,b02)
        results={};failures={};docs={}
        def material_doc(p):
            if p not in docs:
                a.doc_body(a.file_for_guid(x.project,p[0],{".mat",".asset"}),21,p[1],"Material")
                docs[p]=True
        for owner in OWNERS:
            phase="scene_guid_lookup"
            try:
                guid,fid,_=mapping[owner];path=a.file_for_guid(x.project,guid,{".unity"})
                phase="scene_yaml";actual=a.doc_body(path,104,fid,"RenderSettings")
                phase="scene_comparison";results[owner]=b.old.compare_one(rows[owner],actual,w1,material_doc)
            except Exception as exc:failures[owner]={"phase":phase,"reason":b.scene_failure(exc)}
        phase="source_recheck";b.verify_staged(x.destination,pins)
        report.update(summarize(results,failures),scenes=results,scene_failures=failures,source_unchanged=True,same_instance_trace_mapping_proven=True,same_export_mapping_proven=not failures,distinct_scene_guids=True)
    except Exception:report.update(phase=phase,reason="unclassified_error")
    return report
def render(raw):
    s=trace.render(raw).decode("utf8")
    guard='if (asset.ClassID != 104 || asset.Collection.Name != "level38") // Exact RenderSettings only.'
    selected=" && ".join('asset.Collection.Name != "'+o+'"' for o in OWNERS)
    s=trace.once(s,guard,"if (asset.ClassID != 104 || ("+selected+")) // Exact selected RenderSettings only.")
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
        print("GT_EARLY_HELPER_SHA256="+hashlib.sha256(raw).hexdigest())
        return 0
    try:r=authenticate(x.source,x.destination) if x.mode=="stage" else compare(x)
    except Exception:r={"status":"INCONCLUSIVE","phase":x.mode,"reason":"unclassified_error"}
    x.report.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_EARLY_EXPORT_"+x.mode.upper()+" "+json.dumps(r,sort_keys=True,separators=(",",":")))
    return 0 if r["status"] in (STAGE,PASS) else 2
if __name__=="__main__":raise SystemExit(main())
