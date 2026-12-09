"""Source-free bounded Private arithmetic barrier calibration.

A validated exact float32 scalar/vector FMul or GLSL.std.450 Fma may be
crossed as a no-memory-write operation. No arithmetic value dependency is
inferred; no target-store, pointer, alias, call or control-flow rule changes.
"""
import argparse
import json
import struct
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions, require
from tools.gt_volumetric_unity.authored_private_reaching_definition import (
    CASES, fixture, chain, LOAD, VLOAD, CALLEE, MAX_HOPS)
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import (
    classify_typed, validated_index, NEW, vfixture, V, DISTINCT, SCALAR, VECTOR, result)


def import_index(rows):
    imports={}
    for op,a in rows:
        if op==11:
            require(len(a)>=2 and a[0] not in imports,"import_index")
            raw=struct.pack("<"+"I"*len(a[1:]),*a[1:])
            require(b"\0" in raw,"import_termination")
            name,pad=raw.split(b"\0",1)
            require(not any(pad),"import_padding")
            imports[a[0]]=name==b"GLSL.std.450"
    return imports


def arithmetic_kind(op,a,types,imports,complete):
    if op==133 and len(a)==4:
        kind="fmul"; operands=a[2:]
    elif op==12 and len(a)==7 and imports.get(a[2]) is True and a[3]==50:
        kind="glsl_fma"; operands=a[4:]
    else:
        return None
    t=a[0]
    row=types.get(t)
    scalar=row==(22,(32,))
    vector=bool(row and row[0]==23 and len(row[1])==2 and
                row[1][1] in (2,3,4) and types.get(row[1][0])==(22,(32,)))
    if not (scalar or vector) or complete.get(a[1])!=t or any(complete.get(x)!=t for x in operands):
        return None
    return kind


def classify_arithmetic(rows, load_id, complete_types):
    """Return a new cross-block edge only in the explicitly calibrated domain.

    Caller must first validate the actual SPIR-V binary. This function is not
    a substitute for validation and deliberately rejects many valid modules.
    """
    imports = import_index(rows)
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
    require(all(complete_types.get(i)==t for i,t in values.items()), "restricted_index_identity")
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
                # Narrow exception for the exact observed domain: a direct,
                # distinct Function variable, with a missing restricted value
                # type independently established by validated disassembly.
                # Never use this to admit a target store or resolve an alias.
                if (dt is not None and variables[dst][1] == 7 and dst != root
                        and val not in values and complete_types.get(val) == dt):
                    continue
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
            if arithmetic_kind(op, a, types, imports, complete_types) is not None:
                continue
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


def ext(source):
    return source.replace("OpMemoryModel Logical GLSL450",
                          '%90 = OpExtInstImport "GLSL.std.450"\nOpMemoryModel Logical GLSL450',1)

FMUL_S="%304 = OpFMul %3 %9 %10\n"
FMUL_V="%304 = OpFMul %4 %11 %12\n"
FMA_S="%305 = OpExtInst %3 %90 Fma %9 %10 %9\n"
FMA_V="%305 = OpExtInst %4 %90 Fma %11 %12 %11\n"
BLOCK=result("unsupported_instruction")
NEW_ARITH={
    "fmul_scalar":(fixture(chain("OpStore %20 %9",FMUL_S+LOAD)),BLOCK,result("admitted_cross_block",1,SCALAR)),
    "fmul_vector":(fixture(chain("OpStore %22 %11",FMUL_V+VLOAD)),BLOCK,result("admitted_cross_block",1,VECTOR)),
    "fma_scalar":(ext(fixture(chain("OpStore %20 %9",FMA_S+LOAD))),BLOCK,result("admitted_cross_block",1,SCALAR)),
    "fma_vector":(ext(fixture(chain("OpStore %22 %11",FMA_V+VLOAD))),BLOCK,result("admitted_cross_block",1,VECTOR)),
    "combined_distinct_store":(ext(vfixture(chain(V+"OpStore %22 %11",FMUL_V+FMA_V+DISTINCT+VLOAD))),BLOCK,result("admitted_cross_block",1,VECTOR)),
    "other_extended_instruction":(ext(fixture(chain("OpStore %20 %9","%305 = OpExtInst %3 %90 FClamp %9 %9 %10\n"+LOAD))),BLOCK,BLOCK),
    "pointer_writing_extended_instruction":(ext(fixture(chain("%301 = OpVariable %15 Function\nOpStore %20 %9","%305 = OpExtInst %3 %90 Modf %9 %301\n"+LOAD))),BLOCK,BLOCK),
    "opaque_call_preserved":(fixture(chain("OpStore %20 %9\n%303 = OpFunctionCall %1 %200",FMUL_S+LOAD),CALLEE),BLOCK,result("opaque_call",1)),
    "target_store_not_relaxed":(fixture(chain("OpStore %22 %11",FMUL_V+"OpStore %22 %304\n"+VLOAD)),result("unknown_store_pointer_or_type"),result("unknown_store_pointer_or_type")),
    "no_target_store":(fixture(chain("OpStore %21 %9",FMUL_S+LOAD)),BLOCK,result("entry_without_store",1)),
    "merge_preserved":(ext(fixture("OpStore %20 %9\nOpSelectionMerge %104 None\nOpBranchConditional %8 %102 %103\n%102 = OpLabel\nOpBranch %104\n%103 = OpLabel\nOpBranch %104\n%104 = OpLabel\n"+FMA_S+LOAD+"\nOpReturn")),BLOCK,result("multiple_predecessors")),
}


def main():
    p=argparse.ArgumentParser()
    for k in ("typed-prior","frontier","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    prior=json.loads(a.typed_prior.read_text())
    frontier=json.loads(a.frontier.read_text())
    require(prior["run"]==48406164186 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"],"typed_prior")
    require(frontier["run"]==48408127707 and frontier["conclusion"]=="success" and frontier["independent_aggregate_pass"] and frontier["private_cleanup_pass"],"frontier")
    fo=frontier["observed"]
    require(fo["terminal_lanes"]==8 and fo["distinct_loads"]==2 and fo["additional_edges_applied"]==0 and
            sorted((g["shadow_terminal_opcode"],g["lanes"],g["shadow_decision"],g["shadow_hops"]) for g in fo["groups"])==
            [(12,4,"unsupported_instruction",0),(133,4,"unsupported_instruction",0)],"frontier_exact")
    old_results={};typed_results={};new_results={};negative={}
    with tempfile.TemporaryDirectory(prefix="gt-authored-arithmetic-") as d:
        root=Path(d)
        def run(name,source):
            asm=root/(name+".spvasm");binary=root/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes())
            return rows,validated_index(binary,rows)
        for name,(source,decision,hops,lanes) in CASES.items():
            rows,index=run("old_"+name,source)
            old=classify_typed(rows,300,index);new=classify_arithmetic(rows,300,index)
            require(old==new==prior["observed"]["prior_results"][name]==result(decision,hops,lanes),"old_"+name)
            old_results[name]=new
        for name,(source,expected) in NEW.items():
            rows,index=run("typed_"+name,source)
            old=classify_typed(rows,300,index);new=classify_arithmetic(rows,300,index)
            require(old==new==prior["observed"]["new_results"][name]["typed"]==expected,"typed_"+name)
            typed_results[name]=new
        for name,(source,expected_old,expected_new) in NEW_ARITH.items():
            rows,index=run("arith_"+name,source)
            old=classify_typed(rows,300,index);new=classify_arithmetic(rows,300,index)
            require(old==expected_old and new==expected_new,"arith_"+name)
            new_results[name]=dict(prior=old,arithmetic=new)
            if name in ("fmul_vector","fma_vector"):
                rid=304 if name=="fmul_vector" else 305
                missing=dict(index);del missing[rid]
                wrong=dict(index);wrong[rid]=3
                require(classify_arithmetic(rows,300,missing)==BLOCK,"missing_type_"+name)
                require(classify_arithmetic(rows,300,wrong)==BLOCK,"wrong_type_"+name)
                negative[name]=dict(missing_result_type_rejected=True,wrong_result_type_rejected=True)
    positives=[g["arithmetic"] for g in new_results.values() if g["arithmetic"]["decision"]=="admitted_cross_block"]
    o=dict(status="AUTHORED_PRIVATE_ARITHMETIC_BOUNDARY_PASS",
           prior_cases_exact=len(old_results)+len(typed_results),validated_vulkan11=len(old_results)+len(typed_results)+len(new_results),
           new_cases=len(new_results),new_positive_cases=len(positives),new_positive_lanes=sum(len(g["lanes"]) for g in positives),
           new_nonadmitted_cases=len(new_results)-len(positives),old_results=old_results,typed_results=typed_results,
           new_results=new_results,negative_index_controls=negative,frontier_exact=True,
           allowed_arithmetic=["float32_fmul","float32_glsl_fma"],original_read=False,original_tracer_changed=False,
           original_edges_admitted=False,executable_binary_changed=False,call_return_edges_added=False,
           arithmetic_value_edges_added=False,runtime=False,production=False,device=False,XAPK=False)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_ARITHMETIC_BOUNDARY "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
