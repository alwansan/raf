"""Early six distinct source settings census; no original values or IDs published."""
import argparse,contextlib,json,os,csv
from collections import Counter
from pathlib import Path
from scripts.b21_scene_lightmap_links import PIN as ORIGINAL
from tools.gt_render_settings_source_census import audit as c
a=c.a;r=c.r;scene=c.scene
LEVELS=tuple(range(6))
OIDS=("2aec4377058baf72656a2ba0daea9aefc67fcb7e","1944f11673108f8db2084906ff5899003c97fc4a","a45e7c562ea249a08980198c8afca850f7b09778","f394bff39030688193ba62c11acc819ad459a821","03bcf6426b1152f0c4de0ecc16a90d4ae766cf1a","99582def7e1cdc101504d2dbd2c687c6b9c327eb")
TOTAL=6021696
RECEIPT=Path("clients/GT/sessions/20261202-render-settings-remaining-later-export/actual-46875178217.json")
RECEIPT_BLOB="86c5fa34ff5ae33c20e56ab1e48986fa789b4f20"
PASS="PASS_EARLY_SOURCE_SETTINGS_SCHEMA_AND_PROVIDER_PLANNING"
def pins():
    p=c.pinned_json(RECEIPT,RECEIPT_BLOB);x=p["same_export"];i=p["independent"]
    a.require(p["run"]==46875178217 and x["status"]=="PASS_LEVEL30_RENDER_SETTINGS_SAME_EXPORT" and x["streamed_document"] is True and x["source_unchanged"] is True and x["same_export_mapping_proven"] is True and x["result"]["fields"]["fields_equal"]==19 and x["result"]["skybox"]["status"]=="MATCH_TYPED_ACTUAL_MATERIAL" and x["result"]["sun"]["status"]=="MATCH_NULL" and i["distinct_completed_levels"]==list(range(6,40)) and i["remaining_early"]==list(LEVELS) and i["remaining_later"]==[],"prior_scope")
    a.require(set(ORIGINAL)=={f"level{i}" for i in LEVELS},"early_pin_population")
    rows={f"level{i}":{"bytes":ORIGINAL[f"level{i}"][0],"sha256":ORIGINAL[f"level{i}"][1],"kind":"plain","git_object":OIDS[i]} for i in LEVELS}
    a.require(sum(x["bytes"] for x in rows.values())==TOTAL,"early_byte_budget")
    return rows
def verify_manifest(source,rows):
    r.authenticate_manifest(source)
    with (source/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:
        table=list(csv.DictReader(f,delimiter="\t"))
    for name,p in rows.items():
        h=[x for x in table if x["relative_path_under_Raft"]=="Raft_Data/"+name]
        a.require(len(h)==1 and (h[0]["kind"],h[0]["bytes"],h[0]["sha256"])==("plain",str(p["bytes"]),p["sha256"]),"early_manifest_pin")
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({x.name for x in root.iterdir()}==set(rows),"early_source_population")
def inspect(env,catalog):
    # Reuse exact RenderSettings schema checks; classify Sun by native type
    # rather than assuming null from the later cohort.
    item=c.inspect(env,catalog)
    obj=next(o for o in env.file.objects.values() if scene.kind(o)==("RenderSettings",104))
    d=scene.tree(obj)
    a.require(isinstance(d,dict),"source_render_settings_typetree")
    item["sun_binding"]=scene.pointer(d.get("m_Sun"),env.file.objects,("Light",108))
    return item
def summarize(results):
    a.require(set(results)=={f"level{i}" for i in LEVELS},"early_report_population")
    observed=[v for v in results.values() if v["status"]=="OBSERVED"]
    known=sum(v["known_fields"] for v in observed)
    unknown=sum(len(a.FIELDS)-v["known_fields"] for v in observed)
    unobserved=(len(LEVELS)-len(observed))*len(a.FIELDS)
    a.require(known+unknown+unobserved==114,"field_partition")
    sky=Counter(v["skybox"]["status"] for v in observed)
    sun=Counter(v["sun_binding"] for v in observed)
    providers=Counter(v["skybox"]["provider"] for v in observed if "provider" in v["skybox"])
    ok=len(observed)==6 and known==114 and all(v["source_verified"] is True and v["source_unchanged"] is True for v in observed) and sum(sky.get(k,0) for k in ("null","local_typed_material","external_provider_identified_not_typed"))==6 and sum(sun.get(k,0) for k in ("null","local_typed"))==6
    return {"status":PASS if ok else "PARTIAL_EARLY_SOURCE_SETTINGS_OBSERVATION","source_commit":scene.PIN,"selected_scenes":6,"verified_scenes":sum(v["source_verified"] for v in results.values()),"observed_scenes":len(observed),"source_unchanged_scenes":sum(v.get("source_unchanged",False) for v in results.values()),"known_fields":known,"unknown_fields":unknown,"unobserved_fields":unobserved,"expected_fields":114,"skybox_states":dict(sky),"sun_binding_states":dict(sun),"external_provider_scene_counts":dict(providers),"scenes":results,"external_material_identity_verified":False,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,"XAPK":False}
def run(source,output):
    import UnityPy
    rows=pins();verify_manifest(source,rows);catalog=r.catalog();results={}
    with open(os.devnull,"w") as quiet:
        for name,p in rows.items():
            item={"source_verified":False,"status":"INCONCLUSIVE"}
            try:
                r.verify_payload(source,{"provider":name,"pin":p})
                path=source/"Raft/Raft_Data"/name
                item["source_verified"]=True
                with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                    env=UnityPy.load(str(path))
                    observation=inspect(env,catalog)
                    del env
                r.verify_payload(source,{"provider":name,"pin":p})
                item.update(observation,source_unchanged=True,status="OBSERVED")
            except Exception:
                item["reason"]="source_or_reader_unresolved"
            results[name]=item
    report=summarize(results)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_RENDER_SETTINGS_EARLY_SOURCE "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    x=p.parse_args();raise SystemExit(run(x.source,x.output))
