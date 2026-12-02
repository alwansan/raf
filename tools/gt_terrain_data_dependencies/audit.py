"""Original TerrainData geometry cardinality and typed dependency audit.
Only bounded fixed-state counts leave the disposable reader. No source sample
values, object IDs, raw names, dependency paths or exception text are emitted.
"""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_data_shapes import audit as shapes
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

prior, a, r, c, scene = shapes.prior, shapes.a, shapes.r, shapes.c, shapes.scene
ROOT = Path("clients/GT/sessions/20261202-terrain-source")
SHAPES_RECEIPT = ROOT / "terrain-data-shapes-actual-46911827183.json"
PUBLIC_RECEIPT = ROOT / "terrain-data-public-schema-actual-46913669557.json"
PARTITION = ROOT / "terrain-data-schema-partition.json"
SHAPES_BLOB = "6ce90332a4aff4f1b85d86a4eb5c8db526eba3cd"
PUBLIC_BLOB = "eebf7be6f38fcff0a71f61cd555215e267c19b8d"
PARTITION_BLOB = "2e1a0333c2cd2423b16fdc1bf1114ca4d2d37f35"
PUBLIC_COMMIT = "036098ab525a3f9f693dc101edeb21faad4d32d8"
TARGET = ("TerrainData",156)
LIST_FIELDS = {
    "m_TerrainLayers":("TerrainLayer",1953259897),
    "m_AlphaTextures":("Texture2D",28),
}
TARGETS = set(LIST_FIELDS.values())
DETAIL_FIELDS = ("m_TreeInstances","m_TreePrototypes","m_DetailPrototypes")
MAX_SAMPLES = 17_000_000
MAX_LIST_ITEMS = 100_000
PASS = "OBSERVED_BOUNDED_TERRAINDATA_GEOMETRY_AND_DEPENDENCY_STATES"

def selected_plan():
    counts,rows,catalog = shapes.selected_plan()
    q = c.pinned_json(SHAPES_RECEIPT,SHAPES_BLOB)
    pub = c.pinned_json(PUBLIC_RECEIPT,PUBLIC_BLOB)
    partition = c.pinned_json(PARTITION,PARTITION_BLOB)
    x,p = q["observed"],pub["observed"]
    a.require(q["run"]==46911827183 and pub["run"]==46913669557
              and x["status"]==shapes.PASS and x["source_commit"]==scene.PIN
              and x["verified_providers"]==x["observed_providers"]==x["unchanged_providers"]==32
              and x["version_states"]=={"exact_expected_version":32}
              and x["counts"]=={"headers":33,"strict_decoded":33,"typed_headers":33}
              and x["schema_origin"]=={"reader_schema_provenance_unconfirmed":33}
              and p["status"]=="EXACT_VERSION_PUBLIC_TERRAINDATA_SCHEMA_OBSERVED"
              and p["version"]==shapes.EXPECTED_VERSION and p["native_class"]==156
              and p["public_synthetic_only"] is True and p["original_source_read_by_schema_program"] is False
              and p["manual_controls_passed"] is True and p["known_pointer_and_absence_controls_passed"] is True
              and partition["prior_actual_receipt_blob"]==SHAPES_BLOB
              and partition["public_actual_receipt_blob"]==PUBLIC_BLOB
              and partition["public_reference_commit"]==PUBLIC_COMMIT
              and partition["direct_shape_or_absence_compatible_observations"]==330
              and partition["representation_difference_observations"]==33
              and partition["independent_original_reader_schema_equivalence_proven"] is False
              and x["terrain_data_payload_verified"] is False and p["terrain_data_payload_verified"] is False,
              "prior_schema_evidence")
    fields = p["public_release_fields"]
    a.require(all(fields["m_SplatDatabase."+k]=="list" for k in LIST_FIELDS)
              and all(fields["m_DetailDatabase."+k]=="list" for k in DETAIL_FIELDS)
              and fields["m_Heightmap.m_Heights"]=="list"
              and fields["m_Heightmap.m_Resolution"]=="integer_primitive"
              and fields["m_Heightmap.m_HolesLOD"]=="byte_array"
              and "m_Heightmap.m_Width" not in fields and "m_Heightmap.m_Height" not in fields,
              "public_release_field_contract")
    a.require(set(q["providers"])==set(rows)
              and all(q["providers"][k]["status"]=="OBSERVED"
                      and q["providers"][k]["counts"]["strict_decoded"]==n for k,n in counts.items()),
              "retained_provider_distribution")
    return counts,rows,catalog

def height_cardinality(data):
    h = data.get("m_Heightmap")
    if not isinstance(h,dict):
        return "heightmap_absent_or_unknown"
    if "m_Resolution" not in h or "m_Heights" not in h:
        return "required_field_absent"
    resolution,heights = h["m_Resolution"],h["m_Heights"]
    # The exact-version public walk uses Resolution, and the pinned public
    # width/height accessor uses it only when Width/Height are absent.
    if "m_Width" in h or "m_Height" in h:
        return "explicit_dimensions_need_separate_contract"
    if type(resolution) is not int or resolution <= 0 or not isinstance(heights,(list,tuple)):
        return "dimension_or_sample_shape_unknown"
    if resolution*resolution > MAX_SAMPLES or len(heights)>MAX_SAMPLES:
        return "sample_budget_exceeded"
    if not all(type(v) is int for v in heights):
        return "sample_element_shape_unknown"
    return "resolution_square_matches" if len(heights)==resolution*resolution else "resolution_square_mismatch"

def array_state(parent,key):
    if not isinstance(parent,dict):
        return "parent_shape_unknown"
    if key not in parent:
        return "absent"
    v=parent[key]
    if not isinstance(v,(list,tuple)):
        return "array_shape_unknown"
    if len(v)>MAX_LIST_ITEMS:
        return "array_budget_exceeded"
    return "array_nonempty" if v else "array_empty"

def holes_lod_state(data):
    h=data.get("m_Heightmap")
    if not isinstance(h,dict):
        return "parent_shape_unknown"
    if "m_HolesLOD" not in h:
        return "absent"
    v=h["m_HolesLOD"]
    if isinstance(v,(bytes,bytearray)):
        return "byte_array_nonempty" if v else "byte_array_empty"
    if isinstance(v,(list,tuple)):
        return "reader_array_nonempty" if v else "reader_array_empty"
    return "array_shape_unknown"

def list_observation(env,owner,parent,key,catalog):
    state=array_state(parent,key)
    if state not in ("array_nonempty","array_empty"):
        return state,[]
    return state,[prior.pointer(env,owner,{"p":item},"p",catalog) for item in parent[key]]

def inspect(env,owner,catalog):
    table=env.file.objects
    a.require(isinstance(table,dict) and len(table)<=scene.MAX_OBJECTS,"owner_object_budget")
    a.require(getattr(env.file,"unity_version",None)==shapes.EXPECTED_VERSION,"source_version")
    counts,geometry,lod=Counter(),Counter(),Counter()
    detail={k:Counter() for k in DETAIL_FIELDS}
    list_states={k:Counter() for k in LIST_FIELDS}
    headers={t:set() for t in TARGETS}
    candidates={k:[] for k in LIST_FIELDS}
    for ident,obj in table.items():
        kind=scene.kind(obj)
        for target in TARGETS:
            if kind[0]==target[0] or kind[1]==target[1]:
                if prior.native_id(obj,ident,target):
                    headers[target].add(ident)
                else:
                    counts["dependency_header_identity_unproven"]+=1
        if kind[0]!=TARGET[0] and kind[1]!=TARGET[1]:
            continue
        counts["headers"]+=1
        if not prior.native_id(obj,ident,TARGET):
            counts["header_identity_unproven"]+=1
            continue
        counts["typed_headers"]+=1
        try:
            data=obj.read_typetree(check_read=True)
            if not isinstance(data,dict):
                raise ValueError("shape")
            g=height_cardinality(data)
            h=holes_lod_state(data)
            d={k:array_state(data.get("m_DetailDatabase"),k) for k in DETAIL_FIELDS}
            ls={k:list_observation(env,owner,data.get("m_SplatDatabase"),k,catalog) for k in LIST_FIELDS}
        except Exception:
            counts["strict_decode_unresolved"]+=1
            continue
        counts["strict_decoded"]+=1
        geometry[g]+=1
        lod[h]+=1
        for key,state in d.items():
            detail[key][state]+=1
        for key,(state,items) in ls.items():
            list_states[key][state]+=1
            candidates[key].extend(items)
    n=counts["strict_decoded"]
    a.require(counts["headers"]==counts["typed_headers"]+counts["header_identity_unproven"]
              and counts["typed_headers"]==n+counts["strict_decode_unresolved"]
              and sum(geometry.values())==sum(lod.values())==n
              and all(sum(v.values())==n for v in (*detail.values(),*list_states.values())),
              "owner_partition")
    return {"counts":dict(counts),"height_cardinality":dict(geometry),"holes_lod_states":dict(lod),
            "detail_list_states":{k:dict(v) for k,v in detail.items()},
            "dependency_list_states":{k:dict(v) for k,v in list_states.items()},
            "headers":headers,"candidates":candidates}

def resolve(field,candidate,index):
    state,target=candidate
    if target is None:
        return state
    provider,ident=target
    if provider not in index:
        return "provider_not_observed"
    if ident not in index[provider][LIST_FIELDS[field]]:
        return "target_class_or_identity_unproven"
    return "local_typed_header" if state=="local_candidate" else "external_typed_header"

def summarize(results,private,expected):
    a.require(set(results)==set(expected)
              and set(private)=={k for k,v in results.items() if v["status"]=="OBSERVED"},"provider_partition")
    index={k:v["headers"] for k,v in private.items()}
    counts,geometry,lod=Counter(),Counter(),Counter()
    detail={k:Counter() for k in DETAIL_FIELDS}
    lists={k:Counter() for k in LIST_FIELDS}
    links={k:Counter() for k in LIST_FIELDS}
    targets=Counter()
    for owner,row in private.items():
        counts.update(row["counts"])
        geometry.update(row["height_cardinality"])
        lod.update(row["holes_lod_states"])
        for key in DETAIL_FIELDS:
            detail[key].update(row["detail_list_states"][key])
        owner_links={}
        for key in LIST_FIELDS:
            lists[key].update(row["dependency_list_states"][key])
            states=Counter(resolve(key,v,index) for v in row["candidates"][key])
            a.require(sum(states.values())==len(row["candidates"][key]),"link_partition")
            links[key].update(states)
            owner_links[key]=dict(states)
        header_counts={pair[0]:len(ids) for pair,ids in row["headers"].items()}
        targets.update(header_counts)
        results[owner].update({k:v for k,v in row.items() if k not in ("headers","candidates")},
                              dependency_pointer_states=owner_links,target_class_headers=header_counts)
    n=counts["strict_decoded"]
    a.require(sum(geometry.values())==sum(lod.values())==n
              and all(sum(v.values())==n for v in (*detail.values(),*lists.values())),"aggregate_partition")
    verified=sum(v["source_verified"] for v in results.values())
    unchanged=sum(v.get("source_unchanged",False) for v in results.values())
    distribution=all(results[k]["status"]=="OBSERVED"
                     and results[k]["counts"].get("typed_headers",0)==expected[k] for k in expected)
    complete=(len(expected)==len(private)==verified==unchanged==32 and distribution
              and counts["headers"]==counts["typed_headers"]==n==33
              and not counts["dependency_header_identity_unproven"])
    # PASS is completeness of the observation, not successful geometry or link restoration.
    return {"status":PASS if complete else "PARTIAL_TERRAINDATA_GEOMETRY_AND_DEPENDENCY_OBSERVATION",
            "source_commit":scene.PIN,"selected_providers":len(expected),"observed_providers":len(private),
            "verified_providers":verified,"unchanged_providers":unchanged,"counts":dict(counts),
            "provider_distribution_matches":distribution,"height_cardinality":dict(geometry),
            "holes_lod_states":dict(lod),"detail_list_states":{k:dict(v) for k,v in detail.items()},
            "dependency_list_states":{k:dict(v) for k,v in lists.items()},
            "dependency_pointer_states":{k:dict(v) for k,v in links.items()},
            "target_class_headers":dict(targets),
            "all_height_cardinalities_match":complete and geometry["resolution_square_matches"]==33,
            "full_dependency_closure_proven":False,"individual_scene_to_target_bijection_proven":False,
            "independent_original_reader_schema_equivalence_proven":False,
            "terrain_data_payload_verified":False,"same_export_mapping_proven":False,
            "Unity_import_verified":False,"device_pixels_proven":False,"production_integration":False,
            "XAPK":False,"providers":results}

def run(source,output):
    import UnityPy
    expected,rows,catalog=selected_plan()
    r.authenticate_manifest(source)
    root=scene.safe(source/"Raft/Raft_Data",True)
    a.require({p.name for p in root.iterdir()}==set(rows),"selected_provider_population")
    results,private={},{}
    with tempfile.TemporaryDirectory(prefix="gt-terraindata-dependencies-") as td,open(os.devnull,"w") as quiet:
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
    report=summarize(results,private,expected)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAINDATA_DEPENDENCIES "+json.dumps({k:v for k,v in report.items() if k!="providers"},sort_keys=True,separators=(",",":")))
    print("GT_TERRAINDATA_DEPENDENCY_PROVIDERS "+json.dumps(results,sort_keys=True,separators=(",",":")))
    return 0 if report["status"]==PASS else 2

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    raise SystemExit(run(args.source,args.output))
