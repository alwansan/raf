"""CPU-only post-cleanup interface map census; original strict gate unchanged."""
import argparse
import json
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
SIDES = ("mesh_inputs", "vertex_outputs", "fragment_inputs", "fragment_outputs")
STATES = {"equal", "missing_locations", "extra_locations", "relocation_only",
          "type_or_array_drift", "mixed_location_drift"}
DELTAS = {"unchanged", "extra_removal_only", "other_change"}
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_CLEANUP_MAPS"
RECEIPT = "terrain-preload-shader-cleanup-phase-actual-47057160016.json"
RECEIPT_SHA = "e0afdb8901d0d55701d253e4e8504848bd870cf2"


def differences(actual, expected):
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    drift = sum(actual[k] != expected[k] for k in actual.keys() & expected.keys())
    if drift:
        state = "type_or_array_drift"
    elif missing and extra:
        state = ("relocation_only" if Counter(actual.values()) == Counter(expected.values())
                 else "mixed_location_drift")
    elif missing:
        state = "missing_locations"
    elif extra:
        state = "extra_locations"
    else:
        state = "equal"
    return state, len(missing), len(extra), drift


def transition(before, after, expected):
    if before == after:
        return "unchanged"
    if (all(before.get(k) == v and after.get(k) == v for k, v in expected.items())
            and all(before.get(k) == v for k, v in after.items())
            and after.keys() < before.keys()):
        return "extra_removal_only"
    return "other_change"


def maps(interface, vs, fs):
    return (interface(vs, "inputs"), interface(vs, "outputs"),
            interface(fs, "inputs"), interface(fs, "outputs"))


def reference_maps(interface, bvs, bfs, mesh):
    return (interface(mesh, "inputs"), interface(bvs, "outputs"),
            interface(bfs, "inputs"), interface(bfs, "outputs"))


def census(before, after, expected):
    if not len(before) == len(after) == len(expected) == 4:
        raise ValueError("cleanup_map_shape")
    rows = []
    for pre, post, ref in zip(before, after, expected, strict=True):
        a = differences(pre, ref)
        b = differences(post, ref)
        survived = len((pre.keys() - ref.keys()) & (post.keys() - ref.keys()))
        rows.append((a[0], b[0], transition(pre, post, ref), *b[1:], survived))
    vo, fi = after[1:3]
    # Vertex outputs outside the fragment input map are legal.
    pair = differences({k: v for k, v in vo.items() if k in fi}, fi)
    return tuple(rows), (pair[1], pair[3])


def observe(cleanup, ri, original, diagnose, folder, layouts, refs):
    """Capture strict compare arguments without substituting its result."""
    compare = ri.w.compare_interfaces
    seen = []
    try:
        before = maps(ri.w.interface, *(ri.w.read_reflection(folder / (s + "-combined.spv"))
                                       for s in ("vs", "fs")))
        expected = reference_maps(ri.w.interface, *refs)
    except Exception:
        before = expected = None

    def traced(*args):
        try:
            return compare(*args)
        finally:
            seen.append(args)

    with patch.object(ri.w, "compare_interfaces", side_effect=traced):
        trial, result, cause = original(ri, cleanup, diagnose, folder, layouts, refs)
    audit = None
    if trial == "reflection_or_contract_failed" and cause == "pair_interface":
        try:
            if before is None or expected is None or len(seen) != 2 or seen[0] != seen[1]:
                raise ValueError("cleanup_map_observation")
            if tuple(seen[0][2:]) != tuple(refs):
                raise ValueError("cleanup_reference_mismatch")
            after = maps(ri.w.interface, *seen[0][:2])
            audit = census(before, after, expected)
        except Exception:
            audit = None
    return trial, result, cause, audit


def summarize(records):
    sides = {mode: {side: {"before": Counter(), "after": Counter(), "transition": Counter(),
                          "missing_locations": 0, "extra_locations": 0, "type_or_array_drift": 0,
                          "surviving_extra_locations": 0} for side in SIDES} for mode in MODES}
    counts = {mode: Counter() for mode in MODES}
    pair = {mode: Counter() for mode in MODES}
    for mode, audit in records:
        if mode not in MODES:
            raise ValueError("cleanup_map_mode")
        if audit is None:
            counts[mode]["unobserved"] += 1
            continue
        rows, (missing, drift) = audit
        if len(rows) != 4 or any(type(v) is not int or v < 0 for v in (missing, drift)):
            raise ValueError("cleanup_map_contract")
        counts[mode]["observed"] += 1
        pair[mode]["mismatch" if missing or drift else "exact_subset"] += 1
        pair[mode]["missing_locations"] += missing
        pair[mode]["type_or_array_drift"] += drift
        for side, (pre, post, delta, m, e, d, survived) in zip(SIDES, rows, strict=True):
            if (pre not in STATES or post not in STATES or delta not in DELTAS
                    or any(type(v) is not int or v < 0 for v in (m, e, d, survived)) or survived > e):
                raise ValueError("cleanup_map_category")
            row = sides[mode][side]
            row["before"][pre] += 1
            row["after"][post] += 1
            row["transition"][delta] += 1
            row["missing_locations"] += m
            row["extra_locations"] += e
            row["type_or_array_drift"] += d
            row["surviving_extra_locations"] += survived
    return dict(cleanup_map_observations=counts, cleanup_map_sides=sides, cleanup_pair_subset=pair)


def retained(cp, ri):
    plan, _ = cp.retained(ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    ri.need(h["run"] == 47057160016 and h["job"] == 144083304874
            and h["conclusion"] == "success" and h["new_controls_passed"] == 14
            and q["status"] == cp.PASS and q["prior_cleanup_population_reproduced"]
            and all(q["cleanup_phase_first_failures"][m] == {"pair_interface": 3} for m in MODES)
            and q["retained_interface_strict_pair_passes"] == q["counterfactuals_admitted"] == 0
            and q["source_unchanged"] is q["private_scratch_removed"] is True)
    return plan, q


def compare(cp, ri, args, q):
    _, prior = retained(cp, ri)
    records = []
    original = cp.observe

    def monitored(ri, cleanup, diagnose, folder, layouts, refs):
        mode = folder.name.removeprefix("retained-interface-")
        trial, result, cause, audit = observe(cleanup, ri, original, diagnose, folder, layouts, refs)
        records.append((mode, audit))
        return trial, result, cause

    with patch.object(cp, "observe", side_effect=monitored):
        cp.compare(ri, args, q)
    q.update(summarize(records))
    ri.need(len(records) == 6 and q["cleanup_phase_first_failures"] == prior["cleanup_phase_first_failures"])
    for mode in MODES:
        ri.need(q["cleanup_map_observations"][mode] == {"observed": 3})
        for side in SIDES:
            ri.need(q["cleanup_map_sides"][mode][side]["before"] ==
                    prior["retained_interface_side_states"][mode][side])
    q.update(status=PASS, phase="complete", diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_MAPS", phase="retained",
             diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
             original_terrain_links_loaded=False, full_dependency_closure_proven=False,
             shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
             production_integration=False, unity=False, device=False, XAPK=False)
    try:
        compare(cp, ri, args, q)
    except Exception:
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_MAPS",
                 diagnostic_complete=False, failure_category="cleanup_map_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CLEANUP_MAPS " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    v = ("vec4", ())
    t = ("vec3", ())
    a = ("vec4", (2,))

    def test_equal(self):
        self.assertEqual(differences({0: self.v}, {0: self.v}), ("equal", 0, 0, 0))

    def test_missing(self):
        self.assertEqual(differences({}, {0: self.v}), ("missing_locations", 1, 0, 0))

    def test_extra(self):
        self.assertEqual(differences({0: self.v, 1: self.v}, {0: self.v}), ("extra_locations", 0, 1, 0))

    def test_relocated(self):
        self.assertEqual(differences({2: self.v}, {0: self.v}), ("relocation_only", 1, 1, 0))

    def test_mixed(self):
        self.assertEqual(differences({2: self.t}, {0: self.v}), ("mixed_location_drift", 1, 1, 0))

    def test_type_array(self):
        self.assertEqual(differences({0: self.t, 1: self.a}, {0: self.v, 1: self.v}),
                         ("type_or_array_drift", 0, 0, 2))

    def test_extra_removed(self):
        self.assertEqual(transition({0: self.v, 1: self.v}, {0: self.v}, {0: self.v}), "extra_removal_only")

    def test_loss_not_removal_only(self):
        self.assertEqual(transition({0: self.v, 1: self.v}, {1: self.v}, {0: self.v}), "other_change")

    def test_pair_subset(self):
        after = ({}, {0: self.v, 1: self.v}, {0: self.v}, {})
        self.assertEqual(census(after, after, after)[1], (0, 0))

    def test_pair_mismatch(self):
        after = ({}, {0: self.v}, {0: self.t, 1: self.v}, {})
        self.assertEqual(census(after, after, after)[1], (1, 1))

    def test_surviving_extras(self):
        pre = ({0: self.v, 1: self.v}, {}, {}, {})
        post = ({0: self.v, 1: self.v, 2: self.v}, {}, {}, {})
        ref = ({0: self.v}, {}, {}, {})
        result = summarize([(MODES[0], census(pre, post, ref))])
        self.assertEqual(result["cleanup_map_sides"][MODES[0]]["mesh_inputs"]["surviving_extra_locations"], 1)

    def test_unobserved(self):
        self.assertEqual(summarize([(MODES[0], None)])["cleanup_map_observations"][MODES[0]], {"unobserved": 1})

    def test_strict_failure_preserved(self):
        vs = {"inputs": {0: self.v}, "outputs": {1: self.v}}
        fs = {"inputs": {1: self.v}, "outputs": {}}
        refs = (vs, fs, vs)
        def reject(*args):
            raise ValueError("private text")
        def read(path):
            return vs if path.name.startswith("vs") else fs
        ri = SimpleNamespace(w=SimpleNamespace(compare_interfaces=reject, read_reflection=read,
                                               interface=lambda obj, side: obj[side]))
        def original(ri, cleanup, diagnose, folder, layouts, refs):
            for _ in range(2):
                with self.assertRaises(ValueError):
                    ri.w.compare_interfaces(vs, fs, *refs)
            return "reflection_or_contract_failed", None, "pair_interface"
        trial, result, cause, audit = observe(None, ri, original, None, Path("scratch"), [], refs)
        self.assertEqual((trial, result, cause), ("reflection_or_contract_failed", None, "pair_interface"))
        self.assertIsNotNone(audit)
        self.assertIs(ri.w.compare_interfaces, reject)


if __name__ == "__main__":
    raise SystemExit(main())
