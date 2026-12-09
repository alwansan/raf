"""Validated float32 vector operations as no-memory-write crossings.

Only exact typed VectorShuffle and vector CompositeConstruct/Extract/Insert
are added. A valid undef shuffle component is not a memory write; it does
not imply a defined value. No SSA dependency, alias or target-store change.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions, require
from tools.gt_volumetric_unity.authored_private_reaching_definition import CASES, fixture, chain, LOAD, VLOAD, CALLEE, MAX_HOPS
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index, NEW, result, VECTOR, V, DISTINCT, vfixture
from tools.gt_volumetric_unity.authored_private_arithmetic_boundary import (
    classify_arithmetic, import_index, arithmetic_kind, NEW_ARITH, ext, FMA_V, BLOCK)


def float_width(types,t):
    row=types.get(t)
    if row==(22,(32,)):
        return 1
    if row and row[0]==23 and len(row[1])==2 and row[1][1] in (2,3,4) and types.get(row[1][0])==(22,(32,)):
        return row[1][1]
    return 0


def composite_kind(op,a,types,complete):
    if op not in (79,80,81,82) or len(a)<3 or complete.get(a[1])!=a[0]:
        return None
    t=a[0];w=float_width(types,t)
    if not w:
        return None
    def typ(i):return complete.get(i)
    def width(i):return float_width(types,typ(i))
    def component(t):return t if float_width(types,t)==1 else types[t][1][0]
    if op==79 and len(a)==4+w and w>1:
        x,y=a[2:4];wx,wy=width(x),width(y)
        if wx>1 and wy>1 and component(typ(x))==component(t)==component(typ(y)) and all(k==0xffffffff or 0<=k<wx+wy for k in a[4:]):
            return "vector_shuffle"
    elif op==80 and w>1:
        ws=[width(i) for i in a[2:]]
        if all(ws) and sum(ws)==w and all(component(typ(i))==component(t) for i in a[2:]):
            return "vector_construct"
    elif op==81 and len(a)==4 and w==1:
        x,k=a[2:]
        if width(x)>1 and component(typ(x))==t and 0<=k<width(x):
            return "vector_extract"
    elif op==82 and len(a)==5 and w>1:
        x,y,k=a[2:]
        if typ(y)==t and typ(x)==component(t) and 0<=k<w:
            return "vector_insert"
    return None


def classify_vector(rows, load_id, complete_types):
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
            if composite_kind(op, a, types, complete_types) is not None:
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


def vf(body,callee=""):
    return vfixture(body,callee).replace("%17 = OpTypeVector %3 2\n","").replace(
        "%16 = OpTypePointer Function %4",
        "%16 = OpTypePointer Function %4\n%17 = OpTypeVector %3 2\n%18 = OpConstantComposite %17 %9 %10\n%25 = OpTypeVector %13 2\n%26 = OpConstantComposite %25 %14 %14")


SHUFFLE="%310 = OpVectorShuffle %4 %11 %12 3 2 5 0\n"
CONSTRUCT="%311 = OpCompositeConstruct %4 %9 %10 %9 %10\n"
EXTRACT="%312 = OpCompositeExtract %3 %11 2\n"
INSERT="%313 = OpCompositeInsert %4 %9 %11 1\n"
POS=result("admitted_cross_block",1,VECTOR)
NEW_VECTOR={
    "shuffle_vector":(vf(chain("OpStore %22 %11",SHUFFLE+VLOAD)),BLOCK,POS),
    "shuffle_mixed_width":(vf(chain("OpStore %22 %11","%310 = OpVectorShuffle %4 %18 %11 0 1 2 5\n"+VLOAD)),BLOCK,POS),
    "shuffle_undef":(vf(chain("OpStore %22 %11","%310 = OpVectorShuffle %4 %11 %12 0 4294967295 4 1\n"+VLOAD)),BLOCK,POS),
    "construct_scalars":(vf(chain("OpStore %22 %11",CONSTRUCT+VLOAD)),BLOCK,POS),
    "construct_mixed":(vf(chain("OpStore %22 %11","%311 = OpCompositeConstruct %4 %18 %9 %10\n"+VLOAD)),BLOCK,POS),
    "extract_vector_scalar":(vf(chain("OpStore %22 %11",EXTRACT+VLOAD)),BLOCK,POS),
    "insert_scalar_vector":(vf(chain("OpStore %22 %11",INSERT+VLOAD)),BLOCK,POS),
    "combined_vector_and_arithmetic":(ext(vf(chain(V+"OpStore %22 %11",SHUFFLE+CONSTRUCT+EXTRACT+INSERT+FMA_V+DISTINCT+VLOAD))),BLOCK,POS),
    "integer_shuffle_blocked":(vf(chain("OpStore %22 %11","%310 = OpVectorShuffle %25 %26 %26 0 2\n"+VLOAD)),BLOCK,BLOCK),
    "opaque_call_preserved":(vf(chain("OpStore %22 %11\n%303 = OpFunctionCall %1 %200",SHUFFLE+VLOAD),CALLEE),BLOCK,result("opaque_call",1)),
    "target_store_not_relaxed":(vf(chain("OpStore %22 %11",SHUFFLE+"OpStore %22 %310\n"+VLOAD)),result("unknown_store_pointer_or_type"),result("unknown_store_pointer_or_type")),
    "no_target_store":(vf(chain("OpStore %20 %9",SHUFFLE+VLOAD)),BLOCK,result("entry_without_store",1)),
    "merge_preserved":(vf("OpStore %22 %11\nOpSelectionMerge %104 None\nOpBranchConditional %8 %102 %103\n%102 = OpLabel\nOpBranch %104\n%103 = OpLabel\nOpBranch %104\n%104 = OpLabel\n"+SHUFFLE+VLOAD+"\nOpReturn"),BLOCK,result("multiple_predecessors")),
    "pointer_write_preserved":(ext(vf(chain("%301 = OpVariable %15 Function\nOpStore %22 %11","%305 = OpExtInst %3 %90 Modf %9 %301\n"+SHUFFLE+VLOAD))),BLOCK,BLOCK),
    "unrelated_opcode_preserved":(vf(chain("OpStore %22 %11","%305 = OpFAdd %4 %11 %12\n"+SHUFFLE+VLOAD)),BLOCK,BLOCK),
    "aliased_store_preserved":(vf(chain("OpStore %22 %11","%306 = OpAccessChain %5 %22 %14\nOpStore %306 %9\n"+SHUFFLE+VLOAD)),BLOCK,result("unknown_store_pointer_or_type")),
}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--prior",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    prior=json.loads(a.prior.read_text())
    require(prior["run"]==48410219647 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["authored_calibration_independent_pass"] and prior["private_cleanup_pass"],"prior")
    o=prior["observed"];c=prior["calibration"]
    require(o["first_arithmetic_certified_lanes"]==o["terminal_lanes"]==8 and o["additional_edges_applied"]==0 and len(o["groups"])==2 and all(g["terminal_opcode"]==79 and g["decision"]=="unsupported_instruction" and g["hops"]==0 and g["lanes"]==4 for g in o["groups"]),"frontier")
    require(c["validated_vulkan11"]==37,"prior_population")
    old={};typed={};arith={};new={};negative={}
    with tempfile.TemporaryDirectory(prefix="gt-authored-vector-") as d:
        root=Path(d)
        def run(name,source):
            asm=root/(name+".spvasm");binary=root/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes())
            return rows,validated_index(binary,rows)
        def replay(group,name,source,expected,dest):
            rows,index=run(group+"_"+name,source)
            r=classify_vector(rows,300,index)
            require(r==classify_arithmetic(rows,300,index)==expected,"replay_"+group+"_"+name)
            dest[name]=r
        for name,(source,_,__,___) in CASES.items():replay("old",name,source,c["old_results"][name],old)
        for name,(source,_) in NEW.items():replay("typed",name,source,c["typed_results"][name],typed)
        for name,(source,_,__) in NEW_ARITH.items():replay("arith",name,source,c["new_results"][name]["arithmetic"],arith)
        for name,(source,expected_old,expected_new) in NEW_VECTOR.items():
            rows,index=run("vector_"+name,source)
            r=classify_vector(rows,300,index)
            require(classify_arithmetic(rows,300,index)==expected_old and r==expected_new,"new_"+name)
            new[name]=dict(prior=expected_old,vector=r)
            if name in ("shuffle_vector","construct_scalars","extract_vector_scalar","insert_scalar_vector"):
                rid={"shuffle_vector":310,"construct_scalars":311,"extract_vector_scalar":312,"insert_scalar_vector":313}[name]
                missing=dict(index);del missing[rid]
                wrong=dict(index);wrong[rid]=13
                require(classify_vector(rows,300,missing)==classify_vector(rows,300,wrong)==BLOCK,"index_control_"+name)
                negative[name]=dict(missing_result_type_rejected=True,wrong_result_type_rejected=True)
    positives=[v["vector"] for v in new.values() if v["vector"]["decision"]=="admitted_cross_block"]
    out=dict(status="AUTHORED_PRIVATE_VECTOR_BOUNDARY_PASS",prior_cases_exact=len(old)+len(typed)+len(arith),
             validated_vulkan11=len(old)+len(typed)+len(arith)+len(new),new_cases=len(new),
             new_positive_cases=len(positives),new_positive_lanes=sum(len(r["lanes"]) for r in positives),
             new_nonadmitted_cases=len(new)-len(positives),old_results=old,typed_results=typed,arithmetic_results=arith,
             new_results=new,negative_index_controls=negative,frontier_exact=True,
             allowed_vector_ops=["vector_shuffle","vector_construct","vector_extract","vector_insert"],
             original_read=False,original_tracer_changed=False,original_edges_admitted=False,
             executable_binary_changed=False,call_return_edges_added=False,arithmetic_value_edges_added=False,
             vector_value_edges_added=False,runtime=False,production=False,device=False,XAPK=False)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_VECTOR_BOUNDARY "+json.dumps(out,sort_keys=True))


if __name__=="__main__":
    main()
