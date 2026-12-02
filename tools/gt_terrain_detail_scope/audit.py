"""Bounded reader observation of original TerrainData detail prototypes.
Only fixed-state counts and authenticated catalog owner names may be emitted.
"""
import argparse
import contextlib
import json
import math
import os
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path("clients/GT/sessions/20261202-terrain-source")
PIN = "15964ea8f246b6e076ce26b60931ee2e1a9a2385"
VERSION = "2021.3.45f2"
TOTAL = 233248736
PASS = "OBSERVED_BOUNDED_DETAIL_PROTOTYPE_FIELD_AND_DEPENDENCY_SCOPE"
MAX_PER_TERRAIN = 4096
MAX_ENTRIES = 65536
COLORS = ("dryColor", "healthyColor")
COMPONENTS = ("a", "b", "g", "r")
FLOATS = ("holeTestRadius", "maxHeight", "maxWidth", "minHeight", "minWidth", "noiseSpread")
INTS = ("noiseSeed", "renderMode", "useInstancing", "usePrototypeMesh")
TARGETS = {"prototype": ("GameObject", 1), "prototypeTexture": ("Texture2D", 28)}
TOP = set(COLORS) | set(FLOATS) | set(INTS) | set(TARGETS)
FIELDS = tuple(sorted(TOP | {f"{k}.{c}" for k in COLORS for c in COMPONENTS}))
CANDIDATES = frozenset(("local_candidate", "external_candidate"))
NO_TARGET = frozenset(("exact_null", "absent", "parent_unproven", "unknown_pointer_schema",
                       "external_slot_unknown", "external_path_schema_unknown", "external_provider_outside_scope",
                       "pointer_observation_unresolved"))


def require(ok):
    if not ok:
        raise ValueError("detail_scope_contract")


def primitive(value, expected):
    if type(value) is bool:
        return "boolean_reader_representation"
    if type(value) is int:
        return "integer_reader" if expected == "integer" else "integer_reader_representation"
    if type(value) is float:
        if not math.isfinite(value):
            return "nonfinite_float"
        return "finite_float_reader" if expected == "float" else "float_reader_representation"
    return "primitive_shape_unproven"


def leaf(parent, key, expected):
    if not isinstance(parent, dict):
        return "parent_unproven"
    if key not in parent:
        return "absent"
    return primitive(parent[key], expected)


def pointer_observation(entry, key, resolve_pointer, catalog, owner):
    if not isinstance(entry, dict):
        return "parent_unproven", None
    if key not in entry:
        return "absent", None
    raw = entry[key]
    if not isinstance(raw, dict) or set(raw) != {"m_FileID", "m_PathID"}:
        return "unknown_pointer_schema", None
    f, p = raw["m_FileID"], raw["m_PathID"]
    if (type(f) is not int or type(p) is not int or not 0 <= f < 2**31
            or not -(2**63) <= p < 2**63 or (p == 0 and f != 0)):
        return "unknown_pointer_schema", None
    try:
        state, target = resolve_pointer(entry, key)
    except Exception:
        return "pointer_observation_unresolved", None
    if state in CANDIDATES:
        require(isinstance(target, tuple) and len(target) == 2 and target[0] in catalog
                and target[1] == p and type(target[1]) is int and p != 0
                and ((state == "local_candidate" and f == 0 and target[0] == owner)
                     or (state == "external_candidate" and f > 0)))
    else:
        require(state in NO_TARGET and target is None)
        require((state == "exact_null") == (f == 0 and p == 0))
    return state, target


def observe_entry(entry, resolve_pointer, catalog, owner):
    shape = {}
    pointers = {}
    extras = Counter()
    if isinstance(entry, dict):
        extras["unknown_top_level_keys"] += len(set(entry) - TOP)
    for key in COLORS:
        color = entry.get(key) if isinstance(entry, dict) else None
        if not isinstance(entry, dict):
            shape[key] = "parent_unproven"
        elif key not in entry:
            shape[key] = "absent"
        elif not isinstance(color, dict):
            shape[key] = "mapping_shape_unproven"
        else:
            extra = len(set(color) - set(COMPONENTS))
            extras["unknown_color_keys"] += extra
            shape[key] = "mapping_exact" if set(color) == set(COMPONENTS) else "mapping_fields_differ"
        for c in COMPONENTS:
            shape[f"{key}.{c}"] = leaf(color, c, "float")
    for key in FLOATS:
        shape[key] = leaf(entry, key, "float")
    for key in INTS:
        shape[key] = leaf(entry, key, "integer")
    for key in TARGETS:
        state, target = pointer_observation(entry, key, resolve_pointer, catalog, owner)
        pointers[key] = state, target
        shape[key] = "pointer_schema_observed" if state in CANDIDATES | {"exact_null", "external_slot_unknown", "external_path_schema_unknown", "external_provider_outside_scope"} else state
    require(set(shape) == set(FIELDS) and set(pointers) == set(TARGETS))
    return shape, pointers, dict(extras)


def inspect(env, owner, catalog, dep):
    table = env.file.objects
    require(isinstance(table, dict) and len(table) <= dep.scene.MAX_OBJECTS
            and env.file.unity_version == VERSION)
    headers = {t: set() for t in TARGETS.values()}
    header_disagreements = 0
    terrain_count = 0
    lists = Counter()
    rows = []
    for ident, obj in table.items():
        kind = dep.scene.kind(obj)
        for target in headers:
            if kind[0] == target[0] or kind[1] == target[1]:
                if dep.prior.native_id(obj, ident, target):
                    headers[target].add(ident)
                else:
                    header_disagreements += 1
        if kind[0] != dep.TARGET[0] and kind[1] != dep.TARGET[1]:
            continue
        require(dep.prior.native_id(obj, ident, dep.TARGET))
        data = obj.read_typetree(check_read=True)
        require(isinstance(data, dict) and isinstance(data.get("m_DetailDatabase"), dict))
        values = data["m_DetailDatabase"].get("m_DetailPrototypes")
        require(type(values) in (list, tuple) and len(values) <= MAX_PER_TERRAIN
                and len(rows) + len(values) <= MAX_ENTRIES)
        terrain_count += 1
        lists["array_nonempty" if values else "array_empty"] += 1
        for entry in values:
            rows.append(observe_entry(entry, lambda x, k: dep.prior.pointer(env, owner, x, k, catalog), catalog, owner))
    return {"terrain_count": terrain_count, "lists": dict(lists), "entries": rows,
            "headers": headers, "header_disagreements": header_disagreements}


def summarize(private, counts, prior_lists, catalog):
    require(len(counts) == len(private) == 32 and set(private) == set(counts) == set(prior_lists)
            and set(private) <= set(catalog))
    field_states = {k: Counter() for k in FIELDS}
    pointer_states = {k: Counter() for k in TARGETS}
    outside = {k: Counter() for k in TARGETS}
    distinct = {k: set() for k in TARGETS}
    typed = {k: set() for k in TARGETS}
    headers = Counter()
    extras = Counter()
    list_states = Counter()
    n = 0
    disagreements = 0
    for owner, row in private.items():
        require(row["terrain_count"] == counts[owner] and row["lists"] == prior_lists[owner])
        require(set(row["headers"]) == set(TARGETS.values()))
        list_states.update(row["lists"])
        disagreements += row["header_disagreements"]
        for target, ids in row["headers"].items():
            headers[target[0]] += len(ids)
        n += len(row["entries"])
        require(n <= MAX_ENTRIES)
        for shape, pointers, extra in row["entries"]:
            require(set(shape) == set(FIELDS) and set(pointers) == set(TARGETS))
            extras.update(extra)
            for key, state in shape.items():
                field_states[key][state] += 1
            for key, (state, target) in pointers.items():
                if state in CANDIDATES:
                    provider, ident = target
                    require(provider in catalog)
                    distinct[key].add(target)
                    if provider not in private:
                        require(state == "external_candidate")
                        outside[key][provider] += 1
                        state = "catalog_basename_candidate_outside_admitted_owners"
                    elif ident in private[provider]["headers"][TARGETS[key]]:
                        typed[key].add(target)
                        state = "local_typed_header" if state == "local_candidate" else "external_basename_candidate_typed_header"
                    else:
                        state = "target_class_or_identity_unproven"
                else:
                    require(state in NO_TARGET and target is None)
                pointer_states[key][state] += 1
    require(sum(counts.values()) == 33 and list_states == {"array_empty": 6, "array_nonempty": 27}
            and 27 <= n <= MAX_ENTRIES
            and all(sum(v.values()) == n for v in (*field_states.values(), *pointer_states.values()))
            and all(sum(outside[k].values()) == pointer_states[k]["catalog_basename_candidate_outside_admitted_owners"] for k in TARGETS))
    return {"status": PASS, "source_commit": PIN, "unity_version": VERSION,
            "serialized_owners": 32, "verified_serialized_bytes": TOTAL, "stream_providers_admitted": 0,
            "terrain_data_objects": 33, "detail_list_states": dict(list_states), "detail_entries_observed": n,
            "field_shape_observations": n * len(FIELDS), "field_states": {k: dict(v) for k, v in field_states.items()},
            "pointer_observations": n * len(TARGETS), "pointer_states": {k: dict(v) for k, v in pointer_states.items()},
            "typed_header_counts": dict(headers), "target_header_disagreements": disagreements,
            "distinct_candidate_targets": {k: len(v) for k, v in distinct.items()},
            "distinct_candidate_typed_targets": {k: len(v) for k, v in typed.items()},
            "outside_scope_catalog_owner_counts": {k: dict(v) for k, v in outside.items()},
            "unknown_key_counts": dict(extras), "source_unchanged": True, "actual_export": False,
            "original_schema_equivalence_proven": False, "full_dependency_closure_proven": False,
            "detail_payload_verified": False, "terrain_data_payload_verified": False,
            "production_integration": False, "Unity_import_verified": False, "device": False, "XAPK": False}


def plan(dep):
    counts, rows, catalog = dep.selected_plan()
    pub = dep.c.pinned_json(ROOT / "terrain-detail-public-schema-actual-46946342496.json", "d1f40ae2aa3bf1a692d0bbcd78aef35510fe6746")
    scope = dep.c.pinned_json(ROOT / "terrain-detail-scope-retained-partition.json", "238cf0ba25aa840e36b75fb8619b2221b6773c3c")
    layers = dep.c.pinned_json(ROOT / "terrain-layer-links-actual-46937112841.json", "e258bf3081ba298a18b79ad2c49fa1260cb77391")
    prior = dep.c.pinned_json(ROOT / "terrain-data-dependencies-actual-46916059412.json", "954b36cf265d599fe1ef0b36ae03514ca6e9241d")
    p = pub["observed"]
    expected = {k: "mapping" for k in COLORS} | {k: "float_primitive" for k in FLOATS} | {f"{k}.{c}": "float_primitive" for k in COLORS for c in COMPONENTS} | {k: "integer_primitive" for k in INTS} | {"prototype": "pointer:AssetRipper.SourceGenerated.Classes.ClassID_1.IGameObject", "prototypeTexture": "pointer:AssetRipper.SourceGenerated.Classes.ClassID_28.ITexture2D"}
    require(pub["run"] == 46946342496 and pub["conclusion"] == "success" and pub["compiled_and_walked"] is True
            and p["version"] == VERSION and p["native_class"] == 156 and p["public_synthetic_only"] is True
            and p["original_source_read"] is False and p["editor"] == p["release"] == expected
            and pub["partition"]["groups"] == {"shared_shape_equal": list(FIELDS), "editor_only": [], "release_only": [], "shared_shape_drift": []}
            and pub["detail_payload_verified"] is False
            and scope["source_commit"] == PIN and scope["observed"]["detail_prototype_nonempty_objects"] == 27
            and scope["observed"]["detail_prototype_empty_objects"] == 6 and scope["detail_payload_verified"] is False
            and layers["run"] == 46937112841 and layers["conclusion"] == "success"
            and layers["observed"]["ordered_layer_links_equal"] == 206 and layers["observed"]["source_unchanged"] is True
            and layers["observed"]["terrain_layer_list_verified"] is True and layers["production_integration"] is False
            and prior["run"] == 46916059412 and prior["observed"]["source_commit"] == PIN
            and set(prior["providers"]) == set(rows) and len(rows) == 32 and sum(counts.values()) == 33
            and sum(v["bytes"] for v in rows.values()) == TOTAL)
    prior_lists = {k: prior["providers"][k]["detail_list_states"]["m_DetailPrototypes"] for k in counts}
    require(all(prior["providers"][k]["source_verified"] is True and prior["providers"][k]["source_unchanged"] is True
                and sum(prior_lists[k].values()) == counts[k] for k in counts))
    return counts, rows, catalog, prior_lists


def run(source):
    import UnityPy
    from tools.gt_terrain_data_dependencies import audit as dep
    counts, rows, catalog, prior_lists = plan(dep)
    dep.r.authenticate_manifest(source)
    root = dep.scene.safe(source / "Raft/Raft_Data", True)
    require({p.name for p in root.iterdir()} == set(rows))
    private = {}
    n = 0
    with tempfile.TemporaryDirectory(prefix="gt-detail-scope-") as td, open(os.devnull, "w") as quiet:
        for owner, pin in rows.items():
            dep.r.verify_payload(source, {"provider": owner, "pin": pin})
            with tempfile.TemporaryDirectory(dir=td) as sub:
                dest = Path(sub)
                staged = dep.stage(source, dest, {"Raft_Data/" + owner: (pin["bytes"], pin["sha256"])})
                require(staged["verified_bytes"] == pin["bytes"] and not staged["lfs_used"] and len(staged["owners"]) == 1)
                path = dest / "Raft_Data" / owner
                dep.safe(path)
                require(dep.fingerprint(path) == (pin["bytes"], pin["sha256"]))
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    env = UnityPy.load(str(path))
                    observation = inspect(env, owner, catalog, dep)
                    del env
                require(dep.fingerprint(path) == (pin["bytes"], pin["sha256"]))
            dep.r.verify_payload(source, {"provider": owner, "pin": pin})
            require(observation["terrain_count"] == counts[owner] and observation["lists"] == prior_lists[owner])
            n += len(observation["entries"])
            require(n <= MAX_ENTRIES)
            private[owner] = observation
        for owner, pin in rows.items():
            dep.r.verify_payload(source, {"provider": owner, "pin": pin})
    return summarize(private, counts, prior_lists, catalog)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(args.source)
    except Exception:
        report = {"status": "INCONCLUSIVE_DETAIL_PROTOTYPE_SCOPE", "actual_export": False,
                  "detail_payload_verified": False, "production_integration": False, "XAPK": False}
    args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_DETAIL_SCOPE " + json.dumps(report, sort_keys=True, separators=(",", ":")))
    raise SystemExit(0 if report["status"] == PASS else 2)
