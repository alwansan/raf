"""Bounded original TerrainLayer texture pointer observations; no payload publication."""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_data_dependencies import audit as dep
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

a,r,c,scene,prior=dep.a,dep.r,dep.c,dep.scene,dep.prior
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-data-dependencies-actual-46916059412.json")
RECEIPT_BLOB="954b36cf265d599fe1ef0b36ae03514ca6e9241d"
LAYER=("TerrainLayer",1953259897)
TEXTURE=("Texture2D",28)
FIELDS=("m_DiffuseTexture","m_NormalMapTexture","m_MaskMapTexture")
EXPECTED={"sharedassets1.assets":14,"sharedassets29.assets":5,"sharedassets35.assets":6}
TOTAL=70931880
PASS="OBSERVED_ALL_25_SCOPED_TERRAINLAYER_TEXTURE_POINTER_STATES"

def plan():
    _,full,catalog=dep.selected_plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46916059412 and x["status"]==dep.PASS and x["source_commit"]==scene.PIN
              and x["verified_providers"]==x["observed_providers"]==x["unchanged_providers"]==32
              and x["counts"]=={"headers":33,"strict_decoded":33,"typed_headers":33}
              and x["height_cardinality"]=={"resolution_square_matches":33}
              and x["dependency_pointer_states"]=={"m_AlphaTextures":{"local_typed_header":66},
                                                    "m_TerrainLayers":{"external_typed_header":181,"local_typed_header":25}}
              and x["target_class_headers"]["TerrainLayer"]==25
              and x["full_dependency_closure_proven"] is False
              and x["terrain_data_payload_verified"] is False
              and set(q["providers"])==set(full),"prior_dependency_receipt")
    counts={k:v["target_class_headers"]["TerrainLayer"] for k,v in q["providers"].items()
            if v["target_class_headers"]["TerrainLayer"]}
    a.require(counts==EXPECTED,"layer_owner_partition")
    rows={k:full[k] for k in sorted(counts)}
    a.require(all(v["kind"]=="plain" for v in rows.values())
              and sum(v["bytes"] for v in rows.values())==TOTAL,"provider_budget")
    return rows,catalog

def schema_check(path):
    q=json.loads(path.read_text())
    a.require(q["status"]=="EXACT_VERSION_PUBLIC_TERRAINLAYER_SCHEMA_OBSERVED"
              and q["version"]==dep.shapes.EXPECTED_VERSION and q["native_class"]==LAYER[1]
              and q["public_synthetic_only"] is True
              and q["manual_controls_passed"] is True
              and q["known_pointer_and_absence_controls_passed"] is True
              and q["original_source_read_by_schema_program"] is False
              and q["release"]=={k:"texture2d_default_null_pointer" for k in FIELDS}
              and all(q[k] is False for k in ("actual_export","production_integration","XAPK")),
              "public_schema_contract")

def inspect(env,owner,catalog):
    table=env.file.objects
    a.require(isinstance(table,dict) and len(table)<=scene.MAX_OBJECTS,"owner_object_budget")
    a.require(getattr(env.file,"unity_version",None)==dep.shapes.EXPECTED_VERSION,"source_version")
    counts=Counter()
    headers=set()
    candidates={k:[] for k in FIELDS}
    for ident,obj in table.items():
        kind=scene.kind(obj)
        if kind[0]==TEXTURE[0] or kind[1]==TEXTURE[1]:
            if prior.native_id(obj,ident,TEXTURE) and type(obj.path_id) is int:
                headers.add(ident)
            else:
                counts["texture_header_identity_unproven"]+=1
        if kind[0]!=LAYER[0] and kind[1]!=LAYER[1]:
            continue
        counts["headers"]+=1
        if not prior.native_id(obj,ident,LAYER) or type(obj.path_id) is not int:
            counts["header_identity_unproven"]+=1
            continue
        counts["typed_headers"]+=1
        try:
            data=obj.read_typetree(check_read=True)
            if not isinstance(data,dict):
                raise ValueError("mapping")
            entry={k:prior.pointer(env,owner,data,k,catalog) for k in FIELDS}
        except Exception:
            counts["strict_decode_unresolved"]+=1
            continue
        counts["strict_decoded"]+=1
        for k,v in entry.items():
            candidates[k].append(v)
    a.require(counts["headers"]==counts["typed_headers"]+counts["header_identity_unproven"]
              and counts["typed_headers"]==counts["strict_decode_unresolved"]+counts["strict_decoded"]
              and all(len(v)==counts["strict_decoded"] for v in candidates.values()),"owner_partition")
    return {"counts":dict(counts),"headers":headers,"candidates":candidates}

def resolve(candidate,index):
    state,target=candidate
    if target is None:
        return state,None
    provider,ident=target
    if provider not in index:
        return "provider_not_observed",provider
    if ident not in index[provider]:
        return "target_class_or_identity_unproven",None
    return ("local_typed_header" if state=="local_candidate" else "external_typed_header"),None

def summarize(results,private,expected):
    a.require(set(results)==set(expected)
              and set(private)=={k for k,v in results.items() if v["status"]=="OBSERVED"},"provider_partition")
    index={k:v["headers"] for k,v in private.items()}
    counts=Counter()
    fields={k:Counter() for k in FIELDS}
    missing=Counter()
    for name,row in private.items():
        counts.update(row["counts"])
        owner_fields={}
        for key in FIELDS:
            states=Counter()
            for ptr in row["candidates"][key]:
                state,provider=resolve(ptr,index)
                states[state]+=1
                if state=="provider_not_observed":
                    missing[provider]+=1
            fields[key].update(states)
            owner_fields[key]=dict(states)
        results[name].update(counts=row["counts"],texture_headers=len(row["headers"]),
                             field_states=owner_fields)
    n=counts["strict_decoded"]
    a.require(all(sum(v.values())==n for v in fields.values()),"aggregate_partition")
    verified=sum(v["source_verified"] for v in results.values())
    unchanged=sum(v.get("source_unchanged",False) for v in results.values())
    complete=(set(expected)==set(EXPECTED) and len(private)==verified==unchanged==3
              and counts["headers"]==counts["typed_headers"]==n==25
              and not counts["texture_header_identity_unproven"]
              and all(results[k]["counts"]["typed_headers"]==v for k,v in EXPECTED.items()))
    return {"status":PASS if complete else "PARTIAL_TERRAINLAYER_POINTER_OBSERVATION",
            "source_commit":scene.PIN,"selected_providers":len(expected),"verified_providers":verified,
            "unchanged_providers":unchanged,"observed_providers":len(private),"counts":dict(counts),
            "field_states":{k:dict(v) for k,v in fields.items()},
            "texture_headers":sum(len(v) for v in index.values()),
            "unobserved_catalog_provider_candidate_counts":dict(missing),
            "full_dependency_closure_proven":False,"terrain_layer_payload_verified":False,
            "same_export_mapping_proven":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False,"providers":results}

def run(source,output,schema):
    import UnityPy
    schema_check(schema)
    rows,catalog=plan()
    r.authenticate_manifest(source)
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({p.name for p in root.iterdir()}==set(rows),"selected_provider_population")
    results,private={},{}
    with tempfile.TemporaryDirectory(prefix="gt-terrainlayer-") as td,open(os.devnull,"w") as quiet:
        for name,pin in rows.items():
            row={"status":"INCONCLUSIVE","source_verified":False}
            try:
                r.verify_payload(source,{"provider":name,"pin":pin})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest=Path(sub)
                    staged=stage(source,dest,{"Raft_Data/"+name:(pin["bytes"],pin["sha256"])})
                    a.require(staged["verified_bytes"]==pin["bytes"] and not staged["lfs_used"]
                              and len(staged["owners"])==1,"staged_provider")
                    path=dest/"Raft_Data"/name
                    safe(path)
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"provider_digest")
                    row["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env=UnityPy.load(str(path))
                        observation=inspect(env,name,catalog)
                        del env
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"provider_recheck")
                r.verify_payload(source,{"provider":name,"pin":pin})
                private[name]=observation
                row.update(status="OBSERVED",source_unchanged=True)
            except Exception:
                row["reason"]="provider_source_or_reader_unresolved"
            results[name]=row
    report=summarize(results,private,EXPECTED)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAINLAYER_SOURCE "+json.dumps({k:v for k,v in report.items() if k!="providers"},sort_keys=True,separators=(",",":")))
    print("GT_TERRAINLAYER_PROVIDERS "+json.dumps(results,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--schema",type=Path,required=True)
    args=parser.parse_args()
    raise SystemExit(run(args.source,args.output,args.schema))
