"""Anonymous census of the exact sink-reachable frontier of the 60-edge overlay.

Probe actual typed terminal keys with the unchanged component tracer.
Count unique call result/lane keys separately from output-lane visits.
No call effects or new graph edges are admitted.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_struct_member_edge_overlay as member
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side, component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-struct-member-edge-overlay-actual-48500929607.json")
CALL_CLASSES={"selected_uniform_case","selected_constant_case","selected_mixed_case","selected_default","incomplete_return_partition","unknown_selector","unsupported_switch"}
STORAGE={0,1,2,3,4,5,6,7,8,9,10,11,12}


def width(types,t):
    op,a=types.get(t,(0,()))
    if op in (21,22):return 1
    if op==23 and len(a)==2 and a[1] in (2,3,4) and types.get(a[0],(0,()))[0] in (21,22):return a[1]
    return 0


def count_groups(rows):
    c=Counter(json.dumps(r,sort_keys=True) for r in rows)
    return [dict(count=n,observation=json.loads(k)) for k,n in sorted(c.items())]


def call_profile(index,cid,lanes):
    owner,call=index.callers[cid];ret,params,body=index.m.signature(call[2])
    w=width(index.m.types,ret)
    need(call[0]==ret and index.complete.get(cid)==ret and w>0 and all(0<=l<w for l in lanes) and len(params)==len(call[3:]) and all(index.complete.get(v)==t for v,(t,_) in zip(call[3:],params,strict=True)),"frontier_signature")
    result=switch.classify(index.m,owner,call)
    o=result["observation"];kind="unsupported_switch";chosen=[]
    literal=False;all_returns=False
    if o is not None:
        all_returns=bool(o["all_switch_targets_return"])
        reason,bits=selection.selector_check(index,owner,call)
        if o["selector_bits"] is not None:
            need(reason=="literal" and bits==o["selector_bits"],"frontier_selector_agreement")
            literal=True
        if not literal:kind="unknown_selector"
        elif not all_returns:kind="incomplete_return_partition"
        elif o["selected_kind"]=="default":kind="selected_default"
        elif o["selected_kind"]=="case":
            values=o["selected_return_lanes"]
            need(o["callee_memory_write_free_in_whitelist"] and len(values)==w,"frontier_return")
            element=index.m.types[ret][1][0]
            for lane in sorted(lanes):
                v=values[lane];need(v[0] in ("uniform","constant"),"frontier_origin")
                if v[0]=="uniform":
                    t=index.m.uniform_root(v[1])
                    need(t is not None and len(v[2])<=8,"frontier_uniform_root")
                    for z in v[2]:
                        need(type(z) is int and z>=0 and t is not None,"frontier_uniform_path")
                        t=index.m.child(t,z)
                    need(t==element,"frontier_uniform_type")
                else:
                    c=index.m.constant_lanes(v[1])
                    need(c is not None and 0<=v[2]<len(c[1]) and (c[0]==element or index.m.types.get(c[0],(0,()))[1][0]==element),"frontier_constant_type")
                chosen.append(v[0])
            kinds=set(chosen)
            kind="selected_uniform_case" if kinds=={"uniform"} else "selected_constant_case" if kinds=={"constant"} else "selected_mixed_case"
    need(kind in CALL_CLASSES,"frontier_call_class")
    return dict(classification=kind,result_width=w,reachable_result_lanes=len(lanes),blocks=sum(op==248 for op,_ in body),
                pointer_parameters=sum(index.m.types.get(t,(0,()))[0]==32 for t,_ in params),parameters=len(params),
                literal_agreement=literal,all_switch_targets_return=all_returns,
                selected_uniform_lanes=chosen.count("uniform"),selected_constant_lanes=chosen.count("constant"))


def load_profile(index,lid,lanes,classes):
    owner,block,at,a=index.loads[lid]
    pt=index.pointee(a[2]);q=index.resolve(a[2])
    sc=classes.get(lid,"unknown")
    need(sc=="unknown" or sc in STORAGE,"frontier_load_class")
    resolved_storage="unknown" if pt is None or pt[0] not in STORAGE else pt[0]
    root_kind="unresolved" if q is None else index.root_kind(q[0],owner)
    need(root_kind in ("unresolved","global_variable","local_variable","formal","foreign"),"frontier_root_kind")
    if q is not None:need(q[2]==a[0] and resolved_storage==index.roots[q[0]][1],"frontier_load_type")
    return dict(trace_storage=sc,typed_pointer_storage=resolved_storage,root_kind=root_kind,path_depth=None if q is None else len(q[1]),reachable_lanes=len(lanes))


def census(index,types,ops,constants,imports,seeds,targets,edges,classes,expected):
    # Candidate probes are precisely endpoints where the unchanged tracer
    # would terminate. Existing matrix targets retain precedence.
    callkeys={(i,n) for i,(op,t,a) in ops.items() if op==57 for n in range(width(types,t))}
    loadkeys={(i,n) for i,(op,t,a) in ops.items() if op==61 for n in range(width(types,t)) if (i,n) not in edges}
    ck=callkeys-set(targets);lk=loadkeys-set(targets)
    need(not ck&lk and len(ck)+len(lk)<=100000,"frontier_probe_bound")
    # Each sink output lane must occur only once; sets then count visits
    # exactly, even when the same SSA lane is used by multiple outputs.
    sinkids=[(s,b+n) for s,i,b in seeds for n in range(width(types,ops[i][1]))]
    need(len(sinkids)==len(set(sinkids)),"frontier_sink_identity")
    baseline,stats=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(stats==expected,"frontier_baseline")
    all_targets=dict(targets);all_targets.update({k:None for k in ck|lk})
    hits,probe=component_trace(types,ops,constants,imports,seeds,all_targets,edges,classes)
    need(all(hits[k]==v for k,v in baseline.items()),"frontier_target_preservation")
    calls={k:v for k,v in hits.items() if k in ck and v}
    loads={k:v for k,v in hits.items() if k in lk and v}
    cv=sum(map(len,calls.values()));lv=sum(map(len,loads.values()))
    terminal=Counter()
    for (i,n),sinks in loads.items():
        for label,_ in sinks:terminal[label+":storage:"+str(classes.get(i,"unknown"))]+=1
    f=dict(stats["frontier_opcodes"])
    if "57" in f:need(f.pop("57")==cv,"frontier_call_visits")
    else:need(cv==0,"frontier_call_visits")
    need(dict(terminal)==stats["terminal_loads"] and lv==sum(terminal.values()),"frontier_load_visits")
    need(probe["frontier_opcodes"]==f and not probe["terminal_loads"] and all(probe[k]==stats[k] for k in ("sinks","followed_loads","traversed_opcodes")),"frontier_probe_parity")
    bycall={};byload={}
    for i,n in calls:bycall.setdefault(i,set()).add(n)
    for i,n in loads:byload.setdefault(i,set()).add(n)
    callrows=[call_profile(index,i,ns) for i,ns in sorted(bycall.items())]
    loadrows=[load_profile(index,i,ns,classes) for i,ns in sorted(byload.items())]
    callgroups=count_groups(callrows);loadgroups=count_groups(loadrows)
    return dict(call_visits=cv,unique_call_results=len(bycall),unique_call_lanes=len(calls),unique_callees=len({index.callers[i][1][2] for i in bycall}),
                call_groups=callgroups,selected_uniform_case_lanes=sum(x["selected_uniform_lanes"] for x in callrows),
                selected_constant_case_lanes=sum(x["selected_constant_lanes"] for x in callrows),
                terminal_load_visits=lv,unique_terminal_loads=len(byload),unique_terminal_load_lanes=len(loads),terminal_groups=loadgroups,
                terminal_visits_by_sink_storage=dict(sorted(terminal.items())),other_frontier_visits=f,
                exact_probe_parity=True,original_target_hits=sum(bool(v) for v in baseline.values()))


def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-reachable-frontier-") as d:
        src=switch.FIXTURE
        a="%934 = OpFunctionCall %4 %4600 %902\nOpReturn"
        need(src.count(a)==1,"frontier_fixture")
        src=src.replace(a,"%934 = OpFunctionCall %4 %4600 %902\n%940 = OpVectorShuffle %4 %920 %920 0 0 0 0\n%941 = OpLoad %3 %31\n%942 = OpLoad %3 %31\nOpReturn")
        ix=selection.build_index(src,Path(d),"frontier")
        ix=join.Refined(ix.rows,ix.complete,ix.defs)
        ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
        types=ix.m.types;classes={941:6}
        seeds=[("position",940,0),("varying",920,0),("varying",921,4),("varying",922,8),("varying",923,12),("varying",925,16),("varying",929,20),("other",941,0),("other",942,1)]
        _,stats=component_trace(types,ops,{}, {},seeds,{}, {},classes)
        result=census(ix,types,ops,{}, {},seeds,{}, {},classes,stats)
        need((result["call_visits"],result["unique_call_results"],result["unique_call_lanes"],result["unique_callees"])==(28,6,24,4),"frontier_authored_calls")
        expected={"selected_uniform_case":2,"selected_default":1,"unknown_selector":1,"incomplete_return_partition":1,"unsupported_switch":1}
        got=Counter()
        for g in result["call_groups"]:got[g["observation"]["classification"]]+=g["count"]
        need(dict(got)==expected and result["selected_uniform_case_lanes"]==8 and result["selected_constant_case_lanes"]==0,"frontier_authored_class")
        need(result["terminal_load_visits"]==result["unique_terminal_loads"]==result["unique_terminal_load_lanes"]==2 and result["terminal_visits_by_sink_storage"]=={"other:storage:6":1,"other:storage:unknown":1},"frontier_authored_load")
        # Negative controls: visit-count drift and duplicate sink identity.
        for mode in ("wrong_visit_count","duplicate_sink"):
            changed=dict(stats);ss=list(seeds)
            if mode=="wrong_visit_count":changed["frontier_opcodes"]={"57":27}
            else:ss.append(seeds[0])
            try:census(ix,types,ops,{}, {},ss,{}, {},classes,changed)
            except ValueError:pass
            else:raise ValueError("frontier_authored_negative")
    report=dict(status="AUTHORED_OUTPUT_REACHABLE_CALL_FRONTIER_PASS",validated_vulkan11_modules=1,controls=3,result=result,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_REACHABLE_CALL_FRONTIER "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    actual=json.loads(read(RECEIPT,256*1024))
    need(actual["run"]==48500929607 and actual["conclusion"]=="success" and all(actual[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"frontier_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"reachable-call-frontier-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_REACHABLE_CALL_FRONTIER_PASS" and cal["controls"]==3 and not cal["original_read"],"frontier_calibration")
    indices=[];graphs=[]
    def capture_certify(index,keys):
        need(not indices,"frontier_index_capture");indices.append(index)
        return member.certify(index,keys)
    def capture_clone(fn,changes):
        if fn is trace_side and "same_block_memory_edges" in changes:
            def comp(types,ops,constants,imports,seeds,targets,edges,classes):
                r=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
                if len(edges)==60:
                    need(not graphs,"frontier_graph_capture")
                    graphs.append((types,ops,constants,imports,seeds,targets,edges,classes,r))
                return r
            return clone(fn,dict(changes,component_trace=comp))
        return clone(fn,changes)
    result=clone(member.observe,{"certify":capture_certify,"clone":capture_clone})(a)
    need(len(indices)==len(graphs)==1 and json.loads(read(a.output.parent/"struct-member-overlay.json",256*1024))==actual["observed"],"frontier_prior_replay")
    ix=indices[0];types,ops,constants,imports,seeds,targets,edges,classes,(reached,stats)=graphs[0]
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs and len(edges)==60 and stats==actual["observed"]["after"]["component"],"frontier_graph_identity")
    refined=join.Refined(ix.rows,ix.complete,ix.defs)
    census_result=census(refined,types,ops,constants,imports,seeds,targets,edges,classes,stats)
    need(census_result["call_visits"]==80 and census_result["terminal_load_visits"]==14 and census_result["original_target_hits"]==0 and read(p,1024*1024)==raw and member.observe.__globals__["clone"] is clone and member.observe.__globals__["certify"] is member.certify,"frontier_original_identity")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_REACHABLE_CALL_FRONTIER",prior_run=48500929607,exact_prior_replay=True,diagnostic_overlay_edges=60,**census_result,original_binary_unchanged=True,additional_edges_applied=0,original_edges_admitted=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"reachable-call-frontier.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_REACHABLE_CALL_FRONTIER "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--frontier-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--frontier-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                safe=set("frontier_signature frontier_selector_agreement frontier_return frontier_origin frontier_uniform_root frontier_uniform_path frontier_uniform_type frontier_constant_type frontier_call_class frontier_load_class frontier_root_kind frontier_load_type frontier_probe_bound frontier_sink_identity frontier_baseline frontier_target_preservation frontier_call_visits frontier_load_visits frontier_probe_parity frontier_receipt frontier_calibration frontier_index_capture frontier_graph_capture frontier_prior_replay frontier_graph_identity frontier_original_identity".split())
                print("GT_REACHABLE_FRONTIER_GATE "+(str(exc) if str(exc) in safe else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
