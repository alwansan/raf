"""Observe use of the retained extra inputs in promoted SPIR-V, not the old binary."""
import argparse
import json
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_USE"
RECEIPT = "terrain-preload-shader-post-promotion-maps-actual-47067208182.json"
RECEIPT_SHA = "8a6b532b28385c24b6dfb0d8a75aeb91d80e8da6"
USES = {"declaration_only", "direct_load_only", "pointer_access", "other_use", "unknown"}
PATTERNS = {"unused", "local_store", "output_store", "nonlocal_store",
            "composite_or_copy", "arithmetic_or_logic", "call_or_control", "unknown", "mixed"}


def need(ok):
    if not ok:
        raise ValueError("post_promotion_use_contract")


def observe(u, lc, ri, trial, folder, layouts, refs, stage, diagnose):
    read = ri.w.read_reflection
    captured = []
    def traced(path):
        reflection = read(path)
        if path.name == "promoted.spv" and path.parent.parent == folder:
            try:
                expected = ri.w.interface(refs[2 if stage == "vs" else 1], "inputs")
                before = ri.w.interface(read(folder / (stage + "-cleanup.spv")), "inputs")
                after = ri.w.interface(reflection, "inputs")
                need(before == after and all(after.get(k) == v for k, v in expected.items()))
                extras = after.keys() - expected.keys()
                need(1 <= len(extras) <= 3)
                instructions = u.disassemble(path)
                rows = []
                for loc in extras:
                    kind = u.classify(instructions, loc, stage)
                    need(kind in USES)
                    if kind == "direct_load_only":
                        loads, counts, pattern = lc.analyze(u, instructions, loc, stage)
                        rows.append((kind, loads, counts, pattern))
                    else:
                        rows.append((kind, 0, {}, None))
                captured.append(rows)
            except Exception:
                captured.append(None)
        return reflection
    with patch.object(ri.w, "read_reflection", side_effect=traced):
        result = trial(ri, folder, layouts, refs, stage, diagnose)
    return result, captured[0] if len(captured) == 1 else None


def summarize(records):
    out = {m: {s: dict(inputs=0, use_counts=Counter(), direct_loads=0,
                       consumers=Counter(), direct_load_patterns=Counter()) for s in STAGES} for m in MODES}
    pairs = {}
    count = {m: Counter() for m in MODES}
    for key, mode, stage, rows in records:
        need(mode in MODES and stage in STAGES and rows is not None and 1 <= len(rows) <= 3)
        pair = pairs.setdefault(key, {})
        need(mode not in pair)
        pair[mode] = stage
        count[mode][stage] += 1
        dst = out[mode][stage]
        for kind, loads, consumers, pattern in rows:
            need(kind in USES and type(loads) is int and loads >= 0)
            dst["inputs"] += 1
            dst["use_counts"][kind] += 1
            if kind == "direct_load_only":
                need(loads > 0 and bool(consumers) and
                     all(k in PATTERNS - {"mixed"} and type(v) is int and v > 0 for k, v in consumers.items())
                     and sum(consumers.values()) >= loads and
                     pattern == (next(iter(consumers)) if len(consumers) == 1 else "mixed"))
                dst["direct_loads"] += loads
                dst["consumers"].update(consumers)
                dst["direct_load_patterns"][pattern] += 1
            else:
                need(loads == 0 and consumers == {} and pattern is None)
    need(len(pairs) == 3 and all(set(v) == set(MODES) and len(set(v.values())) == 1 for v in pairs.values()))
    for m in MODES:
        need(count[m] == {"vs": 2, "fs": 1} and out[m]["vs"]["inputs"] == 3 and out[m]["fs"]["inputs"] == 1)
    return dict(post_promotion_input_use=out, post_promotion_use_distinct_pairs=len(pairs))


def retained(m, p, lc, u, cm, cp, ri):
    m.retained(p, lc, u, cm, cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    need(h["run"] == 47067208182 and h["job"] == 144117157932 and h["conclusion"] == "success"
         and h["code_and_receipt_pins"] == 199 and h["new_controls_passed"] == 19
         and q["status"] == m.PASS and q["diagnostic_complete"] is True
         and q["source_unchanged"] is q["private_scratch_removed"] is True
         and q["counterfactuals_admitted"] == q["local_promotion_distinct_cpu_pair_passes"] == 0
         and q["strict_acceptance_changed"] is False
         and q["prior_local_promotion_population_reproduced"] is True)
    for mode in MODES:
        for side, n in zip(m.SIDES, (3, 0, 1, 0), strict=True):
            need(q["post_promotion_map_sides"][mode][side] == dict(
                unchanged_observations=3, extra_before=n, extra_after=n, retained_extra=n,
                removed_extra=0, new_extra=0, missing_expected=0, expected_type_array_drift=0))
    return q


def compare(m, p, lc, u, cm, cp, ri, args, q):
    prior = retained(m, p, lc, u, cm, cp, ri)
    original = p.trial
    records = []
    def monitored(ri, folder, layouts, refs, stage, diagnose):
        result, rows = observe(u, lc, ri, original, folder, layouts, refs, stage, diagnose)
        need(result == ("strict_pair_failed", "pair_interface") and rows is not None)
        records.append((folder.parent, folder.name.removeprefix("retained-interface-"), stage, rows))
        return result
    with patch.object(p, "trial", side_effect=monitored):
        m.compare(p, lc, u, cm, cp, ri, args, q)
    need(q == prior)
    q.update(summarize(records), prior_post_promotion_maps_reproduced=True,
             status=PASS, diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import post_promotion_maps as m, cleanup_local_promotion as p
    from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = m.initial()
    try:
        compare(m, p, lc, u, cm, cp, ri, args, q)
    except Exception:
        q = m.initial()
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_USE",
                 failure_category="post_promotion_use_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_USE " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    def records(self):
        return [(k, m, s, [("direct_load_only", 1, {"local_store": 1}, "local_store")] * n)
                for m in MODES for k, (s, n) in enumerate((("vs", 2), ("vs", 1), ("fs", 1)))]
    def test_counts(self):
        q = summarize(self.records())
        self.assertEqual(q["post_promotion_use_distinct_pairs"], 3)
        self.assertEqual(q["post_promotion_input_use"][MODES[0]]["vs"]["direct_loads"], 3)
    def test_declaration(self):
        rows = self.records()
        rows[0][3][0] = ("declaration_only", 0, {}, None)
        q = summarize(rows)["post_promotion_input_use"][MODES[0]]["vs"]
        self.assertEqual(q["use_counts"], {"declaration_only": 1, "direct_load_only": 2})
    def test_mixed(self):
        rows = self.records()
        rows[0][3][0] = ("direct_load_only", 1, {"local_store": 1, "output_store": 1}, "mixed")
        self.assertEqual(summarize(rows)["post_promotion_input_use"][MODES[0]]["vs"]["direct_load_patterns"]["mixed"], 1)
    def test_missing(self):
        with self.assertRaises(ValueError):
            summarize(self.records()[:-1])
    def test_duplicate(self):
        rows = self.records()
        with self.assertRaises(ValueError):
            summarize(rows + [rows[0]])
    def test_unknown_category(self):
        rows = self.records()
        rows[0][3][0] = ("private", 0, {}, None)
        with self.assertRaises(ValueError):
            summarize(rows)
    def test_non_direct_not_load(self):
        rows = self.records()
        rows[0][3][0] = ("other_use", 1, {}, None)
        with self.assertRaises(ValueError):
            summarize(rows)
    def fixture(self, repeated=False, drift=False):
        folder = Path("synthetic")
        ref = {0: "vec4"}
        before = {0: "vec4", 1: "vec4"}
        post = {0: "vec4", 1: "vec3"} if drift else before
        path = folder / "temporary" / "promoted.spv"
        def read(p):
            return post if p == path else before
        ri = SimpleNamespace(w=SimpleNamespace(read_reflection=read, interface=lambda obj, side: obj))
        paths = []
        u = SimpleNamespace(disassemble=lambda p: paths.append(p) or [],
                            classify=lambda *a: "direct_load_only")
        lc = SimpleNamespace(analyze=lambda *a: (1, {"local_store": 1}, "local_store"))
        def trial(ri, *args):
            for _ in range(2 if repeated else 1):
                self.assertIs(ri.w.read_reflection(path), post)
            return "strict_pair_failed", "pair_interface"
        result, rows = observe(u, lc, ri, trial, folder, [], (ref, ref, ref), "vs", None)
        self.assertEqual(result, ("strict_pair_failed", "pair_interface"))
        self.assertIs(ri.w.read_reflection, read)
        self.assertTrue(all(p == path for p in paths))
        return rows
    def test_observe_promoted_only(self):
        self.assertEqual(self.fixture(), [("direct_load_only", 1, {"local_store": 1}, "local_store")])
    def test_duplicate_observation(self):
        self.assertIsNone(self.fixture(repeated=True))
    def test_map_drift(self):
        self.assertIsNone(self.fixture(drift=True))


if __name__ == "__main__":
    raise SystemExit(main())
