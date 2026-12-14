#!/usr/bin/env python3
"""Static, conservative fragment def-use provenance for exact route0 shader arms.
No lane, path, numeric, runtime binding or causal equivalence inference.
"""
import argparse, contextlib, json, re
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_fragment_discriminator as old

BASE, need = old.BASE, old.need
HOST=BASE/"p05-top-route0-fragment-discriminator-actual-49308244310.json"
DRAW=BASE/"p05-top-route0-sentinel-draw-actual-49344785065.json"
ID=re.compile(r"%\d+\b")
LINE=re.compile(r"^(?:(%\d+)\s*=\s*)?(Op\w+)(?:\s+(.*))?$")
ACCESS={"OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyObject"}
SAMPLES=("OpImageSample","OpImageSparseSample","OpImageFetch","OpImageSparseFetch","OpImageGather","OpImageSparseGather","OpImageDrefGather","OpImageRead","OpImageSparseRead")
STORAGE=("Input","Uniform","UniformConstant","PushConstant","StorageBuffer","Output","Private","Function","Workgroup")

def previous():
    h=json.loads(HOST.read_text()); d=json.loads(DRAW.read_text()); v=d["observed"]["view"]
    need(h["run"]==49308244310 and h["conclusion"]=="success" and h["actual_observed"] and h["independent_aggregate_pass"] and h["cleanup_pass"],"host_receipt")
    need(d["run"]==49344785065 and d["conclusion"]=="success" and d["actual_observed"] and d["diagnostic_gate_pass"] and d["independent_aggregate_pass"] and d["cleanup_pass"] and d["artifact_api_and_upload_log_digest_agree"],"draw_receipt")
    need(d["sentinel_finite_zero_class_only"] and d["bypass_background_independent_output_observed"] and v["sentinel_classified_pixels"]==181 and v["sentinel_exact_marker_coverage"] and v["repeated_readbacks_byte_exact"],"draw_scope")
    need(not d["actual_game_visual_repair_verified"] and not d["observed"]["original_unmodified_runtime_values_verified"] and not any(d[k] for k in ("production","game","device","XAPK")),"draw_scope")
    need(d["source_stage"]["diagnostic_shader_sha256"]==[r["shader_sha256"] for r in h["observed"]["rows"]],"shader_identity")
    return h

def graph(dis):
    defs={}; variables={}; instructions=[]; builtin=set(); location={}; unsupported=set()
    for line in dis.splitlines():
        line=line.strip()
        if not line or line.startswith(";"): continue
        m=LINE.fullmatch(line)
        need(m is not None,"instruction_parse")
        ident,op,raw=m.groups(); raw=raw or ""
        args=ID.findall(raw)
        if ident:
            need(ident not in defs,"duplicate_id")
            defs[ident]=(op,args)
        if op=="OpVariable":
            t=raw.split()
            need(ident is not None and len(t)>=2,"variable_parse")
            variables[ident]=t[1]
        elif op=="OpDecorate":
            t=raw.split()
            if len(t)>=3 and t[1]=="BuiltIn":builtin.add(t[0])
            if len(t)==3 and t[1]=="Location":location[t[0]]=int(t[2])
        elif op in {"OpMemberDecorate","OpGroupDecorate","OpGroupMemberDecorate"}:
            if "BuiltIn" in raw or "Location" in raw or op!="OpMemberDecorate":
                unsupported.add("aggregate_or_group_decoration")
        if op in {"OpFunctionCall","OpFunctionParameter","OpCopyMemory","OpCopyMemorySized","OpImageWrite"} or op.startswith("OpAtomic"):
            unsupported.add("interprocedural_or_indirect_memory")
        instructions.append((ident,op,args))
    def root(ptr):
        seen=set()
        while ptr not in variables:
            if ptr in seen or ptr not in defs:return None
            seen.add(ptr); op,args=defs[ptr]
            if op not in ACCESS or len(args)<2:return None
            ptr=args[1]
        return ptr
    stores={}; output=[]; controls=[]; unknown_loads=unknown_stores=0
    for ident,op,args in instructions:
        if op=="OpStore":
            need(len(args)>=2,"store_parse")
            r=root(args[0])
            if r is None:unknown_stores+=1;continue
            stores.setdefault(r,[]).append(args[1])
            if variables[r]=="Output":
                output.append((r,args[1]))
        if op=="OpLoad":
            need(len(args)>=2,"load_parse")
            if root(args[1]) is None:unknown_loads+=1
        if op in {"OpBranchConditional","OpSwitch"}:
            need(bool(args),"control_parse");controls.append(args[0])
    if unknown_loads or unknown_stores:unsupported.add("unresolved_pointer_roots")
    if any(variables[v] not in STORAGE for v in variables):unsupported.add("unclassified_storage")
    if any(r not in location and r not in builtin for r,_ in output):unsupported.add("unresolved_output_location")
    def walk(seeds):
        seen=set(); pending=list(seeds)
        while pending:
            ident=pending.pop()
            if ident in seen:continue
            seen.add(ident)
            if ident not in defs:
                unsupported.add("undefined_operand");continue
            op,args=defs[ident];pending.extend(args)
            if op=="OpLoad":
                r=root(args[1])
                if r is not None:pending.extend(stores.get(r,()))
        return seen
    def summarize(seen):
        return dict(sample_results=sum(1 for i in seen if i in defs and defs[i][0].startswith(SAMPLES)),
                    input_varying_variables=sum(1 for i in seen if variables.get(i)=="Input" and i not in builtin),
                    input_builtin_variables=sum(1 for i in seen if variables.get(i)=="Input" and i in builtin),
                    uniform_variables=sum(1 for i in seen if variables.get(i)=="Uniform"),
                    resource_variables=sum(1 for i in seen if variables.get(i)=="UniformConstant"),
                    push_constant_variables=sum(1 for i in seen if variables.get(i)=="PushConstant"),
                    storage_buffer_variables=sum(1 for i in seen if variables.get(i)=="StorageBuffer"))
    color=[v for r,v in output if location.get(r)==0]
    need(bool(color),"no_color_output")
    data=summarize(walk(color)); ctrl=summarize(walk(controls))
    count=sum(1 for _,op,_ in instructions if op.startswith(SAMPLES))
    need(data["sample_results"]<=count and ctrl["sample_results"]<=count,"sample_population")
    return dict(color_location0_stores=len(color),other_output_stores=len(output)-len(color),
                image_read_or_sample_results=count,branch_or_switch_predicates=len(controls),
                kill_instructions=sum(op=="OpKill" for _,op,_ in instructions),
                color_data=data,all_branch_predicate_data=ctrl,unknown_load_roots=unknown_loads,
                unknown_store_roots=unknown_stores,unsupported_categories=sorted(unsupported),
                conservative_same_root_store_union=True,exact_lane_or_path_dependency_verified=False)

def selftest():
    previous()
    fixture="""%1 = OpTypeFloat 32
%2 = OpTypePointer Input %1
%3 = OpVariable %2 Input
%4 = OpTypePointer Uniform %1
%5 = OpVariable %4 Uniform
%6 = OpTypePointer UniformConstant %1
%7 = OpVariable %6 UniformConstant
%8 = OpTypePointer Output %1
%9 = OpVariable %8 Output
OpDecorate %9 Location 0
%10 = OpTypePointer Function %1
%11 = OpVariable %10 Function
%12 = OpLoad %1 %3
%13 = OpLoad %1 %5
%14 = OpLoad %1 %7
%15 = OpImageSampleImplicitLod %1 %14 %12
OpStore %11 %15
%16 = OpLoad %1 %11
%17 = OpFAdd %1 %16 %13
%18 = OpImageSampleImplicitLod %1 %14 %12
%19 = OpVariable %2 Input
%20 = OpLoad %1 %19
OpBranchConditional %20 %21 %22
%21 = OpLabel
OpKill
%22 = OpLabel
OpStore %9 %17
"""
    r=graph(fixture)
    need(r["color_data"]==dict(sample_results=1,input_varying_variables=1,input_builtin_variables=0,uniform_variables=1,resource_variables=1,push_constant_variables=0,storage_buffer_variables=0),"fixture_data")
    need(r["image_read_or_sample_results"]==2 and r["all_branch_predicate_data"]["input_varying_variables"]==1 and r["all_branch_predicate_data"]["sample_results"]==0 and r["kill_instructions"]==1 and not r["unsupported_categories"],"fixture_control")
    r=graph(fixture.replace("OpStore %9 %17","OpStore %9 %12"))
    need(r["color_data"]["sample_results"]==0 and r["color_data"]["uniform_variables"]==0,"fixture_dead_sample")
    r=graph(fixture+"%23 = OpLoad %1 %24\n")
    need(r["unknown_load_roots"]==1 and "unresolved_pointer_roots" in r["unsupported_categories"],"fixture_unresolved")
    try:graph(fixture.replace("Location 0","Location 1"))
    except ValueError:pass
    else:raise AssertionError("wrong target accepted")
    print("GT_P05_TOP_ROUTE0_OUTPUT_PROVENANCE_CONTROLS_PASS")

def actual(a):
    prior=previous(); compiled=[]; original=old.compile_shader
    def capture(raw,root,stage,entry):
        binary,dis=original(raw,root,stage,entry)
        if stage=="frag":compiled.append((old.mesh.sha(raw),old.mesh.sha(binary),graph(dis)))
        return binary,dis
    with patch.object(old,"compile_shader",capture):
        observed=old.actual(a)
    need(observed==prior["observed"],"exact_host_replay")
    need(len(compiled)==4,"arm_count")
    rows=[]
    for (shader_hash,fragment_hash,agg),p in zip(compiled,prior["observed"]["rows"],strict=True):
        need(shader_hash==p["shader_sha256"] and fragment_hash==p["fragment_sha256"] and agg["kill_instructions"]==p["kill"],"compiled_identity")
        rows.append(dict(kind=p["kind"],shader_sha256=shader_hash,fragment_sha256=fragment_hash,**agg))
    marker=rows[1]
    need(marker["color_data"]["sample_results"]==marker["color_data"]["resource_variables"]==marker["color_data"]["uniform_variables"]==0,"marker_negative")
    return dict(status="OBSERVED_P05_TOP_ROUTE0_STATIC_OUTPUT_PROVENANCE",prior_host_run=49308244310,prior_draw_run=49344785065,route_ordinal=0,exact_prior_host_replay=True,exact_draw_shader_hashes=True,rows=rows,
                conservative_static_analysis_only=True,branch_predicates_not_path_specific=True,resource_binding_or_zero_cause_verified=False,original_unmodified_values_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fixed-fragment-value-preflight-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_OUTPUT_PROVENANCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_P05_TOP_ROUTE0_OUTPUT_PROVENANCE_BLOCKED type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
