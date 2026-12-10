"""Exact selected-switch return SSA to immutable Uniform target join.

This diagnostic composes the already verified sink-to-call probes with an
independent typed selected-arm SSA walk. Never substitute equal addresses
for equal SSA load endpoints. Original tracer, binary and memory graph remain
unchanged. Only anonymous counts and sink-lane sets are published.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-reachable-call-frontier-actual-48504042464.json")


def load_origin(ix,lid,lane):
    f,b,p,a=ix.loads[lid]
    need(len(a)==3 and ix.complete.get(lid)==a[0],"uniform_load_type")
    q=ix.resolve(a[2]);pt=ix.pointee(a[2])
    need(q is not None and pt==(2,a[0]) and ix.roots.get(q[0])==(None,2,"variable") and q[2]==a[0],"uniform_load_pointer")
    w=ix.m.width(a[0]);need(w in (1,2,3,4) and 0<=lane<w,"uniform_load_lane")
    root,path,t=q
    st=ix.m.uniform_root(root);need(st is not None,"uniform_root")
    for j in path:
        need(st is not None and type(j) is int and j>=0,"uniform_path")
        st=ix.m.child(st,j)
    need(st==t,"uniform_path_type")
    return root,path+((lane,) if w>1 else ())


def selected(ix,cid):
    owner,call=ix.callers[cid]
    profile=frontier.call_profile(ix,cid,set(range(ix.m.width(call[0]))))
    if profile["classification"]!="selected_uniform_case":return None
    r=switch.classify(ix.m,owner,call)["observation"]
    why,bits=selection.selector_check(ix,owner,call)
    need(why=="literal" and bits==r["selector_bits"],"uniform_selector")
    rt,params,body=ix.m.signature(call[2]);w=ix.m.width(rt)
    blocks={};label=None
    for op,a in body:
        if op==248:label=a[0];blocks[label]=[]
        else:blocks[label].append((op,a))
    sw=next(iter(blocks.values()))[-1]
    need(sw[0]==251,"uniform_switch")
    cases=dict(zip(sw[1][2::2],sw[1][3::2],strict=True))
    need(bits in cases and len(cases)*2+2==len(sw[1]),"uniform_case")
    label=cases[bits];rows=blocks[label]
    need(rows[-1][0]==254 and len(rows[-1][1])==1,"uniform_return")
    env={}
    def get(v):
        return env.get(v)
    for op,a in rows[:-1]:
        if op in (65,66):continue
        t,id_,*args=a
        need(id_ not in env and ix.complete.get(id_)==t,"uniform_ssa_type")
        if op==61:
            f,b,_,words=ix.loads[id_]
            need(f==call[2] and b==label and words==a,"uniform_selected_load")
            env[id_]=[(id_,n,load_origin(ix,id_,n)) for n in range(ix.m.width(t))]
        elif op==80:
            vals=[get(x) for x in args]
            if any(v is None for v in vals):return None
            need(len(args)==ix.m.width(t) and all(len(v)==1 for v in vals),"uniform_construct")
            env[id_]=[v[0] for v in vals]
        elif op==81:
            need(len(args)==2,"uniform_extract")
            x,n=args;v=get(x)
            if v is None:return None
            need(0<=n<len(v),"uniform_extract_lane")
            env[id_]=[v[n]]
        elif op==83:
            need(len(args)==1,"uniform_copy")
            v=get(args[0])
            if v is None:return None
            env[id_]=v[:]
        else:raise ValueError("uniform_opcode")
        need(len(env[id_])==ix.m.width(t),"uniform_ssa_width")
    vals=get(rows[-1][1][0])
    need(vals is not None and len(vals)==w,"uniform_return_width")
    need(all(v[2]==(p[1],tuple(p[2])) and p[0]=="uniform" for v,p in zip(vals,r["selected_return_lanes"],strict=True)),"uniform_independent_origin")
    return {(cid,n):(lid,lane,origin) for n,(lid,lane,origin) in enumerate(vals)}


def target_origin(ix,ops,key,seen=()):
    lid,lane=key
    need(key not in seen and len(seen)<32 and lid in ops,"uniform_target_key")
    op,t,a=ops[lid]
    need(ix.complete.get(lid)==t and 0<=lane<ix.m.width(t),"uniform_target_type")
    if op==61:return load_origin(ix,lid,lane)
    if op==83 and len(a)==1:
        return target_origin(ix,ops,(a[0],lane),seen+(key,))
    if op in (81,77) and len(a)==2 and lane==0:
        n=a[1] if op==81 else ix.m.int_constants.get(a[1],(None,None))[1]
        need(type(n) is int,"uniform_target_extract")
        return target_origin(ix,ops,(a[0],n),seen+(key,))
    raise ValueError("uniform_target_opcode")


def target_index(ix,ops,targets):
    by_member={};by_ordinal={};by_origin={}
    for key,(ordinal,path) in targets.items():
        root,full=target_origin(ix,ops,key)
        need(type(ordinal) is int and ordinal>=0 and len(full)==3 and tuple(path)==full[1:] and all(0<=n<4 for n in path),"uniform_target_path")
        member=(root,full[0])
        need(by_member.get(member,ordinal)==ordinal and by_ordinal.get(ordinal,member)==member,"uniform_target_ambiguity")
        by_member[member]=ordinal;by_ordinal[ordinal]=member
        by_origin.setdefault((root,full),set()).add(key)
    return by_member,by_origin


def compose(ix,types,ops,constants,imports,seeds,targets,edges,classes,expected):
    old_hits,stats=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(stats==expected,"uniform_baseline")
    callkeys={(i,n) for i,(op,t,a) in ops.items() if op==57 for n in range(frontier.width(types,t))}
    ck=callkeys-set(targets)
    need(len(ck)<=100000,"uniform_probe_bound")
    hits,probe=component_trace(types,ops,constants,imports,seeds,dict(targets)|{k:None for k in ck},edges,classes)
    need(all(hits[k]==v for k,v in old_hits.items()),"uniform_probe_preservation")
    reachable={k:v for k,v in hits.items() if k in ck and v}
    visit_count=sum(map(len,reachable.values()))
    need(visit_count==stats["frontier_opcodes"].get("57",0),"uniform_call_visits")
    need(probe["frontier_opcodes"]=={k:v for k,v in stats["frontier_opcodes"].items() if k!="57"} and all(probe[k]==stats[k] for k in ("sinks","followed_loads","terminal_loads","traversed_opcodes")),"uniform_probe_parity")
    members,origins=target_index(ix,ops,targets)
    mappings={}
    for cid in sorted({i for i,n in reachable}):
        m=selected(ix,cid)
        if m:mappings.update(m)
    matched={};partition=Counter();uniform_sources=set()
    for k,sinks in reachable.items():
        if k not in mappings:partition["unsupported_return"]+=1;continue
        lid,lane,origin=mappings[k];key=(lid,lane)
        uniform_sources.add(key)
        need(load_origin(ix,lid,lane)==origin,"uniform_source_identity")
        if key in targets:need(key in origins.get(origin,set()),"uniform_source_identity")
        if key in targets:
            need(target_origin(ix,ops,key)==origin,"uniform_exact_target")
            partition["exact_target_load"]+=1;matched[k]=key
        elif (origin[0],origin[1][0]) in members:
            partition["target_member_without_exact_load"]+=1
        else:partition["other_uniform_member"]+=1
    need(sum(partition.values())==len(reachable),"uniform_partition")
    # Compose only certified exact SSA matches, never an address-only alias.
    projected={k:set(v) for k,v in old_hits.items()}
    for k,t in matched.items():projected[t].update(reachable[k])
    # Independent inverse mapping/probe for each exact target key. This does
    # not alter memory_edges or synthesize a replacement SPIR-V instruction.
    for t in set(matched.values()):
        keys={k for k,v in matched.items() if v==t}
        sub,_=component_trace(types,ops,constants,imports,seeds,dict(targets)|{k:None for k in keys},edges,classes)
        want=set(old_hits[t])
        for k in keys:want.update(sub[k])
        need(want==projected[t],"uniform_inverse_probe")
    rows=[]
    for ordinal in sorted({n for n,p in targets.values()}):
        keys={k for k,(n,p) in targets.items() if n==ordinal}
        used={k for k in keys if projected[k]}
        sinks=set().union(*(projected[k] for k in used)) if used else set()
        rows.append(dict(typed_target_lanes=len(keys),baseline_reachable_lanes=sum(bool(old_hits[k]) for k in keys),
            projected_reachable_lanes=len(used),projected_storage_elements=len({targets[k][1] for k in used}),
            position_lanes=sorted(l for s,l in sinks if s=="position"),
            varying_lanes=sorted(l for s,l in sinks if s=="varying")))
    return dict(call_visits=visit_count,unique_call_lanes=len(reachable),selected_uniform_lanes=len(set(reachable)&set(mappings)),
        unique_uniform_source_lanes=len(uniform_sources),partition=dict(sorted(partition.items())),
        distinct_exact_target_load_lanes=len(set(matched.values())),exact_target_call_visits=sum(len(reachable[k]) for k in matched),
        target_rows=rows,exact_probe_parity=True,inverse_probe_parity=True,additional_memory_edges=0)


def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-selected-uniform-join-") as d:
        ix=selection.build_index(switch.FIXTURE,Path(d),"uniform")
        ix=join.Refined(ix.rows,ix.complete,ix.defs)
        types=ix.m.types;ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
        seeds=[("position",920,0),("varying",921,0),("other",922,0),("other",923,4),("other",925,8),("other",929,12)]
        # Authored matrix member 1, column 2, exact scalar SSA loads.
        target={(i,0):(0,(2,n)) for n,i in enumerate((1075,1077,1079,1081))}
        # Array column 20 also has typed Uniform origins but is not a matrix target.
        need(set(selected(ix,920))=={(920,n) for n in range(4)} and selected(ix,922) is None and selected(ix,923) is None and selected(ix,925) is None and selected(ix,929) is None,"uniform_authored_selection")
        classes={}
        _,s=component_trace(types,ops,{}, {},seeds,target,{},classes)
        exact=compose(ix,types,ops,{}, {},seeds,target,{},classes,s)
        need(exact["partition"]=={"exact_target_load":4,"other_uniform_member":4,"unsupported_return":16} and exact["distinct_exact_target_load_lanes"]==4 and exact["target_rows"]==[dict(typed_target_lanes=4,baseline_reachable_lanes=0,projected_reachable_lanes=4,projected_storage_elements=4,position_lanes=[0,1,2,3],varying_lanes=[])],"uniform_authored_exact")
        # A different selected column is not equal merely because it is in the same member.
        other={(i,0):(0,(1,n)) for n,i in enumerate((1063,1065,1067,1069))}
        _,s=component_trace(types,ops,{}, {},seeds,other,{},classes)
        unmatched=compose(ix,types,ops,{}, {},seeds,other,{},classes,s)
        need(unmatched["partition"]=={"other_uniform_member":4,"target_member_without_exact_load":4,"unsupported_return":16} and unmatched["distinct_exact_target_load_lanes"]==0,"uniform_authored_unmatched")
        for mode in ("wrong_path","ambiguous_member"):
            bad=dict(target)
            if mode=="wrong_path":bad[(1075,0)]=(0,(2,1))
            else:bad[(1075,0)]=(1,(2,0))
            try:target_index(ix,ops,bad)
            except ValueError:pass
            else:raise ValueError("uniform_authored_reject")
        # Independently exercise vector load, extract and copy on a validated
        # fixture replacing one selected scalar-construct arm.
        original="%1074 = OpAccessChain %10 %30 %41 %42 %40\n%1075 = OpLoad %3 %1074\n%1076 = OpAccessChain %10 %30 %41 %42 %41\n%1077 = OpLoad %3 %1076\n%1078 = OpAccessChain %10 %30 %41 %42 %42\n%1079 = OpLoad %3 %1078\n%1080 = OpAccessChain %10 %30 %41 %42 %43\n%1081 = OpLoad %3 %1080\n%1082 = OpCompositeConstruct %4 %1075 %1077 %1079 %1081\nOpReturnValue %1082"
        replacement="%1074 = OpAccessChain %9 %30 %41 %42\n%1075 = OpLoad %4 %1074\n%1077 = OpCompositeExtract %3 %1075 0\n%1079 = OpCompositeExtract %3 %1075 1\n%1080 = OpCompositeExtract %3 %1075 2\n%1081 = OpCompositeExtract %3 %1075 3\n%1082 = OpCompositeConstruct %4 %1077 %1079 %1080 %1081\n%1083 = OpCopyObject %4 %1082\nOpReturnValue %1083"
        need(switch.FIXTURE.count(original)==1,"uniform_fixture")
        ix=selection.build_index(switch.FIXTURE.replace(original,replacement),Path(d),"vector")
        ix=join.Refined(ix.rows,ix.complete,ix.defs)
        ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
        target={(1075,n):(0,(2,n)) for n in range(4)}
        _,s=component_trace(ix.m.types,ops,{}, {},seeds,target,{},classes)
        vector=compose(ix,ix.m.types,ops,{}, {},seeds,target,{},classes,s)
        need(vector==exact,"uniform_authored_vector")
    report=dict(status="AUTHORED_OUTPUT_SELECTED_UNIFORM_JOIN_PASS",validated_vulkan11_modules=2,controls=5,exact=exact,unmatched=unmatched,vector_equal_scalar=True,wrong_path_rejected=True,ambiguous_member_rejected=True,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_SELECTED_UNIFORM_JOIN "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    actual=json.loads(read(RECEIPT,256*1024))
    need(actual["run"]==48504042464 and actual["conclusion"]=="success" and all(actual[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"uniform_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"selected-uniform-join-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_SELECTED_UNIFORM_JOIN_PASS" and cal["controls"]==5 and cal["validated_vulkan11_modules"]==2 and not cal["original_read"],"uniform_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"uniform_capture")
        captures.append(args)
        return frontier.census(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(frontier.observe,{"census":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"reachable-call-frontier.json",256*1024))==actual["observed"],"uniform_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"uniform_binary_identity")
    before=dict(edges);t0=dict(targets)
    r=compose(*captures[0])
    need(r["call_visits"]==80 and r["unique_call_lanes"]==r["selected_uniform_lanes"]==32 and not r["partition"].get("unsupported_return") and len(r["target_rows"])==2 and all(x["typed_target_lanes"]==16 and x["baseline_reachable_lanes"]==0 for x in r["target_rows"]),"uniform_original_partition")
    need(edges==before and targets==t0 and read(p,1024*1024)==raw and frontier.observe.__globals__["census"] is frontier.census,"uniform_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_SELECTED_UNIFORM_JOIN",prior_run=48504042464,exact_prior_replay=True,diagnostic_overlay_edges=60,**r,original_binary_unchanged=True,original_edges_admitted=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"selected-uniform-join.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_SELECTED_UNIFORM_JOIN "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--uniform-join-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--uniform-join-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                safe=set("uniform_load_type uniform_load_pointer uniform_load_lane uniform_root uniform_path uniform_path_type uniform_selector uniform_switch uniform_case uniform_return uniform_ssa_type uniform_selected_load uniform_construct uniform_extract uniform_extract_lane uniform_copy uniform_opcode uniform_ssa_width uniform_return_width uniform_independent_origin uniform_target_key uniform_target_type uniform_target_extract uniform_target_opcode uniform_target_path uniform_target_ambiguity uniform_baseline uniform_probe_bound uniform_probe_preservation uniform_call_visits uniform_probe_parity uniform_source_identity uniform_exact_target uniform_partition uniform_inverse_probe uniform_receipt uniform_calibration uniform_capture uniform_prior_replay uniform_binary_identity uniform_original_partition uniform_unchanged".split())
                print("GT_SELECTED_UNIFORM_JOIN_GATE "+(str(exc) if str(exc) in safe else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
