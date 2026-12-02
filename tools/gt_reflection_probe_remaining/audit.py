"""Complete the other 42 native ReflectionProbe owners; two exact scene schema observations."""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_reflection_probe_source import audit as p
from scripts.w1_stage_zip2_owners import stage,fingerprint,safe
a=p.a;r=p.r;c=p.c;scene=p.scene
RECEIPT=Path("clients/GT/sessions/20261202-reflection-probe-source/actual-46878637354.json")
RECEIPT_BLOB="662e517f4dfc3a6211a25d3164b8989518fd5628"
EARLY=("level0","level1")
EXPECTED={"level0":2,"level1":1}
ASSET_BYTES=586357383
SCENE_BYTES=5928940
TOTAL=592286323
PASS="PASS_REMAINING_REFLECTION_PROBE_SOURCE_OBSERVATION"
def prior():
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB);x=q["observed"];s=q["nonempty_or_failed_scenes"]
    a.require(q["run"]==46878637354 and x["status"]==p.PASS and x["verified_scenes"]==x["source_unchanged_scenes"]==x["observed_scenes"]==40 and x["probe_headers"]==x["decoded_probes"]==3 and x["owner_bindings"]=={"reciprocal_local_gameobject":3} and x["field_schema_states"]["m_CullingMask"]=={"schema_unknown":3} and x["field_schema_states"]["m_Intensity"]=={"absent":3} and set(s)==set(EARLY) and q["remaining_asset_owners"]==42,"prior_scene_scope")
    for k,v in s.items():
        a.require(v["status"]=="OBSERVED" and v["source_verified"] is True and v["source_unchanged"] is True and v["probe_headers"]==v["decoded_probes"]==EXPECTED[k],"prior_scene_population")
    return q
def pins():
    prior()
    early=p.early.pins();catalog=r.catalog()
    rows={**catalog,**{k:early[k] for k in EARLY}}
    a.require(len(catalog)==42 and len(rows)==44 and sum(v["bytes"] for v in catalog.values())==ASSET_BYTES and sum(rows[k]["bytes"] for k in EARLY)==SCENE_BYTES and sum(v["bytes"] for v in rows.values())==TOTAL and sum(len(v.get("parts",[])) for v in rows.values())==9,"remaining_owner_budget")
    return rows
def verify_manifest(source,rows):
    r.authenticate_manifest(source)
    import csv
    with (source/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:table=list(csv.DictReader(f,delimiter="\t"))
    for k in EARLY:
        v=rows[k];hits=[x for x in table if x["relative_path_under_Raft"]=="Raft_Data/"+k]
        a.require(len(hits)==1 and (hits[0]["kind"],hits[0]["bytes"],hits[0]["sha256"])==("plain",str(v["bytes"]),v["sha256"]),"early_manifest_pin")
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({v.name for v in root.iterdir()}==set(rows),"source_population")
def mask_state(d):
    if "m_CullingMask" not in d:return "absent"
    v=d["m_CullingMask"];prefix="scalar_"
    if isinstance(v,dict):
        if set(v)!={"m_Bits"}:return "unknown"
        v=v["m_Bits"];prefix="layer_mask_bits_"
    if type(v) is not int:return "unknown"
    if 0<=v<(1<<32):return prefix+"uint32"
    if -(1<<31)<=v<0:return prefix+"signed32"
    return "unknown"
def intensity_state(d,k):
    if k not in d:return "absent"
    try:a.num(d[k]);return "schema_known"
    except Exception:return "schema_unknown"
def schema(env):
    masks=Counter();intensity=Counter();multiplier=Counter();pairs=Counter();n=0
    for ident,obj in env.file.objects.items():
        if scene.kind(obj)!=("ReflectionProbe",215):continue
        a.require(a.pid(ident) and obj.path_id==ident,"probe_native_identity")
        d=scene.tree(obj)
        if d is None:continue
        n+=1;masks[mask_state(d)]+=1
        i=intensity_state(d,"m_Intensity");m=intensity_state(d,"m_IntensityMultiplier")
        intensity[i]+=1;multiplier[m]+=1;pairs[i+"__"+m]+=1
    return {"decoded_probes":n,"culling_mask_shapes":dict(masks),"intensity_field_states":dict(intensity),"intensity_multiplier_field_states":dict(multiplier),"intensity_field_cooccurrence":dict(pairs)}
def inspect(env,catalog):
    x=p.inspect(env,catalog);extra=schema(env)
    a.require(extra["decoded_probes"]==x["decoded_probes"],"schema_population")
    return {**x,"schema_extension":extra}
def verify_scene(name,x,old):
    a.require(x["probe_headers"]==x["decoded_probes"]==EXPECTED[name],"scene_probe_population_drift")
    a.require(all(x[k]==old[k] for k in ("probe_headers","decoded_probes","owner_bindings","field_schema_states","texture_binding_states","external_provider_reference_counts")),"prior_scene_observation_drift")
def summarize(results,old):
    expected=set(r.catalog())|set(EARLY)
    a.require(set(results)==expected,"remaining_owner_partition")
    assets={k:v for k,v in results.items() if k not in EARLY};early={k:results[k] for k in EARLY}
    observed=[v for v in assets.values() if v["status"]=="OBSERVED"]
    headers=sum(v["probe_headers"] for v in observed);decoded=sum(v["decoded_probes"] for v in observed)
    verified=sum(v["source_verified"] for v in assets.values());unchanged=sum(v.get("source_unchanged",False) for v in assets.values())
    scene_ok=all(v["status"]=="OBSERVED" and v.get("prior_scene_observation_retained") is True for v in early.values())
    population=old["observed"]["probe_headers"]+headers
    complete=len(observed)==verified==unchanged==42 and decoded==headers and scene_ok
    return {"status":PASS if complete else "PARTIAL_REMAINING_REFLECTION_PROBE_SOURCE_OBSERVATION","source_commit":scene.PIN,"prior_scene_owners_verified":40,"prior_scene_probe_headers":3,"asset_owners_selected":42,"asset_owners_verified":verified,"asset_owners_observed":len(observed),"asset_owners_unchanged":unchanged,"asset_probe_headers":headers,"asset_decoded_probes":decoded,"asset_owners_with_probes":sum(v["probe_headers"]>0 for v in observed),"early_schema_recheck_passed":scene_ok,"combined_distinct_owner_observations":40+len(observed),"combined_probe_headers_observed":population,"all_82_owner_probe_population_proven":complete,"historical_four_probe_count_matched":complete and population==4,"remaining_owner_results":results,"external_texture_identity_verified":False,"same_export_mapping_proven":False,"full_scene_provider_closure_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,"XAPK":False}
def run(source,output):
    import UnityPy
    old=prior();rows=pins();verify_manifest(source,rows);catalog=r.catalog();results={}
    with tempfile.TemporaryDirectory(prefix="gt-reflection-remain-") as td,open(os.devnull,"w") as quiet:
        for name,v in rows.items():
            item={"source_verified":False,"status":"INCONCLUSIVE"}
            try:
                r.verify_payload(source,{"provider":name,"pin":v})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest=Path(sub)
                    staged=stage(source,dest,{"Raft_Data/"+name:(v["bytes"],v["sha256"])})
                    a.require(staged["verified_bytes"]==v["bytes"] and not staged["lfs_used"] and len(staged["owners"])==1,"staged_owner")
                    path=dest/"Raft_Data"/name;safe(path)
                    a.require(fingerprint(path)==(v["bytes"],v["sha256"]),"owner_digest")
                    item["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env=UnityPy.load(str(path));observation=inspect(env,catalog);del env
                    a.require(fingerprint(path)==(v["bytes"],v["sha256"]),"owner_recheck")
                r.verify_payload(source,{"provider":name,"pin":v})
                if name in EARLY:
                    verify_scene(name,observation,old["nonempty_or_failed_scenes"][name])
                    item["prior_scene_observation_retained"]=True
                item.update(observation,source_unchanged=True,status="OBSERVED")
            except Exception:item["reason"]="owner_source_or_schema_unresolved"
            results[name]=item
    report=summarize(results,old)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_REFLECTION_REMAINING_SOURCE "+json.dumps({k:v for k,v in report.items() if k!="remaining_owner_results"},sort_keys=True,separators=(",",":")))
    print("GT_REFLECTION_REMAINING_NONEMPTY "+json.dumps({k:v for k,v in results.items() if k in EARLY or v["status"]!="OBSERVED" or v["probe_headers"]},sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True);parser.add_argument("--output",type=Path,required=True)
    x=parser.parse_args();raise SystemExit(run(x.source,x.output))
