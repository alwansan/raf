"""Inspect second-trial consumers and conditionally try official vector simplification.
No manual input removal or admission; source and prior strict gates remain unchanged.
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
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_SECOND_VECTOR_CLI"
RECEIPT = "terrain-preload-shader-private-scope-maps-actual-47076818553.json"
RECEIPT_SHA = "07df3510af561fae02fb2c13afea31372b9ff2fc"
FLAGS = ("--preserve-bindings", "--simplify-instructions", "--vector-dce",
         "--eliminate-dead-inserts", "--eliminate-dead-code-aggressive",
         "--remove-unused-interface-variables")


def need(ok):
    if not ok:
        raise ValueError("second_vector_contract")


def eligible(rows):
    # Only try vector cleanup on an observed vector/composite consumer route.
    return bool(rows) and all(loads > 0 and counts and
         set(counts) <= {"composite_or_copy", "arithmetic_or_logic", "local_store"}
         for loads,counts,_ in rows) and any("composite_or_copy" in counts for _,counts,_ in rows)


def supported():
    try:
        q = subprocess.run(["spirv-opt","--help"],capture_output=True,timeout=15,check=False)
        return q.returncode == 0 and all(f.encode() in q.stdout for f in FLAGS)
    except Exception:
        return False


def trial(p,ri,folder,layouts,refs,stage,diagnose,have_tools=supported):
    if not have_tools():
        return "tool_unavailable",None
    paths = [folder/(s+".spv") for s in STAGES]
    hashes = [p.digest(f) for f in paths]
    try:
        with tempfile.TemporaryDirectory(prefix="vector-",dir=folder) as t:
            dst = Path(t)/"candidate.spv"
            i = STAGES.index(stage)
            candidates = list(paths)
            try:
                ri.d.run_tool(["spirv-opt","--target-env=vulkan1.1",*FLAGS,str(paths[i]),"-o",str(dst)])
                p.digest(dst)
            except Exception:
                return "optimization_failed",None
            candidates[i] = dst
            try:
                for f in candidates:
                    ri.d.run_tool(["spirv-val","--target-env","vulkan1.1",str(f)])
            except Exception:
                return "validation_failed",None
            try:
                reflected = [ri.w.read_reflection(f) for f in candidates]
            except Exception:
                return "reflection_failed",None
            try:
                need(ri.strict_pair(reflected,layouts,*refs)["entrypoints"] == 2)
            except Exception:
                try:
                    cause = diagnose(reflected,layouts,refs,ri.w.offsets,ri.rr.exact_register_map,ri.w.compare_interfaces)
                except Exception:
                    cause = "unknown"
                return "strict_pair_failed",cause if cause in p.CAUSES else "unknown"
            return "strict_pair_pass",None
    finally:
        need(hashes == [p.digest(f) for f in paths])


def observe(z,x,k,u,lc,m,p,ri,original,old_trial,folder,layouts,refs,stage,diagnose,delta,scratch):
    before = z.maps(ri, *(ri.w.read_reflection(folder/(s+".spv")) for s in STAGES))
    expected = ri.w.interface(refs[2 if stage=="vs" else 1],"inputs")
    i = 0 if stage=="vs" else 2
    extras = before[i].keys() - expected.keys()
    need(1 <= len(extras) <= 3)
    disassemble = u.disassemble
    seen = []
    def traced(path):
        instructions = disassemble(path)
        if path.name=="candidate.spv" and path.parent.parent==folder:
            need(z.storage_counts(instructions)["Private"]==0)
            rows = [lc.analyze(u,instructions,loc,stage) for loc in extras]
            copied = None
            if eligible(rows):
                copied = scratch
                copied.mkdir()
                for s in STAGES:
                    f = path if s==stage else folder/(s+".spv")
                    out = copied/(s+".spv")
                    h = p.digest(f)
                    shutil.copyfile(f,out)
                    need(h == p.digest(out) == p.digest(f))
            seen.append((rows,copied))
        return instructions
    with patch.object(u,"disassemble",side_effect=traced):
        outcome,row = original(x,k,u,lc,m,p,ri,old_trial,folder,layouts,refs,stage,diagnose,delta)
    need(outcome==("strict_pair_failed","pair_interface") and len(seen)==1
         and all(v["unchanged"] for v in row["audit"]["sides"].values()))
    rows,copied = seen[0]
    need(len(rows)==len(extras))
    return outcome,row,rows,copied


def retained(z,x,k,n,m,p,lc,u,cm,cp,ri):
    z.retained(x,k,n,m,p,lc,u,cm,cp,ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT/RECEIPT,RECEIPT_SHA)
    q = h["observed"]
    need(h["run"]==47076818553 and h["job"]==144150089401 and h["conclusion"]=="success"
         and h["code_and_receipt_pins"]==207 and h["retained_controls_passed"]==380
         and h["new_controls_passed"]==9 and q["status"]==z.PASS
         and q["diagnostic_complete"] is q["source_unchanged"] is q["private_scratch_removed"]
             is q["second_trial_scratch_removed"] is q["prior_private_to_local_reproduced"] is True
         and q["counterfactuals_admitted"]==q["private_to_local_trials"]["distinct_cpu_pair_passes"]==0
         and q["strict_acceptance_changed"] is False)
    for mode in MODES:
        for stage,roots,extra,private,fn_before,fn_after,alias in (
                ("vs",9,3,15,77,75,1),("fs",4,1,5,23,20,2)):
            need(q["second_trial_private_scope"][mode][stage]==dict(
                 root_scope={"single_function":roots},roots_with_feature={"load":roots,"store":roots,"pointer_alias":alias},
                 surviving_extra_input_use={"direct_load_only":extra},
                 variable_counts_before={"Private":private,"Function":fn_before},
                 variable_counts_after={"Private":0,"Function":fn_after}))
        for side,count in zip(m.SIDES,(3,0,1,0),strict=True):
            need(q["second_trial_maps"]["post_promotion_map_sides"][mode][side]==dict(
                unchanged_observations=3,extra_before=count,extra_after=count,retained_extra=count,
                removed_extra=0,new_extra=0,missing_expected=0,expected_type_array_drift=0))
    return q


def compare(z,x,k,n,m,p,lc,u,cm,cp,ri,args,q):
    prior = retained(z,x,k,n,m,p,lc,u,cm,cp,ri)
    original, aggregate = z.observe,z.aggregate
    pending, records = [], []
    with tempfile.TemporaryDirectory(prefix="gt-second-vector-") as scratch:
        def monitored(x,k,u,lc,m,p,ri,old_trial,folder,layouts,refs,stage,diagnose,delta):
            outcome,row,rows,copied = observe(z,x,k,u,lc,m,p,ri,original,old_trial,folder,layouts,refs,stage,
                                              diagnose,delta,Path(scratch)/str(len(pending)))
            pending.append((stage,rows,copied,layouts,refs,diagnose))
            return outcome,row
        def grouped(m,n,old_records):
            result = aggregate(m,n,old_records)
            need(len(old_records)==len(pending)==6 and not records)
            for (key,mode,stage,_),(s,rows,copied,layouts,refs,diagnose) in zip(old_records,pending,strict=True):
                need(stage==s)
                records.append((key,mode,stage,rows,copied,layouts,refs,diagnose))
            return result
        with patch.object(z,"observe",side_effect=monitored),patch.object(z,"aggregate",side_effect=grouped):
            z.compare(x,k,n,m,p,lc,u,cm,cp,ri,args,q)
        need(q==prior and len(records)==6)
        consumers = []
        trials = []
        eligible_count = 0
        for key,mode,stage,rows,copied,layouts,refs,diagnose in records:
            consumers.append((mode,{s:rows if s==stage else [] for s in STAGES}))
            need((copied is not None)==eligible(rows))
            eligible_count += int(copied is not None)
            result,cause = ("not_eligible",None) if copied is None else trial(p,ri,copied,layouts,refs,stage,diagnose)
            trials.append((key,mode,stage,result,cause))
        consumer_summary = lc.summarize(consumers)
        trial_summary = p.summarize(trials)
    need(not Path(scratch).exists())
    q.update(second_trial_load_consumers=consumer_summary,vector_trial_eligible=eligible_count,
             vector_trials={k.removeprefix("local_promotion_"):v for k,v in trial_summary.items()},
             prior_private_scope_reproduced=True,vector_trial_scratch_removed=True,
             vector_counterfactual_only=True,status=PASS,diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import private_scope_maps as z, post_promotion_private as x
    from tools.gt_terrain_preload_shaders import post_promotion_composite as k,post_promotion_use as n
    from tools.gt_terrain_preload_shaders import post_promotion_maps as m,cleanup_local_promotion as p
    from tools.gt_terrain_preload_shaders import cleanup_load_consumers as lc,cleanup_input_use as u
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm,cleanup_phase as cp,retained_interface as ri
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    q=m.initial()
    try:
        compare(z,x,k,n,m,p,lc,u,cm,cp,ri,args,q)
    except Exception:
        q=m.initial()
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_SECOND_VECTOR_CLI",
                 failure_category="second_vector_contract_unproven")
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_SECOND_VECTOR_CLI "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    def test_eligible(self):
        self.assertTrue(eligible([(1,{"composite_or_copy":1},"composite_or_copy")]))
        self.assertTrue(eligible([(1,{"local_store":1},"local_store"),(1,{"composite_or_copy":1},"composite_or_copy")]))
    def test_ineligible(self):
        self.assertFalse(eligible([]))
        self.assertFalse(eligible([(1,{"local_store":1},"local_store")]))
        self.assertFalse(eligible([(1,{"composite_or_copy":1,"output_store":1},"mixed")]))
    def test_observer_passes_original_trial(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            for s in STAGES:
                (folder/(s+".spv")).write_bytes(b"original"*4)
            original_trial=object()
            z=SimpleNamespace(maps=lambda *a:({0:"a",1:"b"},{},{},{}),
                              storage_counts=lambda a:{"Private":0,"Function":1})
            ri=SimpleNamespace(w=SimpleNamespace(read_reflection=lambda f:{},interface=lambda a,b:a))
            u=SimpleNamespace(disassemble=lambda f:[])
            lc=SimpleNamespace(analyze=lambda *a:(1,{"local_store":1},"local_store"))
            def original(x,k,u,lc,m,p,ri,passed,folder,layouts,refs,stage,diagnose,delta):
                self.assertIs(passed,original_trial)
                path=folder/"temporary"/"candidate.spv"
                u.disassemble(path)
                return ("strict_pair_failed","pair_interface"),{"audit":{"sides":{"mesh_inputs":{"unchanged":True}}}}
            result,row,rows,copied=observe(z,SimpleNamespace(second_trial=object()),None,u,lc,None,None,ri,
                original,original_trial,folder,[],({},{},{0:"a"}),"vs",None,None,folder/"scratch")
            self.assertEqual(result,("strict_pair_failed","pair_interface"))
            self.assertEqual(rows,[(1,{"local_store":1},"local_store")])
            self.assertIsNone(copied)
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
                self.assertEqual(data,[b"original"*4,b"candidate"*4])
                if fail=="strict":
                    raise ValueError("private")
                return {"entrypoints":2}
            ri=SimpleNamespace(d=SimpleNamespace(run_tool=run),
                w=SimpleNamespace(read_reflection=lambda f:f.read_bytes(),offsets=None,compare_interfaces=None),
                rr=SimpleNamespace(exact_register_map=None),strict_pair=strict)
            result=trial(p,ri,folder,[],(),"fs",lambda *a:"pair_interface",lambda:tools)
            self.assertEqual(sorted(x.name for x in folder.iterdir()),["fs.spv","vs.spv"])
            self.assertTrue(all(x.read_bytes()==b"original"*4 for x in folder.iterdir()))
            return result,calls
    def test_trial(self):
        result,calls=self.fake()
        self.assertEqual(result,("strict_pair_pass",None))
        self.assertEqual([x[0] for x in calls],["spirv-opt","spirv-val","spirv-val"])
        self.assertEqual(tuple(calls[0][2:-3]),FLAGS)
        self.assertTrue(all(x[:3] == ["spirv-val","--target-env","vulkan1.1"] and len(x)==4 for x in calls[1:]))
    def test_unsupported(self):
        self.assertEqual(self.fake(tools=False),(("tool_unavailable",None),[]))
    def test_optimization_failure(self):
        self.assertEqual(self.fake("opt")[0],("optimization_failed",None))
    def test_validation_failure(self):
        self.assertEqual(self.fake("val")[0],("validation_failed",None))
    def test_strict_failure(self):
        self.assertEqual(self.fake("strict")[0],("strict_pair_failed","pair_interface"))


if __name__=="__main__":
    raise SystemExit(main())
