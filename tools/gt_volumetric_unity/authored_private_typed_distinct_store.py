"""Source-free calibration of a narrowly typed distinct-Function-store skip.

Only a validated complete type index may establish a missing value type for
an otherwise already-proven direct, distinct Function variable. No alias,
target-store, CFG, opcode, or opaque-call rule is relaxed.
"""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions, require
from tools.gt_volumetric_unity.authored_private_reaching_definition import (
    classify, CASES, HEADER, fixture, chain, LOAD, VLOAD, CALLEE, MAX_HOPS)


def validated_index(path, rows):
    """Only consume disassembly after spirv-val succeeds; compare typed calls."""
    subprocess.run(["spirv-val", "--target-env", "vulkan1.1", str(path)], check=True)
    proc=subprocess.run(["spirv-dis", "--raw-id", str(path)], capture_output=True, timeout=30)
    require(proc.returncode==0 and 0<len(proc.stdout)<=8*1024*1024,"disassembly")
    defs=[]
    for line in proc.stdout.decode("utf-8").splitlines():
        m=re.match(r"^\s*%(\d+)\s*=\s*(Op\w+)(?:\s+%(\d+))?(?:\s|$)",line)
        if m:
            defs.append((int(m[1]),m[2],int(m[3]) if m[3] else None))
    require(len(defs)==len({i for i,_,_ in defs}),"disassembly_duplicate")
    types={i for i,op,_ in defs if op.startswith("OpType")}
    values={i:t for i,op,t in defs if t in types and not op.startswith("OpType") and op!="OpFunction"}
    require({a[1]:a[0] for op,a in rows if op==57}=={i:t for i,op,t in defs if op=="OpFunctionCall"},"call_disassembly_identity")
    return values


def classify_typed(rows, load_id, complete_types):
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


def vfixture(body,callee=""):
    return fixture(body,callee).replace("%15 = OpTypePointer Function %3",
        "%15 = OpTypePointer Function %3\n%16 = OpTypePointer Function %4")


S = "%301 = OpVariable %15 Function\n%302 = OpFNegate %3 %9\n"
V = "%301 = OpVariable %16 Function\n%302 = OpCompositeConstruct %4 %9 %10 %9 %10\n"
DISTINCT = "OpStore %301 %302\n"
SCALAR = [[0,9,0]]
VECTOR = [[i,11,i] for i in range(4)]
def result(decision,hops=0,lanes=None):
    return dict(decision=decision,hops=hops,lanes=[] if lanes is None else lanes)

NEW = {
    "scalar_distinct_function": (vfixture(chain(S+"OpStore %20 %9",DISTINCT+LOAD)),
        result("admitted_cross_block",1,SCALAR)),
    "vector_distinct_function": (vfixture(chain(V+"OpStore %22 %11",DISTINCT+VLOAD)),
        result("admitted_cross_block",1,VECTOR)),
    "distinct_private_not_relaxed": (vfixture(chain(S+"OpStore %20 %9","OpStore %21 %302\n"+LOAD)),
        result("unknown_store_pointer_or_type")),
    "target_store_not_relaxed": (vfixture(chain(S+"OpStore %20 %9","OpStore %20 %302\n"+LOAD)),
        result("unknown_store_pointer_or_type")),
    "alias_not_relaxed": (vfixture(chain(V+"OpStore %22 %11",
        "%3020 = OpAccessChain %5 %22 %14\n%3021 = OpCompositeExtract %3 %302 0\nOpStore %3020 %3021\n"+VLOAD)),
        result("unknown_store_pointer_or_type")),
    "no_target_store": (vfixture(chain(S+"OpStore %21 %9",DISTINCT+LOAD)),
        result("unsupported_instruction",1)),
    "opaque_call_preserved": (vfixture(chain(S+"OpStore %20 %9\n%303 = OpFunctionCall %1 %200",DISTINCT+LOAD),CALLEE),
        result("opaque_call",1)),
    "same_block_not_admitted": (vfixture(chain(S+"OpStore %20 %9","OpStore %20 %10\n"+DISTINCT+LOAD)),
        result("same_block_store")),
}


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","predicate","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    prior=json.loads(a.prior.read_text())
    predicate=json.loads(a.predicate.read_text())
    require(prior["run"]==48400657353 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"],"prior_receipt")
    require(predicate["run"]==48404217242 and predicate["conclusion"]=="success" and predicate["independent_aggregate_pass"] and predicate["private_cleanup_pass"],"predicate_receipt")
    po=predicate["observed"]
    require(po["rejected_loads"]==2 and po["rejected_lanes"]==8 and len(po["groups"])==1,"predicate_population")
    g=po["groups"][0]["predicate"]
    require(g==dict(access_chain=False,direct_variable=True,full_pointer_typed=True,
        full_value_pointee_match=True,full_value_typed=True,pointee_shape="float32_vector",
        pointer_origin="caller_local_whole",pointer_storage=7,restricted_pointee_known=True,
        restricted_storage_allowed=True,restricted_value_indexed=False,restricted_value_matches=False,
        root_relation="distinct_variable",stored_value_shape="float32_vector"),"predicate_exact")
    unchanged={};new={};missing_control=False;conflict_control=False
    with tempfile.TemporaryDirectory(prefix="gt-authored-typed-store-") as d:
        root=Path(d)
        def run(name,source):
            asm=root/(name+".spvasm");binary=root/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes())
            index=validated_index(binary,rows)
            return rows,index
        for name,(source,decision,hops,lanes) in CASES.items():
            rows,index=run(name,source)
            old=classify(rows,300);cur=classify_typed(rows,300,index)
            require(old==cur==prior["observed"]["cases"][name]==result(decision,hops,lanes),"prior_"+name)
            unchanged[name]=cur
        for name,(source,expected) in NEW.items():
            rows,index=run(name,source)
            old=classify(rows,300)
            require(old==result("unknown_store_pointer_or_type"),"old_"+name)
            cur=classify_typed(rows,300,index)
            require(cur==expected,"new_"+name)
            new[name]=dict(restricted=old,typed=cur)
            if name=="vector_distinct_function":
                missing=dict(index);del missing[302]
                require(classify_typed(rows,300,missing)==old,"missing_complete_type")
                missing_control=True
                conflict=dict(index);conflict[11]=3
                try:
                    classify_typed(rows,300,conflict)
                except ValueError as exc:
                    require(str(exc)=="restricted_index_identity","conflict_reason")
                    conflict_control=True
                else:
                    raise ValueError("conflicting_type_accepted")
    require(missing_control and conflict_control,"negative_index_controls")
    positive=[x["typed"] for x in new.values() if x["typed"]["decision"]=="admitted_cross_block"]
    o=dict(status="AUTHORED_PRIVATE_TYPED_DISTINCT_STORE_PASS",
        prior_cases_exact=len(unchanged),validated_vulkan11=len(unchanged)+len(new),
        new_cases=len(new),new_positive_cases=len(positive),new_positive_lanes=sum(len(x["lanes"]) for x in positive),
        new_nonadmitted_cases=len(new)-len(positive),prior_results=unchanged,new_results=new,
        missing_complete_index_rejected=missing_control,conflicting_complete_index_rejected=conflict_control,
        prior_predicate_exact=True,original_read=False,original_tracer_changed=False,
        original_edges_admitted=False,executable_binary_changed=False,call_return_edges_added=False,
        runtime=False,production=False,device=False,XAPK=False)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n")
    print("GT_AUTHORED_PRIVATE_TYPED_DISTINCT_STORE "+json.dumps(o,sort_keys=True))


if __name__=="__main__":
    main()
