"""Classify nonlocal store roots, then try official Private-to-Function promotion only when eligible.
Counterfactual only; no manual deletion, candidate admission, or semantic equivalence claim.
"""
import argparse
import json
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_PRIVATE"
RECEIPT = "terrain-preload-shader-post-promotion-composite-actual-47071888240.json"
RECEIPT_SHA = "b107edee8de9c68b6cfebf56a2828580bb50cd9e"
STORAGE = {"Private", "Workgroup", "Uniform", "UniformConstant", "StorageBuffer",
           "PushConstant", "Input", "Output", "Function", "CrossWorkgroup",
           "AtomicCounter", "Image", "PhysicalStorageBuffer", "Generic", "unknown"}


def need(ok):
    if not ok:
        raise ValueError("post_promotion_private_contract")


def root(lc, defs, pointer):
    seen = set()
    while pointer not in seen and len(seen) < 64:
        seen.add(pointer)
        op, a = defs.get(pointer, ("", ()))
        if op == "OpVariable" and len(a) >= 2:
            return pointer, a[1] if a[1] in STORAGE else "unknown"
        if op in lc.CHAINS | {"OpCopyObject"} and len(a) >= 2:
            pointer = a[1]
        else:
            break
    return None, "unknown"


def destinations(k, lc, defs, users, loaded):
    todo = [r for r, op, a in k.uses(lc, users, loaded)]
    need(len(todo) == 1 and todo[0] in defs)
    visited, stores = set(), []
    while todo:
        value = todo.pop()
        if value in visited:
            continue
        need(len(visited) < k.LIMIT and defs.get(value, ("", ()))[0] in k.COMPOSITES)
        visited.add(value)
        for result, op, a in k.uses(lc, users, value):
            if op in k.COMPOSITES:
                need(result in defs and value in a[1:])
                todo.append(result)
            else:
                need(op == "OpStore" and len(a) >= 2 and a[1] == value
                     and a.count(value) == 1 and lc.consumer(value, op, a, defs) == "nonlocal_store")
                stores.append(root(lc, defs, a[0]))
        need(len(todo) <= k.LIMIT and len(stores) <= k.LIMIT)
    need(bool(stores))
    return stores


def inspect(k, u, lc, instructions, extras, stage):
    defs, users = lc.index(instructions)
    rows = []
    for loc in extras:
        first, nodes, edges = k.analyze(u, lc, instructions, loc, stage)
        need(first == "OpCompositeConstruct" and set(edges) == {"nonlocal_store"})
        targets = [a[0] for _, op, a in instructions if op == "OpDecorate"
                   and len(a) == 3 and a[1:] == ("Location", str(loc))
                   and defs.get(a[0], ("", ()))[0] == "OpVariable"
                   and len(defs[a[0]][1]) >= 2 and defs[a[0]][1][1] == "Input"]
        need(len(targets) == 1)
        loads = [r for r, op, a in users[targets[0]] if op == "OpLoad" and len(a) >= 2 and a[1] == targets[0]]
        need(len(loads) == 1 and loads[0] in defs)
        stores = destinations(k, lc, defs, users, loads[0])
        need(len(stores) == edges["nonlocal_store"])
        rows.append(stores)
    return rows


def eligible(rows):
    return bool(rows) and all(bool(row) and all(r is not None and s == "Private" for r,s in row) for row in rows)


def flags_available():
    try:
        q = subprocess.run(["spirv-opt", "--help"], capture_output=True, timeout=15, check=False)
        return q.returncode == 0 and b"--private-to-local" in q.stdout
    except Exception:
        return False


def second_trial(p, ri, folder, layouts, refs, stage, diagnose, have_tools=flags_available):
    if not have_tools():
        return "tool_unavailable", None
    paths = [folder / (s + ".spv") for s in STAGES]
    hashes = [p.digest(x) for x in paths]
    try:
        with tempfile.TemporaryDirectory(prefix="private-to-local-", dir=folder) as t:
            dst = Path(t) / "candidate.spv"
            i = STAGES.index(stage)
            candidates = list(paths)
            try:
                ri.d.run_tool(["spirv-opt", "--target-env=vulkan1.1",
                               "--preserve-bindings", "--private-to-local", *p.FLAGS[1:],
                               str(paths[i]), "-o", str(dst)])
                p.digest(dst)
            except Exception:
                return "optimization_failed", None
            candidates[i] = dst
            try:
                for x in candidates:
                    ri.d.run_tool(["spirv-val", "--target-env", "vulkan1.1", str(x)])
            except Exception:
                return "validation_failed", None
            try:
                reflected = [ri.w.read_reflection(x) for x in candidates]
            except Exception:
                return "reflection_failed", None
            try:
                need(ri.strict_pair(reflected, layouts, *refs)["entrypoints"] == 2)
            except Exception:
                try:
                    cause = diagnose(reflected, layouts, refs, ri.w.offsets,
                                     ri.rr.exact_register_map, ri.w.compare_interfaces)
                except Exception:
                    cause = "unknown"
                return "strict_pair_failed", cause if cause in p.CAUSES else "unknown"
            return "strict_pair_pass", None
    finally:
        need(hashes == [p.digest(x) for x in paths])


def summarize(p, records, trials):
    need(len(records) == len(trials) == 6)
    census = {m: {s: dict(inputs=0, store_edges=Counter(), inputs_with_storage=Counter(),
                          distinct_root_observations=Counter()) for s in STAGES} for m in MODES}
    counts = {m: Counter() for m in MODES}
    for key, mode, stage, rows in records:
        need(mode in MODES and stage in STAGES and 1 <= len(rows) <= 3)
        counts[mode][stage] += 1
        dst = census[mode][stage]
        all_roots = set()
        for row in rows:
            need(bool(row) and all(s in STORAGE for _,s in row))
            dst["inputs"] += 1
            dst["store_edges"].update(s for _,s in row)
            dst["inputs_with_storage"].update(set(s for _,s in row))
            all_roots.update((r,s) for r,s in row if r is not None)
        dst["distinct_root_observations"].update(s for _,s in all_roots)
    for m in MODES:
        need(counts[m] == {"vs":2,"fs":1})
        for s, inputs, edges in (("vs",3,14),("fs",1,4)):
            need(census[m][s]["inputs"] == inputs and sum(census[m][s]["store_edges"].values()) == edges)
    need([(k,m,s) for k,m,s,_ in records] == [(k,m,s) for k,m,s,_,_ in trials])
    summary = p.summarize(trials)
    return dict(post_promotion_store_roots=census,
                private_to_local_eligible_trials=sum(eligible(rows) for _,_,_,rows in records),
                private_to_local_trials={k.removeprefix("local_promotion_"):v for k,v in summary.items()})


def retained(k,n,m,p,lc,u,cm,cp,ri):
    k.retained(n,m,p,lc,u,cm,cp,ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    need(h["run"] == 47071888240 and h["job"] == 144133121684 and h["conclusion"] == "success"
         and h["code_and_receipt_pins"] == 203 and h["new_controls_passed"] == 8
         and h["retained_controls_passed"] == 361 and q["status"] == k.PASS
         and q["source_unchanged"] is q["private_scratch_removed"] is q["diagnostic_complete"] is True
         and q["prior_post_promotion_use_reproduced"] is True
         and q["counterfactuals_admitted"] == q["local_promotion_distinct_cpu_pair_passes"] == 0
         and q["strict_acceptance_changed"] is False)
    for mode in MODES:
        for stage, count, edges in (("vs",3,14),("fs",1,4)):
            need(q["post_promotion_composite_census"][mode][stage] == dict(
                inputs=count, first_composite={"OpCompositeConstruct":count},
                composite_nodes={"OpCompositeConstruct":count,"OpCompositeExtract":edges},
                boundary_edges={"nonlocal_store":edges}, inputs_with_boundary={"nonlocal_store":count}))
    return q


def compare(k,n,m,p,lc,u,cm,cp,ri,args,q):
    prior = retained(k,n,m,p,lc,u,cm,cp,ri)
    original = n.observe
    records, pending, trials = [], [], []
    with tempfile.TemporaryDirectory(prefix="gt-private-to-local-") as scratch:
        def monitored(u,lc,ri,trial,folder,layouts,refs,stage,diagnose):
            expected = ri.w.interface(refs[2 if stage == "vs" else 1], "inputs")
            before = ri.w.interface(ri.w.read_reflection(folder / (stage+"-cleanup.spv")), "inputs")
            extras = before.keys() - expected.keys()
            need(1 <= len(extras) <= 3)
            disassemble = u.disassemble
            observed = []
            def traced(path):
                instructions = disassemble(path)
                if path.name == "promoted.spv" and path.parent.parent == folder:
                    rows = inspect(k,u,lc,instructions,extras,stage)
                    trial_folder = None
                    if eligible(rows):
                        trial_folder = Path(scratch) / str(len(records))
                        trial_folder.mkdir()
                        for s in STAGES:
                            source = path if s == stage else folder / (s+"-cleanup.spv")
                            dest = trial_folder / (s+".spv")
                            h = p.digest(source)
                            shutil.copyfile(source,dest)
                            need(p.digest(dest) == p.digest(source) == h)
                    observed.append((rows,trial_folder))
                return instructions
            with patch.object(u,"disassemble",side_effect=traced):
                result, use = original(u,lc,ri,trial,folder,layouts,refs,stage,diagnose)
            need(result == ("strict_pair_failed","pair_interface") and use is not None
                 and len(observed) == 1 and len(observed[0][0]) == len(use) == len(extras))
            rows,trial_folder = observed[0]
            key,mode = folder.parent,folder.name.removeprefix("retained-interface-")
            records.append((key,mode,stage,rows))
            pending.append((key,mode,stage,trial_folder,layouts,refs,diagnose))
            return result,use
        with patch.object(n,"observe",side_effect=monitored):
            k.compare(n,m,p,lc,u,cm,cp,ri,args,q)
        need(q == prior and len(records) == len(pending) == 6)
        # All original observation wrappers have exited; do not perturb the original strict check.
        # New binaries are isolated, only after exact prior aggregate reproduction.
        for key,mode,stage,folder,layouts,refs,diagnose in pending:
            outcome,cause = ("not_eligible",None) if folder is None else second_trial(p,ri,folder,layouts,refs,stage,diagnose)
            trials.append((key,mode,stage,outcome,cause))
        summary = summarize(p,records,trials)
    need(not Path(scratch).exists())
    q.update(summary, prior_post_promotion_composite_reproduced=True, second_trial_scratch_removed=True,
             private_to_local_counterfactual_only=True, status=PASS, diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import post_promotion_composite as k, post_promotion_use as n
    from tools.gt_terrain_preload_shaders import post_promotion_maps as m, cleanup_local_promotion as p
    from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    q=m.initial()
    try:
        compare(k,n,m,p,lc,u,cm,cp,ri,args,q)
    except Exception:
        q=m.initial()
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_PRIVATE",
                 failure_category="post_promotion_private_contract_unproven")
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_POST_PROMOTION_PRIVATE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    def probe(self,body):
        from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc, cleanup_input_use as u
        defs,users=lc.index(u.parse(body))
        return lc,defs,users
    def test_private_root(self):
        lc,d,_=self.probe("%3 = OpVariable %9 Private\n%4 = OpAccessChain %8 %3 %7\n%5 = OpCopyObject %8 %4")
        self.assertEqual(root(lc,d,"%5"),("%3","Private"))
    def test_unknown_root(self):
        lc,d,_=self.probe("%3 = OpPhi %9 %4 %1 %5 %2")
        self.assertEqual(root(lc,d,"%3"),(None,"unknown"))
    def test_nonprivate_root(self):
        lc,d,_=self.probe("%3 = OpVariable %9 Workgroup")
        self.assertEqual(root(lc,d,"%3"),("%3","Workgroup"))
        self.assertFalse(eligible([[("%3","Workgroup")]]))
    def test_eligible(self):
        self.assertTrue(eligible([[("%1","Private"),("%2","Private")]]))
        self.assertFalse(eligible([[("%1","Private"),(None,"unknown")]]))
        self.assertFalse(eligible([]))
    def test_destinations(self):
        from tools.gt_terrain_preload_shaders import post_promotion_composite as k
        lc,d,u=self.probe("%3 = OpVariable %9 Private\n%4 = OpAccessChain %8 %3 %7\n%2 = OpCompositeConstruct %9 %1\n%6 = OpCompositeExtract %8 %2 0\nOpStore %4 %6")
        self.assertEqual(destinations(k,lc,d,u,"%1"),[("%3","Private")])
    def test_refuse_output_boundary(self):
        from tools.gt_terrain_preload_shaders import post_promotion_composite as k
        lc,d,u=self.probe("%3 = OpVariable %9 Output\n%2 = OpCompositeConstruct %9 %1\nOpStore %3 %2")
        with self.assertRaises(ValueError):
            destinations(k,lc,d,u,"%1")
    def fake(self,fail=None,tools=True):
        from tools.gt_terrain_preload_shaders import cleanup_local_promotion as p
        calls=[]
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            for s in STAGES:
                (folder/(s+".spv")).write_bytes(b"original"*4)
            def run(cmd):
                calls.append(cmd)
                if cmd[0]=="spirv-opt":
                    if fail=="opt":
                        raise ValueError("private")
                    Path(cmd[-1]).write_bytes(b"candidate"*4)
                elif fail=="val":
                    raise ValueError("private")
            def strict(data,layouts,*refs):
                self.assertEqual(data,[b"candidate"*4,b"original"*4])
                if fail=="strict":
                    raise ValueError("private")
                return {"entrypoints":2}
            ri=SimpleNamespace(d=SimpleNamespace(run_tool=run),
                w=SimpleNamespace(read_reflection=lambda f:f.read_bytes(),offsets=None,compare_interfaces=None),
                rr=SimpleNamespace(exact_register_map=None),strict_pair=strict)
            result=second_trial(p,ri,folder,[],(),"vs",lambda *a:"pair_interface",lambda:tools)
            self.assertEqual(sorted(x.name for x in folder.iterdir()),["fs.spv","vs.spv"])
            self.assertTrue(all(x.read_bytes()==b"original"*4 for x in folder.iterdir()))
            return result,calls
    def test_second_trial(self):
        result,calls=self.fake()
        self.assertEqual(result,("strict_pair_pass",None))
        self.assertEqual([x[0] for x in calls],["spirv-opt","spirv-val","spirv-val"])
        self.assertIn("--private-to-local",calls[0])
        self.assertIn("--preserve-bindings",calls[0])
    def test_unsupported(self):
        self.assertEqual(self.fake(tools=False),(("tool_unavailable",None),[]))
    def test_optimization_failure(self):
        self.assertEqual(self.fake("opt")[0],("optimization_failed",None))
    def test_validation_failure(self):
        self.assertEqual(self.fake("val")[0],("validation_failed",None))
    def test_strict_failure(self):
        self.assertEqual(self.fake("strict")[0],("strict_pair_failed","pair_interface"))


if __name__ == "__main__":
    raise SystemExit(main())
