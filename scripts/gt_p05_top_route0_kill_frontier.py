#!/usr/bin/env python3
"""Conservative CFG kill frontier and sampled-image descriptor origins.
Graph reachability is structural, not feasible paths or invocation evidence.
No original identifiers, source values or disassembly in the safe result.
"""
import argparse, contextlib, json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_output_provenance as prior

need=prior.need
RECEIPT=prior.BASE/"p05-top-route0-output-provenance-actual-49369637849.json"
BRANCH={"OpBranch","OpBranchConditional","OpSwitch"}
TERMINAL={"OpKill","OpReturn","OpReturnValue","OpUnreachable","OpTerminateInvocation"}
RETURN={"OpReturn","OpReturnValue"}

def previous():
    r=json.loads(RECEIPT.read_text()); q=r["observed"]
    need(r["run"]==49369637849 and r["head"]=="fcf4a9704a3a511b1a34f858de28d0de7787cdae" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    need(q["exact_prior_host_replay"] and q["exact_draw_shader_hashes"] and q["conservative_static_analysis_only"] and [x["kill_instructions"] for x in q["rows"]]==[1,0,0,0] and [x["image_read_or_sample_results"] for x in q["rows"]]==[7,0,7,7] and all(not x["unsupported_categories"] and not x["unknown_load_roots"] and not x["unknown_store_roots"] for x in q["rows"]),"prior_scope")
    return q

def closure(seeds,edges):
    seen=set();todo=list(seeds)
    while todo:
        x=todo.pop()
        if x not in seen:
            seen.add(x);todo.extend(edges(x))
    return seen

def analyze(dis,old):
    defs={};variables={};instructions=[];blocks={};entries=[];functions=[]
    loc={};builtins=set();sets={};bindings={};fn=None;block=None
    for line in dis.splitlines():
        line=line.strip()
        if not line or line.startswith(";"):continue
        m=prior.LINE.fullmatch(line);need(m is not None,"instruction_parse")
        ident,op,raw=m.groups();raw=raw or "";args=prior.ID.findall(raw)
        if ident:
            need(ident not in defs,"duplicate_id");defs[ident]=(op,args)
        if op=="OpEntryPoint":
            need(raw.startswith("Fragment ") and bool(args),"entry_model");entries.append(args[0])
        if op=="OpVariable":
            variables[ident]=raw.split()[1]
        if op=="OpDecorate":
            t=raw.split()
            if len(t)>=3 and t[1]=="BuiltIn":builtins.add(t[0])
            if len(t)==3 and t[1] in ("Location","DescriptorSet","Binding"):
                target={"Location":loc,"DescriptorSet":sets,"Binding":bindings}[t[1]]
                need(t[0] not in target,"duplicate_decoration");target[t[0]]=int(t[2])
        if op=="OpFunction":
            need(fn is None and ident is not None,"function_parse");fn=ident;functions.append(ident);block=None
        elif op=="OpFunctionEnd":
            need(fn is not None,"function_end");fn=None;block=None
        elif op=="OpLabel":
            need(fn is not None and ident is not None,"label_parse");block=ident;blocks[block]=[]
        elif block is not None:
            if op not in ("OpLine","OpNoLine"):blocks[block].append((ident,op,args))
        instructions.append((ident,op,args))
    need(len(entries)==len(functions)==1 and entries==functions and blocks and fn is None,"single_inlined_fragment")
    need(not old["unsupported_categories"] and not old["unknown_load_roots"] and not old["unknown_store_roots"],"unsupported_prior_graph")
    def root(ptr):
        seen=set()
        while ptr not in variables:
            need(ptr in defs and ptr not in seen,"pointer_root");seen.add(ptr);op,args=defs[ptr]
            need(op in prior.ACCESS and len(args)>=2,"pointer_alias");ptr=args[1]
        return ptr
    stores={};colors=[];sample_ids=set()
    for ident,op,args in instructions:
        if op=="OpStore":
            r=root(args[0]);stores.setdefault(r,[]).append(args[1])
            if variables[r]=="Output" and loc.get(r)==0:colors.append(args[1])
        if ident and op.startswith(prior.SAMPLES):sample_ids.add(ident)
    def data(seeds):
        def edges(x):
            need(x in defs,"unknown_data_operand")
            op,args=defs[x];return args+stores.get(root(args[1]),[]) if op=="OpLoad" else args
        return closure(seeds,edges)
    def summarize(ids):
        return dict(sample_results=len(ids&sample_ids),
                    input_varying_variables=sum(variables.get(x)=="Input" and x not in builtins for x in ids),
                    input_builtin_variables=sum(variables.get(x)=="Input" and x in builtins for x in ids),
                    uniform_variables=sum(variables.get(x)=="Uniform" for x in ids),
                    resource_variables=sum(variables.get(x)=="UniformConstant" for x in ids),
                    push_constant_variables=sum(variables.get(x)=="PushConstant" for x in ids),
                    storage_buffer_variables=sum(variables.get(x)=="StorageBuffer" for x in ids))
    successors={};terms={};predicates={};reverse={x:set() for x in blocks}
    for block,body in blocks.items():
        need(bool(body) and body[-1][1] in BRANCH|TERMINAL and all(op not in BRANCH|TERMINAL for _,op,_ in body[:-1]),"terminator")
        _,op,args=body[-1];terms[block]=op
        if op=="OpBranch":
            need(len(args)==1,"branch");targets=args
        elif op=="OpBranchConditional":
            need(len(args)==3,"conditional");predicates[block]=args[0];targets=args[1:]
        elif op=="OpSwitch":
            need(len(args)>=2,"switch");predicates[block]=args[0];targets=args[1:]
        else:targets=[]
        successors[block]=set(targets)
        need(successors[block]<=blocks.keys(),"target")
        for t in targets:reverse[t].add(block)
    reachable=closure([next(iter(blocks))],lambda x:successors[x])
    kills={x for x in reachable if terms[x]=="OpKill"};returns={x for x in reachable if terms[x] in RETURN}
    may_kill=closure(kills,lambda x:reverse[x]&reachable);may_return=closure(returns,lambda x:reverse[x]&reachable)
    direct=[];frontier=[];kill_vs_return=[]
    for b in predicates:
        if b not in reachable:continue
        targets=successors[b];yes=targets&may_kill;no=targets-may_kill
        if targets&kills:direct.append(b)
        if yes and no:
            frontier.append(b)
            if no&may_return:kill_vs_return.append(b)
    color=data(colors); allpred=data(predicates.values()); front=data(predicates[x] for x in frontier); direct_data=data(predicates[x] for x in direct)
    need(summarize(color)==old["color_data"] and summarize(allpred)==old["all_branch_predicate_data"] and len(predicates)==old["branch_or_switch_predicates"] and len(sample_ids)==old["image_read_or_sample_results"] and len(kills)==old["kill_instructions"],"independent_prior_reconciliation")
    def descriptor_type(x):
        op,args=defs[x];need(op=="OpVariable" and bool(args),"variable_type")
        t=args[0];seen=set()
        while t not in seen:
            seen.add(t);op,args=defs[t]
            if op in ("OpTypePointer","OpTypeArray","OpTypeRuntimeArray"):
                need(bool(args),"descriptor_type");t=args[0];continue
            return {"OpTypeImage":"image","OpTypeSampler":"sampler","OpTypeSampledImage":"combined"}.get(op,"other")
        raise ValueError("descriptor_type_cycle")
    families=("image","sampler","combined","other")
    def resource_set(ids):
        return {x for x in ids if variables.get(x)=="UniformConstant"}
    def descriptor_counts(ids):
        resources=resource_set(ids)
        paired={x for x in resources if x in sets and x in bindings}
        addresses={(sets[x],bindings[x]) for x in paired}
        return dict(resource_roots=len(resources),typed={f:sum(descriptor_type(x)==f for x in resources) for f in families},
                    both_set_and_binding=len(paired),distinct_set_binding_pairs=len(addresses))
    samples=[]
    # Module-local order only; no SPIR-V ID or source name leaves the runner.
    for ident,op,args in instructions:
        if ident not in sample_ids:continue
        need(len(args)>=2,"sample_operand")
        origins=data([args[1]]);d=descriptor_counts(origins)
        samples.append(dict(ordinal=len(samples),operand_descriptors=d,in_color_data=ident in color,in_kill_frontier_data=ident in front,in_direct_kill_predicate_data=ident in direct_data))
    need(len(samples)==len(sample_ids) and len(front&sample_ids)<=len(allpred&sample_ids),"sample_reconciliation")
    return dict(blocks=len(blocks),reachable_blocks=len(reachable),reachable_kill_blocks=len(kills),reachable_return_blocks=len(returns),
                reachable_conditional_or_switch_blocks=len(set(predicates)&reachable),direct_kill_target_conditionals=len(direct),
                structural_kill_frontier_conditionals=len(frontier),kill_frontier_with_nonkill_return_conditionals=len(kill_vs_return),
                frontier_data=summarize(front),direct_kill_predicate_data=summarize(direct_data),
                frontier_color_shared_sample_results=len(front&color&sample_ids),frontier_color_shared_resource_roots=len(resource_set(front)&resource_set(color)),
                frontier_descriptors=descriptor_counts(front),color_descriptors=descriptor_counts(color),samples=samples,
                graph_reachability_not_path_feasibility=True,source_identifiers_published=False)

def selftest():
    previous();prior.selftest()
    fixture="""OpEntryPoint Fragment %30 "main" %3 %9
%1 = OpTypeFloat 32
%2 = OpTypePointer Input %1
%3 = OpVariable %2 Input
%4 = OpTypeImage %1 2D 0 0 0 1 Unknown
%5 = OpTypePointer UniformConstant %4
%6 = OpVariable %5 UniformConstant
OpDecorate %6 DescriptorSet 0
OpDecorate %6 Binding 1
%7 = OpTypePointer Output %1
%9 = OpVariable %7 Output
OpDecorate %9 Location 0
%10 = OpTypeSampler
%11 = OpTypePointer UniformConstant %10
%12 = OpVariable %11 UniformConstant
OpDecorate %12 DescriptorSet 0
OpDecorate %12 Binding 2
%13 = OpTypeSampledImage %4
%14 = OpTypeVoid
%15 = OpTypeFunction %14
%30 = OpFunction %14 None %15
%31 = OpLabel
%16 = OpLoad %1 %3
%17 = OpLoad %4 %6
%18 = OpLoad %10 %12
%19 = OpSampledImage %13 %17 %18
%20 = OpImageSampleImplicitLod %1 %19 %16
OpBranchConditional %16 %32 %33
%32 = OpLabel
OpBranch %34
%33 = OpLabel
OpBranch %34
%34 = OpLabel
OpBranchConditional %20 %35 %36
%35 = OpLabel
OpKill
%36 = OpLabel
OpStore %9 %20
OpReturn
OpFunctionEnd
"""
    q=analyze(fixture,prior.graph(fixture))
    need(q["reachable_kill_blocks"]==1 and q["structural_kill_frontier_conditionals"]==1 and q["direct_kill_target_conditionals"]==1 and q["kill_frontier_with_nonkill_return_conditionals"]==1 and q["frontier_color_shared_sample_results"]==1,"fixture_frontier")
    need(q["samples"][0]["operand_descriptors"]==dict(resource_roots=2,typed={"image":1,"sampler":1,"combined":0,"other":0},both_set_and_binding=2,distinct_set_binding_pairs=2),"fixture_descriptors")
    other=fixture.replace("OpKill","OpReturn")
    q=analyze(other,prior.graph(other));need(q["structural_kill_frontier_conditionals"]==0 and not q["samples"][0]["in_kill_frontier_data"],"fixture_no_kill")
    other=fixture.replace("Binding 2","Binding 1")
    q=analyze(other,prior.graph(other));need(q["samples"][0]["operand_descriptors"]["distinct_set_binding_pairs"]==1,"fixture_alias")
    try:analyze(fixture.replace("OpBranch %34","OpBranch %99",1),prior.graph(fixture))
    except ValueError:pass
    else:raise AssertionError("missing target accepted")
    print("GT_P05_TOP_ROUTE0_KILL_FRONTIER_CONTROLS_PASS")

def actual(a):
    expected=previous();captures=[];original=prior.graph
    def capture(dis):
        q=original(dis);captures.append(analyze(dis,q));return q
    with patch.object(prior,"graph",capture):
        replay=prior.actual(a)
    need(replay==expected and len(captures)==4,"exact_prior_replay")
    rows=[dict(kind=r["kind"],shader_sha256=r["shader_sha256"],fragment_sha256=r["fragment_sha256"],**q) for r,q in zip(replay["rows"],captures,strict=True)]
    need([r["reachable_kill_blocks"] for r in rows]==[1,0,0,0] and all(not r["structural_kill_frontier_conditionals"] for r in rows[1:]),"kill_negative")
    return dict(status="OBSERVED_P05_TOP_ROUTE0_KILL_FRONTIER",prior_run=49369637849,prior_draw_run=49344785065,exact_prior_provenance_replay=True,rows=rows,structural_only=True,actual_discard_execution_verified=False,material_or_runtime_binding_verified=False,zero_output_cause_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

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
        print("GT_P05_TOP_ROUTE0_KILL_FRONTIER_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        safe={"instruction_parse","duplicate_id","entry_model","duplicate_decoration","function_parse","function_end","label_parse","single_inlined_fragment","unsupported_prior_graph","pointer_root","pointer_alias","unknown_data_operand","terminator","branch","conditional","switch","target","independent_prior_reconciliation","variable_type","descriptor_type","descriptor_type_cycle","sample_operand","sample_reconciliation","exact_prior_replay","kill_negative","paths"}
        print("GT_P05_TOP_ROUTE0_KILL_FRONTIER_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
