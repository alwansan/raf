"""GT G6: bounded next original Light hierarchy cohort, aggregate only."""
import argparse
from collections import Counter
import contextlib
import json
import os
from pathlib import Path
import tempfile

from tools.gt_original_light_hierarchy.audit import classify
from tools.gt_remaining_scene_lighting.audit import PIN, load_pins, safe, verified_scene

EXPECTED = {
    35: {"bytes": 5678944, "kind": "plain",
         "git_object": "c0a7e5a72d7d4e37729ddf8289e770ab0f526155",
         "sha256": "b4a5e83f4b80a0be23603f4e38640364c801b567fc072b5a42aa234a3fe77a0e",
         "lights": 28},
    36: {"bytes": 8235320, "kind": "plain",
         "git_object": "a02aa2d9033ee3e36e22e39a55a992fefd57bfbe",
         "sha256": "8d312d883a44d0bde6ee68470c007b9a93a413c4d9babdd2b88b3449e0ae4041",
         "lights": 21},
}


def selected_rows(rows):
    selected = [r for r in rows if r.get("level") in EXPECTED]
    if [r["level"] for r in selected] != list(EXPECTED):
        raise ValueError("cohort_population")
    for row in selected:
        for k, v in EXPECTED[row["level"]].items():
            if k != "lights" and row.get(k) != v:
                raise ValueError("cohort_pin")
    return selected


def assessment(result, expected):
    """Do not equate a parsed Light header with a complete admitted hierarchy."""
    c, depths = result["counts"], result["root_depth_histogram"]
    if not all(type(v) is int and v >= 0 for v in c.values()):
        return "INVALID_COUNTER"
    required = ("light_headers", "light_decoded", "light_enabled_yes",
                "typed_local_light_owner", "reciprocal_light_owner_membership",
                "owner_unique_transform", "complete_hierarchy",
                "finite_local_trs_and_composed_forward")
    if any(c.get(k, 0) != expected for k in required) or c.get("light_enabled_no", 0):
        return "INCOMPLETE_OR_POPULATION_MISMATCH"
    if any(v and (k.startswith(("unresolved_", "trs_unresolved_"))
                  or (k.endswith("_unknown") and k != "prior_int_only_would_be_unknown"))
           for k, v in c.items()):
        return "UNRESOLVED_HIERARCHY"
    for prefix in ("owner_self_active_", "hierarchy_active_"):
        if c.get(prefix + "yes", 0) + c.get(prefix + "no", 0) != expected:
            return "INCOMPLETE_ACTIVATION"
    active = c.get("serialized_light_and_hierarchy_active", 0)
    inactive = c.get("serialized_light_and_hierarchy_inactive", 0)
    if (active + inactive != expected or active != c.get("hierarchy_active_yes", 0)
            or inactive != c.get("hierarchy_active_no", 0)):
        return "INCOMPLETE_ACTIVATION"
    if c.get("composed_forward_differs_from_positive_z", 0) + c.get("composed_forward_is_local_positive_z", 0) != expected:
        return "INCOMPLETE_FORWARD"
    if not all(isinstance(k, str) and k.isascii() and k.isdecimal()
               and str(int(k)) == k and 0 <= int(k) < 256
               and type(v) is int and v > 0 for k, v in depths.items()):
        return "INVALID_DEPTH_HISTOGRAM"
    nodes = sum((int(k) + 1) * v for k, v in depths.items())
    if (sum(depths.values()) != expected or nodes !=
            sum(v for k, v in c.items() if k.startswith("hierarchy_node_active_schema_"))):
        return "INCOMPLETE_DEPTH_HISTOGRAM"
    return "PASS_COMPLETE_SOURCE_HIERARCHY"


def run(source, pins, output):
    import UnityPy
    source = safe(source, True)
    rows = selected_rows(load_pins(pins, source))
    out = {"source_commit": PIN, "unitypy_version": getattr(UnityPy, "__version__", "unknown"),
           "scope": "level35 and level36 only", "levels": {},
           "source_export_mapping_proven": False, "runtime_active_hierarchy_observed": False,
           "runtime_world_transform_observed": False, "device_pixels_proven": False,
           "original_assets_modified": False, "original_assets_published": False,
           "Unity_import_verified": False, "XAPK": False}
    total = Counter()
    with tempfile.TemporaryDirectory(prefix="gt-light-cohort-") as td, open(os.devnull, "w") as quiet:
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
    print("GT_REMAINING_LIGHT_HIERARCHY " + json.dumps(out, sort_keys=True, separators=(",", ":")))
    return 0 if len(passed) == 2 else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--pins", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    raise SystemExit(run(a.source, a.pins, a.output))
