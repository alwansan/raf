"""Resolve only five retained TerrainLayer external texture candidates.
Keep identities private; the target provider is indexed by header only.
"""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_layer_source import audit as layer
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

a,r,c,scene,prior=layer.a,layer.r,layer.c,layer.scene,layer.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-source-actual-46917859439.json")
RECEIPT_BLOB="55a96837b872527990f85b05b4c1e20e72fde29f"
OWNER="sharedassets1.assets"
PROVIDER="sharedassets0.assets"
TOTAL=150866500
EXPECTED={"m_DiffuseTexture":3,"m_NormalMapTexture":2,"m_MaskMapTexture":0}
BASELINE={"m_DiffuseTexture":{"local_typed_header":11,"provider_not_observed":3},
          "m_NormalMapTexture":{"local_typed_header":10,"exact_null":2,"provider_not_observed":2},
          "m_MaskMapTexture":{"exact_null":14}}
PASS="RESOLVED_FIVE_SCOPED_TERRAINLAYER_EXTERNAL_TEXTURE_LINKS"

def plan():
    owners,catalog=layer.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x,p=q["observed"],q["public_schema"]
    a.require(q["run"]==46917859439 and x["status"]==layer.PASS
              and x["source_commit"]==scene.PIN
              and x["verified_providers"]==x["observed_providers"]==x["unchanged_providers"]==3
              and x["counts"]=={"headers":25,"strict_decoded":25,"typed_headers":25}
              and x["field_states"]=={"m_DiffuseTexture":{"local_typed_header":22,"provider_not_observed":3},
                                      "m_NormalMapTexture":{"local_typed_header":20,"exact_null":3,"provider_not_observed":2},
                                      "m_MaskMapTexture":{"exact_null":25}}
              and x["unobserved_catalog_provider_candidate_counts"]=={PROVIDER:5}
              and x["full_dependency_closure_proven"] is False
              and x["terrain_layer_payload_verified"] is False
              and q["providers"][OWNER]["field_states"]==BASELINE
              and q["providers"][OWNER]["counts"]=={"headers":14,"strict_decoded":14,"typed_headers":14}
              and q["providers"][OWNER]["texture_headers"]==416
              and all(v["source_verified"] is True and v["source_unchanged"] is True
                      for v in q["providers"].values())
              and set(q["providers"])==set(owners),"prior_layer_receipt")
    a.require(p["status"]=="EXACT_VERSION_PUBLIC_TERRAINLAYER_SCHEMA_OBSERVED"
              and p["version"]==layer.dep.shapes.EXPECTED_VERSION
              and p["native_class"]==layer.LAYER[1]
              and p["manual_controls_passed"] is True
              and p["known_pointer_and_absence_controls_passed"] is True
              and p["public_synthetic_only"] is True
              and p["original_source_read_by_schema_program"] is False
              and p["release"]=={k:"texture2d_default_null_pointer" for k in layer.FIELDS}
              and p["production_integration"] is False,"retained_public_schema")
    rows={OWNER:owners[OWNER],PROVIDER:catalog[PROVIDER]}
    a.require(rows[OWNER]["kind"]=="plain" and rows[PROVIDER]["kind"]=="split"
              and len(rows[PROVIDER]["parts"])==3
              and sum(v["bytes"] for v in rows.values())==TOTAL,"provider_budget")
    return rows,catalog

def target_headers(env):
    table=env.file.objects
    a.require(isinstance(table,dict) and len(table)<=scene.MAX_OBJECTS,"object_budget")
    a.require(getattr(env.file,"unity_version",None)==layer.dep.shapes.EXPECTED_VERSION,"source_version")
    ids=set()
    invalid=0
    for ident,obj in table.items():
        name,cid=scene.kind(obj)
        if name==layer.TEXTURE[0] or cid==layer.TEXTURE[1]:
            if prior.native_id(obj,ident,layer.TEXTURE) and type(obj.path_id) is int:
                ids.add(ident)
            else:
                invalid+=1
    return {"headers":ids,"invalid_headers":invalid}

def summarize(results,private):
    a.require(set(results)=={OWNER,PROVIDER}
              and set(private)=={k for k,v in results.items() if v["status"]=="OBSERVED"},"provider_partition")
    baseline={k:Counter() for k in layer.FIELDS}
    resolved={k:Counter() for k in layer.FIELDS}
    candidate_counts=Counter()
    unique=set()
    resolved_unique=set()
    replay_match=False
    owner=private.get(OWNER)
    provider=private.get(PROVIDER)
    if owner is not None:
        index={OWNER:owner["headers"]}
        extended=dict(index)
        if provider is not None:
            extended[PROVIDER]=provider["headers"]
        for key in layer.FIELDS:
            for ptr in owner["candidates"][key]:
                state,name=layer.resolve(ptr,index)
                baseline[key][state]+=1
                if state!="provider_not_observed":
                    continue
                # Admit only the one observed catalog provider. No expansion.
                if name!=PROVIDER or ptr[0]!="external_candidate":
                    resolved[key]["unexpected_candidate_provider"]+=1
                    continue
                candidate_counts[key]+=1
                unique.add(ptr[1])
                state,_=layer.resolve(ptr,extended)
                resolved[key][state]+=1
                if state=="external_typed_header":
                    resolved_unique.add(ptr[1])
        replay_match=(owner["counts"]=={"headers":14,"typed_headers":14,"strict_decoded":14}
                      and len(owner["headers"])==416
                      and {k:dict(v) for k,v in baseline.items()}==BASELINE
                      and all(candidate_counts[k]==n for k,n in EXPECTED.items()))
        results[OWNER].update(counts=owner["counts"],texture_headers=len(owner["headers"]))
    if provider is not None:
        results[PROVIDER].update(texture_headers=len(provider["headers"]),
                                 invalid_headers=provider["invalid_headers"])
    verified=sum(v["source_verified"] for v in results.values())
    unchanged=sum(v.get("source_unchanged",False) for v in results.values())
    matched=sum(v["external_typed_header"] for v in resolved.values())
    observed=sum(sum(v.values()) for v in resolved.values())
    complete=(len(private)==verified==unchanged==2 and replay_match
              and provider["invalid_headers"]==0 and matched==observed==5
              and all(resolved[k]["external_typed_header"]==n for k,n in EXPECTED.items()))
    return {"status":PASS if complete else "PARTIAL_EXTERNAL_TERRAINLAYER_LINK_OBSERVATION",
            "source_commit":scene.PIN,"selected_owners":2,"verified_owners":verified,
            "unchanged_owners":unchanged,"observed_owners":len(private),
            "baseline_replay_matches_retained_owner":replay_match,
            "reobserved_owner_field_states":{k:dict(v) for k,v in baseline.items()},
            "external_candidate_counts":{k:candidate_counts[k] for k in layer.FIELDS},
            "external_candidate_resolution_states":{k:dict(v) for k,v in resolved.items()},
            "distinct_candidate_target_count":len(unique),
            "distinct_resolved_target_count":len(resolved_unique),
            "scoped_five_external_links_resolved":complete,
            "all_75_retained_layer_pointer_states_accounted":complete,
            "full_dependency_closure_proven":False,"terrain_layer_payload_verified":False,
            "same_export_mapping_proven":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False,"owners":results}

def run(source,output):
    import UnityPy
    rows,catalog=plan()
    r.authenticate_manifest(source)
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({p.name for p in root.iterdir()}==set(rows),"selected_population")
    results,private={},{}
    with tempfile.TemporaryDirectory(prefix="gt-layer-external-") as td,open(os.devnull,"w") as quiet:
        for name,pin in rows.items():
            row={"status":"INCONCLUSIVE","source_verified":False}
            try:
                r.verify_payload(source,{"provider":name,"pin":pin})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest=Path(sub)
                    staged=stage(source,dest,{"Raft_Data/"+name:(pin["bytes"],pin["sha256"])})
                    a.require(staged["verified_bytes"]==pin["bytes"] and not staged["lfs_used"]
                              and len(staged["owners"])==1,"staged_owner")
                    path=dest/"Raft_Data"/name
                    safe(path)
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"provider_digest")
                    row["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env=UnityPy.load(str(path))
                        observation=(layer.inspect(env,name,catalog) if name==OWNER
                                     else target_headers(env))
                        del env
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"provider_recheck")
                r.verify_payload(source,{"provider":name,"pin":pin})
                private[name]=observation
                row.update(status="OBSERVED",source_unchanged=True)
            except Exception:
                row["reason"]="owner_source_or_reader_unresolved"
            results[name]=row
    report=summarize(results,private)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAINLAYER_EXTERNAL "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    raise SystemExit(run(args.source,args.output))
