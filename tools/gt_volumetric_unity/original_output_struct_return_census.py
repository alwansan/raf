"""Anonymous exact output struct-return/member census.

Observe the already accepted blocking store identities without changing the
historical analyzer. Classify the exact selected struct members and all
static return sites. Do not add memory, aggregate, or call-return edges.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import FunctionType

from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_pointer_call_structure import shape, index_roots, pointer_origin
from tools.gt_volumetric_unity.original_private_caller_interval_census import positions
from tools.gt_volumetric_unity.original_private_output_store_frontier_census import (
    observe as prior_observe, capture_store_rejections, predicates, definitions)
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def clone(fn,changes):
    g=dict(fn.__globals__);g.update(changes)
    return FunctionType(fn.__code__,g,fn.__name__,fn.__defaults__,fn.__closure__)


def census(rows,complete,defs,endpoints):
    m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"struct_type_index")
    m.values.update(complete)
    variables,loads,stores,calls,entries,first=positions(rows)
    roots,chains,callers=index_roots(m,rows)
    known_defs={}
    for op,a in rows:
        if op in (44,57,59,61,65,66,67,70,80,81,82,83) and len(a)>=2:
            need(a[1] not in known_defs and complete.get(a[1])==a[0],"struct_definition_index")
            known_defs[a[1]]=(op,a)
    constant_int={}
    for op,a in rows:
        if op==43 and len(a)==3 and m.types.get(a[0]) in ((21,(32,0)),(21,(32,1))) and a[2]<2**31:
            constant_int[a[1]]=a[2]
    groups=Counter();used_calls=set();used_callees=set();used_roots=set();used_members=set();used_returns=set()
    for (lid,lane),(root,path,store) in sorted(endpoints.items()):
        need(lid in loads and root in variables and len(path)==1 and type(path[0]) is int and path[0]>=0,"struct_load_path")
        owner,block,at,la=loads[lid]
        lt,_,lp=la
        var_owner,var=variables[root]
        need(len(la)==3 and var_owner==owner and var[2]==7 and m.width(lt) in (2,4) and 0<=lane<m.width(lt),"struct_load_scope")
        rt=m.types.get(var[0],(0,()))
        need(rt[0]==32 and len(rt[1])==2 and rt[1][0]==7,"struct_root_type")
        st=rt[1][1];kind,members=m.types.get(st,(0,()))
        member=path[0]
        need(kind==30 and 0<=member<len(members) and members[member]==lt,"struct_member_type")
        need(complete.get(lp) is not None and m.types.get(complete[lp])==(32,(7,lt)),"struct_member_pointer")
        # Reconcile the actual binary path independently of the historical ptr.
        ptr_op,ptr_args=known_defs.get(lp,(0,()))
        need(ptr_op in (65,66) and len(ptr_args)==4 and ptr_args[2]==root and constant_int.get(ptr_args[3])==member,"struct_exact_access_chain")
        need(len(store)==2 and store[0]==root and complete.get(store[1])==st and defs.get(store[1])=="OpFunctionCall","struct_store")
        value=store[1]
        need(value in callers and callers[value][0]==owner,"struct_call_owner")
        call=callers[value][1]
        need(call[0]==st and call[1]==value,"struct_call_type")
        callee=call[2]
        sig=m.signature(callee)
        need(sig is not None,"struct_signature")
        ret,params,body=sig
        need(ret==st and len(call[3:])==len(params) and all(complete.get(arg)==t for arg,(t,_) in zip(call[3:],params,strict=True)),"struct_signature_exact")
        exact_stores=[x for x in stores if x[0]==owner and x[1]==block and x[2]<at and x[3]==store]
        exact_calls=[x for x in calls if x[3]==call]
        need(len(exact_stores)==len(exact_calls)==1 and exact_calls[0][0:2]==(owner,block) and exact_calls[0][2]<exact_stores[0][2],"struct_call_store_order")
        need(0<len(body)<=20000,"struct_body_bound")
        returns=[(i,a) for i,(op,a) in enumerate(body) if op==254]
        need(0<len(returns)<=64 and all(len(a)==1 and complete.get(a[0])==st for i,a in returns),"struct_returns_exact")
        result_groups=Counter()
        for i,ra in returns:
            rv=ra[0];used_returns.add((callee,i))
            rop,rargs=known_defs.get(rv,(0,()))
            selected=None;local_origin="not_load"
            classification="unresolved_return_definition"
            if rop in (44,80) and len(rargs)==len(members)+2 and rargs[0]==st and all(complete.get(v)==t for v,t in zip(rargs[2:],members,strict=True)):
                selected=rargs[2+member]
                classification="exact_construct_member_operand"
            elif rop==61 and len(rargs)>=3:
                local_origin=pointer_origin(m,roots,chains,callee,rargs[2])
                classification="whole_struct_reload"
            elif rop==57:
                classification="nested_struct_call"
            elif rop==82:
                classification="composite_insert_unresolved"
            elif rop==83:
                classification="composite_copy_unresolved"
            record=dict(return_definition=defs.get(rv,"unknown"),return_value_shape=shape(m,complete.get(rv)),
                classification=classification,selected_member_operand_type_exact=selected is not None and complete.get(selected)==lt,
                selected_member_operand_definition=defs.get(selected,"unknown") if selected is not None else "not_resolved",
                return_load_pointer_origin=local_origin)
            result_groups[json.dumps(record,sort_keys=True)]+=1
        # All output remains anonymous; a direct composite operand is a
        # structural observation only, never an admitted call-return edge.
        record=dict(load_width=m.width(lt),root_member_count=len(members),selected_member_shape=shape(m,lt),
            call_argument_count=len(params),pointer_parameter_count=sum(m.types.get(t,(0,()))[0]==32 for t,_ in params),
            callee_blocks=sum(op==248 for op,_ in body),callee_nested_call_sites=sum(op==57 for op,_ in body),
            callee_load_sites=sum(op==61 for op,_ in body),callee_store_sites=sum(op==62 for op,_ in body),
            return_sites=len(returns),return_groups=[dict(sites=n,observation=json.loads(k)) for k,n in sorted(result_groups.items())],
            call_store_same_block_order=True,exact_member_pointer=True,call_signature_exact=True)
        groups[json.dumps(record,sort_keys=True)]+=1
        used_calls.add(value);used_callees.add(callee);used_roots.add(root);used_members.add((root,member))
    need(sum(groups.values())==len(endpoints)==6,"struct_lane_partition")
    return dict(terminal_lanes=6,distinct_terminal_loads=len({k[0] for k in endpoints}),
        distinct_store_roots=len(used_roots),distinct_struct_calls=len(used_calls),distinct_callees=len(used_callees),
        distinct_selected_members=len(used_members),distinct_static_return_sites=len(used_returns),
        groups=[dict(lanes=n,observation=json.loads(k)) for k,n in sorted(groups.items())])


def authored_source(mode):
    header=HEADER.replace("%20 = OpVariable", """%40 = OpTypeVector %3 2
%41 = OpTypeStruct %4 %40
%42 = OpTypePointer Function %41
%43 = OpTypePointer Function %4
%44 = OpTypePointer Function %40
%45 = OpTypeFunction %41
%46 = OpConstant %13 1
%47 = OpConstantComposite %40 %9 %10
%20 = OpVariable""",1)
    main=function(100,"%310 = OpVariable %42 Function\n%110 = OpFunctionCall %41 %200\nOpStore %310 %110\n%320 = OpAccessChain %43 %310 %14\n%300 = OpLoad %4 %320\n%321 = OpAccessChain %44 %310 %46\n%301 = OpLoad %40 %321")
    construct="%202 = OpCompositeConstruct %41 %11 %47\n"
    if mode=="construct":
        body=construct+"OpReturnValue %202\n"
    elif mode=="reload":
        body="%203 = OpVariable %42 Function\n"+construct+"OpStore %203 %202\n%204 = OpLoad %41 %203\nOpReturnValue %204\n"
    elif mode=="nested":
        body="%202 = OpFunctionCall %41 %220\nOpReturnValue %202\n"
    else:raise ValueError("authored_mode")
    callee="%200 = OpFunction %41 None %45\n%201 = OpLabel\n"+body+"OpFunctionEnd\n"
    extra="%220 = OpFunction %41 None %45\n%221 = OpLabel\n%222 = OpCompositeConstruct %41 %11 %47\nOpReturnValue %222\nOpFunctionEnd\n" if mode=="nested" else ""
    return header+main+callee+extra


def calibrate(output):
    global phase
    phase="authored_struct_returns"
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-output-struct-") as d:
        tmp=Path(d)
        for mode,expected in (("construct","exact_construct_member_operand"),("reload","whole_struct_reload"),("nested","nested_struct_call")):
            asm=tmp/(mode+".spvasm");bin=tmp/(mode+".spv")
            asm.write_text(authored_source(mode),encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(bin)],check=True)
            rows=instructions(bin.read_bytes());complete=validated_index(bin,rows);defs=definitions(bin,complete)
            endpoints={(lid,lane):(310,(member,),(310,110)) for lid,member,width in ((300,0,4),(301,1,2)) for lane in range(width)}
            result=census(rows,complete,defs,endpoints)
            need(result["distinct_struct_calls"]==result["distinct_callees"]==result["distinct_store_roots"]==result["distinct_static_return_sites"]==1 and result["distinct_selected_members"]==result["distinct_terminal_loads"]==2,"authored_population")
            for g in result["groups"]:
                o=g["observation"];r=o["return_groups"][0]["observation"]
                need(r["classification"]==expected and g["lanes"]==o["load_width"] and o["root_member_count"]==2 and o["return_sites"]==1,"authored_return_shape")
                need(r["selected_member_operand_type_exact"] is (mode=="construct"),"authored_member_scope")
                if mode=="reload":need(r["return_load_pointer_origin"]=="caller_local_whole","authored_reload")
            cases[mode]=result
    o=dict(status="AUTHORED_OUTPUT_STRUCT_RETURN_CENSUS_PASS",validated_vulkan11=3,
           cases=cases,original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_STRUCT_RETURN_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    prior=json.loads(read(a.frontier_actual,256*1024))
    cal=json.loads(read(a.struct_calibration,256*1024))
    need(prior["run"]==48428029371 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] and prior["authored_calibration_independent_pass"] and prior["private_cleanup_pass"],"frontier_actual")
    expected=prior["observed"]
    need(expected["terminal_output_lanes"]==6 and expected["distinct_terminal_loads"]==2 and expected["diagnostic_overlay_edges"]==48 and len(expected["groups"])==2 and all(g["observation"]["full_value_definition"]=="OpFunctionCall" and g["observation"]["full_value_shape"]=="struct" and g["observation"]["full_value_pointee_match"] and g["observation"]["load_path_depth"]==1 and g["observation"]["store_path_depth"]==0 and g["observation"]["store_destination_direct"] for g in expected["groups"]),"frontier_exact")
    need(cal["status"]=="AUTHORED_OUTPUT_STRUCT_RETURN_CENSUS_PASS" and cal["validated_vulkan11"]==3 and set(cal["cases"])=={"construct","reload","nested"} and not cal["original_read"] and not cal["original_edges_admitted"],"struct_calibration")
    phase="exact_frontier_replay"
    endpoints={};captures=[]
    def wrapped(*args):
        need(not captures,"struct_capture_scope")
        def capture(types,ops,variables,ptr,complete,defs,m,load,lane,target,store,stored_type,store_lanes):
            r=predicates(types,ops,variables,ptr,complete,defs,m,load,lane,target,store,stored_type,store_lanes)
            root,path=ptr(ops[load][2][0])
            key=(load,lane)
            need(key not in endpoints and r["full_value_definition"]=="OpFunctionCall" and r["full_value_pointee_match"],"struct_capture_identity")
            endpoints[key]=(root,path,store)
            return r
        need(capture_store_rejections.__globals__["predicates"] is predicates,"struct_predicate_identity")
        result=clone(capture_store_rejections,{"predicates":capture})(*args)
        captures.append(True)
        return result
    need(prior_observe.__globals__["capture_store_rejections"] is capture_store_rejections,"struct_observer_identity")
    result=clone(prior_observe,{"capture_store_rejections":wrapped})(a)
    need(result==expected and len(captures)==1 and len(endpoints)==6,"struct_exact_replay")
    need(prior_observe.__globals__["capture_store_rejections"] is capture_store_rejections and capture_store_rejections.__globals__["predicates"] is predicates,"struct_observer_identity")
    phase="struct_return_census"
    p=a.private/"1/named.spv";raw=read(p,1024*1024);rows=instructions(raw)
    complete=typed_disassembly(p,rows);defs=definitions(p,complete)
    observed=census(rows,complete,defs,endpoints)
    need(read(p,1024*1024)==raw,"struct_binary_identity")
    return dict(status="OBSERVED_ORIGINAL_OUTPUT_STRUCT_RETURN_CENSUS",prior_run=48428029371,
        exact_frontier_replayed=True,exact_selected_member_identity=True,exact_static_return_site_partition=True,
        **observed,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,
        structural_census_only=True,original_edges_admitted=False,aggregate_edges_added=False,
        call_return_edges_added=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,
        negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","diagnostic-failure","profile-control","root-actual","interval-calibration",
              "interval-actual","declaration-calibration","declaration-actual","overlay-calibration","overlay-failure",
              "parity-failure","overlay-actual","output-calibration","frontier-actual","struct-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("struct_type_index struct_definition_index struct_load_path struct_load_scope struct_root_type struct_member_type struct_member_pointer struct_exact_access_chain struct_store struct_call_owner struct_call_type struct_signature struct_signature_exact struct_call_store_order struct_body_bound struct_returns_exact struct_lane_partition authored_mode authored_population authored_return_shape authored_member_scope authored_reload frontier_actual frontier_exact struct_calibration struct_capture_scope struct_capture_identity struct_predicate_identity struct_observer_identity struct_exact_replay struct_binary_identity".split())
    try:
        if a.calibrate:calibrate(a.output);return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"struct_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_OUTPUT_STRUCT_RETURN_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_STRUCT_RETURN_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
