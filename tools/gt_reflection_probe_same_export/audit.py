"""Bounded source -> actual export ReflectionProbe class215 and reciprocal GameObject1 proof."""
import argparse
import contextlib
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from tools.gt_render_settings_early_export import audit as early
from tools.gt_render_settings_source_census import audit as census
from tools.gt_reflection_probe_export_contract import contract
from tools.gt_light_same_export import audit as light
from tools.gt_light_same_export.stage_trace import once
from scripts import b21_stage_light_lineage as b21

b = early.b
a = early.a
scene = b.scene
require = a.require
OWNERS = {"level0": 2, "level1": 1, "sharedassets0.assets": 1}
RECEIPT = Path("clients/GT/sessions/20261202-reflection-probe-source/actual-46882002925.json")
RECEIPT_BLOB = "e54142b818b828c74633f335d6584fbf1e455f44"
STAGE = "PASS_REFLECTION_PROBE_SOURCE_STAGE"
PASS = "PASS_REFLECTION_PROBE_SAME_EXPORT"


def plan():
    q = census.pinned_json(RECEIPT, RECEIPT_BLOB)
    x = q["observed"]
    require(q["run"] == 46882002925 and x["status"] == "PASS_REMAINING_REFLECTION_PROBE_SOURCE_OBSERVATION"
            and x["all_82_owner_probe_population_proven"] is True
            and x["combined_distinct_owner_observations"] == 82
            and x["combined_probe_headers_observed"] == 4
            and x["asset_owners_verified"] == x["asset_owners_unchanged"] == 42
            and x["early_schema_recheck_passed"] is True
            and x["same_export_mapping_proven"] is False, "prior_scope")
    rows = q["nonempty_or_failed_owners"]
    require(set(rows) == set(OWNERS), "prior_owner_population")
    for owner, n in OWNERS.items():
        v = rows[owner]
        require(v["status"] == "OBSERVED" and v["source_verified"] is True and v["source_unchanged"] is True
                and v["probe_headers"] == v["decoded_probes"] == n
                and v["owner_bindings"] == {"reciprocal_local_gameobject": n}
                and v["schema_extension"]["culling_mask_shapes"] == {"layer_mask_bits_uint32": n}
                and v["schema_extension"]["intensity_field_cooccurrence"] == {"absent__schema_known": n}
                and v["texture_binding_states"] == {"m_BakedTexture": {"null": n}, "m_CustomBakedTexture": {"null": n}, "m_RealtimeTexture": {"absent": n}},
                "prior_probe_schema")
    pins = early.plan()
    require(set(OWNERS) <= set(pins) and len(pins) == 15 and sum(p["bytes"] for p in pins.values()) == 167041702,
            "bounded_context")
    return pins


def source_model(env, owner):
    require(owner in OWNERS, "source_owner")
    table = env.file.objects
    require(len(table) <= scene.MAX_OBJECTS, "source_object_budget")
    models = {}
    for ident, obj in table.items():
        name, cid = scene.kind(obj)
        if name != "ReflectionProbe" and cid != 215:
            continue
        require((name, cid) == ("ReflectionProbe", 215) and a.pid(ident) and obj.path_id == ident,
                "source_probe_identity")
        d = scene.tree(obj)
        require(isinstance(d, dict), "source_probe_typetree")
        pointer = a.source_pointer(d.get("m_GameObject"))
        require(pointer is not None and pointer[0] == 0, "source_probe_owner_pointer")
        gid = pointer[1]
        go = table.get(gid)
        require(go is not None and scene.kind(go) == ("GameObject", 1) and go.path_id == gid,
                "source_owner_class")
        body = scene.tree(go)
        require(isinstance(body, dict) and isinstance(body.get("m_Component"), list)
                and len(body["m_Component"]) <= 100000, "source_component_list")
        refs = []
        for item in body["m_Component"]:
            require(isinstance(item, dict) and "component" in item, "source_component_schema")
            refs.append(a.source_pointer(item["component"]))
        require(refs.count((0, ident)) == 1, "source_reciprocity")
        # Strictly validate the original selected schema before comparing exported values.
        for k in contract.VALUES:
            require(k in d, "source_field_missing")
            contract.value(k, d[k])
        require(all(k not in d for k in contract.ABSENT)
                and all(contract.exact_null(d.get(k), ("m_FileID", "m_PathID")) for k in contract.NULL),
                "source_presence_or_pointer_drift")
        models[(owner, ident)] = (gid, d)
    require(len(models) == OWNERS[owner], "source_probe_population")
    return models


# Diagnostic allowlist: never serialize an exception message, native ID, path or value.
SAFE_REASONS = {
    "prior_scope", "prior_owner_population", "prior_probe_schema", "bounded_context",
    "source_owner", "source_object_budget", "source_probe_identity", "source_probe_typetree",
    "source_probe_owner_pointer", "source_owner_class", "source_component_list",
    "source_component_schema", "source_pointer_schema", "source_null_external",
    "source_reciprocity", "source_field_missing", "source_presence_or_pointer_drift",
    "source_probe_population", "source_total", "source_provider_population", "source_stage",
    "staged_provider_population", "staged_file", "staged_plain_digest", "staged_split_digest",
    "numeric_schema", "unadmitted_schema",
}


def fixed_reason(exc):
    if isinstance(exc, ValueError) and len(exc.args) == 1 and type(exc.args[0]) is str and exc.args[0] in SAFE_REASONS:
        return exc.args[0]
    return "unclassified_error"


def field_schema(k, d):
    if k in contract.ABSENT:
        return "unexpected_presence" if k in d else "known_absence"
    if k not in d:
        return "missing"
    if k in contract.NULL:
        raw = d[k]
        if contract.exact_null(raw, ("m_FileID", "m_PathID")):
            return "exact_null"
        try:
            pointer = a.source_pointer(raw)
        except Exception:
            return "pointer_schema_unknown"
        return "null_with_additional_members" if pointer is None else "nonnull"
    try:
        contract.value(k, d[k])
        return "schema_known"
    except (ValueError, OverflowError):
        raw = d[k]
        if k in contract.VECTORS and isinstance(raw, dict):
            keys = set(contract.VECTORS[k])
            if keys < set(raw):
                try:
                    contract.value(k, {n: raw[n] for n in contract.VECTORS[k]})
                    return "vector_additional_members"
                except (ValueError, OverflowError):
                    pass
        return "schema_unknown"


def observe_schema(env):
    table = env.file.objects
    require(len(table) <= scene.MAX_OBJECTS, "source_object_budget")
    fields = {k: Counter() for k in contract.SCOPE}
    headers = decoded = 0
    for ident, obj in table.items():
        name, cid = scene.kind(obj)
        if name != "ReflectionProbe" and cid != 215:
            continue
        require((name, cid) == ("ReflectionProbe", 215) and a.pid(ident) and obj.path_id == ident,
                "source_probe_identity")
        headers += 1
        d = scene.tree(obj)
        if not isinstance(d, dict):
            continue
        decoded += 1
        for k in contract.SCOPE:
            fields[k][field_schema(k, d)] += 1
    require(all(sum(v.values()) == decoded for v in fields.values()), "source_field_partition")
    return {"probe_headers": headers, "decoded_probes": decoded,
            "field_schema_states": {k: dict(v) for k, v in fields.items()}}


def models(destination, diagnostics=None):
    import UnityPy
    out = {}
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        for owner in OWNERS:
            if diagnostics is None:
                env = UnityPy.load(str(destination / "Raft_Data" / owner))
                out.update(source_model(env, owner))
                del env
                continue
            item = {"strict_model_accepted": False}
            diagnostics[owner] = item
            try:
                env = UnityPy.load(str(destination / "Raft_Data" / owner))
                try:
                    item["schema_observation"] = observe_schema(env)
                except Exception as exc:
                    item["schema_observation_reason"] = fixed_reason(exc)
                try:
                    out.update(source_model(env, owner))
                    item["strict_model_accepted"] = True
                finally:
                    del env
            except Exception as exc:
                item["strict_reason"] = fixed_reason(exc)
    require(len(out) == 4, "source_total")
    return out


def check_original(source, pins):
    b.r.authenticate_manifest(source)
    root = source / "Raft" / "Raft_Data"
    b.safe(root)
    require(root.is_dir() and {p.name for p in root.iterdir()} == set(pins), "source_provider_population")
    for name, pin in pins.items():
        b.r.verify_payload(source, {"provider": name, "pin": pin})


def stage(source, destination):
    report = {"status": "INCONCLUSIVE", "source_unchanged": False,
              "actual_export": False, "strict_source_model_accepted": False, "owner_diagnostics": {}}
    phase = "prior_plan"
    try:
        pins = plan()
        phase = "original_authentication"
        check_original(source, pins)
        report["original_authenticated"] = True
        phase = "stage_copy"
        result = b.stage(source, destination, {"Raft_Data/" + k: (v["bytes"], v["sha256"]) for k, v in pins.items()})
        require(not result["lfs_used"] and len(result["owners"]) == 15 and result["verified_bytes"] == 167041702,
                "source_stage")
        phase = "staged_rehash_before"
        b.verify_staged(destination, pins)
        report.update(verified_files=15, verified_bytes=167041702, verified_split_parts=3)
        phase = "source_model"
        failure = None
        try:
            rows = models(destination, report["owner_diagnostics"])
            report["strict_source_model_accepted"] = True
        except Exception as exc:
            failure = fixed_reason(exc)
        phase = "staged_rehash_after"
        b.verify_staged(destination, pins)
        phase = "original_rehash_after"
        check_original(source, pins)
        report["source_unchanged"] = True
        if failure is not None:
            report.update(phase="source_model", reason=failure)
            return report
        report.update(status=STAGE, source_probes=len(rows), source_reciprocal_owners=len(rows))
    except Exception as exc:
        report.update(phase=phase, reason=fixed_reason(exc))
    return report


def mappings(rows, trace, w1, b02):
    a.same_instance(trace, w1, b02)
    require(trace.get("nonexportable_probe_objects_skipped") == 0, "nonexportable_probe")
    wanted = {k: 215 for k in rows}
    for (owner, _), (gid, _) in rows.items():
        key = (owner, gid)
        require(key not in wanted or wanted[key] == 1, "source_class_collision")
        wanted[key] = 1
    seen = set()
    mapped = {}
    targets = set()
    for row in trace["objects"]:
        require(isinstance(row, dict) and type(row.get("class_id")) is int and row["class_id"] in (1, 215)
                and isinstance(row.get("source"), dict), "trace_identity_schema")
        src = row["source"]
        require(set(src) == {"owner", "path_id"} and src["owner"] in OWNERS and a.pid(src["path_id"]),
                "trace_identity")
        key = (src["owner"], src["path_id"])
        require(key not in seen, "duplicate_source_trace")
        seen.add(key)
        if key not in wanted:
            require(row["class_id"] == 1, "unexpected_probe_trace")
            continue
        require(row["class_id"] == wanted[key], "trace_class_mismatch")
        ptr = a.trace_pointer(row.get("export"))
        require(ptr[:2] not in targets, "collapsed_selected_trace")
        targets.add(ptr[:2])
        mapped[key] = ptr
    require(set(mapped) == set(wanted), "missing_selected_trace")
    for (owner, ident), (gid, _) in rows.items():
        require(mapped[(owner, ident)][0] == mapped[(owner, gid)][0], "owner_guid_split")
    return mapped


def compare_pair(source, actual_probe, actual_go, probe_pointer, go_pointer):
    require(probe_pointer[0] == go_pointer[0], "owner_guid_split")
    require(light.ptr(actual_probe.get("m_GameObject")) == go_pointer[1], "export_probe_owner_drift")
    require(light.listptr(actual_go.get("m_Component"), components=True).count(probe_pointer[1]) == 1,
            "export_reciprocity")
    result = contract.compare(source, actual_probe)
    require(sum(result["counts"].values()) == 25, "field_partition")
    return result


def export_rejection_shape(k, raw):
    """Fixed schema categories only, never serialized field contents or unknown keys."""
    if k in contract.NULL:
        if not isinstance(raw, dict):
            return "pointer_not_mapping"
        keys = set(raw)
        if keys == {"fileID"}:
            return "local_pointer_nonzero" if type(raw["fileID"]) is int and raw["fileID"] != 0 else "local_pointer_type"
        if keys == {"fileID", "guid", "type"}:
            if type(raw["fileID"]) is not int or type(raw["guid"]) is not str or type(raw["type"]) is not int:
                return "full_pointer_type"
            return "full_pointer_zero_file_id" if raw["fileID"] == 0 else "full_pointer_nonzero_file_id"
        return "pointer_other_members"
    if k == "m_CullingMask":
        if type(raw) is int:
            return "mask_scalar_uint32" if 0 <= raw < (1 << 32) else "mask_scalar_out_of_range"
        if isinstance(raw, dict):
            return "mask_bits_rejected" if set(raw) == {"m_Bits"} else "mask_other_members"
        return "mask_other_type"
    if k in contract.VECTORS:
        if not isinstance(raw, dict):
            return "vector_not_mapping"
        return "vector_components_rejected" if set(raw) == set(contract.VECTORS[k]) else "vector_other_members"
    if k in contract.FLAGS:
        return "flag_value_rejected" if type(raw) in (int, bool) else "flag_type_rejected"
    if k in contract.INTS:
        return "integer_range_rejected" if type(raw) is int else "integer_type_rejected"
    if k in contract.FLOATS:
        return "numeric_value_rejected" if type(raw) in (int, float) else "numeric_type_rejected"
    return "unclassified_schema"


def export_diagnostics(result, actual):
    states = result["states"]
    require(set(states) == set(contract.SCOPE), "diagnostic_field_scope")
    require(dict(Counter(states.values())) == result["counts"], "diagnostic_field_partition")
    shapes = {k: export_rejection_shape(k, actual.get(k)) for k in contract.SCOPE
              if states[k] in ("export_schema_unknown", "export_null_unproven")}
    return states, shapes


def targeted_candidate_states(source, actual, states):
    """Independent bounded observations, never an alternative acceptance rule."""
    mask = "m_CullingMask"
    baked = "m_BakedTexture"
    if states[mask] == "export_schema_unknown":
        raw = actual.get(mask)
        if isinstance(raw, dict) and set(raw) == {"serializedVersion", "m_Bits"}:
            version = raw["serializedVersion"]
            if type(version) is not int:
                mask_state = "version_type_rejected"
            elif version != 2:
                mask_state = "version_not_two"
            else:
                try:
                    lhs = contract.value(mask, source[mask])
                    rhs = contract.value(mask, {"m_Bits": raw["m_Bits"]})
                    mask_state = "version_two_bits_equal" if contract.equal(lhs, rhs) else "version_two_bits_drift"
                except (ValueError, OverflowError, KeyError):
                    mask_state = "version_two_bits_unproven"
        else:
            mask_state = "different_shape"
    elif states[mask] == "equal":
        mask_state = "strict_equal"
    else:
        mask_state = "other_strict_state"
    if states[baked] == "export_null_unproven":
        if baked not in actual:
            baked_state = "field_absent"
        elif actual[baked] is None:
            baked_state = "yaml_null_scalar"
        elif type(actual[baked]) is int:
            baked_state = "integer_scalar"
        elif type(actual[baked]) is str:
            baked_state = "string_scalar"
        elif isinstance(actual[baked], dict):
            baked_state = "mapping_rejected"
        else:
            baked_state = "other_shape"
    elif states[baked] == "null_equal":
        baked_state = "strict_null_equal"
    else:
        baked_state = "other_strict_state"
    return {mask: mask_state, baked: baked_state}


def compare(x):
    report = {"status": "INCONCLUSIVE", "source_commit": b.ZIP2_SHA,
              "same_export_mapping_proven": False, "source_unchanged": False, "fields_unobserved": 100,
              "full_scene_provider_closure_proven": False, "Unity_import_verified": False,
              "device_pixels_proven": False, "production_integration": False, "XAPK": False}
    phase = "source"
    pins = None
    try:
        pins = plan()
        b.verify_staged(x.destination, pins)
        rows = models(x.destination)
        phase = "trace"
        tr, w1, b02 = [a.read_trace(p) for p in (x.trace, x.w1, x.b02)]
        mapping = mappings(rows, tr, w1, b02)
        files = {}
        counts = Counter()
        by_owner = {k: Counter() for k in OWNERS}
        by_field = {k: Counter() for k in contract.SCOPE}
        by_shape = {k: Counter() for k in contract.SCOPE}
        candidate = {k: Counter() for k in ("m_CullingMask", "m_BakedTexture")}
        admitted = failures = 0
        for (owner, ident), (gid, d) in rows.items():
            subphase = "document_lookup"
            try:
                pp = mapping[(owner, ident)]
                gp = mapping[(owner, gid)]
                guid = pp[0]
                if guid not in files:
                    files[guid] = a.file_for_guid(x.project, guid, {".unity", ".prefab", ".asset"})
                subphase = "typed_yaml"
                probe = a.doc_body(files[guid], 215, pp[1], "ReflectionProbe")
                go = a.doc_body(files[guid], 1, gp[1], "GameObject")
                subphase = "reciprocity_and_fields"
                item = compare_pair(d, probe, go, pp, gp)
                field_states, rejected_shapes = export_diagnostics(item, probe)
                targeted = targeted_candidate_states(d, probe, field_states)
                counts.update(item["counts"])
                for k, state in field_states.items():
                    by_field[k][state] += 1
                for k, shape in rejected_shapes.items():
                    by_shape[k][shape] += 1
                for k, state in targeted.items():
                    candidate[k][state] += 1
                by_owner[owner].update(item["counts"])
                admitted += 1
            except Exception:
                by_owner[owner]["unresolved_" + subphase] += 1
                failures += 1
        phase = "source_recheck"
        b.verify_staged(x.destination, pins)
        check_original(x.source, pins)
        require(admitted + failures == 4 and sum(counts.values()) + 25 * failures == 100, "result_partition")
        require(all(sum(v.values()) == admitted for v in by_field.values()), "diagnostic_population")
        require(all(sum(by_shape[k].values()) == by_field[k]["export_schema_unknown"] + by_field[k]["export_null_unproven"]
                    for k in contract.SCOPE), "diagnostic_shape_partition")
        require(all(sum(v.values()) == admitted for v in candidate.values()), "candidate_partition")
        ok = admitted == 4 and counts == {"equal": 84, "absence_equal": 8, "null_equal": 8}
        report.update(status=PASS if ok else "PARTIAL_REFLECTION_PROBE_SAME_EXPORT",
                      source_unchanged=True, same_export_mapping_proven=admitted == 4,
                      typed_reciprocal_probes=admitted, unresolved_probes=failures,
                      field_states=dict(counts), fields_unobserved=25 * failures,
                      owner_aggregates={k: dict(v) for k, v in by_owner.items()},
                      field_aggregates={k: dict(v) for k, v in by_field.items()},
                      rejected_export_shapes={k: dict(v) for k, v in by_shape.items() if v},
                      targeted_candidate_states={k: dict(v) for k, v in candidate.items()},
                      targeted_candidates_are_not_admission=True)
    except Exception:
        report.update(phase=phase, reason="unclassified_error")
    return report


def render(raw):
    text = b21.render(raw).decode("utf8")
    guard = 'if (asset.ClassID is not (1 or 108)) // Native GameObject1 and Light108 only.'
    names = " && ".join('asset.Collection.Name != "' + n + '"' for n in OWNERS)
    text = once(text, guard, "if (asset.ClassID is not (1 or 215) || (" + names + ")) // Selected probe owners only.")
    text = once(text, "if (asset.ClassID == 108) nonExportable++;", "if (asset.ClassID == 215) nonExportable++;")
    text = once(text, '"nonexportable_light_objects_skipped"', '"nonexportable_probe_objects_skipped"')
    text = once(text, "RAFT_PRIVATE_EXPORT_LIGHT_LINEAGE", "RAFT_PRIVATE_EXPORT_REFLECTION_LINEAGE")
    require(text.count('json.WriteString("export_instance", exportInstance);') == 3
            and text.count("FileMode.CreateNew") == 3, "trace_preservation")
    return text.encode("utf8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("stage", "compare", "trace"))
    for name in ("source", "destination", "project", "trace", "w1", "b02", "report", "base-helper"):
        parser.add_argument("--" + name, type=Path)
    x = parser.parse_args()
    if x.mode == "trace":
        require(x.base_helper.is_file() and not x.base_helper.is_symlink() and not x.destination.exists()
                and not x.destination.is_symlink() and not x.destination.parent.is_symlink(), "unsafe_private_destination")
        raw = render(x.base_helper.read_bytes())
        with x.destination.open("xb") as out:
            out.write(raw)
        print("GT_REFLECTION_HELPER_SHA256=" + hashlib.sha256(raw).hexdigest())
        return 0
    try:
        report = stage(x.source, x.destination) if x.mode == "stage" else compare(x)
    except Exception:
        report = {"status": "INCONCLUSIVE", "phase": x.mode, "reason": "unclassified_error"}
    x.report.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("GT_REFLECTION_SAME_EXPORT_" + x.mode.upper() + " " + json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if report["status"] in (STAGE, PASS) else 2


if __name__ == "__main__":
    raise SystemExit(main())
