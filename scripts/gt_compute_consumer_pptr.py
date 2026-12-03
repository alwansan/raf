"""Bounded original serialized ComputeShader consumer candidate census, counts only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
from scripts.gt_compute_same_export_identity import (
    OWNERS, PINS, FFT, CATEGORIES, audit, source_names, text_file, fingerprint
)

MAX_OBJECT = 8 * 1024 * 1024
MAX_NODES = 200000
MAX_OBJECTS = 100000
MAX_EDGES = 100000
PHASES = ("oversized", "raw_unreadable", "no_raw_candidate", "tree_unreadable",
          "tree_bound_or_shape", "no_parsed_pointer", "parsed_pointer")


def file_targets(owner, externals):
    if owner not in OWNERS or len(externals) > 1024:
        raise ValueError("owner_or_external_bound")
    counts = Counter(x for x in externals if isinstance(x, str))
    admitted = {0: owner}
    for i, label in enumerate(externals, 1):
        if isinstance(label, str) and label in OWNERS and counts[label] == 1:
            admitted[i] = label
    return admitted


def raw_patterns(mapping):
    return tuple({struct.pack(order + "iq", file_id, path_id)
                  for file_id, owner in mapping.items()
                  for target_owner, path_id in PINS if owner == target_owner
                  for order in ("<", ">")})


def parsed_pointers(tree, mapping, limit=MAX_NODES):
    # Parsed PPtr-shaped records with independently authenticated class72 targets.
    # Does not establish the declared managed field type.
    if not isinstance(tree, dict):
        raise ValueError("root_shape")
    stack = [(tree, 0)]
    nodes = 0
    result = Counter()
    while stack:
        obj, depth = stack.pop()
        nodes += 1
        if nodes > limit or depth > 48:
            raise ValueError("tree_bound")
        if isinstance(obj, dict):
            if set(obj) == {"m_FileID", "m_PathID"}:
                f, p = obj["m_FileID"], obj["m_PathID"]
                if type(f) is int and type(p) is int and f in mapping:
                    k = (mapping[f], p)
                    if k in PINS:
                        result[k] += 1
                        if result.total() > MAX_EDGES:
                            raise ValueError("edge_bound")
                continue
            children = obj.values()
        elif isinstance(obj, (list, tuple)):
            children = obj
        else:
            continue
        for child in children:
            if isinstance(child, (dict, list, tuple)):
                if len(stack) >= limit:
                    raise ValueError("tree_bound")
                stack.append((child, depth + 1))
    return result


def classify_object(obj, mapping, patterns):
    size = getattr(obj, "byte_size", None)
    if type(size) is not int or not 0 <= size <= MAX_OBJECT:
        return PHASES[0], Counter()
    try:
        raw = obj.get_raw_data()
        if not isinstance(raw, bytes) or len(raw) != size:
            return PHASES[1], Counter()
    except Exception:
        return PHASES[1], Counter()
    if not any(p in raw for p in patterns):
        return PHASES[2], Counter()
    try:
        tree = obj.read_typetree(check_read=True)
    except Exception:
        return PHASES[3], Counter()
    try:
        links = parsed_pointers(tree, mapping)
    except (ValueError, TypeError):
        return PHASES[4], Counter()
    return (PHASES[6] if links else PHASES[5]), links


def report(root, project, trace_path):
    import UnityPy
    names = source_names(root)
    trace = json.loads(text_file(trace_path, 128 * 1024 * 1024))
    identities, extra = audit(project / "Assets", trace, names, diagnostic=True)
    exact = {key for key, cat in identities.items() if cat == CATEGORIES[10]}
    if (exact != set(PINS) or extra["trace_class72_rows"] != 13
            or extra["trace_expected_identity_rows"] != 9
            or extra["unadmitted_identity_classes"] != [0, 0, 0, 4]
            or extra["unadmitted_exportable_rows"] != 0
            or extra["unadmitted_type2_class72_pointer_rows"] != 0
            or extra["candidate_guids_shared_with_unadmitted_rows"] != 0
            or extra["strict_trace_population_pass"] is not False
            or extra["migration_authorized"] is not False):
        raise ValueError("identity_regression")
    phases, edges, mono = Counter(), Counter(), Counter()
    external_total = external_admitted = 0
    for owner in OWNERS:
        env = UnityPy.load(str(root / owner))
        original = env.file
        ext = [getattr(e, "path", None) for e in original.externals]
        mapping = file_targets(owner, ext)
        external_total += len(ext)
        external_admitted += len(mapping) - 1
        patterns = raw_patterns(mapping)
        for obj in original.objects.values():
            if phases.total() >= MAX_OBJECTS:
                raise ValueError("object_bound")
            category, found = classify_object(obj, mapping, patterns)
            phases[category] += 1
            if obj.type.name == "MonoBehaviour":
                mono[category] += 1
            edges.update(found)
            if edges.total() > MAX_EDGES:
                raise ValueError("edge_bound")
        del env
    if any(fingerprint(root / owner) != pin for owner, pin in OWNERS.items()):
        raise ValueError("source_rehash")
    return {"status": "COMPLETE_BOUNDED_COMPUTE_CONSUMER_CANDIDATE_CENSUS",
            "source_owners": len(OWNERS), "source_bytes": sum(v[0] for v in OWNERS.values()),
            "objects_examined": phases.total(), "object_phase_counts": [phases[k] for k in PHASES],
            "monobehaviour_phase_counts": [mono[k] for k in PHASES],
            "external_slots_total": external_total, "external_slots_exact_owner_label": external_admitted,
            "parsed_pointer_occurrences": edges.total(),
            "parsed_fft_pointer_occurrences": edges[FFT],
            "parsed_nonfft_pointer_occurrences": edges.total() - edges[FFT],
            "distinct_pinned_targets_referenced": len(edges),
            "distinct_nonfft_targets_referenced": len(set(edges) - {FFT}),
            "parsed_pointers_to_same_export_exact_targets": sum(v for k, v in edges.items() if k in exact),
            "same_export_exact_target_count": len(exact),
            "strict_trace_population_pass": False,
            "source_rehash_verified": True, "bounded_source_only": True,
            "full_dependency_closure": False, "consumer_export_pointer_verified": False,
            "declared_managed_field_type_verified": False, "kernel_runtime_indices_verified": False,
            "migration_authorized": False, "production": False, "unity": False,
            "device": False, "XAPK": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("root", "project", "trace", "output"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    try:
        if a.output.exists() or a.output.is_relative_to(a.root) or a.output.is_relative_to(a.project):
            raise ValueError("output_scope")
        data = report(a.root, a.project, a.trace)
        s = json.dumps(data, sort_keys=True)
        a.output.write_text(s + "\n", encoding="utf-8")
        print("GT_COMPUTE_CONSUMER_CENSUS " + s, flush=True)
    except Exception:
        print("GT_COMPUTE_CONSUMER_CENSUS_INCONCLUSIVE", flush=True)
        raise SystemExit(2)
