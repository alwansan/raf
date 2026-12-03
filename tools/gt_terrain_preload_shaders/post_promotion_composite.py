"""Bounded structural SSA census after the verified local promotion.
No dataflow equivalence, component liveness, or semantic deadness claim.
"""
import argparse
import json
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_COMPOSITE"
RECEIPT = "terrain-preload-shader-post-promotion-use-actual-47070215813.json"
RECEIPT_SHA = "45c1f69595d95c76ae9d1c4cb559e49b1c889253"
COMPOSITES = {"OpCompositeConstruct", "OpCompositeExtract", "OpCompositeInsert",
              "OpVectorShuffle", "OpVectorExtractDynamic", "OpVectorInsertDynamic", "OpCopyObject"}
BOUNDARIES = {"unused_result", "local_store", "output_store", "nonlocal_store",
              "arithmetic_or_logic", "call_or_control", "unknown"}
LIMIT = 512


def need(ok):
    if not ok:
        raise ValueError("post_promotion_composite_contract")


def uses(lc, users, value):
    return [(r, op, a) for r, op, a in users[value]
            if not (op in lc.META and a.count(value) == 1 and a[0] == value)]


def trace(lc, defs, users, loaded):
    immediate = uses(lc, users, loaded)
    need(len(immediate) == 1 and immediate[0][1] in COMPOSITES and immediate[0][0] in defs)
    first, first_op, _ = immediate[0]
    todo, visited = [first], set()
    composites, boundaries = Counter(), Counter()
    while todo:
        v = todo.pop()
        if v in visited:
            continue
        need(len(visited) < LIMIT and v in defs and defs[v][0] in COMPOSITES)
        visited.add(v)
        composites[defs[v][0]] += 1
        edges = uses(lc, users, v)
        need(len(edges) <= LIMIT)
        if not edges:
            boundaries["unused_result"] += 1
        for result, op, args in edges:
            if op in COMPOSITES:
                need(result in defs and v in args[1:])
                todo.append(result)
            else:
                category = lc.consumer(v, op, args, defs)
                need(category in BOUNDARIES)
                boundaries[category] += 1
        need(len(todo) <= LIMIT)
    need(bool(boundaries))
    return first_op, dict(composites), dict(boundaries)


def analyze(u, lc, instructions, location, stage):
    need(lc.analyze(u, instructions, location, stage) ==
         (1, {"composite_or_copy": 1}, "composite_or_copy"))
    defs, users = lc.index(instructions)
    targets = [a[0] for _, op, a in instructions if op == "OpDecorate"
               and len(a) == 3 and a[1:] == ("Location", str(location))
               and defs.get(a[0], ("", ()))[0] == "OpVariable"
               and len(defs[a[0]][1]) >= 2 and defs[a[0]][1][1] == "Input"]
    need(len(targets) == 1)
    loads = [r for r, op, a in users[targets[0]]
             if op == "OpLoad" and len(a) >= 2 and a[1] == targets[0]]
    need(len(loads) == 1 and loads[0] in defs)
    return trace(lc, defs, users, loads[0])


def summarize(records):
    out = {m: {s: dict(inputs=0, first_composite=Counter(), composite_nodes=Counter(),
                       boundary_edges=Counter(), inputs_with_boundary=Counter()) for s in STAGES} for m in MODES}
    pairs = {}
    counts = {m: Counter() for m in MODES}
    for key, mode, stage, rows in records:
        need(mode in MODES and stage in STAGES and 1 <= len(rows) <= 3)
        pair = pairs.setdefault(key, {})
        need(mode not in pair)
        pair[mode] = stage
        counts[mode][stage] += 1
        dst = out[mode][stage]
        for first, nodes, edges in rows:
            need(first in COMPOSITES and first in nodes and bool(edges)
                 and all(k in COMPOSITES and type(v) is int and v > 0 for k,v in nodes.items())
                 and all(k in BOUNDARIES and type(v) is int and v > 0 for k,v in edges.items())
                 and sum(nodes.values()) <= LIMIT)
            dst["inputs"] += 1
            dst["first_composite"][first] += 1
            dst["composite_nodes"].update(nodes)
            dst["boundary_edges"].update(edges)
            dst["inputs_with_boundary"].update(edges.keys())
    need(len(pairs) == 3 and all(set(p) == set(MODES) and len(set(p.values())) == 1 for p in pairs.values()))
    for m in MODES:
        need(counts[m] == {"vs": 2, "fs": 1} and out[m]["vs"]["inputs"] == 3 and out[m]["fs"]["inputs"] == 1)
    return dict(post_promotion_composite_census=out, post_promotion_composite_distinct_pairs=3)


def retained(n, m, p, lc, u, cm, cp, ri):
    n.retained(m, p, lc, u, cm, cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    need(h["run"] == 47070215813 and h["job"] == 144127399114 and h["conclusion"] == "success"
         and h["code_and_receipt_pins"] == 201 and h["retained_controls_passed"] == 351
         and h["new_controls_passed"] == 10 and q["status"] == n.PASS
         and q["diagnostic_complete"] is q["source_unchanged"] is q["private_scratch_removed"] is True
         and q["prior_post_promotion_maps_reproduced"] is True
         and q["counterfactuals_admitted"] == q["local_promotion_distinct_cpu_pair_passes"] == 0
         and q["strict_acceptance_changed"] is False)
    for mode in MODES:
        for stage, count in zip(STAGES, (3,1), strict=True):
            need(q["post_promotion_input_use"][mode][stage] == dict(
                inputs=count, direct_loads=count, use_counts={"direct_load_only": count},
                consumers={"composite_or_copy": count}, direct_load_patterns={"composite_or_copy": count}))
    return q


def compare(n, m, p, lc, u, cm, cp, ri, args, q):
    prior = retained(n, m, p, lc, u, cm, cp, ri)
    original = n.observe
    records = []
    def monitored(u, lc, ri, trial, folder, layouts, refs, stage, diagnose):
        expected = ri.w.interface(refs[2 if stage == "vs" else 1], "inputs")
        before = ri.w.interface(ri.w.read_reflection(folder / (stage + "-cleanup.spv")), "inputs")
        extras = before.keys() - expected.keys()
        need(1 <= len(extras) <= 3)
        disassemble = u.disassemble
        observed = []
        def traced(path):
            instructions = disassemble(path)
            if path.name == "promoted.spv" and path.parent.parent == folder:
                observed.append([analyze(u, lc, instructions, loc, stage) for loc in extras])
            return instructions
        with patch.object(u, "disassemble", side_effect=traced):
            result, rows = original(u, lc, ri, trial, folder, layouts, refs, stage, diagnose)
        need(result == ("strict_pair_failed", "pair_interface") and rows is not None
             and len(observed) == 1 and len(observed[0]) == len(rows) == len(extras))
        records.append((folder.parent, folder.name.removeprefix("retained-interface-"), stage, observed[0]))
        return result, rows
    with patch.object(n, "observe", side_effect=monitored):
        n.compare(m, p, lc, u, cm, cp, ri, args, q)
    need(q == prior)
    q.update(summarize(records), prior_post_promotion_use_reproduced=True,
             structural_composite_census_only=True, status=PASS, diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import post_promotion_use as n, post_promotion_maps as m
    from tools.gt_terrain_preload_shaders import cleanup_local_promotion as p, cleanup_load_consumers as lc
    from tools.gt_terrain_preload_shaders import cleanup_input_use as u, cleanup_maps as cm
    from tools.gt_terrain_preload_shaders import cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = m.initial()
    try:
        compare(n,m,p,lc,u,cm,cp,ri,args,q)
    except Exception:
        q = m.initial()
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_COMPOSITE",
                 failure_category="post_promotion_composite_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_COMPOSITE " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    def probe(self, body):
        from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
        instructions = u.parse(body)
        defs, users = lc.index(instructions)
        return trace(lc, defs, users, "%1")
    def test_unused(self):
        self.assertEqual(self.probe("%2 = OpCopyObject %9 %1"),
                         ("OpCopyObject", {"OpCopyObject":1}, {"unused_result":1}))
    def test_output_boundary(self):
        q = self.probe("%7 = OpVariable %9 Output\n%2 = OpCompositeExtract %9 %1 0\nOpStore %7 %2")
        self.assertEqual(q[2], {"output_store":1})
    def test_chain(self):
        q = self.probe("%2 = OpCopyObject %9 %1\n%3 = OpVectorShuffle %9 %2 %2 0 1\n%4 = OpFAdd %9 %3 %3")
        self.assertEqual(q[1], {"OpCopyObject":1,"OpVectorShuffle":1})
        self.assertEqual(q[2], {"arithmetic_or_logic":1})
    def test_unknown_boundary(self):
        self.assertEqual(self.probe("%2 = OpCopyObject %9 %1\n%3 = OpExtInst %9 %8 1 %2")[2], {"unknown":1})
    def test_metadata(self):
        self.assertEqual(self.probe('%2 = OpCopyObject %9 %1\nOpName %2 "private"')[2], {"unused_result":1})
    def test_not_composite(self):
        with self.assertRaises(ValueError):
            self.probe("%2 = OpFAdd %9 %1 %1")
    def test_multiple_initial(self):
        with self.assertRaises(ValueError):
            self.probe("%2 = OpCopyObject %9 %1\n%3 = OpCopyObject %9 %1")
    def test_population(self):
        rows = [(k,m,s,[("OpCopyObject",{"OpCopyObject":1},{"unused_result":1})]*n)
                for m in MODES for k,(s,n) in enumerate((("vs",2),("vs",1),("fs",1)))]
        q = summarize(rows)
        self.assertEqual(q["post_promotion_composite_census"][MODES[0]]["vs"]["inputs_with_boundary"],{"unused_result":3})
        with self.assertRaises(ValueError):
            summarize(rows[:-1])


if __name__ == "__main__":
    raise SystemExit(main())
