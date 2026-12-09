"""Root writer census: authored controls and privacy-safe failed-gate diagnosis.

Reuse the original scanner verbatim. Independently authored cases exercise
direct stores, initialized roots, partial stores, sibling functions and
shared-root accounting. Never relax a failed source or identity gate.
"""
import argparse
import inspect
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import FunctionType
from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.original_private_root_writer_census import observe, scan


def function(id_,body):
    return f"%{id_} = OpFunction %1 None %2\n%{id_+1} = OpLabel\n"+body+"\nOpReturn\nOpFunctionEnd\n"


def observation(**overrides):
    o=dict(lanes=4,root_has_initializer=False,initializer_type_matches=False,
           load_owner_is_entry=True,load_owner_entry_reachable=True,
           load_owner_call_sites=0,distinct_direct_callers=0,
           strict_ancestor_functions=0,strict_descendant_functions=0,
           direct_or_derived_store_count=0,distinct_store_functions=0,store_groups=[],
           same_block_prior_direct_caller_store_pairs=0,root_or_derived_pointer_call_arguments=0,
           other_explicit_memory_destination_opcodes={},extended_pointer_operand_mentions=0,
           derived_pointer_defs=0)
    o.update(overrides)
    return o


def group(rel,where,whole,stores=1):
    return dict(pointer_relation=rel,function_relation=where,whole_typed_store=whole,stores=stores)


def cal_case(source,loads,expected,distinct_roots=1,distinct_owners=1):
    return source,loads,dict(distinct_private_roots=distinct_roots,distinct_load_owners=distinct_owners,
                             explicit_private_stores_with_unresolved_origin=0,
                             core_instruction_disassembly_identity=True,groups=expected)


def entry(load="%300 = OpLoad %4 %22"):
    return HEADER+function(100,load)


def grouped(o,n=1):
    return [dict(loads=n,observation=o)]


LOAD="%300 = OpLoad %4 %22"
CALL="%110 = OpFunctionCall %1 %200"
SUB=observation(load_owner_is_entry=False,load_owner_call_sites=1,distinct_direct_callers=1,strict_ancestor_functions=1)
CASES={
    "direct_caller_writer":cal_case(
        HEADER+function(100,"OpStore %22 %11\n"+CALL)+function(200,LOAD),{300},
        grouped(dict(SUB,direct_or_derived_store_count=1,distinct_store_functions=1,
                     store_groups=[group("direct","caller_ancestor",True)],
                     same_block_prior_direct_caller_store_pairs=1))),
    "initializer_only":cal_case(
        entry().replace("%22 = OpVariable %6 Private\n","%22 = OpVariable %6 Private %11\n"),{300},
        grouped(observation(root_has_initializer=True,initializer_type_matches=True))),
    "partial_store_after_load":cal_case(
        entry(LOAD+"\n%302 = OpAccessChain %5 %22 %14\nOpStore %302 %9"),{300},
        grouped(observation(direct_or_derived_store_count=1,distinct_store_functions=1,
                            derived_pointer_defs=1,store_groups=[group("derived_exact","same_block_after",False)]))),
    "sibling_writer":cal_case(
        HEADER+function(100,CALL+"\n%111 = OpFunctionCall %1 %210")+
        function(200,"OpStore %22 %11")+function(210,LOAD),{300},
        grouped(dict(SUB,direct_or_derived_store_count=1,distinct_store_functions=1,
                     store_groups=[group("direct","other_entry_reachable",True)]))),
    "shared_root_two_loads":cal_case(
        entry(LOAD+"\n%301 = OpLoad %4 %22"),{300,301},grouped(observation(),2)),
    "same_function_before":cal_case(
        entry("OpStore %22 %11\n"+LOAD),{300},
        grouped(observation(direct_or_derived_store_count=1,distinct_store_functions=1,
                            store_groups=[group("direct","same_block_before",True)]))),
    "callee_writer":cal_case(
        HEADER+function(100,LOAD+"\n"+CALL)+function(200,"OpStore %22 %12"),{300},
        grouped(observation(strict_descendant_functions=1,direct_or_derived_store_count=1,
                            distinct_store_functions=1,store_groups=[group("direct","callee_descendant",True)]))),
    "distinct_private_roots":cal_case(
        entry(LOAD+"\n%301 = OpLoad %4 %24").replace("%22 = OpVariable %6 Private\n",
            "%22 = OpVariable %6 Private\n%24 = OpVariable %6 Private\n"),{300,301},
        grouped(observation(),2),2),
}


# Export only predefined symbolic gate labels that occur in authored code.
# An unrecognized exception message, traceback, private operand or ID is
# never emitted. A prior replay failure remains distinguishable from scan.
GATE_LABELS=set("""
receipt frontier_exact duplicate_load exact_frontier historical_globals exact_prior_replay exact_loads
original_bytes file_bound graph_bound typed_index entry function variable formal load store call
other_memory other_memory_operands pointer_select pointer_phi pointer_definition function_graph
disassembly store_disassembly_identity call_disassembly_identity load_disassembly_identity
variable_disassembly_identity load_identity target target_pointer variable_definition access_chain
call_owner disassembly_duplicate duplicate_type duplicate_value function_boundary function_end
unterminated_function chain_definition global_definition calibration_identity authored_population
calibration_case calibration_receipt calibration_scope scan_identity
prior_receipt prior_population arithmetic_actual arithmetic_calibration_identity vector_calibration
vector_regression vector_scope trace_hooks vector_hooks historical_globals vector_load_identity
vector_prior_exact vector_first_exact vector_unmatched_preserved vector_raw_unchanged
vector_population vector_exact_population arithmetic_exact_replay prior_exact_replay scope
trace_available trace_identity exact_first_skip raw_unchanged original_globals_unchanged
exact_load_population prior_census_exact predicate_exact_replay restricted_index_identity
""".split())
phase="setup"


def safe_failure(exc):
    label=str(exc)
    return ("gate="+label) if isinstance(exc,ValueError) and label in GATE_LABELS else ("class="+type(exc).__name__)


def calibrate(output):
    global phase
    phase="authored_calibration"
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-root-writer-authored-") as d:
        tmp=Path(d)
        for name,(source,loads,expected) in CASES.items():
            # The case names are authored and public, not original identifiers.
            print("GT_ROOT_WRITER_AUTHORED_CASE "+name,flush=True)
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            subprocess.run(["spirv-val","--target-env","vulkan1.1",str(binary)],check=True)
            rows=instructions(binary.read_bytes())
            actual=scan(binary,rows,loads)
            need(actual==expected,"calibration_case")
            results[name]=actual
    out=dict(status="AUTHORED_PRIVATE_ROOT_WRITER_CENSUS_PASS",
             validated_vulkan11=len(results),cases=results,unchanged_scanner=True,
             original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_ROOT_WRITER_CENSUS "+json.dumps(out,sort_keys=True),flush=True)


def diagnostic(a):
    global phase
    phase="receipt_authentication"
    cal=json.loads(read(a.root_calibration,256*1024))
    fail=json.loads(read(a.failed_actual,256*1024))
    need(fail["run"]==48413782717 and fail["conclusion"]=="failure" and fail["private_cleanup_pass"] and
         not fail["independent_aggregate_pass"] and not fail["artifact_published"],"calibration_receipt")
    need(cal["status"]=="AUTHORED_PRIVATE_ROOT_WRITER_CENSUS_PASS" and cal["validated_vulkan11"]==8 and
         cal["cases"]=={k:v[2] for k,v in CASES.items()} and cal["unchanged_scanner"] and
         not cal["original_read"] and not cal["original_edges_admitted"],"calibration_identity")
    phase="exact_prior_replay"
    def checked_scan(path,rows,loads):
        global phase
        print("GT_ROOT_WRITER_EXACT_FRONTIER_REPLAY_PASS",flush=True)
        phase="original_scan"
        result=scan(path,rows,loads)
        print("GT_ROOT_WRITER_EXPLICIT_SCAN_PASS",flush=True)
        phase="final_aggregate"
        return result
    g=dict(observe.__globals__)
    need(g["scan"] is scan,"scan_identity")
    g["scan"]=checked_scan
    clone=FunctionType(observe.__code__,g,observe.__name__,observe.__defaults__,observe.__closure__)
    result=clone(a)
    need(observe.__globals__["scan"] is scan,"scan_identity")
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","root-calibration","failed-actual","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.calibrate:
            need(a.output is not None,"authored_population")
            calibrate(a.output)
            return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"calibration_receipt")
        o=diagnostic(a)
    except Exception as exc:
        print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS_DIAGNOSTIC_FAILED phase="+phase+" "+safe_failure(exc),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
