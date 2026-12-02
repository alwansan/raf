"""Bounded original TerrainData provider schema/shape observation.
No source IDs, raw fields, values, arrays, filenames outside the fixed catalog,
or exception strings are published. This is not payload/export/device parity.
"""
import argparse
import contextlib
import json
import math
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_source import audit as prior
from scripts.w1_stage_zip2_owners import stage, fingerprint, safe

a, r, c, scene = prior.a, prior.r, prior.c, prior.scene
RECEIPT = Path("clients/GT/sessions/20261202-terrain-source/actual-46905801667.json")
RECEIPT_BLOB = "cd67ec98b68c9754f113091a949f5b9a1423dc00"
SCOPE = Path("clients/GT/sessions/20261202-terrain-source/terrain-data-next-scope.json")
SCOPE_BLOB = "901b041d08111347f65b78643b795af4494a9492"
EXPECTED_VERSION = "2021.3.45f2"
TARGET = ("TerrainData", 156)
TOTAL = 233248736
PASS = "OBSERVED_BOUNDED_TERRAINDATA_PROVIDER_SHAPES"

# Fixed observation probes, not a claim that these fields exist in this version.
# Do not infer aliases or publish arbitrary schema field names.
PROBES = (
    ("m_Heightmap",),
    ("m_Heightmap", "m_Heights"),
    ("m_Heightmap", "m_Resolution"),
    ("m_Heightmap", "m_Scale"),
    ("m_Heightmap", "m_Holes"),
    ("m_Heightmap", "m_HolesTexture"),
    ("m_SplatDatabase",),
    ("m_SplatDatabase", "m_AlphamapTextures"),
    ("m_SplatDatabase", "m_TerrainLayers"),
    ("m_DetailDatabase",),
    ("m_TreeDatabase",),
)
FIELDS = tuple(".".join(x) for x in PROBES)

def selected_plan():
    q = c.pinned_json(RECEIPT, RECEIPT_BLOB)
    p = c.pinned_json(SCOPE, SCOPE_BLOB)
    x = q["observed"]
    counts = x["external_candidate_provider_counts"]["m_TerrainData"]
    a.require(q["run"] == p["source_run"] == 46905801667
              and q["head"] == p["source_head"]
              and x["source_commit"] == p["source_commit"] == scene.PIN
              and x["status"] == prior.PASS
              and x["all_82_scoped_owner_population_proven"] is True
              and all(x[k] == 82 for k in ("selected_owners", "observed_owners", "verified_owners", "unchanged_owners"))
              and x["counts"]["terrain_headers"] == x["counts"]["terrain_decoded"] == 33
              and x["counts"]["owner_reciprocal_local_gameobject"] == 33
              and x["target_class_headers"]["TerrainData"] == 33
              and x["field_states"] == {"m_TerrainData":{"external_typed_header":33},
                                       "m_MaterialTemplate":{"exact_null":33}}
              and x["terrain_data_payload_verified"] is False
              and x["production_integration"] is False
              and p["actual_source_observed"] is False
              and counts == p["provider_candidate_link_counts"]
              and p["provider_count"] == len(counts) == 32
              and all(type(n) is int and n > 0 for n in counts.values())
              and sum(counts.values()) == 33, "prior_provider_scope")
    catalog = r.catalog()
    a.require(set(counts) <= set(catalog), "provider_catalog_scope")
    rows = {k:catalog[k] for k in sorted(counts)}
    a.require(all(v["kind"] == "plain" and "parts" not in v for v in rows.values())
              and sum(v["bytes"] for v in rows.values()) == TOTAL, "provider_budget")
    return counts, rows, catalog

def pointer_shape(raw, table, env, catalog):
    if set(raw) != {"m_FileID", "m_PathID"}:
        return "pointer_schema_unknown"
    f, p = raw["m_FileID"], raw["m_PathID"]
    if type(f) is not int or not 0 <= f < (1 << 31) or not scene.int64(p):
        return "pointer_schema_unknown"
    if p == 0:
        return "exact_null" if f == 0 else "pointer_schema_unknown"
    if f == 0:
        obj = table.get(p)
        return ("local_header_identity_observed" if obj is not None
                and type(getattr(obj, "path_id", None)) is int and obj.path_id == p
                and isinstance(scene.kind(obj)[0], str)
                and type(scene.kind(obj)[1]) is int else "local_header_identity_unproven")
    refs = getattr(env.file, "externals", None)
    if not isinstance(refs, (list, tuple)) or f > len(refs):
        return "external_slot_unknown"
    name = getattr(refs[f-1], "path", None)
    if not isinstance(name, str) or not 0 < len(name) <= 4096 or any(ord(ch)<32 or ord(ch)==127 for ch in name):
        return "external_path_schema_unknown"
    provider = name.replace(chr(92), "/").rsplit("/", 1)[-1]
    # Only a catalog candidate, never proof of its target class/identity.
    return "external_catalog_candidate" if provider in catalog else "external_provider_outside_catalog"

def shape(v, table, env, catalog):
    if isinstance(v, dict):
        if "m_FileID" in v or "m_PathID" in v:
            return pointer_shape(v, table, env, catalog)
        return "mapping_nonempty" if v else "mapping_empty"
    if isinstance(v, (list, tuple)):
        return "array_nonempty" if v else "array_empty"
    if isinstance(v, (bytes, bytearray)):
        return "bytes_nonempty" if v else "bytes_empty"
    if type(v) is bool:
        return "boolean"
    if type(v) is int:
        return "integer"
    if type(v) is float:
        return "finite_float" if math.isfinite(v) else "nonfinite_float"
    if isinstance(v, str):
        return "string"
    return "unknown_value_shape"

def observe_path(data, path, table, env, catalog):
    value = data
    for i, key in enumerate(path):
        if not isinstance(value, dict):
            return "parent_shape_unknown"
        if key not in value:
            return "absent" if i == len(path)-1 else "parent_absent"
        value = value[key]
    return shape(value, table, env, catalog)

def inspect(env, catalog):
    table = env.file.objects
    a.require(isinstance(table, dict) and len(table) <= scene.MAX_OBJECTS, "owner_object_budget")
    version = getattr(env.file, "unity_version", None)
    version_state = "exact_expected_version" if version == EXPECTED_VERSION else "unsupported_or_unknown_version"
    counts, fields, schemas = Counter(), {k:Counter() for k in FIELDS}, Counter()
    for ident, obj in table.items():
        name, cid = scene.kind(obj)
        if name != TARGET[0] and cid != TARGET[1]:
            continue
        counts["headers"] += 1
        if not prior.native_id(obj, ident, TARGET):
            counts["header_identity_unproven"] += 1
            continue
        counts["typed_headers"] += 1
        if version_state != "exact_expected_version":
            counts["version_unadmitted"] += 1
            continue
        try:
            # The original loose reader is not used; require full byte-consumption checking.
            data = obj.read_typetree(check_read=True)
            if not isinstance(data, dict):
                raise ValueError("non_mapping")
            schema = ("embedded_node_present" if getattr(getattr(obj, "serialized_type", None), "node", None) is not None
                      else "reader_schema_provenance_unconfirmed")
            states = { ".".join(p):observe_path(data,p,table,env,catalog) for p in PROBES }
        except Exception:
            counts["strict_decode_unresolved"] += 1
            continue
        counts["strict_decoded"] += 1
        schemas[schema] += 1
        for k, state in states.items():
            fields[k][state] += 1
    a.require(counts["headers"] == counts["typed_headers"] + counts["header_identity_unproven"]
              and counts["typed_headers"] == counts["version_unadmitted"] + counts["strict_decode_unresolved"] + counts["strict_decoded"]
              and sum(schemas.values()) == counts["strict_decoded"]
              and all(sum(v.values()) == counts["strict_decoded"] for v in fields.values()), "shape_partition")
    return {"version_state":version_state, "counts":dict(counts),
            "schema_origin":dict(schemas), "field_shapes":{k:dict(v) for k,v in fields.items()}}

def summarize(results, counts_expected):
    a.require(set(results) == set(counts_expected), "provider_partition")
    counts, fields, schemas, versions = Counter(), {k:Counter() for k in FIELDS}, Counter(), Counter()
    for row in results.values():
        if row["status"] != "OBSERVED":
            continue
        counts.update(row["counts"])
        schemas.update(row["schema_origin"])
        versions[row["version_state"]] += 1
        a.require(set(row["field_shapes"]) == set(FIELDS), "field_partition")
        for k in FIELDS:
            fields[k].update(row["field_shapes"][k])
    verified = sum(row["source_verified"] for row in results.values())
    unchanged = sum(row.get("source_unchanged",False) for row in results.values())
    observed = sum(row["status"] == "OBSERVED" for row in results.values())
    distribution_matches = all(results[k]["status"] == "OBSERVED"
                               and results[k]["counts"].get("typed_headers",0) == expected
                               for k,expected in counts_expected.items())
    a.require(all(sum(v.values()) == counts["strict_decoded"] for v in fields.values())
              and sum(schemas.values()) == counts["strict_decoded"], "aggregate_partition")
    complete = (len(results) == verified == unchanged == observed == 32
                and versions["exact_expected_version"] == 32 and distribution_matches
                and counts["headers"] == counts["typed_headers"] == counts["strict_decoded"] == 33)
    return {"status":PASS if complete else "PARTIAL_TERRAINDATA_PROVIDER_SHAPE_OBSERVATION",
            "source_commit":scene.PIN,"selected_providers":len(results),"verified_providers":verified,
            "unchanged_providers":unchanged,"observed_providers":observed,"version_states":dict(versions),
            "counts":dict(counts),"schema_origin":dict(schemas),"field_shapes":{k:dict(v) for k,v in fields.items()},
            "provider_header_count_matches_prior_link_distribution":distribution_matches,
            "individual_scene_to_target_bijection_proven":False,
            "independent_exact_version_schema_equivalence_proven":False,
            "terrain_data_payload_verified":False,"material_shader_mapping_verified":False,
            "same_export_mapping_proven":False,"Unity_import_verified":False,"device_pixels_proven":False,
            "production_integration":False,"XAPK":False,"providers":results}

def run(source, output):
    import UnityPy
    expected, rows, catalog = selected_plan()
    r.authenticate_manifest(source)
    root = scene.safe(source / "Raft/Raft_Data", True)
    a.require({p.name for p in root.iterdir()} == set(rows), "selected_provider_population")
    results = {}
    with tempfile.TemporaryDirectory(prefix="gt-terraindata-shapes-") as td, open(os.devnull,"w") as quiet:
        for name, pin in rows.items():
            row = {"status":"INCONCLUSIVE","source_verified":False}
            try:
                r.verify_payload(source, {"provider":name,"pin":pin})
                with tempfile.TemporaryDirectory(dir=td) as sub:
                    dest = Path(sub)
                    staged = stage(source,dest,{"Raft_Data/"+name:(pin["bytes"],pin["sha256"])})
                    a.require(staged["verified_bytes"] == pin["bytes"] and not staged["lfs_used"]
                              and len(staged["owners"]) == 1,"staged_provider")
                    path = dest/"Raft_Data"/name
                    safe(path)
                    a.require(fingerprint(path) == (pin["bytes"],pin["sha256"]),"provider_digest")
                    row["source_verified"] = True
                    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        observation = inspect(env,catalog)
                        del env
                    a.require(fingerprint(path) == (pin["bytes"],pin["sha256"]),"provider_recheck")
                r.verify_payload(source, {"provider":name,"pin":pin})
                row.update(observation, status="OBSERVED", source_unchanged=True)
            except Exception:
                row["reason"] = "provider_source_or_reader_unresolved"
            results[name] = row
    report = summarize(results,expected)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAINDATA_SHAPES "+json.dumps({k:v for k,v in report.items() if k!="providers"},sort_keys=True,separators=(",",":")))
    print("GT_TERRAINDATA_PROVIDERS "+json.dumps(results,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] == PASS else 2

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.source,args.output))
