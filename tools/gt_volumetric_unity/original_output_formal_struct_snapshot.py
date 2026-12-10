"""Conservative census of the two sink-reachable formal member lanes.

Authenticate the same-block whole-struct SSA snapshot before the unique call.
A snapshot candidate is not a transitive memory or runtime equivalence proof.
No original graph edges are inserted; only anonymous partitions leave CI.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_terminal_writer_frontier as terminal
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-terminal-writer-frontier-actual-48512018251.json")
DECISIONS=set("unsupported_formal non_entry_block callee_writer_or_barrier nonunique_call unsupported_actual other_pointer_alias caller_writer_or_barrier caller_not_whole_load source_not_local_ssa source_pointer_unresolved source_alias exact_snapshot_candidate".split())


def classify(ix,lid,n):
    f,b,p,a=ix.loads[lid]
    w=frontier.width(ix.m.types,a[0])
    need(len(a)==3 and w in (2,3,4) and 0<=n<w and ix.complete.get(lid)==a[0],"formal_load")
    q=ix.resolve(a[2])
    o=dict(decision="unsupported_formal",call_sites=None,callee_boundary=None,caller_boundary=None,source_root_kind=None,source_storage=None,source_path_depth=None,source_boundary=None,source_writer_shape=None,source_writer_definition=None,source_same_block=False)
    if q is None:return o
    r,path,t=q
    pt=ix.pointee(r)
    if len(path)!=1 or t!=a[0] or ix.roots[r]!=(f,7,"formal") or pt is None or pt[0]!=7 or ix.m.types.get(pt[1],(0,()))[0]!=30 or ix.m.child(pt[1],path[0])!=t:return o
    st=pt[1];target=path+(n,)
    ret,params,body=ix.m.signature(f)
    if not body or body[0][0]!=248 or tuple(body[0][1])!=(b,):
        o["decision"]="non_entry_block";return o
    why,_,_,_=ix.backward(f,b,p,r,target)
    o["callee_boundary"]=why
    if why!="entry_without_writer":
        o["decision"]="callee_writer_or_barrier";return o
    found=[i for i,(typ,formal) in enumerate(params) if formal==r]
    need(len(found)==1 and params[found[0]][0]==ix.complete.get(r),"formal_parameter")
    sites=[(cf,cb,cp,c) for cf,cb,cp,c in ix.calls if c[2]==f]
    o["call_sites"]=len(sites)
    if len(sites)!=1:
        o["decision"]="nonunique_call";return o
    cf,cb,cp,c=sites[0]
    need(ix.callers.get(c[1])==(cf,c) and c[0]==ret and len(c[3:])==len(params) and all(ix.complete.get(v)==typ for v,(typ,_) in zip(c[3:],params,strict=True)),"formal_call_identity")
    actual=c[3+found[0]]
    z=ix.resolve(actual)
    if z is None or z!=(actual,(),st) or ix.pointee(actual)!=(7,st) or ix.roots.get(actual)!=(cf,7,"variable"):
        o["decision"]="unsupported_actual";return o
    for j,v in enumerate(c[3:]):
        if j==found[0] or ix.pointee(v) is None:continue
        other=ix.resolve(v)
        if other is None or other[0]==actual or ix.roots.get(other[0])!=(cf,7,"variable"):
            o["decision"]="other_pointer_alias";return o
    why,store,dest,skip=ix.backward(cf,cb,cp,actual,target)
    o["caller_boundary"]=why
    if why!="covering_store":
        o["decision"]="caller_writer_or_barrier";return o
    if dest!=(actual,(),st) or len(store)!=2 or store[0]!=actual or ix.complete.get(store[1])!=st or ix.defs.get(store[1])!="OpLoad" or store[1] not in ix.loads:
        o["decision"]="caller_not_whole_load";return o
    sp=cp-1-skip
    need(ix.rows[sp]==(62,store) and sum(sf==cf and sb==cb and pos==sp and a0==store for sf,sb,pos,a0 in ix.stores)==1,"formal_store_identity")
    sf,sb,lp,la=ix.loads[store[1]]
    if sf!=cf or sb!=cb or not lp<sp<cp or len(la)!=3 or la[0]!=st or ix.complete.get(la[1])!=st:
        o["decision"]="source_not_local_ssa";return o
    need(ix.rows[lp]==(61,la),"formal_source_identity")
    o["source_same_block"]=True
    src=ix.resolve(la[2]);spt=ix.pointee(la[2])
    if src is None or spt is None or spt[1]!=st or src[2]!=st or ix.roots.get(src[0],(None,None,None))[1]!=spt[0]:
        o["decision"]="source_pointer_unresolved";return o
    sr,base,_=src
    kind=ix.root_kind(sr,cf)
    o.update(source_root_kind=kind,source_storage=spt[0],source_path_depth=len(base))
    if sr==actual or kind not in ("local_variable","global_variable","formal"):
        o["decision"]="source_alias";return o
    s=terminal.scan(ix,cf,cb,lp,sr,base+target)
    o.update(source_boundary=s["first_boundary"],source_writer_shape=s["writer_shape"],source_writer_definition=s["writer_definition"],decision="exact_snapshot_candidate")
    return o


def census(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    baseline,actual=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(actual==stats,"formal_baseline")
    keys={(i,n) for i,(op,t,a) in ops.items() if op==61 for n in range(frontier.width(types,t)) if (i,n) not in edges and (i,n) not in targets}
    need(len(keys)<=100000,"formal_probe_bound")
    hits,probe=component_trace(types,ops,constants,imports,seeds,dict(targets)|{k:None for k in keys},edges,classes)
    need(all(hits[k]==v for k,v in baseline.items()) and not probe["terminal_loads"] and all(probe[k]==stats[k] for k in ("sinks","followed_loads","traversed_opcodes","frontier_opcodes")),"formal_probe")
    all_loads={k:v for k,v in hits.items() if k in keys and v}
    counts=Counter()
    formal={}
    for (i,n),sinks in all_loads.items():
        for label,_ in sinks:counts[label+":storage:"+str(classes.get(i,"unknown"))]+=1
        profile=frontier.load_profile(ix,i,{n},classes)
        if profile["typed_pointer_storage"]==7 and profile["root_kind"]=="formal":
            formal[i,n]=sinks
    need(dict(counts)==stats["terminal_loads"],"formal_visit_partition")
    rows=[classify(ix,i,n) for i,n in sorted(formal)]
    partition=Counter(x["decision"] for x in rows)
    need(set(partition)<=DECISIONS and sum(partition.values())==len(formal),"formal_partition")
    return dict(terminal_lanes=len(all_loads),terminal_visits=sum(counts.values()),formal_loads=len({i for i,n in formal}),formal_lanes=len(formal),formal_visits=sum(map(len,formal.values())),partition=dict(sorted(partition.items())),groups=frontier.count_groups(rows),exact_probe_parity=True,additional_memory_edges=0)


def fixture(mode):
    h=join.HEADER.replace("%20 = OpVariable","%40 = OpTypeStruct %4 %4\n%41 = OpTypePointer Function %40\n%42 = OpTypePointer Function %4\n%43 = OpTypeFunction %1 %41\n%44 = OpConstant %13 1\n%45 = OpConstantComposite %40 %11 %12\n%46 = OpTypeFunction %1 %41 %41\n%20 = OpVariable",1)
    main="%200 = OpVariable %41 Function\n%201 = OpVariable %41 Function\nOpStore %200 %45\n%210 = OpLoad %40 %200\nOpStore %201 %210\n%211 = OpFunctionCall %1 %220 %201"
    callee="%220 = OpFunction %1 None %43\n%221 = OpFunctionParameter %41\n%222 = OpLabel\n%230 = OpAccessChain %42 %221 %44\n%300 = OpLoad %4 %230\nOpReturn\nOpFunctionEnd\n"
    helper=""
    if mode=="caller_partial":
        main=main.replace("%211 =","%212 = OpAccessChain %42 %201 %44\nOpStore %212 %11\n%211 =")
    if mode=="caller_barrier":
        main=main.replace("%211 =","%213 = OpFunctionCall %1 %240\n%211 =")
        helper=join.function(240,"")
    if mode=="source_barrier":
        main=main.replace("%210 =","%213 = OpFunctionCall %1 %240\n%210 =")
        helper=join.function(240,"")
    if mode=="callee_write":
        callee=callee.replace("%300 =","OpStore %230 %12\n%300 =")
    if mode=="formal_alias":
        main=main.replace("%220 %201","%220 %201 %201")
        callee=callee.replace("None %43","None %46").replace("%222 = OpLabel","%223 = OpFunctionParameter %41\n%222 = OpLabel")
    if mode=="multiple_call":
        main+="\n%214 = OpFunctionCall %1 %220 %201"
    if mode=="not_load":
        main=main.replace("OpStore %201 %210","OpStore %201 %45")
    if mode=="callee_nonentry":
        callee=callee.replace("%230 =","OpBranch %224\n%224 = OpLabel\n%230 =")
    return h+join.function(100,main)+callee+helper


def calibrate(out):
    expected={"exact":"exact_snapshot_candidate","source_barrier":"exact_snapshot_candidate","caller_partial":"caller_not_whole_load","caller_barrier":"caller_writer_or_barrier","callee_write":"callee_writer_or_barrier","formal_alias":"other_pointer_alias","multiple_call":"nonunique_call","not_load":"caller_not_whole_load","callee_nonentry":"non_entry_block"}
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-formal-struct-snapshot-") as d:
        for mode,want in expected.items():
            i=selection.build_index(fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            _,stats=component_trace(ix.m.types,ops,{}, {},seeds,{}, {},{})
            r=census(ix,ix.m.types,ops,{}, {},seeds,{}, {},{},stats)
            need((r["terminal_lanes"],r["terminal_visits"],r["formal_loads"],r["formal_lanes"],r["formal_visits"])==(4,4,1,4,4) and r["partition"]=={want:4},"formal_authored_partition")
            if want=="exact_snapshot_candidate":
                need(all(g["observation"]["source_boundary"]==("call_barrier" if mode=="source_barrier" else "covering_store") and g["observation"]["source_same_block"] and g["observation"]["source_root_kind"]=="local_variable" for g in r["groups"]),"formal_authored_source")
            cases[mode]=r
    report=dict(status="AUTHORED_OUTPUT_FORMAL_STRUCT_SNAPSHOT_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_FORMAL_STRUCT_SNAPSHOT "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48512018251 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"formal_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"formal-struct-snapshot-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_FORMAL_STRUCT_SNAPSHOT_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==9 and not cal["original_read"],"formal_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"formal_capture")
        captures.append(args)
        return terminal.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(terminal.observe,{"inspect":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"terminal-writer-frontier.json",256*1024))==old["observed"],"formal_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"formal_binary")
    before=(dict(edges),dict(targets))
    c=census(*captures[0])
    need((c["terminal_lanes"],c["terminal_visits"],c["formal_loads"],c["formal_lanes"],c["formal_visits"])==(5,14,1,2,8),"formal_original_population")
    need((edges,targets)==before and read(p,1024*1024)==raw and terminal.observe.__globals__["inspect"] is terminal.inspect,"formal_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_FORMAL_STRUCT_SNAPSHOT",prior_run=48512018251,exact_prior_replay=True,diagnostic_overlay_edges=60,prior_exact_uniform_lanes=32,**c,original_binary_unchanged=True,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"formal-struct-snapshot.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_FORMAL_STRUCT_SNAPSHOT "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--formal-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--formal-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                safe=set("formal_load formal_parameter formal_call_identity formal_store_identity formal_source_identity formal_baseline formal_probe_bound formal_probe formal_visit_partition formal_partition formal_authored_partition formal_authored_source formal_receipt formal_calibration formal_capture formal_prior_replay formal_binary formal_original_population formal_unchanged".split())
                print("GT_FORMAL_STRUCT_SNAPSHOT_GATE "+(str(exc) if str(exc) in safe else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
