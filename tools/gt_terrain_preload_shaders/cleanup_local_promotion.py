"""Bounded official SPIR-V local-memory promotion counterfactual.
No custom input deletion, no source modification, no candidate admission.
"""
import argparse
import hashlib
import json
import runpy
import subprocess
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
FLAGS = ("--preserve-bindings", "--inline-entry-points-exhaustive",
         "--scalar-replacement=100", "--convert-local-access-chains",
         "--eliminate-local-single-block", "--eliminate-local-single-store",
         "--ssa-rewrite", "--eliminate-dead-inserts",
         "--eliminate-dead-code-aggressive", "--remove-unused-interface-variables")
STATES = {"tool_unavailable", "optimization_failed", "validation_failed",
          "reflection_failed", "strict_pair_failed", "strict_pair_pass", "not_eligible"}
CAUSES = {"pair_shape", "vs_entrypoint", "vs_offsets", "vs_register_map",
          "fs_entrypoint", "fs_offsets", "fs_register_map", "pair_interface", "unknown"}
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_CLEANUP_LOCAL_PROMOTION"
RECEIPT = "terrain-preload-shader-cleanup-load-consumers-actual-47061395662.json"
RECEIPT_SHA = "6701a3b8c11eb791871596764b2d0d1179f1e1c7"
MAX_BINARY = 4 * 1024 * 1024


def affected(rows):
    if set(rows) != set(STAGES):
        return None
    selected = [s for s in STAGES if rows[s]]
    if len(selected) != 1:
        return None
    stage = selected[0]
    if len(rows[stage]) > 3 or any(row != (1, {"local_store": 1}, "local_store")
                                    for row in rows[stage]):
        return None
    return stage


def digest(path):
    if not 20 <= path.stat().st_size <= MAX_BINARY:
        raise ValueError("promotion_binary_size")
    return hashlib.sha256(path.read_bytes()).digest()


def supported():
    try:
        p = subprocess.run(["spirv-opt", "--help"], capture_output=True, timeout=15, check=False)
        return p.returncode == 0 and all(f.split("=", 1)[0].encode() in p.stdout for f in FLAGS)
    except Exception:
        return False


def trial(ri, folder, layouts, refs, stage, diagnose, have_tools=supported):
    if stage not in STAGES:
        return "not_eligible", None
    if not have_tools():
        return "tool_unavailable", None
    original = [folder / (s + "-cleanup.spv") for s in STAGES]
    hashes = [digest(p) for p in original]
    try:
        with tempfile.TemporaryDirectory(prefix="local-promotion-", dir=folder) as temporary:
            dst = Path(temporary) / "promoted.spv"
            paths = list(original)
            index = STAGES.index(stage)
            try:
                ri.d.run_tool(["spirv-opt", "--target-env=vulkan1.1", *FLAGS,
                               str(original[index]), "-o", str(dst)])
                digest(dst)
            except Exception:
                return "optimization_failed", None
            paths[index] = dst
            # Revalidate both stages, including the untouched stage.
            try:
                for p in paths:
                    ri.d.run_tool(["spirv-val", "--target-env", "vulkan1.1", str(p)])
            except Exception:
                return "validation_failed", None
            try:
                reflected = [ri.w.read_reflection(p) for p in paths]
            except Exception:
                return "reflection_failed", None
            try:
                result = ri.strict_pair(reflected, layouts, *refs)
                if result["entrypoints"] != 2:
                    raise ValueError("promotion_pair_contract")
            except Exception:
                try:
                    cause = diagnose(reflected, layouts, refs, ri.w.offsets,
                                     ri.rr.exact_register_map, ri.w.compare_interfaces)
                except Exception:
                    cause = "unknown"
                return "strict_pair_failed", cause if cause in CAUSES else "unknown"
            return "strict_pair_pass", None
    finally:
        if hashes != [digest(p) for p in original]:
            raise ValueError("promotion_original_mutated")


def summarize(records):
    by_mode = {m: Counter() for m in MODES}
    by_stage = {m: Counter() for m in MODES}
    failures = {m: Counter() for m in MODES}
    pairs = defaultdict(dict)
    for key, mode, stage, outcome, cause in records:
        if (mode not in MODES or stage not in STAGES or outcome not in STATES
                or mode in pairs[key] or (outcome == "strict_pair_failed") != (cause in CAUSES)
                or (outcome != "strict_pair_failed" and cause is not None)):
            raise ValueError("promotion_record_contract")
        pairs[key][mode] = (stage, outcome)
        by_mode[mode][outcome] += 1
        by_stage[mode][stage] += 1
        if cause is not None:
            failures[mode][cause] += 1
    if (len(pairs) != 3 or any(set(row) != set(MODES) or len({v[0] for v in row.values()}) != 1
                               for row in pairs.values())
            or any(by_stage[m] != {"vs": 2, "fs": 1} for m in MODES)):
        raise ValueError("promotion_population")
    distinct = sum(any(v[1] == "strict_pair_pass" for v in row.values()) for row in pairs.values())
    return dict(local_promotion_trials={m: dict(v) for m, v in by_mode.items()},
                local_promotion_affected_stages={m: dict(v) for m, v in by_stage.items()},
                local_promotion_strict_failure_causes={m: dict(v) for m, v in failures.items()},
                local_promotion_distinct_cpu_pair_passes=distinct,
                local_promotion_mode_passes=sum(v["strict_pair_pass"] for v in by_mode.values()))


def retained(lc, u, cm, cp, ri):
    plan, _ = lc.retained(u, cm, cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    def expected(n):
        return {"inputs": n, "loads": n, "consumer_counts": {"local_store": n},
                "input_patterns": {"local_store": n}}
    ri.need(h["run"] == 47061395662 and h["job"] == 144097501532 and h["conclusion"] == "success"
            and h["new_controls_passed"] == 14 and q["status"] == lc.PASS
            and q["source_unchanged"] is q["private_scratch_removed"] is True
            and q["retained_interface_strict_pair_passes"] == q["counterfactuals_admitted"] == 0
            and q["input_removal_attempted"] is q["extra_input_semantic_deadness_proven"] is False
            and all(q["cleanup_load_consumers"][m] == {"vs": expected(3), "fs": expected(1)} for m in MODES))
    return plan, q


def compare(lc, u, cm, cp, ri, args, q):
    _, prior = retained(lc, u, cm, cp, ri)
    diagnose = runpy.run_path(str(ri.seq.a.ROOT / cp.FIXTURE))["first_failure"]
    original = cm.observe
    records = []

    def monitored(cleanup, ri, original_phase, diagnostic, folder, layouts, refs):
        state, result, cause, audit = original(cleanup, ri, original_phase, diagnostic, folder, layouts, refs)
        if state == "reflection_or_contract_failed" and cause == "pair_interface" and audit is not None:
            stage = affected(lc.census(u, ri, folder, refs))
            ri.need(stage is not None)
            outcome, failed = trial(ri, folder, layouts, refs, stage, diagnose)
            # Pair identity stays in memory and is never reported.
            records.append((folder.parent, folder.name.removeprefix("retained-interface-"),
                            stage, outcome, failed))
        return state, result, cause, audit

    with patch.object(cm, "observe", side_effect=monitored):
        lc.compare(u, cm, cp, ri, args, q)
    ri.need(all(q[k] == prior[k] for k in ("cleanup_map_observations", "cleanup_map_sides",
                "cleanup_pair_subset", "cleanup_phase_first_failures",
                "cleanup_extra_input_use", "cleanup_load_consumers")))
    q.update(summarize(records), local_promotion_counterfactual_only=True,
             manual_input_removal_attempted=False, extra_input_semantic_deadness_proven=False,
             status=PASS, phase="complete", diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_LOCAL_PROMOTION", phase="retained",
             diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
             original_terrain_links_loaded=False, full_dependency_closure_proven=False,
             shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
             production_integration=False, unity=False, device=False, XAPK=False,
             extra_input_semantic_deadness_proven=False, manual_input_removal_attempted=False)
    try:
        compare(lc, u, cm, cp, ri, args, q)
    except Exception:
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_LOCAL_PROMOTION",
                 diagnostic_complete=False, failure_category="local_promotion_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CLEANUP_LOCAL_PROMOTION " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    row = (1, {"local_store": 1}, "local_store")

    def test_affected_vertex(self):
        self.assertEqual(affected({"vs": [self.row, self.row], "fs": []}), "vs")

    def test_affected_fragment(self):
        self.assertEqual(affected({"vs": [], "fs": [self.row]}), "fs")

    def test_reject_both(self):
        self.assertIsNone(affected({"vs": [self.row], "fs": [self.row]}))

    def test_reject_nonlocal(self):
        self.assertIsNone(affected({"vs": [(1, {"output_store": 1}, "output_store")], "fs": []}))

    def test_reject_multiple_loads(self):
        self.assertIsNone(affected({"vs": [(2, {"local_store": 2}, "local_store")], "fs": []}))

    def fake_trial(self, failure=None, tools=True):
        calls = []
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for s in STAGES:
                (folder / (s + "-cleanup.spv")).write_bytes(b"original binary" * 2)
            def run(command):
                calls.append(command)
                if command[0] == "spirv-opt":
                    if failure == "optimization":
                        raise ValueError("private")
                    Path(command[-1]).write_bytes(b"candidate binary" * 2)
                elif failure == "validation":
                    raise ValueError("private")
            def read(p):
                if failure == "reflection":
                    raise ValueError("private")
                return p.read_bytes()
            def strict(data, layouts, *refs):
                self.assertEqual(data, [b"candidate binary" * 2, b"original binary" * 2])
                if failure == "strict":
                    raise ValueError("private")
                return {"entrypoints": 2}
            ri = SimpleNamespace(d=SimpleNamespace(run_tool=run), w=SimpleNamespace(read_reflection=read,
                offsets=None, compare_interfaces=None), rr=SimpleNamespace(exact_register_map=None), strict_pair=strict)
            state = trial(ri, folder, [], (), "vs", lambda *a: "vs_offsets", lambda: tools)
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["fs-cleanup.spv", "vs-cleanup.spv"])
            self.assertTrue(all(p.read_bytes() == b"original binary" * 2 for p in folder.iterdir()))
            return state, calls

    def test_tools_unavailable(self):
        self.assertEqual(self.fake_trial(tools=False), (("tool_unavailable", None), []))

    def test_optimization_failure(self):
        self.assertEqual(self.fake_trial("optimization")[0], ("optimization_failed", None))

    def test_validation_failure(self):
        self.assertEqual(self.fake_trial("validation")[0], ("validation_failed", None))

    def test_reflection_failure(self):
        self.assertEqual(self.fake_trial("reflection")[0], ("reflection_failed", None))

    def test_strict_failure(self):
        self.assertEqual(self.fake_trial("strict")[0], ("strict_pair_failed", "vs_offsets"))

    def test_strict_pass_both_validated(self):
        state, calls = self.fake_trial()
        self.assertEqual(state, ("strict_pair_pass", None))
        self.assertEqual([c[0] for c in calls], ["spirv-opt", "spirv-val", "spirv-val"])
        self.assertTrue(calls[0][-3].endswith("vs-cleanup.spv"))
        self.assertTrue(calls[2][-1].endswith("fs-cleanup.spv"))
        self.assertIn("--preserve-bindings", calls[0])

    def test_distinct_counts(self):
        rows = [(key, mode, stage, "strict_pair_pass" if key == 0 else "strict_pair_failed",
                 None if key == 0 else "pair_interface")
                for key, stage in enumerate(("vs", "vs", "fs")) for mode in MODES]
        result = summarize(rows)
        self.assertEqual(result["local_promotion_distinct_cpu_pair_passes"], 1)
        self.assertEqual(result["local_promotion_mode_passes"], 2)
        with self.assertRaises(ValueError):
            summarize(rows[:-1])


if __name__ == "__main__":
    raise SystemExit(main())
