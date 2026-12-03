"""Locate retained cleanup first failure without replacing its acceptance gate."""
import argparse
import json
import runpy
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
CAUSES = {"vs_reflection", "fs_reflection", "pair_shape", "vs_entrypoint",
          "vs_offsets", "vs_register_map", "fs_entrypoint", "fs_offsets",
          "fs_register_map", "pair_interface", "unknown"}
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_CLEANUP_PHASE"
RECEIPT = "terrain-preload-shader-retained-interface-actual-47054545373.json"
RECEIPT_SHA = "3dbbdd3be38b4617a5974566f5009a707ea77458"
FIXTURE = "retained-interface-cleanup-phase-probe.py"


def observe(ri, original, diagnose, folder, layouts, refs):
    """Execute the original cleanup; report only its first fixed failure."""
    read, strict = ri.w.read_reflection, ri.strict_pair
    failures = []

    def reflection(path):
        try:
            return read(path)
        except Exception:
            failures.append({"vs-cleanup.spv": "vs_reflection",
                             "fs-cleanup.spv": "fs_reflection"}.get(Path(path).name, "unknown"))
            raise

    def pair(data, layout, *reference):
        try:
            return strict(data, layout, *reference)
        except Exception:
            try:
                cause = diagnose(data, layout, reference, ri.w.offsets,
                                 ri.rr.exact_register_map, ri.w.compare_interfaces)
            except Exception:
                cause = "unknown"
            failures.append(cause if cause in CAUSES else "unknown")
            raise

    with patch.object(ri.w, "read_reflection", side_effect=reflection), \
         patch.object(ri, "strict_pair", side_effect=pair):
        trial, result = original(folder, layouts, refs)
    if trial == "reflection_or_contract_failed":
        cause = failures[0] if len(failures) == 1 else "unknown"
    else:
        if failures:
            raise ValueError("cleanup_observer_inconsistent")
        cause = None
    return trial, result, cause


def summarize(records, trials):
    counts = {mode: Counter() for mode in MODES}
    states = {mode: Counter() for mode in MODES}
    for mode, trial, cause in records:
        if mode not in MODES or trial not in {"tool_unavailable", "cleanup_failed",
                "validation_failed", "reflection_or_contract_failed", "strict_pair_pass"}:
            raise ValueError("cleanup_observer_category")
        if trial == "reflection_or_contract_failed":
            if cause not in CAUSES:
                raise ValueError("cleanup_observer_cause")
            counts[mode][cause] += 1
        elif cause is not None:
            raise ValueError("cleanup_observer_cause")
        states[mode][trial] += 1
    for mode in MODES:
        expected = {k: v for k, v in trials[mode].items() if k not in {"not_eligible", "unobserved"}}
        # Direct pre-cleanup strict successes do not invoke cleanup; only a
        # strict success may legitimately be absent from the observer.
        actual = dict(states[mode])
        if any(actual.get(k, 0) != v for k, v in expected.items() if k != "strict_pair_pass"):
            raise ValueError("cleanup_observer_population")
        if any(k not in expected or v > expected[k] for k, v in actual.items()):
            raise ValueError("cleanup_observer_population")
    return {mode: dict(counts[mode]) for mode in MODES}


def retained(ri):
    plan = ri.retained()
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    ri.need(h["run"] == 47054545373 and h["job"] == 144074518550
            and h["conclusion"] == "success" and h["new_controls_passed"] == 12
            and q["status"] == ri.PASS and q["retained_interface_probe_population"] == 3
            and q["retained_interface_strict_pair_passes"] == q["counterfactuals_admitted"] == 0
            and q["source_unchanged"] is q["private_scratch_removed"] is True
            and all(q["retained_interface_trial_states"][mode] == {"reflection_or_contract_failed": 3}
                    for mode in MODES))
    return plan, q


def compare(ri, args, q):
    _, previous = retained(ri)
    diagnose = runpy.run_path(str(ri.seq.a.ROOT / FIXTURE))["first_failure"]
    original = ri.cleanup
    records = []

    def cleanup(folder, layouts, refs):
        mode = folder.name.removeprefix("retained-interface-")
        ri.need(mode in MODES)
        trial, result, cause = observe(ri, original, diagnose, folder, layouts, refs)
        records.append((mode, trial, cause))
        return trial, result

    with patch.object(ri, "cleanup", side_effect=cleanup):
        ri.compare(args, q)
    q["cleanup_phase_first_failures"] = summarize(records, q["retained_interface_trial_states"])
    q["prior_cleanup_population_reproduced"] = all(q[k] == previous[k] for k in (
        "retained_interface_probe_population", "retained_interface_maps_observed",
        "retained_interface_side_states", "retained_interface_trial_states",
        "retained_interface_strict_pair_passes", "original_pass_first_failure_phases"))
    ri.need(q["prior_cleanup_population_reproduced"] and len(records) == 6
            and q["source_unchanged"] and q["private_scratch_removed"])
    q.update(status=PASS, phase="complete", diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_PHASE", phase="retained",
        diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
        original_terrain_links_loaded=False, full_dependency_closure_proven=False,
        shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
        production_integration=False, unity=False, device=False, XAPK=False)
    try:
        compare(ri, args, q)
    except Exception:
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_PHASE", diagnostic_complete=False,
                 failure_category="cleanup_phase_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CLEANUP_PHASE " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    def fake(self, failed_read=None, failed_pair=False):
        def read(p):
            if p.name == failed_read:
                raise ValueError("private path")
            return {}
        def pair(*args):
            if failed_pair:
                raise ValueError("private ID")
            return {"checked": True}
        ri = SimpleNamespace(w=SimpleNamespace(read_reflection=read, offsets=lambda *a: 1,
            compare_interfaces=lambda *a: {}), rr=SimpleNamespace(exact_register_map=lambda *a: True), strict_pair=pair)
        def original(folder, layouts, refs):
            try:
                data = [ri.w.read_reflection(folder / (s + "-cleanup.spv")) for s in ("vs", "fs")]
                return "strict_pair_pass", ri.strict_pair(data, layouts, *refs)
            except Exception:
                return "reflection_or_contract_failed", None
        return ri, original

    def run_fake(self, read=None, pair=False, diagnose=lambda *a: "vs_offsets"):
        ri, original = self.fake(read, pair)
        before = (ri.w.read_reflection, ri.strict_pair)
        result = observe(ri, original, diagnose, Path("scratch"), [[], []], [{}, {}, {}])
        self.assertEqual(before, (ri.w.read_reflection, ri.strict_pair))
        return result

    def test_read_vertex(self):
        self.assertEqual(self.run_fake("vs-cleanup.spv"), ("reflection_or_contract_failed", None, "vs_reflection"))

    def test_read_fragment(self):
        self.assertEqual(self.run_fake("fs-cleanup.spv"), ("reflection_or_contract_failed", None, "fs_reflection"))

    def test_strict_failure(self):
        self.assertEqual(self.run_fake(pair=True), ("reflection_or_contract_failed", None, "vs_offsets"))

    def test_no_false_pass(self):
        self.assertEqual(self.run_fake(pair=True, diagnose=lambda *a: "checks_returned"),
                         ("reflection_or_contract_failed", None, "unknown"))

    def test_strict_success(self):
        self.assertEqual(self.run_fake(), ("strict_pair_pass", {"checked": True}, None))

    def test_counts(self):
        records = [(mode, "reflection_or_contract_failed", "vs_offsets") for mode in MODES for _ in range(3)]
        trials = {mode: {"reflection_or_contract_failed": 3} for mode in MODES}
        self.assertEqual(summarize(records, trials), {mode: {"vs_offsets": 3} for mode in MODES})
        with self.assertRaises(ValueError):
            summarize(records[:-1], trials)

    def test_unknown_rejected(self):
        with self.assertRaises(ValueError):
            summarize([(MODES[0], "reflection_or_contract_failed", "private path")], {m: {} for m in MODES})


if __name__ == "__main__":
    raise SystemExit(main())
