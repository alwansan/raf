"""Read-only census of immediate consumers of the extra input loads.
No semantic dependence/deadness claim; no modifications to binaries.
"""
import argparse
import json
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
KINDS = {"unused", "local_store", "output_store", "nonlocal_store",
         "composite_or_copy", "arithmetic_or_logic", "call_or_control", "unknown"}
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_CLEANUP_LOAD_CONSUMERS"
RECEIPT = "terrain-preload-shader-cleanup-input-use-actual-47059945576.json"
RECEIPT_SHA = "e873a2f248195608ebf0ca5e47a17dfae99a87af"
META = {"OpName", "OpDecorate", "OpDecorateString", "OpDecorateStringGOOGLE"}
CHAINS = {"OpAccessChain", "OpInBoundsAccessChain", "OpPtrAccessChain", "OpInBoundsPtrAccessChain"}
COMPOSITE = {"OpCompositeConstruct", "OpCompositeExtract", "OpCompositeInsert",
             "OpVectorShuffle", "OpVectorExtractDynamic", "OpVectorInsertDynamic", "OpCopyObject"}
CALC = {"OpFAdd", "OpFSub", "OpFMul", "OpFDiv", "OpFNegate", "OpIAdd", "OpISub", "OpIMul",
        "OpSDiv", "OpUDiv", "OpSNegate", "OpFRem", "OpFMod", "OpSRem", "OpSMod", "OpUMod",
        "OpDot", "OpVectorTimesScalar", "OpMatrixTimesScalar", "OpVectorTimesMatrix",
        "OpMatrixTimesVector", "OpMatrixTimesMatrix", "OpOuterProduct", "OpTranspose",
        "OpBitcast", "OpConvertFToU", "OpConvertFToS", "OpConvertSToF", "OpConvertUToF",
        "OpFConvert", "OpSConvert", "OpUConvert", "OpBitwiseAnd", "OpBitwiseOr", "OpBitwiseXor",
        "OpShiftRightLogical", "OpShiftRightArithmetic", "OpShiftLeftLogical",
        "OpLogicalAnd", "OpLogicalOr", "OpLogicalNot", "OpLogicalEqual", "OpLogicalNotEqual"}
CONTROL = {"OpFunctionCall", "OpReturnValue", "OpBranchConditional", "OpSwitch", "OpPhi", "OpSelect"}


def index(instructions):
    definitions = {}
    users = defaultdict(list)
    for result, op, args in instructions:
        if result is not None:
            if result in definitions:
                raise ValueError("duplicate_definition")
            definitions[result] = (op, args)
        for operand in set(args):
            if operand.startswith("%"):
                users[operand].append((result, op, args))
    return definitions, users


def pointer_storage(pointer, defs):
    seen = set()
    while pointer not in seen and len(seen) < 64:
        seen.add(pointer)
        op, args = defs.get(pointer, ("", ()))
        if op == "OpVariable" and len(args) >= 2:
            return args[1]
        if op in CHAINS | {"OpCopyObject"} and len(args) >= 2:
            pointer = args[1]
            continue
        break
    return None


def consumer(value, op, args, defs):
    positions = [i for i, operand in enumerate(args) if operand == value]
    if op == "OpStore" and positions == [1] and len(args) >= 2:
        storage = pointer_storage(args[0], defs)
        if storage == "Function":
            return "local_store"
        if storage == "Output":
            return "output_store"
        return "nonlocal_store" if storage is not None else "unknown"
    if op in COMPOSITE:
        return "composite_or_copy"
    if op in CALC:
        return "arithmetic_or_logic"
    if op in CONTROL:
        return "call_or_control"
    return "unknown"


def analyze(u, instructions, location, stage):
    if u.classify(instructions, location, stage) != "direct_load_only":
        raise ValueError("input_load_contract")
    defs, users = index(instructions)
    candidates = [a[0] for _, op, a in instructions if op == "OpDecorate"
                  and len(a) == 3 and a[1:] == ("Location", str(location))
                  and defs.get(a[0], ("", ()))[0] == "OpVariable"
                  and len(defs[a[0]][1]) >= 2 and defs[a[0]][1][1] == "Input"]
    if len(candidates) != 1:
        raise ValueError("input_location")
    variable = candidates[0]
    loads = [result for result, op, args in users[variable]
             if op == "OpLoad" and len(args) >= 2 and args[1] == variable]
    if not loads or any(x is None or x not in defs for x in loads):
        raise ValueError("input_load_ids")
    counts = Counter()
    for value in loads:
        actual = [(op, args) for _, op, args in users[value]
                  if not (op in META and args.count(value) == 1 and args[0] == value)]
        if not actual:
            counts["unused"] += 1
        else:
            for op, args in actual:
                counts[consumer(value, op, args, defs)] += 1
    pattern = next(iter(counts)) if len(counts) == 1 else "mixed"
    return len(loads), dict(counts), pattern


def census(u, ri, folder, refs):
    rows = {}
    for stage, ref in zip(STAGES, (refs[2], refs[1]), strict=True):
        path = folder / (stage + "-cleanup.spv")
        actual = ri.w.interface(ri.w.read_reflection(path), "inputs")
        expected = ri.w.interface(ref, "inputs")
        if not all(actual.get(k) == v for k, v in expected.items()):
            raise ValueError("input_subset")
        extra = actual.keys() - expected.keys()
        rows[stage] = []
        if extra:
            instructions = u.disassemble(path)
            for loc in extra:
                rows[stage].append(analyze(u, instructions, loc, stage))
    return rows


def summarize(records):
    out = {m: {s: {"inputs": 0, "loads": 0, "consumer_counts": Counter(),
                    "input_patterns": Counter()} for s in STAGES} for m in MODES}
    observations = Counter()
    for mode, data in records:
        if mode not in MODES or set(data) != set(STAGES):
            raise ValueError("consumer_shape")
        observations[mode] += 1
        for stage, rows in data.items():
            for loads, counts, pattern in rows:
                if (type(loads) is not int or loads < 1 or not counts
                    or any(k not in KINDS or type(v) is not int or v < 1 for k, v in counts.items())
                    or sum(counts.values()) < loads
                    or pattern != (next(iter(counts)) if len(counts) == 1 else "mixed")):
                    raise ValueError("consumer_counts")
                row = out[mode][stage]
                row["inputs"] += 1
                row["loads"] += loads
                row["consumer_counts"].update(counts)
                row["input_patterns"][pattern] += 1
    for mode in MODES:
        if observations[mode] != 3 or out[mode]["vs"]["inputs"] != 3 or out[mode]["fs"]["inputs"] != 1:
            raise ValueError("consumer_population")
    return out


def retained(u, cm, cp, ri):
    plan, _ = u.retained(cm, cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    ri.need(h["run"] == 47059945576 and h["job"] == 144092637264 and h["conclusion"] == "success"
            and h["new_controls_passed"] == 12 and q["status"] == u.PASS
            and q["source_unchanged"] is q["private_scratch_removed"] is True
            and q["retained_interface_strict_pair_passes"] == q["counterfactuals_admitted"] == 0
            and q["input_removal_attempted"] is q["extra_input_semantic_deadness_proven"] is False
            and all(q["cleanup_extra_input_use"][m] == {"vs": {"direct_load_only": 3},
                                                       "fs": {"direct_load_only": 1}} for m in MODES))
    return plan, q


def compare(u, cm, cp, ri, args, q):
    _, prior = retained(u, cm, cp, ri)
    original = u.census
    records = []

    def monitored(ri, folder, refs):
        result = original(ri, folder, refs)
        records.append((folder.name.removeprefix("retained-interface-"), census(u, ri, folder, refs)))
        return result

    with patch.object(u, "census", side_effect=monitored):
        u.compare(cm, cp, ri, args, q)
    ri.need(all(q[k] == prior[k] for k in ("cleanup_map_observations", "cleanup_map_sides",
                "cleanup_pair_subset", "cleanup_phase_first_failures", "cleanup_extra_input_use")))
    q.update(cleanup_load_consumers=summarize(records), output_dependence_proven=False,
             extra_input_semantic_deadness_proven=False, input_removal_attempted=False,
             status=PASS, phase="complete", diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import cleanup_input_use as u, cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_LOAD_CONSUMERS", phase="retained",
             diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
             original_terrain_links_loaded=False, full_dependency_closure_proven=False,
             shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
             production_integration=False, unity=False, device=False, XAPK=False,
             extra_input_semantic_deadness_proven=False, input_removal_attempted=False,
             output_dependence_proven=False)
    try:
        compare(u, cm, cp, ri, args, q)
    except Exception:
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_LOAD_CONSUMERS",
                 diagnostic_complete=False, failure_category="cleanup_load_consumer_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CLEANUP_LOAD_CONSUMERS " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    base = '''OpEntryPoint Vertex %1 "gt_vs_main" %3
OpDecorate %3 Location 7
%3 = OpVariable %2 Input
%4 = OpLoad %5 %3
'''
    def check(self, text=""):
        from tools.gt_terrain_preload_shaders import cleanup_input_use as u
        return analyze(u, u.parse(self.base + text), 7, "vs")

    def test_unused(self):
        self.assertEqual(self.check(), (1, {"unused": 1}, "unused"))

    def test_metadata(self):
        self.assertEqual(self.check('OpName %4 "private"\n'), (1, {"unused": 1}, "unused"))

    def test_local_store(self):
        self.assertEqual(self.check("%7 = OpVariable %8 Function\nOpStore %7 %4\n"),
                         (1, {"local_store": 1}, "local_store"))

    def test_local_chain(self):
        self.assertEqual(self.check("%7 = OpVariable %8 Function\n%9 = OpAccessChain %8 %7 %10\nOpStore %9 %4\n"),
                         (1, {"local_store": 1}, "local_store"))

    def test_output_store(self):
        self.assertEqual(self.check("%7 = OpVariable %8 Output\nOpStore %7 %4\n"),
                         (1, {"output_store": 1}, "output_store"))

    def test_nonlocal_store(self):
        self.assertEqual(self.check("%7 = OpVariable %8 Private\nOpStore %7 %4\n"),
                         (1, {"nonlocal_store": 1}, "nonlocal_store"))

    def test_unknown_pointer(self):
        self.assertEqual(self.check("OpStore %7 %4\n"), (1, {"unknown": 1}, "unknown"))

    def test_composite(self):
        self.assertEqual(self.check("%7 = OpCompositeConstruct %8 %4 %4\n"),
                         (1, {"composite_or_copy": 1}, "composite_or_copy"))

    def test_arithmetic(self):
        self.assertEqual(self.check("%7 = OpFAdd %8 %4 %4\n"),
                         (1, {"arithmetic_or_logic": 1}, "arithmetic_or_logic"))

    def test_call(self):
        self.assertEqual(self.check("%7 = OpFunctionCall %8 %9 %4\n"),
                         (1, {"call_or_control": 1}, "call_or_control"))

    def test_mixed(self):
        self.assertEqual(self.check("%7 = OpFAdd %8 %4 %4\nOpReturnValue %4\n"),
                         (1, {"arithmetic_or_logic": 1, "call_or_control": 1}, "mixed"))

    def test_multiple_loads(self):
        self.assertEqual(self.check("%7 = OpLoad %5 %3\nOpReturnValue %7\n"),
                         (2, {"unused": 1, "call_or_control": 1}, "mixed"))

    def test_unknown_opcode(self):
        self.assertEqual(self.check("%7 = OpExtInst %8 %9 1 %4\n"),
                         (1, {"unknown": 1}, "unknown"))

    def test_summary_population(self):
        row = (1, {"local_store": 1}, "local_store")
        data = [{"vs": [row, row], "fs": []}, {"vs": [row], "fs": []}, {"vs": [], "fs": [row]}]
        result = summarize([(m, d) for m in MODES for d in data])
        self.assertEqual(result[MODES[0]]["vs"]["consumer_counts"], {"local_store": 3})
        with self.assertRaises(ValueError):
            summarize([(MODES[0], data[0])])


if __name__ == "__main__":
    raise SystemExit(main())
