"""Read-only census of surviving extra input variables. No semantic-deadness claim."""
import argparse
import json
import re
import subprocess
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

MODES = ("affected_no_optimization", "both_no_optimization")
STAGES = ("vs", "fs")
CATEGORIES = {"declaration_only", "direct_load_only", "pointer_access", "other_use", "unknown"}
MAX_BINARY = 4 * 1024 * 1024
MAX_TEXT = 24 * 1024 * 1024
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|;.*$|[^\s;"]+')
ID = re.compile(r"%[1-9][0-9]*\Z")
PASS = "OBSERVED_TERRAIN_PRELOAD_SHADER_CLEANUP_INPUT_USE"
RECEIPT = "terrain-preload-shader-cleanup-maps-actual-47058402342.json"
RECEIPT_SHA = "635a454bab7d0120cf33023f128f1eceb45ed7ad"


def parse(text):
    if len(text) > MAX_TEXT:
        raise ValueError("disassembly_size")
    instructions = []
    for line in text.splitlines():
        parts = TOKEN.findall(line)
        if parts and parts[-1].startswith(";"):
            parts.pop()
        if not parts:
            continue
        # Reject any skipped malformed text instead of claiming absence of uses.
        if "".join(parts) != re.sub(r"\s+", "", line.split(";", 1)[0]):
            # Names and quoted strings may contain whitespace or semicolons.
            # Check exact coverage using matched spans rather than splitting strings.
            pos = 0
            for m in TOKEN.finditer(line):
                if line[pos:m.start()].strip():
                    raise ValueError("disassembly_token")
                pos = m.end()
            if line[pos:].strip():
                raise ValueError("disassembly_token")
        result = None
        if len(parts) >= 3 and parts[1] == "=":
            result, parts = parts[0], parts[2:]
            if not ID.fullmatch(result):
                raise ValueError("disassembly_id")
        if not parts[0].startswith("Op"):
            raise ValueError("disassembly_opcode")
        instructions.append((result, parts[0], tuple(parts[1:])))
    return instructions


def classify(instructions, location, stage):
    entries = [a for _, op, a in instructions if op == "OpEntryPoint"]
    model, name = {"vs": ("Vertex", '"gt_vs_main"'),
                   "fs": ("Fragment", '"gt_fs_main"')}[stage]
    if len(entries) != 1 or len(entries[0]) < 3 or entries[0][0] != model or entries[0][2] != name:
        return "unknown"
    targets = []
    for _, op, a in instructions:
        if op == "OpDecorate" and len(a) == 3 and a[1:] == ("Location", str(location)):
            targets.append(a[0])
    candidates = []
    for target in targets:
        if not ID.fullmatch(target):
            return "unknown"
        defs = [(op, a) for result, op, a in instructions if result == target]
        if len(defs) != 1:
            return "unknown"
        op, a = defs[0]
        if op == "OpVariable" and len(a) >= 2 and a[1] == "Input":
            candidates.append(target)
    if len(candidates) != 1:
        return "unknown"
    target = candidates[0]
    if entries[0][3:].count(target) != 1:
        return "unknown"
    # A variable-level location must be unique and direct. Do not infer
    # mappings for group/member decorations or ambiguous inputs.
    locs = [a for _, op, a in instructions if op == "OpDecorate"
            and len(a) >= 2 and a[:2] == (target, "Location")]
    if len(locs) != 1:
        return "unknown"
    uses = set()
    for _, op, a in instructions:
        positions = [i for i, operand in enumerate(a) if operand == target]
        if not positions:
            continue
        if op in ("OpName", "OpDecorate", "OpDecorateString", "OpDecorateStringGOOGLE") and positions == [0]:
            continue
        if op == "OpEntryPoint" and len(positions) == 1 and positions[0] >= 3:
            continue
        if op == "OpLoad" and positions == [1]:
            uses.add("direct_load_only")
        elif op in ("OpAccessChain", "OpInBoundsAccessChain", "OpPtrAccessChain",
                    "OpInBoundsPtrAccessChain") and positions == [1]:
            uses.add("pointer_access")
        else:
            uses.add("other_use")
    if "other_use" in uses:
        return "other_use"
    if "pointer_access" in uses:
        return "pointer_access"
    return "direct_load_only" if uses else "declaration_only"


def disassemble(path):
    if not 20 <= path.stat().st_size <= MAX_BINARY:
        raise ValueError("binary_size")
    result = subprocess.run(["spirv-dis", "--raw-id", "--no-header", str(path)],
                            capture_output=True, timeout=30, check=False)
    if result.returncode or len(result.stdout) > MAX_TEXT:
        raise ValueError("disassembly_failed")
    return parse(result.stdout.decode("utf-8", errors="strict"))


def census(ri, folder, refs):
    result = {}
    for stage, ref in zip(STAGES, (refs[2], refs[1]), strict=True):
        path = folder / (stage + "-cleanup.spv")
        actual = ri.w.interface(ri.w.read_reflection(path), "inputs")
        expected = ri.w.interface(ref, "inputs")
        if not all(actual.get(k) == v for k, v in expected.items()):
            raise ValueError("input_subset")
        extra = actual.keys() - expected.keys()
        counts = Counter()
        if extra:
            try:
                instructions = disassemble(path)
                for location in extra:
                    counts[classify(instructions, location, stage)] += 1
            except Exception:
                counts = Counter({"unknown": len(extra)})
        result[stage] = dict(counts)
    return result


def summarize(records):
    counts = {mode: {stage: Counter() for stage in STAGES} for mode in MODES}
    observations = Counter()
    for mode, data in records:
        if mode not in MODES or set(data) != set(STAGES):
            raise ValueError("input_use_shape")
        observations[mode] += 1
        for stage, row in data.items():
            if any(k not in CATEGORIES or type(v) is not int or v <= 0 for k, v in row.items()):
                raise ValueError("input_use_category")
            counts[mode][stage].update(row)
    for mode in MODES:
        if observations[mode] != 3 or sum(counts[mode]["vs"].values()) != 3 or sum(counts[mode]["fs"].values()) != 1:
            raise ValueError("input_use_population")
    return {mode: {stage: dict(row) for stage, row in stages.items()} for mode, stages in counts.items()}


def retained(cm, cp, ri):
    plan, _ = cm.retained(cp, ri)
    h = ri.seq.d.c.pinned_json(ri.seq.a.ROOT / RECEIPT, RECEIPT_SHA)
    q = h["observed"]
    ri.need(h["run"] == 47058402342 and h["job"] == 144087492641 and h["conclusion"] == "success"
            and h["new_controls_passed"] == 13 and q["status"] == cm.PASS
            and q["retained_interface_strict_pair_passes"] == q["counterfactuals_admitted"] == 0
            and q["source_unchanged"] is q["private_scratch_removed"] is True
            and all(q["cleanup_pair_subset"][m] == {"exact_subset": 3, "missing_locations": 0,
                                                   "type_or_array_drift": 0} for m in MODES))
    return plan, q


def compare(cm, cp, ri, args, q):
    _, prior = retained(cm, cp, ri)
    original = cm.observe
    records = []

    def monitored(cleanup, ri, original_phase, diagnose, folder, layouts, refs):
        trial, result, cause, audit = original(cleanup, ri, original_phase, diagnose, folder, layouts, refs)
        if trial == "reflection_or_contract_failed" and cause == "pair_interface" and audit is not None:
            records.append((folder.name.removeprefix("retained-interface-"), census(ri, folder, refs)))
        return trial, result, cause, audit

    with patch.object(cm, "observe", side_effect=monitored):
        cm.compare(cp, ri, args, q)
    ri.need(all(q[k] == prior[k] for k in ("cleanup_map_observations", "cleanup_map_sides",
                                           "cleanup_pair_subset", "cleanup_phase_first_failures")))
    counts = summarize(records)
    q.update(cleanup_extra_input_use=counts, extra_input_semantic_deadness_proven=False,
             input_removal_attempted=False, status=PASS, phase="complete", diagnostic_complete=True)


def main():
    from tools.gt_terrain_preload_shaders import cleanup_maps as cm, cleanup_phase as cp, retained_interface as ri
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    q = dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_INPUT_USE", phase="retained",
             diagnostic_complete=False, actual_export=False, strict_acceptance_changed=False,
             original_terrain_links_loaded=False, full_dependency_closure_proven=False,
             shader_program_parity_proven=False, shaderlab_installed=False, private_output_published=False,
             production_integration=False, unity=False, device=False, XAPK=False,
             extra_input_semantic_deadness_proven=False, input_removal_attempted=False)
    try:
        compare(cm, cp, ri, args, q)
    except Exception:
        q.update(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CLEANUP_INPUT_USE",
                 diagnostic_complete=False, failure_category="cleanup_input_use_contract_unproven")
    args.report.write_text(json.dumps(q, sort_keys=True, indent=2) + "\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CLEANUP_INPUT_USE " + json.dumps(q, sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2


class Controls(unittest.TestCase):
    base = '''OpEntryPoint Vertex %1 "gt_vs_main" %3
OpName %3 "a name with %30 ; punctuation"
OpDecorate %3 Location 7
%3 = OpVariable %2 Input
'''

    def check(self, extra="", location=7, stage="vs"):
        return classify(parse(self.base + extra), location, stage)

    def test_declaration_only(self):
        self.assertEqual(self.check(), "declaration_only")

    def test_direct_load(self):
        self.assertEqual(self.check("%4 = OpLoad %5 %3\n"), "direct_load_only")

    def test_access_chain(self):
        self.assertEqual(self.check("%4 = OpAccessChain %5 %3 %6\n"), "pointer_access")

    def test_other_use(self):
        self.assertEqual(self.check("%4 = OpCopyObject %5 %3\n"), "other_use")

    def test_other_use_precedence(self):
        self.assertEqual(self.check("%4 = OpLoad %5 %3\n%6 = OpCopyObject %5 %3\n"), "other_use")

    def test_exact_token(self):
        self.assertEqual(self.check("%4 = OpLoad %5 %30\n"), "declaration_only")

    def test_missing_location(self):
        self.assertEqual(self.check(location=8), "unknown")

    def test_wrong_stage(self):
        self.assertEqual(self.check(stage="fs"), "unknown")

    def test_duplicate_location(self):
        self.assertEqual(self.check("OpDecorate %3 Location 8\n"), "unknown")

    def test_output_same_location(self):
        self.assertEqual(self.check("OpDecorate %8 Location 7\n%8 = OpVariable %2 Output\n"), "declaration_only")

    def test_group_reference(self):
        self.assertEqual(self.check("OpGroupDecorate %8 %3\n"), "other_use")

    def test_summary_population(self):
        rows = [{"vs": {"direct_load_only": 2}, "fs": {}}, {"vs": {"unknown": 1}, "fs": {}},
                {"vs": {}, "fs": {"declaration_only": 1}}]
        result = summarize([(mode, row) for mode in MODES for row in rows])
        self.assertEqual(result[MODES[0]]["vs"], {"direct_load_only": 2, "unknown": 1})
        with self.assertRaises(ValueError):
            summarize([(MODES[0], rows[0])])


if __name__ == "__main__":
    raise SystemExit(main())
