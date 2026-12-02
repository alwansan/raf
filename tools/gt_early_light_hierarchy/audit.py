"""GT G6: two original early-scene Light hierarchies, aggregate only."""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
import tempfile

from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_remaining_light_hierarchy.audit import assessment
from tools.gt_remaining_scene_lighting.audit import PIN, load_pins, safe, verified_scene

EXPECTED = {
    0: {"level": 0, "bytes": 3927436, "kind": "plain",
        "git_object": "2aec4377058baf72656a2ba0daea9aefc67fcb7e",
        "sha256": "33e7855a700ae0d90d04f50d8ea75ab6f14e9d5aa0314a32e91b96fb1f6a3a62",
        "lights": 1},
    1: {"level": 1, "bytes": 2001504, "kind": "plain",
        "git_object": "1944f11673108f8db2084906ff5899003c97fc4a",
        "sha256": "9ca3a83f4d8841d4052a4899d0855a2bb0fcc87d5378b8c50fb17902cd2418a0",
        "lights": 1},
}


def selected_rows(manifest_text):
    lines = manifest_text.splitlines()
    if not lines or lines[0] != "kind\tbytes\tsha256\tmode\trelative_path_under_Raft":
        raise ValueError("manifest_schema")
    seen = {}
    for line in lines[1:]:
        fields = line.split("\t")
        if len(fields) != 5:
            raise ValueError("manifest_row")
        kind, size, digest, mode, name = fields
        for n, row in EXPECTED.items():
            if name == f"Raft_Data/level{n}":
                if n in seen or (kind, size, digest) != (row["kind"], str(row["bytes"]), row["sha256"]):
                    raise ValueError("early_scene_pin")
                seen[n] = row
    if set(seen) != set(EXPECTED):
        raise ValueError("early_scene_population")
    return [dict(EXPECTED[n]) for n in EXPECTED]


def run(source, pins, output):
    import UnityPy
    source = safe(source, True)
    # Existing loader authenticates the manifest Git blob and all scene names.
    load_pins(pins, source)
    rows = selected_rows(safe(source / "RAFT_FILE_MANIFEST.tsv").read_text(encoding="utf8"))
    out = {"source_commit": PIN, "unitypy_version": getattr(UnityPy, "__version__", "unknown"),
           "scope": "level0 and level1 only", "levels": {},
           "source_export_mapping_proven": False, "runtime_active_hierarchy_observed": False,
           "runtime_world_transform_observed": False, "device_pixels_proven": False,
           "original_assets_modified": False, "original_assets_published": False,
           "Unity_import_verified": False, "XAPK": False}
    total = Counter()
    with tempfile.TemporaryDirectory(prefix="gt-early-light-cohort-") as td, open(os.devnull, "w") as quiet:
        for row in rows:
            n = row["level"]
            item = {"bytes": row["bytes"], "sha256": row["sha256"],
                    "expected_lights": EXPECTED[n]["lights"], "source_verified": False,
                    "status": "SOURCE_NOT_ADMITTED"}
            try:
                with verified_scene(source, row, Path(td)) as path:
                    item["source_verified"] = True
                    item["status"] = "READER_INCONCLUSIVE"
                    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                        env = UnityPy.load(str(path))
                        result = classify(list(env.file.objects.values()))
                        del env
                    item.update(result)
                    item["status"] = assessment(result, EXPECTED[n]["lights"])
                    total.update(result["counts"])
            except Exception:
                # Fixed status only; never disclose exception text or source object identity.
                pass
            out["levels"][str(n)] = item
    out["aggregate_observed_counts"] = dict(sorted(total.items()))
    passed = [v for v in out["levels"].values() if v["status"] == "PASS_COMPLETE_SOURCE_HIERARCHY"]
    out["source_verified_scenes"] = sum(x["source_verified"] for x in out["levels"].values())
    out["complete_scenes"] = len(passed)
    out["admitted_source_lights"] = sum(x["expected_lights"] for x in passed)
    out["status"] = "PASS_SELECTED_SOURCE_HIERARCHIES" if len(passed) == 2 else "PARTIAL_INCONCLUSIVE"
    output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print("GT_EARLY_LIGHT_HIERARCHY " + json.dumps(out, sort_keys=True, separators=(",", ":")))
    return 0 if len(passed) == 2 else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--pins", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    raise SystemExit(run(a.source, a.pins, a.output))
