"""Join exact formal member load snapshots to unique concrete actuals.

Conservative, single entry block, lexical memory census only. A candidate
does not establish a value or complete effect. No original edge admission.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_caller_source_load as prior
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_formal_struct_snapshot as snapshot
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-private-caller-source-load-actual-48942878056.json")
WRITERS=prior.prior.prior.WRITERS
DECISIONS=set("unsupported_formal non_entry_block nonunique_call unsupported_call recursive_call unsupported_actual forwarded_actual callee_unresolved_store callee_untyped_store callee_unsupported_store callee_possible_alias callee_covering_store callee_overlapping_store callee_call_barrier callee_opaque_instruction exact_actual_entry".split())
BOUNDS=set("covering_store overlapping_store possible_alias_store unresolved_store untyped_store unsupported_store_operands call_barrier opaque_instruction root_initializer entry_without_writer".split())


def classify(ix,lid,lane):
    f,b,p,a=ix.loads[lid]
    w=prior.prior.prior.frontier.width(ix.m.types,a[0])
    o=dict(decision="unsupported_formal",load_width=w,prior_boundary=None,call_sites=None,signature_exact=False,
        actual_kind=None,actual_root_exact=False,callee_skipped=None,disjoint_formal_stores=0,
        disjoint_concrete_stores=0,callee_writer_definition=None,caller_boundary=None,
        caller_skipped=None,caller_writer_shape=None,caller_writer_definition=None)
    if len(a)!=3 or w not in (2,3,4) or not 0<=lane<w or ix.complete.get(lid)!=a[0]:return o
    t=a[0];q=ix.resolve(a[2])
    if q is None:return o
    r,path,typ=q;pt=ix.pointee(r)
    if typ!=t or len(path)!=1 or ix.roots.get(r)!=(f,7,"formal") or pt is None or pt[0]!=7 or ix.m.child(pt[1],path[0])!=t:return o
    target=path+(lane,)
    old,_,_,_=ix.backward(f,b,p,r,target)
    o["prior_boundary"]=old
    ret,params,body=ix.m.signature(f)
    if not body or body[0]!=(248,(b,)):
        o["decision"]="non_entry_block";return o
    found=[i for i,(tp,v) in enumerate(params) if v==r]
    need(len(found)==1 and params[found[0]][0]==ix.complete.get(r),"formal_join_parameter")
    sites=[(cf,cb,cp,c) for cf,cb,cp,c in ix.calls if c[2]==f]
    o["call_sites"]=len(sites)
    if len(sites)!=1:o["decision"]="nonunique_call";return o
    cf,cb,cp,c=sites[0]
    if ix.callers.get(c[1])!=(cf,c) or ix.rows[cp]!=(57,c) or c[0]!=ret or len(c[3:])!=len(params) or not all(ix.complete.get(v)==tp for v,(tp,_) in zip(c[3:],params)):
        o["decision"]="unsupported_call";return o
    o["signature_exact"]=True
    if not prior.prior.acyclic(ix,cf):
        o["decision"]="recursive_call";return o
    actual=c[3+found[0]];aq=ix.resolve(actual)
    if aq is None:o["decision"]="unsupported_actual";return o
    o["actual_kind"]=ix.root_kind(aq[0],cf)
    if o["actual_kind"]=="formal":o["decision"]="forwarded_actual";return o
    if aq!=(actual,(),pt[1]) or ix.pointee(actual)!=(7,pt[1]) or ix.roots.get(actual)!=(cf,7,"variable"):
        o["decision"]="unsupported_actual";return o
    o["actual_root_exact"]=True
    # Translate only formal store paths with concrete caller local roots.
    # A forwarded/unresolved argument is never assumed distinct.
    def mapped(root):
        k=ix.roots.get(root)
        if k==(f,7,"formal"):
            idx=[i for i,(_,v) in enumerate(params) if v==root]
            if len(idx)!=1:return None
            arg=c[3+idx[0]];z=ix.resolve(arg);tp=ix.pointee(root)
            if z is None or tp is None or z!=(arg,(),tp[1]) or ix.pointee(arg)!=tp or ix.roots.get(arg)!=(cf,7,"variable"):return None
            return arg
        return None
    start=next(i for i in range(p-1,-1,-1) if ix.rows[i][0]==248)
    need(ix.rows[start]==(248,(b,)),"formal_join_block")
    skipped=0
    def stop(decision):
        o.update(decision=decision,callee_skipped=skipped)
        return o
    for i in range(p-1,start,-1):
        op,args=ix.rows[i]
        if op==62:
            if len(args)!=2:return stop("callee_unsupported_store")
            z=ix.resolve(args[0])
            if z is None:return stop("callee_unresolved_store")
            sr,sp,st=z
            if ix.complete.get(args[1])!=st:return stop("callee_untyped_store")
            k=ix.roots.get(sr)
            if k==(f,7,"formal"):
                ar=mapped(sr)
                if ar is None:return stop("callee_possible_alias")
                if ar!=actual:
                    o["disjoint_formal_stores"]+=1;skipped+=1;continue
                if target[:len(sp)]==sp:
                    definition=ix.defs.get(args[1])
                    o["callee_writer_definition"]=definition if definition in WRITERS else "other"
                    return stop("callee_covering_store")
                if sp[:len(target)]==target:return stop("callee_overlapping_store")
                skipped+=1;continue
            # Concrete Function variables in the callee and global Private
            # objects cannot denote the caller's local Function variable.
            if k in ((f,7,"variable"),(None,6,"variable")):
                o["disjoint_concrete_stores"]+=1;skipped+=1;continue
            return stop("callee_possible_alias")
        if op==57:return stop("callee_call_barrier")
        if not ix.no_write(op,args):return stop("callee_opaque_instruction")
        skipped+=1
    o.update(decision="exact_actual_entry",callee_skipped=skipped)
    why,writer,dest,skip=ix.backward(cf,cb,cp,actual,target)
    need(why in BOUNDS,"formal_join_caller_boundary")
    o.update(caller_boundary=why,caller_skipped=skip)
    if writer is not None and dest is not None:
        wp=cp-1-skip
        need(ix.rows[wp]==(62,writer) and ix.resolve(writer[0])==dest and ix.complete.get(writer[1])==dest[2]
             and sum((ef,eb,ep,ea)==(cf,cb,wp,writer) for ef,eb,ep,ea in ix.stores)==1,"formal_join_caller_writer")
        definition=ix.defs.get(writer[1])
        o.update(caller_writer_definition=definition if definition in WRITERS else "other",
            caller_writer_shape="whole_root" if dest==(actual,(),pt[1]) else "exact_member" if dest==(actual,path,t) else "other_covering")
    return o


def report(ix,lanes):
    rows=[classify(ix,i,n) for i,n in sorted(lanes)]
    counts=Counter(o["decision"] for o in rows);bounds=Counter(o["caller_boundary"] for o in rows if o["caller_boundary"] is not None)
    need(set(counts)<=DECISIONS and set(bounds)<=BOUNDS and sum(counts.values())==len(lanes),"formal_join_partition")
    return dict(lanes=len(lanes),loads=len({i for i,n in lanes}),partition=dict(sorted(counts.items())),
        caller_partition=dict(sorted(bounds.items())),exact_actual_lanes=sum(o["actual_root_exact"] for o in rows),
        exact_entry_lanes=counts["exact_actual_entry"],groups=prior.prior.prior.frontier.count_groups(rows))


def fixtures():
    s=snapshot.fixture("exact")
    alias=snapshot.fixture("formal_alias")
    def inject(text,body):
        return text.replace("%300 = OpLoad",body+"\n%300 = OpLoad",1)
    alias=inject(alias,"%231 = OpAccessChain %42 %223 %44\nOpStore %231 %11")
    distinct=alias.replace("%220 %201 %201","%220 %201 %200",1)
    disjoint_path=alias.replace("%231 = OpAccessChain %42 %223 %44","%231 = OpAccessChain %42 %223 %14",1)
    return {
        "entry":(s,"exact_actual_entry","covering_store",0,0),
        "distinct_formal":(distinct,"exact_actual_entry","covering_store",1,0),
        "same_formal":(alias,"callee_covering_store",None,0,0),
        "same_disjoint_path":(disjoint_path,"exact_actual_entry","covering_store",0,0),
        "private_store":(inject(s,"OpStore %20 %9"),"exact_actual_entry","covering_store",0,1),
        "callee_local":(inject(s.replace("%222 = OpLabel","%222 = OpLabel\n%232 = OpVariable %42 Function",1),"OpStore %232 %11"),"exact_actual_entry","covering_store",0,1),
        "callee_store":(snapshot.fixture("callee_write"),"callee_covering_store",None,0,0),
        "callee_call":(inject(s,"%233 = OpFunctionCall %1 %240")+join.function(240,""),"callee_call_barrier",None,0,0),
        "caller_barrier":(snapshot.fixture("caller_barrier"),"exact_actual_entry","call_barrier",0,0),
        "multiple_call":(snapshot.fixture("multiple_call"),"nonunique_call",None,0,0),
        "nonentry":(snapshot.fixture("callee_nonentry"),"non_entry_block",None,0,0),
    }


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-formal-actual-") as d:
        for mode,(source,decision,boundary,df,dc) in fixtures().items():
            i=selection.build_index(source,Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            r=report(ix,{(300,n) for n in range(4)})
            need(r["partition"]=={decision:4} and r["caller_partition"]==({boundary:4} if boundary else {}),"formal_join_authored_partition")
            for g in r["groups"]:
                o=g["observation"]
                need(o["disjoint_formal_stores"]==df and o["disjoint_concrete_stores"]==dc,"formal_join_authored_alias")
            cases[mode]=r
    data=dict(status="AUTHORED_PRIVATE_FORMAL_ACTUAL_JOIN_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_FORMAL_ACTUAL_JOIN_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48942878056 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"formal_join_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-formal-actual-join-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_FORMAL_ACTUAL_JOIN_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"formal_join_calibration")
    captures=[]
    def capture(ix,lanes):
        need(not captures,"formal_join_capture");captures.append((ix,dict(lanes)))
        return prior.report(ix,lanes)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"report":capture})(a)
    previous=json.loads(read(a.output.parent/"private-caller-source-load.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"formal_join_prior_replay")
    ix,lanes=captures[0]
    need(join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"formal_join_binary")
    keys=set()
    for i,n in lanes:
        o,k=prior.classify(ix,i,n)
        need(o["decision"]=="exact_source_snapshot" and o["source_storage"]=="Function" and o["source_root_kind"]=="formal" and k is not None,"formal_join_source")
        keys.add(k)
    need(len(keys)==3 and len({i for i,n in keys})==2 and sum(map(len,lanes.values()))==6,"formal_join_population")
    c=report(ix,keys)
    need(read(p,1024*1024)==raw,"formal_join_unchanged")
    data=dict(status="OBSERVED_ORIGINAL_PRIVATE_FORMAL_ACTUAL_JOIN",prior_run=48942878056,exact_prior_replay=True,prior_edges=60,diagnostic_overlay_edges=62,prior_exact_uniform_lanes=32,exact_input_lanes=2,private_visits=6,**c,original_binary_unchanged=True,prior_graph_unchanged=True,additional_memory_edges=0,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-formal-actual-join.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_FORMAL_ACTUAL_JOIN_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--formal-actual-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--formal-actual-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
