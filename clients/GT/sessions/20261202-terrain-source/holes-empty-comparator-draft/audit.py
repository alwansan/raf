"""Draft same-instance empty holes audit. No actual runner or source bundled."""
import contextlib
import os
from collections import Counter
from pathlib import Path
from holes import FIELDS, source_state, strict_mapping, compare_field

EXPECTED = 33
TOTAL = 233248736
PASS = "PASS_SCOPED_TERRAINDATA_EMPTY_HOLES"
RECEIPT = Path("clients/GT/sessions/20261202-terrain-source/terrain-layer-links-actual-46937112841.json")
BLOB = "e258bf3081ba298a18b79ad2c49fa1260cb77391"
ALLOWED = frozenset(("empty_payload_equal", "source_empty_unproven", "export_field_absent",
                     "export_scalar_unproven", "export_not_empty", "export_parent_unproven",
                     "native_document_unproven"))


def require(ok):
    if not ok:
        raise ValueError("holes_contract")


def compare_native(states, root):
    require(set(states) == set(FIELDS))
    try:
        fields = strict_mapping(root["m_Heightmap"])
    except (KeyError, TypeError, ValueError):
        return dict.fromkeys(FIELDS, "export_parent_unproven")
    return {key: compare_field(states[key], fields, key) for key in FIELDS}


def summarize(source, results, docs):
    require(type(docs) is int and 0 <= docs <= EXPECTED)
    require(len(source) == len(results) == EXPECTED and set(source) == set(results))
    observed = {key: Counter() for key in FIELDS}
    reader = {key: Counter() for key in FIELDS}
    missing = 0
    for ident, row in results.items():
        old = source[ident]
        require(set(old) == set(row) == set(FIELDS))
        require(all(old[k] == "reader_array_empty" for k in FIELDS))
        require(all(row[k] in ALLOWED for k in FIELDS))
        absent = [row[k] == "native_document_unproven" for k in FIELDS]
        require(all(absent) or not any(absent))
        missing += int(all(absent))
        for key in FIELDS:
            reader[key][old[key]] += 1
            observed[key][row[key]] += 1
    require(docs == EXPECTED - missing)
    equal = sum(v["empty_payload_equal"] for v in observed.values())
    return {"status": PASS if equal == 2 * EXPECTED and docs == EXPECTED else "PARTIAL_SCOPED_TERRAINDATA_EMPTY_HOLES",
            "terrain_documents_compared": docs, "source_reader_states": {k: dict(v) for k, v in reader.items()},
            "field_states": {k: dict(v) for k, v in observed.items()}, "ordered_field_observations": 2 * EXPECTED,
            "empty_fields_equal": equal, "holes_payload_verified": equal == 2 * EXPECTED and docs == EXPECTED,
            "full_holes_geometry_verified": False, "terrain_data_payload_verified": False,
            "production_integration": False, "Unity_import_verified": False, "device": False, "XAPK": False}


def plan():
    from tools.gt_terrain_layer_links import audit as layer
    q = layer.c.pinned_json(RECEIPT, BLOB)
    x = q["observed"]
    require(q["run"] == 46937112841 and q["conclusion"] == "success" and x["status"] == layer.PASS
            and layer.qualified(x) and x["distinct_referenced_layers"] == 25
            and x["source_unchanged"] is True and x["same_instance_trace_mapping_proven"] is True
            and x["verified_export_input_bytes"] == TOTAL and x["serialized_export_inputs_verified_unchanged"] == 32
            and x["stream_providers_admitted"] == 0 and x["terrain_layer_list_verified"] is True
            and x["production_integration"] is False and x["XAPK"] is False)
    counts, rows, _ = layer.plan()
    require(len(rows) == len(counts) == 32 and sum(counts.values()) == EXPECTED)
    return layer.height, counts, rows


def source_model(height, dest, counts, rows):
    import UnityPy
    result = {}
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        for owner in sorted(rows):
            env = UnityPy.load(str(dest / "Raft_Data" / owner))
            table = env.file.objects
            require(isinstance(table, dict) and len(table) <= height.scene.MAX_OBJECTS
                    and getattr(env.file, "unity_version", None) == height.dep.shapes.EXPECTED_VERSION)
            n = 0
            for ident, obj in table.items():
                kind = height.scene.kind(obj)
                target = height.dep.TARGET
                if kind[0] != target[0] and kind[1] != target[1]:
                    continue
                require(height.prior.native_id(obj, ident, target))
                data = obj.read_typetree(check_read=True)
                require(isinstance(data, dict))
                states = {k: source_state(data.get("m_Heightmap"), k) for k in FIELDS}
                require(all(v == "reader_array_empty" for v in states.values()))
                require((owner, ident) not in result)
                result[(owner, ident)] = states
                n += 1
            require(n == counts[owner])
            del env
    require(len(result) == EXPECTED)
    return result


def compare(source, destination, project, trace, w1, b02):
    """Only an admitted disposable same-instance native export may call this."""
    height, counts, rows = plan()
    ex = height.ex
    ex.verify_original(source, rows)
    ex.verify_staged(destination, rows)
    model = source_model(height, destination, counts, rows)
    tr, wt, bt = [ex.yaml_audit.read_trace(p) for p in (trace, w1, b02)]
    ex.yaml_audit.same_instance(tr, wt, bt)
    require(tr.get("nonexportable_terrain_data_objects_skipped") == 0)
    mapping = ex.map_rows(tr, 156, set(model), exact=True)
    require(set(mapping) == set(model) and len(mapping) == EXPECTED)
    results = {}
    docs = 0
    for ident, ptr in mapping.items():
        try:
            path = ex.yaml_audit.file_for_guid(project, ptr[0], {".asset"})
            root = height.payload.native_fields(path, 156, ptr[1], "TerrainData")
        except Exception:
            results[ident] = dict.fromkeys(FIELDS, "native_document_unproven")
            continue
        docs += 1
        results[ident] = compare_native(model[ident], root)
    q = summarize(model, results, docs)
    ex.verify_staged(destination, rows)
    ex.verify_original(source, rows)
    return {**q, "actual_export": True, "source_unchanged": True, "same_instance_trace_mapping_proven": True,
            "serialized_export_inputs_verified_unchanged": 32, "verified_export_input_bytes": TOTAL,
            "stream_providers_admitted": 0, "height_payload_replayed": False, "alpha_payload_replayed": False,
            "layer_links_replayed": False, "full_dependency_closure_proven": False}
