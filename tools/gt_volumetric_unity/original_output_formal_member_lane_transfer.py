"""Bounded formal member lane transfer, without modifying the original graph."""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_formal_struct_snapshot as snapshot
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-formal-struct-snapshot-actual-48515474212.json")


def transfer(ix,lid,lane):
    o=snapshot.classify(ix,lid,lane)
    if o["decision"]!="exact_snapshot_candidate":
        return None,o["decision"]
    if o["source_boundary"]!="covering_store":
        return None,"source_"+o["source_boundary"]
    if o["source_root_kind"]!="local_variable" or o["source_storage"]!=7:
        return None,"unsupported_source_root"
    f,b,p,a=ix.loads[lid]
    r,path,t=ix.resolve(a[2])
    ret,params,body=ix.m.signature(f)
    st=ix.pointee(r)[1]
    target=path+(lane,)
    # Require exact typed float vector, not an integer vector or aggregate.
    op,ta=ix.m.types[t]
    if op!=23 or len(ta)!=2 or ix.m.types.get(ta[0])!=(22,(32,)):
        return None,"unsupported_vector_type"
    pi=[i for i,(_,v) in enumerate(params) if v==r]
    sites=[(cf,cb,cp,c) for cf,cb,cp,c in ix.calls if c[2]==f]
    need(len(pi)==len(sites)==1,"transfer_unique_call")
    cf,cb,cp,c=sites[0]
    actual=c[3+pi[0]]
    why,store,dest,skip=ix.backward(cf,cb,cp,actual,target)
    need(why=="covering_store" and dest==(actual,(),st) and len(store)==2,"transfer_actual")
    sp=cp-1-skip
    need(ix.rows[sp]==(62,store),"transfer_actual_site")
    sf,sb,lp,la=ix.loads[store[1]]
    need(sf==cf and sb==cb and lp<sp<cp and len(la)==3 and la[0]==st,"transfer_snapshot")
    sr,base,sty=ix.resolve(la[2])
    if sty!=st or ix.roots.get(sr)!=(cf,7,"variable") or sr==actual:
        return None,"unsupported_source_root"
    why,writer,dest,skip=ix.backward(cf,cb,lp,sr,base+target)
    if why!="covering_store":
        return None,"source_"+why
    # Only a direct full vector member store is supported. Component,
    # whole-struct, overlapping or differently typed writes stay blocked.
    if dest!=(sr,base+path,t) or len(writer)!=2:
        return None,"source_not_exact_member"
    wid=writer[1]
    if ix.complete.get(wid)!=t or ix.defs.get(wid)!="OpLoad" or wid not in ix.loads:
        return None,"source_not_vector_load"
    wp=lp-1-skip
    wf,wb,wl,wa=ix.loads[wid]
    if wf!=cf or wb!=cb or not wl<wp<lp or len(wa)!=3 or wa[0]!=t:
        return None,"source_load_order"
    if ix.pointee(wa[2]) is None or ix.pointee(wa[2])[1]!=t:
        return None,"source_load_pointer_type"
    # Independently identify the exact lexical store/load events and type.
    need(ix.rows[wp]==(62,writer) and ix.rows[wl]==(61,wa),"transfer_writer_identity")
    need(sum((ef,eb,ep,ea)==(cf,cb,wp,writer) for ef,eb,ep,ea in ix.stores)==1,"transfer_writer_site")
    need(ix.resolve(writer[0])==dest and ix.m.child(st,path[0])==t and ix.complete.get(lid)==ix.complete.get(wid)==t,"transfer_member_type")
    need(lid!=wid and 0<=lane<ta[1],"transfer_lane")
    return (wid,lane),"exact_vector_load_lane"


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    old,base=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(base==stats,"transfer_baseline")
    keys={(i,n) for i,(op,t,a) in ops.items() if op==61 for n in range(frontier.width(types,t)) if (i,n) not in edges and (i,n) not in targets}
    need(len(keys)<=100000,"transfer_bound")
    hits,probe=component_trace(types,ops,constants,imports,seeds,dict(targets)|{k:None for k in keys},edges,classes)
    need(all(hits[k]==v for k,v in old.items()) and not probe["terminal_loads"] and all(probe[k]==stats[k] for k in ("sinks","followed_loads","traversed_opcodes","frontier_opcodes")),"transfer_probe")
    terminals={k:v for k,v in hits.items() if k in keys and v}
    counts=Counter()
    formal={}
    for (i,n),sinks in terminals.items():
        for label,_ in sinks:counts[label+":storage:"+str(classes.get(i,"unknown"))]+=1
        q=frontier.load_profile(ix,i,{n},classes)
        if q["typed_pointer_storage"]==7 and q["root_kind"]=="formal":
            formal[i,n]=sinks
    need(dict(counts)==stats["terminal_loads"],"transfer_partition")
    mapped={};partition=Counter();local_probes=0
    for (i,n),sinks in sorted(formal.items()):
        dst,reason=transfer(ix,i,n)
        partition[reason]+=1
        if dst is None:continue
        need(dst[0] in ops and ops[dst[0]][0]==61 and ops[dst[0]][1]==ops[i][1] and dst[1]==n and (i,n) not in edges,"transfer_endpoint")
        # One isolated edge, one exact source probe, no original sink/graph mutation.
        local,_=component_trace(types,ops,constants,imports,[("local",i,0)],{dst:None},{(i,n):dst},classes)
        need(local[dst]=={("local",n)},"transfer_local_probe")
        local_probes+=1
        mapped[i,n]=dst
    # Check old graph is still the exact baseline; no overlay admitted.
    again,replay=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(again==old and replay==stats and sum(partition.values())==len(formal),"transfer_unchanged")
    return dict(terminal_lanes=len(terminals),terminal_visits=sum(counts.values()),formal_lanes=len(formal),
        formal_visits=sum(map(len,formal.values())),partition=dict(sorted(partition.items())),
        exact_vector_load_lanes=len(mapped),unique_source_lanes=len(set(mapped.values())),
        unique_source_loads=len({x for x,n in mapped.values()}),local_probe_matches=local_probes,
        unchanged_baseline=True,exact_probe_parity=True,additional_memory_edges=0)


def fixture(mode):
    if mode in ("caller_partial","caller_barrier","callee_write","formal_alias","multiple_call","not_load","callee_nonentry"):
        return snapshot.fixture(mode)
    s=snapshot.fixture("exact")
    if mode=="whole_struct":return s
    need(s.count("OpStore %200 %45")==1,"transfer_fixture")
    s=s.replace("%201 = OpVariable %41 Function\n","%201 = OpVariable %41 Function\n%202 = OpVariable %42 Function\n",1)
    s=s.replace("OpStore %200 %45","OpStore %200 %45\nOpStore %202 %11\n%203 = OpLoad %4 %202\n%204 = OpAccessChain %42 %200 %44\nOpStore %204 %203",1)
    if mode=="source_barrier":
        s=s.replace("%210 =","%213 = OpFunctionCall %1 %240\n%210 =",1)+join.function(240,"")
    if mode=="source_constant":
        s=s.replace("OpStore %204 %203","OpStore %204 %12",1)
    if mode=="source_component":
        s=s.replace("%210 =","%205 = OpAccessChain %15 %204 %14\nOpStore %205 %9\n%210 =",1)
    return s


EXPECTED={"vector_exact":{"exact_vector_load_lane":4},"whole_struct":{"source_not_exact_member":4},
    "source_barrier":{"source_call_barrier":4},"source_constant":{"source_not_vector_load":4},
    "source_component":{"exact_vector_load_lane":3,"source_not_exact_member":1},
    "caller_partial":{"caller_not_whole_load":4},"caller_barrier":{"caller_writer_or_barrier":4},
    "callee_write":{"callee_writer_or_barrier":4},"formal_alias":{"other_pointer_alias":4},
    "multiple_call":{"nonunique_call":4},"not_load":{"caller_not_whole_load":4},"callee_nonentry":{"non_entry_block":4}}


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-formal-member-transfer-") as d:
        for mode,want in EXPECTED.items():
            i=selection.build_index(fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            _,stats=component_trace(ix.m.types,ops,{}, {},seeds,{}, {},{})
            r=inspect(ix,ix.m.types,ops,{}, {},seeds,{}, {},{},stats)
            need(r["partition"]==want and (r["formal_lanes"],r["formal_visits"])==(4,4),"transfer_authored_partition")
            for n in range(4):
                endpoint,_=transfer(ix,300,n)
                expected=(203,n) if mode=="vector_exact" or (mode=="source_component" and n!=0) else None
                need(endpoint==expected,"transfer_authored_endpoint")
            need(r["local_probe_matches"]==want.get("exact_vector_load_lane",0),"transfer_authored_probe")
            cases[mode]=r
    report=dict(status="AUTHORED_FORMAL_MEMBER_LANE_TRANSFER_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_FORMAL_MEMBER_LANE_TRANSFER "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48515474212 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"transfer_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"formal-member-lane-transfer-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_FORMAL_MEMBER_LANE_TRANSFER_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(EXPECTED) and not cal["original_read"],"transfer_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"transfer_capture")
        captures.append(args)
        return snapshot.census(*args)
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024)
    result=clone(snapshot.observe,{"census":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"formal-struct-snapshot.json",256*1024))==old["observed"],"transfer_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"transfer_binary")
    before=(dict(edges),dict(targets))
    c=inspect(*captures[0])
    need((c["terminal_lanes"],c["terminal_visits"],c["formal_lanes"],c["formal_visits"])==(5,14,2,8),"transfer_original_population")
    need((edges,targets)==before and read(p,1024*1024)==raw,"transfer_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_FORMAL_MEMBER_LANE_TRANSFER",prior_run=48515474212,exact_prior_replay=True,diagnostic_overlay_edges=60,prior_exact_uniform_lanes=32,**c,
        original_binary_unchanged=True,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"formal-member-lane-transfer.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_FORMAL_MEMBER_LANE_TRANSFER "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--transfer-calibrate" in sys.argv:
        p=argparse.ArgumentParser()
        p.add_argument("--transfer-calibrate",action="store_true")
        p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                msg=str(exc)
                print("GT_FORMAL_MEMBER_LANE_TRANSFER_GATE "+(msg if msg.startswith("transfer_") and msg.replace("_","").isalnum() and len(msg)<80 else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
