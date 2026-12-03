"""Observe exact second-trial interface maps and pretrial Private-root use scopes.
Counts are structural; neither semantic liveness nor optimizer causation is inferred.
"""
import argparse
import json
import runpy
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_PRIVATE_SCOPE_MAPS"
RECEIPT = "terrain-preload-shader-post-promotion-private-actual-47073690378.json"
RECEIPT_SHA = "3608eb4af8a4f777054fac40c853e9159273c8cc"
SCOPE = ("no_function", "single_function", "multiple_functions")
FEATURES = ("load", "store", "pointer_alias", "other_use", "module_reference")
LIMIT = 512


def need(ok):
    if not ok:
        raise ValueError("private_scope_map_contract")


def root_scope(lc, instructions, roots):
    defs, _ = lc.index(instructions)
    need(1 <= len(roots) <= 32)
    results = []
    for root in roots:
        op, a = defs[root]
        need(op == "OpVariable" and len(a) >= 2 and a[1] == "Private")
        aliases = {root}
        for _ in range(LIMIT):
            new = {r for r, (op, args) in defs.items()
                   if op in lc.CHAINS | {"OpCopyObject"} and len(args) >= 2 and args[1] in aliases}
            if new <= aliases:
                break
            aliases.update(new)
            need(len(aliases) <= LIMIT)
        else:
            raise ValueError("private_alias_bound")
        funcs, features, fn = set(), set(), None
        for result, op, args in instructions:
            if op == "OpFunction":
                need(fn is None and result is not None)
                fn = result
            positions = {i for i, v in enumerate(args) if v in aliases}
            if positions:
                if op in lc.META and positions == {0}:
                    pass
                elif fn is None:
                    features.add("module_reference")
                else:
                    funcs.add(fn)
                    if op in lc.CHAINS | {"OpCopyObject"} and positions == {1} and result in aliases:
                        features.add("pointer_alias")
                    elif op == "OpLoad" and positions == {1}:
                        features.add("load")
                    elif op == "OpStore" and positions == {0}:
                        features.add("store")
                    else:
                        features.add("other_use")
            if op == "OpFunctionEnd":
                need(fn is not None)
                fn = None
        need(fn is None and "store" in features)
        scope = SCOPE[min(len(funcs), 2)]
        results.append((scope, features))
    return results


def storage_counts(instructions):
    counts = Counter(a[1] for _,op,a in instructions if op == "OpVariable"
                     and len(a) >= 2 and a[1] in ("Private","Function"))
    return {s:counts[s] for s in ("Private","Function")}


def maps(ri, vs, fs):
    interface = ri.w.interface
    return (interface(vs,"inputs"), interface(vs,"outputs"),
            interface(fs,"inputs"), interface(fs,"outputs"))


def observe(x,k,u,lc,m,p,ri,original,folder,layouts,refs,stage,diagnose,delta):
    files = [folder/(s+".spv") for s in STAGES]
    before = maps(ri, *(ri.w.read_reflection(f) for f in files))
    bvs,bfs,mesh = refs
    expected = (ri.w.interface(mesh,"inputs"), ri.w.interface(bvs,"outputs"),
                ri.w.interface(bfs,"inputs"), ri.w.interface(bfs,"outputs"))
    i = 0 if stage == "vs" else 2
    extra = before[i].keys() - expected[i].keys()
    ins = u.disassemble(files[STAGES.index(stage)])
    roots = x.inspect(k,u,lc,ins,extra,stage)
    need(x.eligible(roots))
    ids = {r for row in roots for r,s in row}
    scopes = root_scope(lc,ins,ids)
    pre_count = storage_counts(ins)
    strict, read = ri.strict_pair, ri.w.read_reflection
    seen, candidate = [], []
    def traced_read(path):
        reflection = read(path)
        if path.name == "candidate.spv" and path.parent.parent == folder:
            try:
                instructions = u.disassemble(path)
                # Reflection maps provide exact input location identity, not raw SPIR-V IDs.
                after = ri.w.interface(reflection,"inputs")
                extra_after = after.keys() - expected[i].keys()
                use = Counter(u.classify(instructions,loc,stage) for loc in extra_after)
                candidate.append((storage_counts(instructions),dict(use)))
            except Exception:
                candidate.append(None)
        return reflection
    def traced_strict(reflected,bound_layouts,*bound_refs):
        try:
            return strict(reflected,bound_layouts,*bound_refs)
        finally:
            try:
                seen.append(maps(ri,*reflected) if bound_layouts is layouts and
                            all(a is b for a,b in zip(bound_refs,refs,strict=True)) else None)
            except Exception:
                seen.append(None)
    with patch.object(ri.w,"read_reflection",side_effect=traced_read), patch.object(ri,"strict_pair",side_effect=traced_strict):
        outcome = original(p,ri,folder,layouts,refs,stage,diagnose)
    need(outcome == ("strict_pair_failed","pair_interface") and len(seen) == len(candidate) == 1
         and seen[0] is not None and candidate[0] is not None)
    post_count,use = candidate[0]
    audit = delta(before,seen[0],expected)
    need(sum(use.values()) == audit["sides"][m.SIDES[i]]["extra_after"])
    return outcome,dict(audit=audit,scopes=scopes,pre_count=pre_count,post_count=post_count,use=use)


def aggregate(m,n,records):
    out = {mode:{s:dict(root_scope=Counter(), roots_with_feature=Counter(),
                         variable_counts_before=Counter(),variable_counts_after=Counter(),
                         surviving_extra_input_use=Counter()) for s in STAGES} for mode in MODES}
    map_records = []
    for key,mode,stage,row in records:
        need(mode in MODES and stage in STAGES)
        dst = out[mode][stage]
        for scope,features in row["scopes"]:
            need(scope in SCOPE and set(features) <= set(FEATURES) and "store" in features)
            dst["root_scope"][scope] += 1
            dst["roots_with_feature"].update(features)
        for field in ("pre_count","post_count"):
            need(set(row[field]) == {"Private","Function"} and all(type(v) is int and v >= 0 for v in row[field].values()))
            dst["variable_counts_before" if field == "pre_count" else "variable_counts_after"].update(row[field])
        need(all(key in n.USES and type(v) is int and v > 0 for key,v in row["use"].items()))
        dst["surviving_extra_input_use"].update(row["use"])
        map_records.append((key,mode,stage,row["audit"]))
    for mode in MODES:
        for stage,count in (("vs",9),("fs",4)):
            need(sum(out[mode][stage]["root_scope"].values()) == count)
    return dict(second_trial_maps=m.summarize(map_records), second_trial_private_scope=out)


def retained(x,k,n,m,p,lc,u,cm,cp,ri):
    x.retained(k,n,m,p,lc,u,cm,cp,ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    need(h["run"] == 47073690378 and h["job"] == 144139282757 and h["conclusion"] == "success"
         and h["code_and_receipt_pins"] == 205 and h["retained_controls_passed"] == 369
         and h["new_controls_passed"] == 11 and q["status"] == x.PASS
         and q["diagnostic_complete"] is q["source_unchanged"] is q["private_scratch_removed"]
             is q["second_trial_scratch_removed"] is q["prior_post_promotion_composite_reproduced"] is True
         and q["counterfactuals_admitted"] == q["private_to_local_trials"]["distinct_cpu_pair_passes"]
             == q["private_to_local_trials"]["mode_passes"] == 0
         and q["private_to_local_eligible_trials"] == 6 and q["strict_acceptance_changed"] is False)
    for mode in MODES:
        need(q["private_to_local_trials"]["strict_failure_causes"][mode] == {"pair_interface":3}
             and q["private_to_local_trials"]["trials"][mode] == {"strict_pair_failed":3})
        for stage,inputs,edges,roots in (("vs",3,14,9),("fs",1,4,4)):
            need(q["post_promotion_store_roots"][mode][stage] == dict(
                inputs=inputs,store_edges={"Private":edges},inputs_with_storage={"Private":inputs},
                distinct_root_observations={"Private":roots}))
    return q


def compare(x,k,n,m,p,lc,u,cm,cp,ri,args,q):
    prior = retained(x,k,n,m,p,lc,u,cm,cp,ri)
    original, summarize = x.second_trial, x.summarize
    delta = runpy.run_path(str(ri.seq.a.ROOT / m.FIXTURE))["map_delta"]
    seen, records = [], []
    def monitored(p,ri,folder,layouts,refs,stage,diagnose):
        outcome,row = observe(x,k,u,lc,m,p,ri,original,folder,layouts,refs,stage,diagnose,delta)
        seen.append((stage,row))
        return outcome
    def summarized(p,old_records,trials):
        result = summarize(p,old_records,trials)
        need(len(seen) == len(old_records) == 6 and not records)
        for (stage,row),(key,mode,original_stage,roots) in zip(seen,old_records,strict=True):
            need(stage == original_stage and len(row["scopes"]) == len({r for rs in roots for r,s in rs}))
            records.append((key,mode,stage,row))
        return result
    with patch.object(x,"second_trial",side_effect=monitored), patch.object(x,"summarize",side_effect=summarized):
        x.compare(k,n,m,p,lc,u,cm,cp,ri,args,q)
    need(q == prior)
    q.update(aggregate(m,n,records), prior_private_to_local_reproduced=True,
             structural_scope_only=True,status=PASS,diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import post_promotion_private as x, post_promotion_composite as k
    from tools.gt_terrain_preload_shaders import post_promotion_use as n, post_promotion_maps as m
    from tools.gt_terrain_preload_shaders import cleanup_local_promotion as p, cleanup_load_consumers as lc
    from tools.gt_terrain_preload_shaders import cleanup_input_use as u, cleanup_maps as cm
    from tools.gt_terrain_preload_shaders import cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    q = m.initial()
    try:
        compare(x,k,n,m,p,lc,u,cm,cp,ri,args,q)
    except Exception:
        q = m.initial()
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_PRIVATE_SCOPE_MAPS",
                 failure_category="private_scope_map_contract_unproven")
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_PRIVATE_SCOPE_MAPS "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    prefix = "%3 = OpVariable %9 Private\n"
    def check(self,body):
        from tools.gt_terrain_preload_shaders import cleanup_input_use as u, cleanup_load_consumers as lc
        return root_scope(lc,u.parse(self.prefix+body),{"%3"})[0]
    def test_single_function(self):
        self.assertEqual(self.check("%1 = OpFunction %9 None %8\nOpStore %3 %7\nOpFunctionEnd"),
                         ("single_function",{"store"}))
    def test_multiple_functions(self):
        self.assertEqual(self.check("%1 = OpFunction %9 None %8\nOpStore %3 %7\nOpFunctionEnd\n%2 = OpFunction %9 None %8\n%5 = OpLoad %9 %3\nOpFunctionEnd"),
                         ("multiple_functions",{"store","load"}))
    def test_alias(self):
        self.assertEqual(self.check("%1 = OpFunction %9 None %8\n%2 = OpAccessChain %8 %3 %7\nOpStore %2 %7\nOpFunctionEnd"),
                         ("single_function",{"pointer_alias","store"}))
    def test_other_use(self):
        self.assertEqual(self.check("%1 = OpFunction %9 None %8\nOpStore %3 %7\n%2 = OpFunctionCall %9 %4 %3\nOpFunctionEnd"),
                         ("single_function",{"other_use","store"}))
    def test_metadata(self):
        self.assertEqual(self.check('OpName %3 "private"\n%1 = OpFunction %9 None %8\nOpStore %3 %7\nOpFunctionEnd'),
                         ("single_function",{"store"}))
    def test_module_reference(self):
        self.assertEqual(self.check("OpEntryPoint Vertex %1 \"main\" %3\n%1 = OpFunction %9 None %8\nOpStore %3 %7\nOpFunctionEnd"),
                         ("single_function",{"module_reference","store"}))
    def test_refuse_no_store(self):
        with self.assertRaises(ValueError):
            self.check("%1 = OpFunction %9 None %8\n%2 = OpLoad %9 %3\nOpFunctionEnd")
    def test_counts(self):
        from tools.gt_terrain_preload_shaders import cleanup_input_use as u
        self.assertEqual(storage_counts(u.parse(self.prefix+"%4 = OpVariable %9 Function\n%5 = OpVariable %9 Output")),{"Private":1,"Function":1})
    def test_map_population(self):
        from tools.gt_terrain_preload_shaders import post_promotion_maps as m,post_promotion_use as n
        rows = []
        for mode in MODES:
            for key,(stage,extra,roots) in enumerate((("vs",2,5),("vs",1,4),("fs",1,4))):
                sides = {s:dict(unchanged=True,**{f:0 for f in m.FIELDS}) for s in m.SIDES}
                sides[m.SIDES[0 if stage=="vs" else 2]].update(extra_before=extra,extra_after=extra,retained_extra=extra)
                rows.append((key,mode,stage,dict(audit=dict(sides=sides,pair_missing=0,pair_type_array_drift=0),
                    scopes=[("single_function",{"store"})]*roots,pre_count={"Private":roots,"Function":0},
                    post_count={"Private":0,"Function":roots},use={"direct_load_only":extra})))
        self.assertEqual(aggregate(m,n,rows)["second_trial_private_scope"][MODES[0]]["vs"]["root_scope"],{"single_function":9})
        with self.assertRaises(ValueError):
            aggregate(m,n,rows[:-1])


if __name__ == "__main__":
    raise SystemExit(main())
