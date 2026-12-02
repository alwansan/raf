"""G1/G2: source-authenticated Terrain218 -> TerrainData156 / Material21 links.
No original IDs, raw values or assets are published. Resolve external links only
against exact owner-scoped class headers collected in this same bounded run.
"""
import argparse
import contextlib
import csv
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_reflection_probe_source import audit as old
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

a, r, c, scene = old.a, old.r, old.c, old.scene
PRIOR = Path("clients/GT/sessions/20261202-light-probe-source/actual-46903785190.json")
PRIOR_BLOB = "0305115c5f040ecdb30498a30463aef6f5d86dd5"
FIELDS = {"m_TerrainData": ("TerrainData",156), "m_MaterialTemplate": ("Material",21)}
TARGETS = set(FIELDS.values())
TERRAIN = ("Terrain",218)
TOTAL = 819595355
HISTORICAL_COUNT = 33
PASS = "OBSERVED_ALL_82_TERRAIN_SOURCE_LINKS"

def require_prior():
    q = c.pinned_json(PRIOR,PRIOR_BLOB)
    x = q["observed"]
    a.require(q["run"] == 46903785190 and x["source_commit"] == scene.PIN
              and x["all_82_scoped_owner_population_proven"] is True
              and x["combined_distinct_owner_observations"] == 82
              and x["no_headers_for_four_classes_observed"] is True
              and x["production_integration"] is False,"prior_scope")

def plan(source):
    require_prior()
    r.authenticate_manifest(source)
    c.pinned_json(c.PINS,c.PINS_BLOB)
    early = old.early.pins()
    later = {f"level{v['level']}":v for v in scene.load_pins(c.PINS,source)}
    catalog = r.catalog()
    rows = {**early,**later,**catalog}
    a.require(len(early)==6 and len(later)==34 and len(catalog)==42 and len(rows)==82
              and sum(v["bytes"] for v in rows.values())==TOTAL
              and sum(len(v.get("parts",[])) for v in rows.values())==13,"owner_budget")
    with (source/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:
        manifest = list(csv.DictReader(f,delimiter="\t"))
    for name,pin in early.items():
        hit = [x for x in manifest if x["relative_path_under_Raft"]=="Raft_Data/"+name]
        a.require(len(hit)==1 and (hit[0]["kind"],hit[0]["bytes"],hit[0]["sha256"])==("plain",str(pin["bytes"]),pin["sha256"]),"early_manifest")
    root = scene.safe(source/"Raft/Raft_Data",True)
    a.require({v.name for v in root.iterdir()}==set(rows),"source_population")
    return rows

def native_id(obj, ident, expected):
    return (type(ident) is int and scene.int64(ident) and ident != 0
            and getattr(obj,"path_id",None)==ident and scene.kind(obj)==expected)

def pointer(env, owner, data, field, owners):
    if field not in data:
        return ("absent",None)
    raw = data[field]
    if not isinstance(raw,dict) or set(raw)!={"m_FileID","m_PathID"}:
        return ("unknown_pointer_schema",None)
    f,p = raw["m_FileID"],raw["m_PathID"]
    if type(f) is not int or not 0<=f<(1<<31) or not scene.int64(p):
        return ("unknown_pointer_schema",None)
    if p==0:
        return ("exact_null" if f==0 else "unknown_pointer_schema",None)
    if f==0:
        return ("local_candidate",(owner,p))
    refs = getattr(env.file,"externals",None)
    if not isinstance(refs,(list,tuple)) or f>len(refs):
        return ("external_slot_unknown",None)
    raw_name = getattr(refs[f-1],"path",None)
    if not isinstance(raw_name,str) or not 0<len(raw_name)<=4096 or any(ord(ch)<32 or ord(ch)==127 for ch in raw_name):
        return ("external_path_schema_unknown",None)
    provider = raw_name.replace(chr(92),"/").rsplit("/",1)[-1]
    if provider not in owners:
        return ("external_provider_outside_scope",None)
    return ("external_candidate",(provider,p))

def inspect(env, owner, owners):
    table = env.file.objects
    a.require(len(table)<=scene.MAX_OBJECTS,"owner_object_budget")
    counts = Counter()
    headers = {k:set() for k in TARGETS}
    entries = []
    for ident,obj in table.items():
        name,cid = scene.kind(obj)
        for expected in TARGETS:
            if name==expected[0] or cid==expected[1]:
                if not native_id(obj,ident,expected):
                    counts["target_header_identity_unproven"]+=1
                else:
                    headers[expected].add(ident)
        if name!=TERRAIN[0] and cid!=TERRAIN[1]:
            continue
        counts["terrain_headers"]+=1
        if not native_id(obj,ident,TERRAIN):
            counts["terrain_unresolved"]+=1
            continue
        data = scene.tree(obj)
        if data is None:
            counts["terrain_unresolved"]+=1
            continue
        counts["terrain_decoded"]+=1
        counts["owner_"+old.owner_state(table,ident,data)]+=1
        entries.append({field:pointer(env,owner,data,field,owners) for field in FIELDS})
    a.require(counts["terrain_headers"]==counts["terrain_decoded"]+counts["terrain_unresolved"]
              and len(entries)==counts["terrain_decoded"],"terrain_partition")
    return {"counts":dict(counts),"headers":headers,"entries":entries}

def resolve(field, candidate, indexed):
    state,target = candidate
    if target is None:
        return state,None
    provider,ident = target
    if provider not in indexed:
        return "provider_unobserved",provider
    if ident in indexed[provider][FIELDS[field]]:
        return ("local_typed_header" if state=="local_candidate" else "external_typed_header"),provider
    # Do not claim missing vs wrong class when only target-class indexes exist.
    return "target_class_or_identity_unproven",provider

def summarize(results, private, owners):
    a.require(set(results)==set(owners) and set(private)=={k for k,v in results.items() if v["status"]=="OBSERVED"},"owner_partition")
    indexed = {k:v["headers"] for k,v in private.items()}
    counts, fields = Counter(),{k:Counter() for k in FIELDS}
    providers = {k:Counter() for k in FIELDS}
    targets = Counter()
    for owner,row in private.items():
        counts.update(row["counts"])
        for pair,ids in row["headers"].items():
            targets[pair[0]]+=len(ids)
        owner_fields = {k:Counter() for k in FIELDS}
        for item in row["entries"]:
            for field in FIELDS:
                state,provider = resolve(field,item[field],indexed)
                fields[field][state]+=1
                owner_fields[field][state]+=1
                if provider is not None and item[field][0]=="external_candidate":
                    providers[field][provider]+=1
        results[owner].update(counts=row["counts"],target_headers={pair[0]:len(ids) for pair,ids in row["headers"].items()},
                              field_states={k:dict(v) for k,v in owner_fields.items()})
    a.require(all(sum(v.values())==counts["terrain_decoded"] for v in fields.values())
              and counts["terrain_headers"]==counts["terrain_decoded"]+counts["terrain_unresolved"]
              and sum(v for k,v in counts.items() if k.startswith("owner_"))==counts["terrain_decoded"],"aggregate_partition")
    verified = sum(v["source_verified"] for v in results.values())
    unchanged = sum(v.get("source_unchanged",False) for v in results.values())
    complete = (len(owners)==len(private)==verified==unchanged==82 and not counts["terrain_unresolved"]
                and not counts["target_header_identity_unproven"])
    return {"status":PASS if complete else "PARTIAL_TERRAIN_SOURCE_LINK_OBSERVATION","source_commit":scene.PIN,
            "selected_owners":len(owners),"observed_owners":len(private),"verified_owners":verified,"unchanged_owners":unchanged,
            "counts":dict(counts),"target_class_headers":dict(targets),
            "field_states":{k:dict(v) for k,v in fields.items()},
            "external_candidate_provider_counts":{k:dict(v) for k,v in providers.items()},
            "historical_terrain_headers":HISTORICAL_COUNT,"historical_terrain_header_count_matches":complete and counts["terrain_headers"]==HISTORICAL_COUNT,
            "all_82_scoped_owner_population_proven":complete,
            "terrain_data_payload_verified":False,"material_shader_mapping_verified":False,
            "same_export_mapping_proven":False,"Unity_import_verified":False,
            "device_pixels_proven":False,"production_integration":False,"XAPK":False,
            "owners":results}

def run(source, output):
    import UnityPy
    rows = plan(source)
    results,private = {},{}
    with tempfile.TemporaryDirectory(prefix="gt-terrain-source-") as td,open(os.devnull,"w") as quiet:
        for name,pin in rows.items():
            row = {"source_verified":False,"status":"INCONCLUSIVE"}
            try:
                r.verify_payload(source,{"provider":name,"pin":pin})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest = Path(sub)
                    staged = stage(source,dest,{"Raft_Data/"+name:(pin["bytes"],pin["sha256"])})
                    a.require(staged["verified_bytes"]==pin["bytes"] and not staged["lfs_used"] and len(staged["owners"])==1,"staged_owner")
                    path = dest/"Raft_Data"/name
                    safe(path)
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"owner_digest")
                    row["source_verified"]=True
                    with contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        observation = inspect(env,name,rows)
                        del env
                    a.require(fingerprint(path)==(pin["bytes"],pin["sha256"]),"owner_recheck")
                r.verify_payload(source,{"provider":name,"pin":pin})
                private[name]=observation
                row.update(source_unchanged=True,status="OBSERVED")
            except Exception:
                row["reason"]="owner_source_or_reader_unresolved"
            results[name]=row
    report=summarize(results,private,rows)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_SOURCE "+json.dumps({k:v for k,v in report.items() if k!="owners"},sort_keys=True,separators=(",",":")))
    print("GT_TERRAIN_OWNERS "+json.dumps({k:v for k,v in results.items() if v["status"]!="OBSERVED" or v["counts"].get("terrain_headers")},sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    raise SystemExit(run(x.source,x.output))
