"""Read-only interface census of the exact guarded local-promotion trials."""
import argparse
import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
SIDES = ("mesh_inputs", "vertex_outputs", "fragment_inputs", "fragment_outputs")
FIELDS = ("extra_before", "extra_after", "retained_extra", "removed_extra",
          "new_extra", "missing_expected", "expected_type_array_drift")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_MAPS"
FIXTURE = "local-promotion-map-observer.py"
RECEIPT = "terrain-preload-shader-cleanup-local-promotion-actual-47062812286.json"
RECEIPT_SHA = "26209fdaa3bd21b99c17b5ad82153875ff09938c"


def require(ok):
    if not ok:
        raise ValueError("post_promotion_map_contract")


def summarize(records):
    counts = {m: {"vs": 0, "fs": 0} for m in MODES}
    sides = {m: {s: dict(unchanged_observations=0, **{k: 0 for k in FIELDS})
                 for s in SIDES} for m in MODES}
    pairs = {}
    cross = {m: dict(exact_subset=0, missing_locations=0, type_or_array_drift=0) for m in MODES}
    for key, mode, stage, audit in records:
        require(mode in MODES and stage in STAGES and isinstance(audit, dict)
                and set(audit) == {"sides", "pair_missing", "pair_type_array_drift"}
                and set(audit["sides"]) == set(SIDES))
        row = pairs.setdefault(key, {})
        require(mode not in row)
        row[mode] = stage
        counts[mode][stage] += 1
        for i, side in enumerate(SIDES):
            value = audit["sides"][side]
            require(set(value) == set(FIELDS) | {"unchanged"}
                    and type(value["unchanged"]) is bool
                    and all(type(value[k]) is int and value[k] >= 0 for k in FIELDS)
                    and value["extra_before"] == value["retained_extra"] + value["removed_extra"]
                    and value["extra_after"] == value["retained_extra"] + value["new_extra"])
            # The other stage is the same original binary, not optimized.
            if (stage == "vs" and i >= 2) or (stage == "fs" and i < 2):
                require(value["unchanged"])
            if value["unchanged"]:
                require(value["removed_extra"] == value["new_extra"] == 0)
            dst = sides[mode][side]
            dst["unchanged_observations"] += int(value["unchanged"])
            for k in FIELDS:
                dst[k] += value[k]
        missing, drift = audit["pair_missing"], audit["pair_type_array_drift"]
        require(all(type(v) is int and v >= 0 for v in (missing, drift)))
        cross[mode]["exact_subset"] += int(missing == drift == 0)
        cross[mode]["missing_locations"] += missing
        cross[mode]["type_or_array_drift"] += drift
    require(len(pairs) == 3 and all(set(row) == set(MODES) and len(set(row.values())) == 1
                                    for row in pairs.values()))
    for mode in MODES:
        require(counts[mode] == {"vs": 2, "fs": 1}
                and [sides[mode][s]["extra_before"] for s in SIDES] == [3, 0, 1, 0])
    return dict(post_promotion_observed_trials=counts, post_promotion_map_sides=sides,
                post_promotion_pair_subset=cross, post_promotion_distinct_pairs=len(pairs))


def retained(p, lc, u, cm, cp, ri):
    p.retained(lc, u, cm, cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    require(h["run"] == 47062812286 and h["job"] == 144102230281
            and h["conclusion"] == "success" and h["code_and_receipt_pins"] == 196
            and h["retained_controls_passed"] == 320 and h["new_controls_passed"] == 12
            and q["status"] == p.PASS and q["diagnostic_complete"] is True
            and q["source_unchanged"] is q["private_scratch_removed"] is True
            and q["strict_acceptance_changed"] is q["manual_input_removal_attempted"] is False
            and q["local_promotion_mode_passes"] == q["local_promotion_distinct_cpu_pair_passes"]
                == q["counterfactuals_admitted"] == 0
            and all(q["local_promotion_trials"][m] == {"strict_pair_failed": 3}
                    and q["local_promotion_strict_failure_causes"][m] == {"pair_interface": 3}
                    and q["local_promotion_affected_stages"][m] == {"vs": 2, "fs": 1}
                    for m in MODES))
    return q


def compare(p, lc, u, cm, cp, ri, args, q):
    prior = retained(p, lc, u, cm, cp, ri)
    observer = runpy.run_path(str(ri.seq.a.ROOT / FIXTURE))["observe"]
    original = p.trial
    records = []

    def monitored(ri, folder, layouts, refs, stage, diagnose):
        result, audit = observer(ri, original, folder, layouts, refs, stage, diagnose)
        require(result == ("strict_pair_failed", "pair_interface") and audit is not None)
        records.append((folder.parent, folder.name.removeprefix("retained-interface-"), stage, audit))
        return result

    with patch.object(p, "trial", side_effect=monitored):
        p.compare(lc, u, cm, cp, ri, args, q)
    require(q == prior)
    q.update(summarize(records), prior_local_promotion_population_reproduced=True,
             status=PASS, diagnostic_complete=True)


def initial():
    return dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_MAPS", phase="retained",
                diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
                original_terrain_links_loaded=False, full_dependency_closure_proven=False,
                shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
                production_integration=False, unity=False, device=False, XAPK=False,
                extra_input_semantic_deadness_proven=False, manual_input_removal_attempted=False)


def main():
    from tools.gt_terrain_preload_shaders import cleanup_local_promotion as p
    from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = initial()
    try:
        compare(p, lc, u, cm, cp, ri, args, q)
    except Exception:
        q = initial()
        q["failure_category"] = "post_promotion_map_contract_unproven"
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_MAPS " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    @staticmethod
    def records():
        result = []
        for mode in MODES:
            for key, (stage, n) in enumerate((("vs", 2), ("vs", 1), ("fs", 1))):
                side = "mesh_inputs" if stage == "vs" else "fragment_inputs"
                sides = {s: dict(unchanged=True, **{k: 0 for k in FIELDS}) for s in SIDES}
                sides[side].update(extra_before=n, extra_after=n, retained_extra=n)
                result.append((key, mode, stage, dict(sides=sides, pair_missing=0, pair_type_array_drift=0)))
        return result

    def test_population(self):
        q = summarize(self.records())
        self.assertEqual(q["post_promotion_distinct_pairs"], 3)
        for m in MODES:
            self.assertEqual(q["post_promotion_map_sides"][m]["mesh_inputs"]["retained_extra"], 3)
            self.assertEqual(q["post_promotion_pair_subset"][m]["exact_subset"], 3)

    def test_extra_removed_and_new(self):
        rows = self.records()
        r = rows[0][3]["sides"]["mesh_inputs"]
        r.update(unchanged=False, extra_after=3, retained_extra=1, removed_extra=1, new_extra=2)
        q = summarize(rows)["post_promotion_map_sides"][MODES[0]]["mesh_inputs"]
        self.assertEqual((q["removed_extra"], q["new_extra"], q["extra_after"]), (1, 2, 4))

    def test_expected_and_cross_stage_drift(self):
        rows = self.records()
        rows[0][3]["sides"]["mesh_inputs"].update(unchanged=False, missing_expected=1, expected_type_array_drift=2)
        rows[0][3]["pair_missing"] = 1
        q = summarize(rows)
        self.assertEqual(q["post_promotion_map_sides"][MODES[0]]["mesh_inputs"]["expected_type_array_drift"], 2)
        self.assertEqual(q["post_promotion_pair_subset"][MODES[0]]["exact_subset"], 2)

    def test_reject_missing_trial(self):
        with self.assertRaises(ValueError):
            summarize(self.records()[:-1])

    def test_reject_duplicate(self):
        rows = self.records()
        with self.assertRaises(ValueError):
            summarize(rows + [rows[0]])

    def test_reject_unaffected_change(self):
        rows = self.records()
        rows[0][3]["sides"]["fragment_outputs"]["unchanged"] = False
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_reject_bad_arithmetic(self):
        rows = self.records()
        rows[0][3]["sides"]["mesh_inputs"]["removed_extra"] = 1
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_reject_unknown_field(self):
        rows = self.records()
        rows[0][3]["sides"]["mesh_inputs"]["private_name"] = "private"
        with self.assertRaises(ValueError):
            summarize(rows)


if __name__ == "__main__":
    raise SystemExit(main())
