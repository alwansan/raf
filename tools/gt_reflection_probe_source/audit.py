"""Read-only native ReflectionProbe215 scene census, not render or export parity."""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_render_settings_early_source import audit as early
from tools.gt_render_settings_source_census import audit as c
a=c.a;r=c.r;scene=c.scene
OWNERS=tuple(f"level{i}" for i in range(40))
TOTAL=233237972
RECEIPT=Path("clients/GT/sessions/20261202-render-settings-early-source/actual-46877273701.json")
RECEIPT_BLOB="49ba1a48bd221cc25844539c0cfd4d9c49a21b80"
PASS="PASS_SCENE_REFLECTION_PROBE_SOURCE_OBSERVATION"
# Field names are an explicit observation scope; absent fields are not fabricated.
FLOATS=("m_Intensity","m_BlendDistance","m_NearClip","m_FarClip","m_ShadowDistance")
INTS=("m_Mode","m_RefreshMode","m_TimeSlicingMode","m_Resolution","m_ClearFlags","m_CullingMask","m_Importance","m_Type")
FLAGS=("m_Enabled","m_HDR","m_BoxProjection","m_RenderDynamicObjects","m_UseOcclusionCulling")
VECTORS={"m_BoxSize":("x","y","z"),"m_BoxOffset":("x","y","z"),"m_BackGroundColor":("r","g","b","a")}
FIELDS=(*FLOATS,*INTS,*FLAGS,*VECTORS)
TEXTURES=("m_BakedTexture","m_CustomBakedTexture","m_RealtimeTexture")
TEXTURE_CLASSES={("Texture2D",28),("Cubemap",89),("RenderTexture",84)}
def plan(source):
    p=early.pins()
    proof=c.pinned_json(RECEIPT,RECEIPT_BLOB);x=proof["same_export"];i=proof["independent"]
    a.require(proof["run"]==46877273701 and x["status"]=="PASS_EARLY_SIX_RENDER_SETTINGS_SAME_EXPORT" and x["source_unchanged"] is True and x["same_export_mapping_proven"] is True and x["fields_equal"]==114 and x["fields_drift"]==x["fields_unknown"]==x["fields_unobserved"]==0 and i["distinct_completed_levels"]==list(range(40)) and i["remaining_later"]==i["remaining_early"]==[] and i["whole_G6_closed"] is False,"prior_settings_coverage")
    c.pinned_json(c.PINS,c.PINS_BLOB)
    r.authenticate_manifest(source)
    # Check both early pins against the immutable manifest, without requiring
    # the checkout to contain ONLY the early six scenes.
    import csv
    with (source/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:table=list(csv.DictReader(f,delimiter="\t"))
    for name,pin in p.items():
        hits=[v for v in table if v["relative_path_under_Raft"]=="Raft_Data/"+name]
        a.require(len(hits)==1 and (hits[0]["kind"],hits[0]["bytes"],hits[0]["sha256"])==("plain",str(pin["bytes"]),pin["sha256"]),"early_manifest_pin")
    later=scene.load_pins(c.PINS,source)
    rows={**{n:dict(v,level=int(n[5:])) for n,v in p.items()},**{f"level{v['level']}":v for v in later}}
    a.require(set(rows)==set(OWNERS) and sum(v["bytes"] for v in rows.values())==TOTAL and {n for n,v in rows.items() if v["kind"]=="split"}=={"level30","level34"},"scene_scope")
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({v.name for v in root.iterdir()}==set(rows),"source_population")
    return rows
def scalar_state(k,d):
    if k not in d:return "absent"
    try:
        v=d[k]
        if k in FLOATS:a.num(v)
        elif k in INTS:a.require(type(v) is int and -(1<<31)<=v<(1<<32),"integer_schema")
        elif k in FLAGS:a.f(v)
        else:a.vector(v,VECTORS[k])
        return "schema_known"
    except Exception:return "schema_unknown"
def owner_state(table,probe_id,d):
    state=scene.pointer(d.get("m_GameObject"),table,("GameObject",1))
    if state!="local_typed":return state
    obj=table[d["m_GameObject"]["m_PathID"]];go=scene.tree(obj)
    if go is None or not isinstance(go.get("m_Component"),list):return "component_list_unknown"
    entries=go["m_Component"]
    if len(entries)>100000:return "component_list_unknown"
    count=0
    for row in entries:
        if not isinstance(row,dict) or "component" not in row:return "component_list_unknown"
        try:p=a.source_pointer(row["component"])
        except a.Rejected:return "component_list_unknown"
        if p==(0,probe_id):count+=1
    return "reciprocal_local_gameobject" if count==1 else "reciprocal_missing_or_duplicate"
def texture_state(env,raw,catalog):
    try:p=a.source_pointer(raw)
    except a.Rejected:return {"status":"unknown_pointer_schema"}
    if p is None:return {"status":"null"}
    slot,ident=p;table=env.file.objects
    if slot==0:
        if ident not in table:return {"status":"local_target_missing"}
        obj=table[ident]
        if scene.kind(obj) not in TEXTURE_CLASSES:return {"status":"local_target_not_admitted_texture_class"}
        if scene.tree(obj) is None:return {"status":"local_texture_typetree_unknown"}
        return {"status":"local_typed_texture","class":scene.kind(obj)[0]}
    refs=getattr(env.file,"externals",None)
    if not isinstance(refs,(list,tuple)) or slot>len(refs):return {"status":"external_slot_unknown"}
    name=getattr(refs[slot-1],"path",None)
    if not isinstance(name,str) or not 0<len(name)<=4096 or any(ord(ch)<32 or ord(ch)==127 for ch in name):return {"status":"external_path_schema_unknown"}
    name=name.replace("\\","/").rsplit("/",1)[-1]
    if not r.NAME.fullmatch(name) or name not in catalog:return {"status":"external_provider_outside_catalog"}
    return {"status":"external_provider_identified_not_typed","provider":name}
def inspect(env,catalog):
    table=env.file.objects
    a.require(len(table)<=scene.MAX_OBJECTS,"scene_object_budget")
    fields={k:Counter() for k in FIELDS};textures={k:Counter() for k in TEXTURES};providers=Counter();owners=Counter();headers=decoded=0
    for i,obj in table.items():
        name,cid=scene.kind(obj)
        if name!="ReflectionProbe" and cid!=215:continue
        headers+=1
        a.require(headers<=10000 and a.pid(i) and obj.path_id==i and (name,cid)==("ReflectionProbe",215),"probe_native_identity")
        d=scene.tree(obj)
        if d is None:continue
        decoded+=1;owners[owner_state(table,i,d)]+=1
        for k in FIELDS:fields[k][scalar_state(k,d)]+=1
        for k in TEXTURES:
            item={"status":"absent"} if k not in d else texture_state(env,d[k],catalog)
            textures[k][item["status"]]+=1
            if "provider" in item:providers[item["provider"]]+=1
    return {"probe_headers":headers,"decoded_probes":decoded,"owner_bindings":dict(owners),"field_schema_states":{k:dict(v) for k,v in fields.items()},"texture_binding_states":{k:dict(v) for k,v in textures.items()},"external_provider_reference_counts":dict(providers)}
def summarize(results):
    a.require(set(results)==set(OWNERS),"report_population")
    observed=[v for v in results.values() if v["status"]=="OBSERVED"]
    headers=sum(v["probe_headers"] for v in observed);decoded=sum(v["decoded_probes"] for v in observed)
    owners=Counter();providers=Counter();fields={k:Counter() for k in FIELDS};textures={k:Counter() for k in TEXTURES}
    for v in observed:
        owners.update(v["owner_bindings"]);providers.update(v["external_provider_reference_counts"])
        for k in FIELDS:fields[k].update(v["field_schema_states"][k])
        for k in TEXTURES:textures[k].update(v["texture_binding_states"][k])
    a.require(sum(owners.values())==decoded and all(sum(v.values())==decoded for v in (*fields.values(),*textures.values())),"probe_aggregate_partition")
    verified=sum(v["source_verified"] for v in results.values())
    unchanged=sum(v.get("source_unchanged",False) for v in results.values())
    ok=len(observed)==verified==unchanged==40 and headers==decoded
    return {"status":PASS if ok else "PARTIAL_SCENE_REFLECTION_PROBE_SOURCE_OBSERVATION","source_commit":scene.PIN,"scope":"40 scene-owned serialized owners only; other 42 asset owners excluded","selected_scenes":40,"verified_scenes":verified,"observed_scenes":len(observed),"source_unchanged_scenes":unchanged,"probe_headers":headers,"decoded_probes":decoded,"probe_scenes":sum(v["probe_headers"]>0 for v in observed),"owner_bindings":dict(owners),"field_schema_states":{k:dict(v) for k,v in fields.items()},"texture_binding_states":{k:dict(v) for k,v in textures.items()},"external_provider_reference_counts":dict(providers),"scenes":results,"all_82_owner_probe_population_proven":False,"external_texture_identity_verified":False,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,"XAPK":False}
def run(source,output):
    import UnityPy
    rows=plan(source);catalog=r.catalog();results={}
    with tempfile.TemporaryDirectory(prefix="gt-reflection-probe-") as td,open(os.devnull,"w") as quiet:
        for name in OWNERS:
            p=rows[name];item={"source_verified":False,"status":"INCONCLUSIVE"}
            try:
                r.verify_payload(source,{"provider":name,"pin":p})
                with scene.verified_scene(source,p,Path(td)) as path:
                    item["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env=UnityPy.load(str(path));observation=inspect(env,catalog);del env
                    a.require(scene.hash_file(path,p["bytes"])==p["sha256"],"source_recheck")
                r.verify_payload(source,{"provider":name,"pin":p})
                item.update(observation,source_unchanged=True,status="OBSERVED")
            except Exception:item["reason"]="source_or_reader_unresolved"
            results[name]=item
    report=summarize(results)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    # Full report is safe aggregate only; console summary omits the repeated empty scenes.
    print("GT_REFLECTION_PROBE_SOURCE "+json.dumps({k:v for k,v in report.items() if k!="scenes"},sort_keys=True,separators=(",",":")))
    print("GT_REFLECTION_PROBE_SCENES "+json.dumps({k:v for k,v in results.items() if v["status"]!="OBSERVED" or v["probe_headers"]},sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    x=p.parse_args();raise SystemExit(run(x.source,x.output))
