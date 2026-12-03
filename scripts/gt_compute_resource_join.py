"""Create a private ordinal-key query from authenticated ResourceManager rows."""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
from scripts.gt_compute_resource_manager import (
    ALL, EXTRA, OWNERS, PINS, FFT, exact_slots, table_rows, row_kind, summarize, source_names,
)
from scripts.gt_zip2_payloads import fingerprint, safe

DLL_PIN = (3211776, "0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e")

def query(records):
    groups = defaultdict(list)
    for row, mapping in records:
        kind, name, key = row_kind(row, mapping)
        if name is None or kind == "invalid_shape":
            raise ValueError("invalid_table")
        groups[name].append((kind, key))
    target_ids = {k: i for i, k in enumerate([FFT] + sorted(set(PINS) - {FFT}))}
    result = []
    for name, members in sorted(groups.items()):
        if len(members) != 1:
            result.append({"key": name, "category": "duplicate", "target": -1})
            continue
        kind, target = members[0]
        result.append({"key": name, "category": kind, "target": target_ids[target] if target is not None else -1})
    return result

def collect(core, extra, dll, prior):
    import UnityPy
    receipt = json.loads(prior.read_text())
    a = receipt["aggregate"]
    if receipt["actual_run"] != 47124090955 or receipt["conclusion"] != "success" or a["resource_manager_phase_counts"] != [0,0,0,1]:
        raise ValueError("prior")
    if fingerprint(dll) != DLL_PIN or set(p.name for p in extra.iterdir()) != set(EXTRA):
        raise ValueError("source")
    if any(fingerprint(extra / n) != pin for n, pin in EXTRA.items()):
        raise ValueError("extra")
    source_names(core)
    records = []
    managers = objects = 0
    for owner in ALL:
        env = UnityPy.load(str((core if owner in OWNERS else extra) / owner))
        f = env.file
        mapping = exact_slots(owner, [getattr(e, "path", None) for e in f.externals])
        for obj in f.objects.values():
            objects += 1
            if objects > 100000:
                raise ValueError("object_bound")
            if obj.type.name != "ResourceManager":
                continue
            managers += 1
            if managers != 1 or not 0 <= obj.byte_size <= 16 * 1024 * 1024:
                raise ValueError("manager")
            rows = table_rows(obj.read_typetree(check_read=True))
            if rows is None:
                raise ValueError("table")
            records.extend((row, mapping) for row in rows)
        del env
    if managers != 1 or objects != a["objects_examined"]:
        raise ValueError("population")
    summary = summarize(records)
    if any(a[k] != v for k,v in summary.items()):
        raise ValueError("table_regression")
    if summary["row_counts"] != [0,17,0,2133,0,7]:
        raise ValueError("row_partition")
    result = query(records)
    if any(fingerprint((core if n in OWNERS else extra) / n) != p for n,p in ALL.items()) or fingerprint(dll) != DLL_PIN:
        raise ValueError("rehash")
    return result

def main():
    parser = argparse.ArgumentParser()
    for name in ("core","extra","dll","prior","output"):
        parser.add_argument(name,type=Path)
    a = parser.parse_args()
    try:
        safe(a.output)
        if a.output.exists() or any(a.output.is_relative_to(p) for p in (a.core,a.extra)):
            raise ValueError("output")
        rows = collect(a.core,a.extra,a.dll,a.prior)
        with a.output.open("x",encoding="utf-8") as f:
            json.dump({"keys":rows},f,ensure_ascii=True)
        print("GT_COMPUTE_RESOURCE_JOIN_QUERY_PASS",flush=True)
    except Exception:
        print("GT_COMPUTE_RESOURCE_JOIN_QUERY_INCONCLUSIVE",flush=True)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
