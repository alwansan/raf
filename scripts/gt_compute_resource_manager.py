"""Bounded original ResourceManager table census. No paths or PPtrs are emitted."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from scripts.gt_compute_same_export_identity import OWNERS, PINS, FFT, source_names
from scripts.gt_zip2_payloads import fingerprint, safe

EXTRA = {
    "globalgamemanagers": (1914356, "6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5"),
    "globalgamemanagers.assets": (758412, "b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28"),
}
ALL = {**OWNERS, **EXTRA}
MAX_ROWS = 200000
MAX_OBJECTS = 100000
ROW_KINDS = ("invalid_shape", "null", "unadmitted_slot", "other_pointer", "fft", "nonfft")
TREE_KINDS = ("oversized", "unreadable", "unsupported_table", "parsed")

def exact_slots(owner, labels):
    if owner not in ALL or len(labels) > 1024:
        raise ValueError("slot_scope")
    counts = Counter(x for x in labels if isinstance(x, str))
    return {0: owner, **{i: x for i, x in enumerate(labels, 1)
                          if isinstance(x, str) and x in ALL and counts[x] == 1}}

def path_shape(value):
    return (type(value) is str and 0 < len(value) <= 1024
            and not any(ord(c) < 32 or ord(c) == 127 for c in value)
            and "\\" not in value and ":" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")))

def row_kind(row, mapping):
    if not isinstance(row, (list, tuple)) or len(row) != 2:
        return "invalid_shape", None, None
    name, p = row
    if not path_shape(name):
        return "invalid_shape", None, None
    if not isinstance(p, dict) or set(p) != {"m_FileID", "m_PathID"}:
        return "invalid_shape", name, None
    f, v = p["m_FileID"], p["m_PathID"]
    if type(f) is not int or type(v) is not int or f < 0:
        return "invalid_shape", name, None
    if v == 0:
        return ("null" if f == 0 else "invalid_shape"), name, None
    if f not in mapping:
        return "unadmitted_slot", name, None
    key = (mapping[f], v)
    if key not in PINS:
        return "other_pointer", name, None
    return ("fft" if key == FFT else "nonfft"), name, key

def table_rows(tree):
    # Preserve duplicate keys. A dict-shaped map may already have lost duplicates.
    if not isinstance(tree, dict):
        return None
    rows = tree.get("m_Container")
    return rows if isinstance(rows, (tuple, list)) and len(rows) <= MAX_ROWS else None

def summarize(records):
    counts, names, targets = Counter(), Counter(), defaultdict(set)
    for row, mapping in records:
        if counts.total() >= MAX_ROWS:
            raise ValueError("row_bound")
        kind, name, key = row_kind(row, mapping)
        counts[kind] += 1
        if name is not None:
            names[name] += 1
        if key is not None:
            targets[name].add(key)
    unique_targets = {next(iter(keys)) for name, keys in targets.items()
                      if names[name] == 1 and len(keys) == 1}
    return {
        "rows": counts.total(),
        "row_counts": [counts[k] for k in ROW_KINDS],
        "distinct_exact_targets": len({k for keys in targets.values() for k in keys}),
        "distinct_exact_nonfft_targets": len({k for keys in targets.values() for k in keys if k != FFT}),
        "distinct_targets_with_unique_table_key": len(unique_targets),
        "distinct_nonfft_targets_with_unique_table_key": len(unique_targets - {FFT}),
        "exact_target_keys_with_duplicate_rows": sum(names[n] > 1 for n in targets),
        "exact_target_keys_with_conflicting_pinned_targets": sum(len(keys) > 1 for keys in targets.values()),
    }

def report(core, extra, prior_path):
    import UnityPy
    prior = json.loads(prior_path.read_text())
    a = prior["aggregate"]
    if (prior["actual_run"] != 47122178659 or prior["conclusion"] != "success"
        or a["nonfft_exact_literal_load_candidates"] != 0
        or a["unmatched_literal_load_candidates"] != 6
        or a["unknown_or_unsafe_literal_load_candidates"] != 1):
        raise ValueError("prior")
    if set(p.name for p in extra.iterdir()) != set(EXTRA):
        raise ValueError("extra_population")
    if any(fingerprint(extra / n) != pin for n, pin in EXTRA.items()):
        raise ValueError("extra_fingerprint")
    source_names(core)
    phases = Counter()
    total_objects = slots = admitted = 0
    records = []
    for owner in ALL:
        root = core if owner in OWNERS else extra
        env = UnityPy.load(str(root / owner))
        original = env.file
        labels = [getattr(e, "path", None) for e in original.externals]
        mapping = exact_slots(owner, labels)
        slots += len(labels)
        admitted += len(mapping) - 1
        for obj in original.objects.values():
            total_objects += 1
            if total_objects > MAX_OBJECTS:
                raise ValueError("object_bound")
            if obj.type.name != "ResourceManager":
                continue
            size = getattr(obj, "byte_size", None)
            if type(size) is not int or not 0 <= size <= 16 * 1024 * 1024:
                phases["oversized"] += 1
                continue
            try:
                tree = obj.read_typetree(check_read=True)
            except Exception:
                phases["unreadable"] += 1
                continue
            rows = table_rows(tree)
            if rows is None:
                phases["unsupported_table"] += 1
                continue
            phases["parsed"] += 1
            if len(records) + len(rows) > MAX_ROWS:
                raise ValueError("row_bound")
            records.extend((row, mapping) for row in rows)
        del env
    result = summarize(records)
    if any(fingerprint((core if n in OWNERS else extra) / n) != p for n, p in ALL.items()):
        raise ValueError("source_rehash")
    return {
        "status": "COMPLETE_BOUNDED_ORIGINAL_RESOURCE_MANAGER_CENSUS",
        "source_files": len(ALL), "source_bytes": sum(p[0] for p in ALL.values()),
        "authenticated_compute_targets": len(PINS), "objects_examined": total_objects,
        "resource_manager_objects": phases.total(), "resource_manager_phase_counts": [phases[k] for k in TREE_KINDS],
        "external_slots_total": slots, "external_slots_exact_owner_label": admitted,
        **result, "source_rehash_verified": True, "bounded_source_only": True,
        "managed_load_path_join_verified": False, "resource_path_resolution_verified": False,
        "receiver_dataflow_verified": False, "consumer_export_pointer_verified": False,
        "kernel_runtime_indices_verified": False, "full_dependency_closure": False,
        "migration_authorized": False, "production": False, "unity": False, "device": False, "XAPK": False,
    }

def main():
    p = argparse.ArgumentParser()
    for name in ("core", "extra", "prior", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or any(a.output.is_relative_to(x) for x in (a.core, a.extra)):
            raise ValueError("output_scope")
        r = report(a.core, a.extra, a.prior)
        s = json.dumps(r, sort_keys=True)
        with a.output.open("x", encoding="utf-8") as f:
            f.write(s + "\n")
        print("GT_RESOURCE_MANAGER_CENSUS " + s, flush=True)
    except Exception:
        print("GT_RESOURCE_MANAGER_CENSUS_INCONCLUSIVE", flush=True)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
