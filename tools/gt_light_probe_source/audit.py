"""G6 distinct original LightProbes / LightingDataAsset link census. Read-only scene owners."""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_reflection_probe_source import audit as old

a, r, scene, c = old.a, old.r, old.scene, old.c
OWNERS = old.OWNERS
TOTAL = old.TOTAL
PASS = "OBSERVED_SCOPED_LIGHT_PROBE_SOURCE_LINKS"
REF = Path("clients/GT/sessions/20261202-reflection-probe-source/reflection-probe-evidence-partition.json")
REF_BLOB = "cb8efe5bc675d2ebfe687c9bfbfb65fa6b73bedc"
FIELDS = {"m_LightProbes": ("LightProbes", 258), "m_LightingDataAsset": ("LightingDataAsset", 1120)}
CLASSES = {("LightProbes", 258), ("LightingDataAsset", 1120),
           ("LightProbeGroup", 220), ("LightProbeProxyVolume", 259)}
CLASS_NAMES = {n for n, _ in CLASSES}
CLASS_IDS = {i for _, i in CLASSES}


def plan(source):
    h = c.pinned_json(REF, REF_BLOB)
    a.require(h["status"] == "SCOPED_REFLECTION_PROBE_EVIDENCE_ACCOUNTED_NOT_INTEGRATED"
              and h["source_commit"] == scene.PIN and h["source_owners_censused"] == 82
              and h["partition"]["strict_equal_or_absent_or_null"] == 92
              and h["partition"]["total_accounted_observations"] == 100
              and h["partition"]["production_integration"] is False, "prior_probe_scope")
    return old.plan(source)


def link(env, d, field, catalog):
    if field not in d:
        return "absent", None
    raw = d[field]
    if not isinstance(raw, dict) or set(raw) != {"m_FileID", "m_PathID"}:
        return "unknown_pointer_schema", None
    f, p = raw["m_FileID"], raw["m_PathID"]
    if type(f) is not int or not 0 <= f < (1 << 31) or not scene.int64(p):
        return "unknown_pointer_schema", None
    if p == 0:
        return ("exact_null" if f == 0 else "unknown_pointer_schema"), None
    if f == 0:
        table = env.file.objects
        target = table.get(p)
        if target is None:
            return "local_target_missing", None
        if scene.kind(target) != FIELDS[field] or getattr(target, "path_id", None) != p:
            return "local_target_class_or_identity_unproven", None
        return "local_typed_header", None
    refs = getattr(env.file, "externals", None)
    if not isinstance(refs, (list, tuple)) or f > len(refs):
        return "external_slot_unknown", None
    raw_name = getattr(refs[f-1], "path", None)
    if not isinstance(raw_name, str) or not 0 < len(raw_name) <= 4096 or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw_name):
        return "external_path_schema_unknown", None
    name = raw_name.replace(chr(92), "/").rsplit("/", 1)[-1]
    if not r.NAME.fullmatch(name) or name not in catalog:
        return "external_provider_outside_catalog", None
    # Only catalog identity, not provider object type or payload.
    return "external_provider_identified_not_typed", name


def inspect(env, catalog):
    table = env.file.objects
    a.require(len(table) <= scene.MAX_OBJECTS, "scene_object_budget")
    counts = Counter()
    fields = {k: Counter() for k in FIELDS}
    providers = {k: Counter() for k in FIELDS}
    classes = Counter()
    for ident, obj in table.items():
        name, cid = scene.kind(obj)
        if name in CLASS_NAMES or cid in CLASS_IDS:
            if (name, cid) not in CLASSES or not scene.int64(ident) or ident == 0 or getattr(obj, "path_id", None) != ident:
                counts["probe_class_identity_unproven"] += 1
            else:
                classes[name] += 1
        if name != "LightmapSettings" and cid != 157:
            continue
        counts["settings_headers"] += 1
        if (name, cid) != ("LightmapSettings", 157) or not scene.int64(ident) or ident == 0 or getattr(obj, "path_id", None) != ident:
            counts["settings_unresolved"] += 1
            continue
        d = scene.tree(obj)
        if d is None:
            counts["settings_unresolved"] += 1
            continue
        counts["settings_decoded"] += 1
        for k in FIELDS:
            state, provider = link(env, d, k, catalog)
            fields[k][state] += 1
            if provider is not None:
                providers[k][provider] += 1
    a.require(counts["settings_headers"] == counts["settings_decoded"] + counts["settings_unresolved"]
              and all(sum(fields[k].values()) == counts["settings_decoded"]
                      and sum(providers[k].values()) == fields[k]["external_provider_identified_not_typed"]
                      for k in FIELDS), "scene_partition")
    return {"counts": dict(counts), "field_states": {k: dict(v) for k, v in fields.items()},
            "catalog_provider_counts": {k: dict(v) for k, v in providers.items()},
            "typed_probe_class_headers": dict(classes)}


def summarize(rows):
    a.require(set(rows) == set(OWNERS), "report_population")
    observed = [x for x in rows.values() if x["status"] == "OBSERVED"]
    counts, classes = Counter(), Counter()
    fields = {k: Counter() for k in FIELDS}
    providers = {k: Counter() for k in FIELDS}
    for row in observed:
        counts.update(row["counts"])
        classes.update(row["typed_probe_class_headers"])
        for k in FIELDS:
            fields[k].update(row["field_states"][k])
            providers[k].update(row["catalog_provider_counts"][k])
    a.require(counts["settings_headers"] == counts["settings_decoded"] + counts["settings_unresolved"]
              and all(sum(fields[k].values()) == counts["settings_decoded"]
                      and sum(providers[k].values()) == fields[k]["external_provider_identified_not_typed"]
                      for k in FIELDS), "aggregate_partition")
    verified = sum(x["source_verified"] for x in rows.values())
    unchanged = sum(x.get("source_unchanged", False) for x in rows.values())
    ok = len(observed) == verified == unchanged == 40 and counts["settings_headers"] == counts["settings_decoded"] == 40 and not counts["probe_class_identity_unproven"]
    return {"status": PASS if ok else "PARTIAL_LIGHT_PROBE_SOURCE_OBSERVATION",
            "source_commit": scene.PIN, "scope": "40 scene owners; only two LightmapSettings links and four probe/data class headers",
            "selected_scenes": 40, "source_verified_scenes": verified, "source_unchanged_scenes": unchanged,
            "observed_scenes": len(observed), "counts": dict(counts), "typed_probe_class_headers": dict(classes),
            "field_states": {k: dict(v) for k, v in fields.items()},
            "catalog_provider_counts": {k: dict(v) for k, v in providers.items()}, "scenes": rows,
            "asset_owner_population_proven": False, "external_target_class_verified": False,
            "baked_coefficients_verified": False, "same_export_mapping_proven": False,
            "Unity_import_verified": False, "device_pixels_proven": False, "production_integration": False, "XAPK": False}


def run(source, output):
    import UnityPy
    pins, catalog = plan(source), r.catalog()
    rows = {}
    with tempfile.TemporaryDirectory(prefix="gt-light-probe-") as td, open(os.devnull, "w") as quiet:
        for owner in OWNERS:
            pin = pins[owner]
            row = {"source_verified": False, "status": "INCONCLUSIVE"}
            try:
                r.verify_payload(source, {"provider": owner, "pin": pin})
                with scene.verified_scene(source, pin, Path(td)) as path:
                    row["source_verified"] = True
                    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        result = inspect(env, catalog)
                        del env
                    a.require(scene.hash_file(path, pin["bytes"]) == pin["sha256"], "source_recheck")
                r.verify_payload(source, {"provider": owner, "pin": pin})
                row.update(result, source_unchanged=True, status="OBSERVED")
            except Exception:
                row["reason"] = "source_or_reader_unresolved"
            rows[owner] = row
    report = summarize(rows)
    output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("GT_LIGHT_PROBE_SOURCE " + json.dumps({k:v for k,v in report.items() if k != "scenes"}, sort_keys=True, separators=(",", ":")))
    print("GT_LIGHT_PROBE_SCENES " + json.dumps(rows, sort_keys=True, separators=(",", ":")))
    return 0 if report["status"] == PASS else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    x = p.parse_args()
    raise SystemExit(run(x.source, x.output))
