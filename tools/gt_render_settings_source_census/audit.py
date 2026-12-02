"""Distinct source-only RenderSettings104 field schema and Skybox provider planning.
No original values, object IDs, paths, or payloads are published. Provider names
are emitted only from the pinned catalog. An external provider is NOT a typed target.
"""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
import tempfile
from tools.gt_remaining_scene_lighting import audit as scene
from tools.gt_ambient_level38_same_export import audit as a
from tools.gt_skybox_level38_exact_provider import resolve as r

LEVELS=tuple(n for n in range(6,40) if n not in (24,38))
HISTORY=Path("clients/GT/sessions/20261128-remaining-scene-lighting/evidence.json")
HISTORY_BLOB="80fef1b1eca80a7436aee268e2e8435c83e4b380"
PINS=Path("tools/gt_remaining_scene_lighting/pins.json")
PINS_BLOB="5113b42905333c70e7ba2c1aa2cdfc4b0f7f39c1"
DONE24=Path("clients/GT/sessions/20261128-skybox-exact-provider/evidence.json")
DONE38=Path("clients/GT/sessions/20261202-skybox-level38-exact-provider/actual-46852026382.json")
DONE24_BLOB="cb153589df24b866a11b04cc579501344a0239fa"
DONE38_BLOB="cb31cf3a47607dd44c4966a621c272fe97ffc33b"

def pinned_json(path,digest):
    raw=scene.safe(path).read_bytes()
    a.require(r.blob(raw)==digest,"receipt_blob_pin")
    return json.loads(raw)

def choose(rows,h):
    a.require([p["level"] for p in rows]==list(range(6,40)),"all_later_scene_pins")
    a.require(h["run"]==46090251018 and h["source_commit"]==scene.PIN,"historical_census_identity")
    selected=[p for p in rows if p["level"] in LEVELS]
    a.require([p["level"] for p in selected]==list(LEVELS) and sum(p["bytes"] for p in selected)==224234368,"selected_scene_budget")
    for p in selected:
        old=h["actual_report"]["scenes"][str(p["level"])]
        c=old["counts"]
        a.require(old["source_verified"] is True and old["sha256"]==p["sha256"] and old["bytes"]==p["bytes"] and c["render_settings_headers"]==1 and c["unique_decoded_render_settings"]==1 and c["render_settings_sun_null"]==1,"historical_settings_identity")
    return selected

def history(rows):
    h=pinned_json(HISTORY,HISTORY_BLOB)
    d24=pinned_json(DONE24,DONE24_BLOB)
    d38=pinned_json(DONE38,DONE38_BLOB)
    for n,d,run,key in ((24,d24,46093780414,"actual_same_export_result"),(38,d38,46852026382,"official_same_export")):
        e=d[key]
        a.require(d["run"]==run and e["status"]=="PASS_EXACT_SKYBOX_SAME_EXPORT" and e["source_commit"]==scene.PIN and e["fields"]["fields_equal"]==19 and e["sun"]["status"]=="MATCH_NULL" and e["skybox"]["status"]=="MATCH_TYPED_ACTUAL_MATERIAL","excluded_completed_scene_identity")
    return choose(rows,h)

def skybox(env,raw,catalog):
    try:
        p=a.source_pointer(raw)
    except a.Rejected:
        return {"status":"unknown_pointer_schema"}
    if p is None:
        return {"status":"null"}
    slot,ident=p
    if slot==0:
        table=env.file.objects
        if ident not in table:return {"status":"local_target_missing"}
        if scene.kind(table[ident])!=("Material",21):return {"status":"local_target_not_material"}
        if scene.tree(table[ident]) is None:return {"status":"local_material_typetree_unknown"}
        return {"status":"local_typed_material"}
    refs=getattr(env.file,"externals",None)
    if not isinstance(refs,(list,tuple)) or slot>len(refs):return {"status":"external_slot_unknown"}
    raw=getattr(refs[slot-1],"path",None)
    if not isinstance(raw,str) or not 0<len(raw)<=4096 or any(ord(c)<32 or ord(c)==127 for c in raw):return {"status":"external_path_schema_unknown"}
    name=raw.replace("\\","/").rsplit("/",1)[-1]
    if not r.NAME.fullmatch(name) or name not in catalog:return {"status":"external_provider_outside_catalog"}
    return {"status":"external_provider_identified_not_typed","provider":name}

def inspect(env,catalog):
    table=env.file.objects
    a.require(len(table)<=scene.MAX_OBJECTS,"scene_object_budget")
    candidates=[o for o in table.values() if scene.kind(o)[0]=="RenderSettings" or scene.kind(o)[1]==104]
    a.require(len(candidates)==1 and scene.kind(candidates[0])==("RenderSettings",104),"source_render_settings_population")
    obj=candidates[0]
    a.require(type(obj.path_id) is int and obj.path_id!=0 and scene.int64(obj.path_id) and table.get(obj.path_id) is obj,"source_settings_identity")
    d=scene.tree(obj)
    a.require(d is not None,"source_render_settings_typetree")
    fields={}
    for k in a.FIELDS:
        if k not in d:fields[k]="missing"
        else:
            try:a.scalar(k,d[k]);fields[k]="schema_known"
            except a.Rejected:fields[k]="schema_unknown"
    try:sun="null" if a.source_pointer(d.get("m_Sun")) is None else "nonnull"
    except a.Rejected:sun="unknown"
    return {"fields":fields,"known_fields":sum(v=="schema_known" for v in fields.values()),"sun":sun,"skybox":skybox(env,d.get("m_SkyboxMaterial"),catalog)}

def run(source,output):
    import UnityPy
    pinned_json(PINS,PINS_BLOB)
    r.authenticate_manifest(source)
    rows=history(scene.load_pins(PINS,source))
    catalog=r.catalog()
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-render-settings-") as td, open(os.devnull,"w") as quiet:
        for row in rows:
            n=row["level"];item={"source_verified":False,"status":"INCONCLUSIVE"}
            try:
                rel="Raft/Raft_Data/level"+str(n)
                r.check_tree(source,rel,row["git_object"],"blob" if row["kind"]=="plain" else "tree")
                for part in row.get("parts",[]):r.check_tree(source,rel+"/"+part["name"],part["blob"],"blob")
                with scene.verified_scene(source,row,Path(td)) as path:
                    item["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env=UnityPy.load(str(path))
                        item.update(inspect(env,catalog))
                        del env
                    a.require(scene.hash_file(path,row["bytes"])==row["sha256"],"source_recheck")
                    item["source_unchanged"]=True
                    item["status"]="OBSERVED"
            except (a.Rejected,scene.AuditError) as e:item["reason"]=str(e)
            except Exception as e:item["reason"]="reader_"+type(e).__name__
            results[str(n)]=item
    observed=[v for v in results.values() if v["status"]=="OBSERVED"]
    known=sum(v["known_fields"] for v in observed)
    unknown=sum(len(a.FIELDS)-v["known_fields"] for v in observed)
    sky=Counter(v["skybox"]["status"] for v in observed)
    providers=Counter(v["skybox"]["provider"] for v in observed if "provider" in v["skybox"])
    sun=Counter(v["sun"] for v in observed)
    complete=len(observed)==len(LEVELS) and unknown==0 and sun=={"null":len(LEVELS)} and sum(sky.get(k,0) for k in ("null","local_typed_material","external_provider_identified_not_typed"))==len(LEVELS)
    report={"status":"PASS_SELECTED_SOURCE_SETTINGS_SCHEMA_AND_PROVIDER_PLANNING" if complete else "PARTIAL_SOURCE_SETTINGS_OBSERVATION",
        "source_commit":scene.PIN,"selected_scenes":len(rows),"source_verified_scenes":sum(v["source_verified"] for v in results.values()),"observed_scenes":len(observed),
        "source_unchanged_scenes":sum(v.get("source_unchanged",False) for v in results.values()),
        "known_fields":known,"unknown_fields":unknown,"expected_fields":len(rows)*len(a.FIELDS),"sun_states":dict(sun),"skybox_states":dict(sky),"external_provider_scene_counts":dict(providers),
        "scenes":results,"external_material_identity_verified":False,"same_export_mapping_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"XAPK":False}
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_SOURCE_CENSUS "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if complete else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    raise SystemExit(run(x.source,x.output))
