"""Source-free calibration of bounded, same-function Private reaching definitions.

A positive result is an exact typed whole-root lane on a chain of unique,
unconditional predecessors only. No original shader, historic analyzer edit,
cross-function inference, alias guessing, or runtime/final-output claim.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions, require

HEADER = """OpCapability Shader
OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %100 "main"
OpExecutionMode %100 LocalSize 1 1 1
%1 = OpTypeVoid
%2 = OpTypeFunction %1
%3 = OpTypeFloat 32
%4 = OpTypeVector %3 4
%5 = OpTypePointer Private %3
%6 = OpTypePointer Private %4
%7 = OpTypeBool
%8 = OpConstantTrue %7
%9 = OpConstant %3 1
%10 = OpConstant %3 2
%11 = OpConstantComposite %4 %9 %10 %9 %10
%12 = OpConstantComposite %4 %10 %9 %10 %9
%13 = OpTypeInt 32 0
%14 = OpConstant %13 0
%15 = OpTypePointer Function %3
%20 = OpVariable %5 Private
%21 = OpVariable %5 Private
%22 = OpVariable %6 Private
%23 = OpVariable %5 Private %9
"""
MAX_HOPS = 4


def classify(rows, load_id):
    """Return a new cross-block edge only in the explicitly calibrated domain.

    Caller must first validate the actual SPIR-V binary. This function is not
    a substitute for validation and deliberately rejects many valid modules.
    """
    types = {}
    variables = {}
    values = {}
    functions = {}
    owner = block = None
    for op, a in rows:
        if op in (22, 23, 32):
            require(len(a) >= 2 and a[0] not in types, "type_index")
            types[a[0]] = (op, tuple(a[1:]))
        if op == 59:
            require(len(a) in (3, 4) and a[1] not in variables, "variable_index")
            variables[a[1]] = (a[0], a[2])
        if op in (41, 42, 43, 44, 46, 57, 59, 61, 65, 66, 83, 129):
            require(len(a) >= 2 and a[1] not in values, "value_index")
            values[a[1]] = a[0]
        if op == 54:
            require(owner is None and len(a) == 4 and a[1] not in functions, "function")
            owner = a[1]
            functions[owner] = {}
        elif op == 56:
            require(owner is not None and block is not None, "function_end")
            owner = block = None
        elif op == 248:
            require(owner is not None and len(a) == 1 and a[0] not in functions[owner], "label")
            block = a[0]
            functions[owner][block] = []
        elif owner is not None and block is not None:
            functions[owner][block].append((op, tuple(a)))
    require(owner is None, "unterminated_function")
    matches = [(bs, b, i, a) for bs in functions.values() for b, body in bs.items()
               for i, (op, a) in enumerate(body) if op == 61 and len(a) >= 2 and a[1] == load_id]
    require(len(matches) == 1, "load_identity")
    bs, label, at, load = matches[0]

    def reject(reason, hops=0):
        return dict(decision=reason, hops=hops, lanes=[])

    def width(t):
        if types.get(t) == (22, (32,)):
            return 1
        v = types.get(t)
        if v and v[0] == 23 and len(v[1]) == 2 and types.get(v[1][0]) == (22, (32,)) and v[1][1] in (2, 3, 4):
            return v[1][1]
        return 0

    def pointee(root):
        v = variables.get(root)
        if not v:
            return None
        p = types.get(v[0])
        if p and p[0] == 32 and len(p[1]) == 2 and p[1][0] == v[1]:
            return p[1][1]
        return None

    if len(load) != 3:
        return reject("unsupported_target")
    t, _, root = load
    if variables.get(root, (None, None))[1] != 6 or pointee(root) != t or not width(t):
        return reject("unsupported_target")

    # Construct only the graph for the function containing the load.
    # Do not follow callers or infer a store from a Private initializer.
    require(0 < len(bs) <= 64, "block_bound")
    pred = {b: set() for b in bs}
    succ = {}
    for b, body in bs.items():
        require(bool(body), "empty_block")
        op, a = body[-1]
        if op == 249 and len(a) == 1:
            targets = set(a)
        elif op == 250 and len(a) in (3, 5):
            targets = set(a[1:3])
        elif op in (253, 254, 255) and len(a) == (1 if op == 254 else 0):
            targets = set()
        else:
            return reject("unsupported_cfg")
        require(targets <= bs.keys(), "branch_target")
        succ[b] = targets
        for dst in targets:
            pred[dst].add(b)
    entry = next(iter(bs))
    require(not pred[entry], "entry_predecessor")
    reachable = set()
    todo = [entry]
    while todo:
        b = todo.pop()
        if b in reachable:
            continue
        reachable.add(b)
        todo.extend(succ[b] - reachable)
    if label not in reachable or reachable != bs.keys():
        return reject("unreachable_cfg")
    seen = set()
    hops = 0
    while True:
        if label in seen:
            return reject("cycle", hops)
        seen.add(label)
        for op, a in reversed(bs[label][:at]):
            if op == 62:
                if len(a) != 2:
                    return reject("unsupported_store_operands", hops)
                dst, val = a
                dt = pointee(dst)
                if dt is None or variables[dst][1] not in (6, 7) or values.get(val) != dt:
                    return reject("unknown_store_pointer_or_type", hops)
                if dst != root:
                    continue
                if dt != t:
                    return reject("store_type", hops)
                if not hops:
                    return reject("same_block_store", hops)
                return dict(decision="admitted_cross_block", hops=hops,
                            lanes=[[i, val, i] for i in range(width(t))])
            if op == 57:
                return reject("opaque_call", hops)
            # A deliberately tiny, no-write whitelist. Aliased stores remain
            # opaque even if their access-chain instruction itself is allowed.
            if op in (0, 317) and not a:
                continue
            if op in (61, 83) and len(a) == 3:
                continue
            if op in (65, 66) and len(a) >= 4:
                continue
            if op == 59 and len(a) == 3 and a[2] == 7:
                continue
            return reject("unsupported_instruction", hops)
        if not pred[label]:
            return reject("entry_without_store", hops)
        if len(pred[label]) != 1:
            return reject("multiple_predecessors", hops)
        prev = next(iter(pred[label]))
        if bs[prev][-1] != (249, (label,)) or succ[prev] != {label}:
            return reject("non_unconditional_predecessor", hops)
        if hops == MAX_HOPS:
            return reject("hop_bound", hops)
        hops += 1
        label = prev
        at = len(bs[label]) - 1


def fixture(body, callee=""):
    return HEADER + "%100 = OpFunction %1 None %2\n%101 = OpLabel\n" + body + "\nOpFunctionEnd\n" + callee


def chain(before, after):
    return before + "\nOpBranch %102\n%102 = OpLabel\n" + after + "\nOpReturn"


LOAD = "%300 = OpLoad %3 %20"
VLOAD = "%300 = OpLoad %4 %22"
CALLEE = "%200 = OpFunction %1 None %2\n%201 = OpLabel\nOpStore %20 %10\nOpReturn\nOpFunctionEnd\n"
CASES = {
    "scalar": (fixture(chain("OpStore %20 %9", LOAD)), "admitted_cross_block", 1, [[0, 9, 0]]),
    "vector": (fixture(chain("OpStore %22 %11", VLOAD)), "admitted_cross_block", 1, [[i, 11, i] for i in range(4)]),
    "two_hops": (fixture("OpStore %20 %9\nOpBranch %102\n%102 = OpLabel\nOpBranch %103\n%103 = OpLabel\n" + LOAD + "\nOpReturn"), "admitted_cross_block", 2, [[0, 9, 0]]),
    "distinct_root": (fixture(chain("OpStore %20 %9", "OpStore %21 %10\n" + LOAD)), "admitted_cross_block", 1, [[0, 9, 0]]),
    "latest_store": (fixture(chain("OpStore %20 %9\nOpStore %20 %10", LOAD)), "admitted_cross_block", 1, [[0, 10, 0]]),
    "same_block": (fixture(chain("OpStore %20 %9", "OpStore %20 %10\n" + LOAD)), "same_block_store", 0, []),
    "no_store": (fixture(chain("OpStore %21 %9", LOAD)), "entry_without_store", 1, []),
    "initializer_only": (fixture(chain("OpStore %21 %9", "%300 = OpLoad %3 %23")), "entry_without_store", 1, []),
    "opaque_call": (fixture(chain("OpStore %20 %9", "%301 = OpFunctionCall %1 %200\n" + LOAD), CALLEE), "opaque_call", 0, []),
    "partial_alias": (fixture(chain("OpStore %22 %11", "%301 = OpAccessChain %5 %22 %14\nOpStore %301 %10\n" + VLOAD)), "unknown_store_pointer_or_type", 0, []),
    "aliased_load": (fixture(chain("OpStore %22 %11", "%301 = OpAccessChain %5 %22 %14\n%300 = OpLoad %3 %301")), "unsupported_target", 0, []),
    "function_target": (fixture(chain("%301 = OpVariable %15 Function\nOpStore %301 %9", "%300 = OpLoad %3 %301")), "unsupported_target", 0, []),
    "unsupported_op": (fixture(chain("OpStore %20 %9", "%301 = OpFAdd %3 %9 %10\n" + LOAD)), "unsupported_instruction", 0, []),
    "join": (fixture("OpStore %20 %9\nOpSelectionMerge %104 None\nOpBranchConditional %8 %102 %103\n%102 = OpLabel\nOpBranch %104\n%103 = OpLabel\nOpBranch %104\n%104 = OpLabel\n" + LOAD + "\nOpReturn"), "multiple_predecessors", 0, []),
    "conditional_arm": (fixture("OpStore %20 %9\nOpSelectionMerge %104 None\nOpBranchConditional %8 %102 %103\n%102 = OpLabel\n" + LOAD + "\nOpBranch %104\n%103 = OpLabel\nOpBranch %104\n%104 = OpLabel\nOpReturn"), "non_unconditional_predecessor", 0, []),
    "loop_header": (fixture("OpStore %20 %9\nOpBranch %102\n%102 = OpLabel\n" + LOAD + "\nOpLoopMerge %104 %103 None\nOpBranchConditional %8 %103 %104\n%103 = OpLabel\nOpBranch %102\n%104 = OpLabel\nOpReturn"), "multiple_predecessors", 0, []),
    "cross_function": (fixture("OpStore %20 %9\n%301 = OpFunctionCall %1 %200\nOpReturn", "%200 = OpFunction %1 None %2\n%201 = OpLabel\n" + LOAD + "\nOpReturn\nOpFunctionEnd\n"), "entry_without_store", 0, []),
    "hop_bound": (fixture("OpStore %20 %9\n" + "".join("OpBranch %" + str(i) + "\n%" + str(i) + " = OpLabel\n" for i in range(102, 107)) + LOAD + "\nOpReturn"), "hop_bound", 4, []),
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prior", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    prior = json.loads(a.prior.read_text())
    require(prior["run"] == 48398527554 and prior["conclusion"] == "success" and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"], "prior_receipt")
    o = prior["observed"]
    require(o["terminal_partition_exact"] and (o["second_restored_events"], o["terminal_transition_events"], o["opaque_wrapper_events"]) == (12, 8, 6), "prior_partition")
    require(o["terminal_reason_by_storage"] == {"6": {"no_prior_same_block_store": 8}} and not o["original_second_gate_passed"], "prior_reason")
    results = {}
    with tempfile.TemporaryDirectory(prefix="gt-authored-private-reaching-") as d:
        root = Path(d)
        for name, (source, expected, hops, lanes) in CASES.items():
            asm = root / (name + ".spvasm")
            binary = root / (name + ".spv")
            asm.write_text(source, encoding="ascii")
            subprocess.run(["spirv-as", "--target-env", "vulkan1.1", "--preserve-numeric-ids", str(asm), "-o", str(binary)], check=True)
            subprocess.run(["spirv-val", "--target-env", "vulkan1.1", str(binary)], check=True)
            raw = binary.read_bytes()
            actual = classify(instructions(raw), 300)
            require(actual == dict(decision=expected, hops=hops, lanes=lanes), "control_" + name)
            results[name] = actual
    positives = [x for x in results.values() if x["decision"] == "admitted_cross_block"]
    out = dict(status="AUTHORED_PRIVATE_REACHING_DEFINITION_PASS", validated_vulkan11=len(results),
               positive_cases=len(positives), positive_lanes=sum(len(x["lanes"]) for x in positives),
               blocked_cases=len(results)-len(positives), max_hops=MAX_HOPS, cases=results,
               prior_receipt_partition_exact=True, original_read=False, original_tracer_changed=False,
               executable_binary_changed=False, original_edges_admitted=False, call_return_edges_added=False,
               runtime=False, production=False, device=False, XAPK=False)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print("GT_AUTHORED_PRIVATE_REACHING_DEFINITION " + json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
