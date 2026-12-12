"""Authenticate exact member writers at a caller's whole-root load snapshot.

Resolve typed member paths before the snapshot, not before the eventual call.
A local probe is diagnostic; the original 62-edge graph is not modified.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_formal_actual_join as prior
from tools.gt_volumetric_unity import original_output_formal_member_lane_transfer as fixture_source
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.original_output_struct_source_load_census import STORAGE
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-private-formal-actual-join-actual-48944751469.json")
DECISIONS=set("blocked_actual not_whole_snapshot unsupported_struct_vector snapshot_order_barrier snapshot_pointer_unresolved snapshot_root_barrier source_writer_barrier source_not_exact_member exact_member_nonload source_load_order_barrier source_load_pointer_barrier exact_member_load_lane".split())


def classify(ix,lid,n):
    old=prior.classify(ix,lid,n)
    o=dict(decision="blocked_actual",load_width=old["load_width"],prior_decision=old["decision"],
        snapshot_exact=False,snapshot_root_kind=None,snapshot_path_depth=None,
        source_boundary=None,source_skipped=None,source_member_exact=False,
        source_definition=None,source_load_storage=None,source_load_root_kind=None,
        source_load_path_depth=None,local_probe_exact=False)
    if old["decision"]!="exact_actual_entry":return o,None
    o["decision"]="not_whole_snapshot"
    if old["caller_boundary"]!="covering_store" or old["caller_writer_shape"]!="whole_root" or old["caller_writer_definition"]!="OpLoad":return o,None
    f,b,p,a=ix.loads[lid]
    r,path,t=ix.resolve(a[2]);st=ix.pointee(r)[1]
    op,ta=ix.m.types[t]
    if ix.m.types[st][0]!=30 or op!=23 or len(ta)!=2 or ix.m.types.get(ta[0])!=(22,(32,)) or not 0<=n<ta[1]:
        o["decision"]="unsupported_struct_vector";return o,None
    ret,params,body=ix.m.signature(f)
    pi=[i for i,(_,v) in enumerate(params) if v==r]
    sites=[(cf,cb,cp,c) for cf,cb,cp,c in ix.calls if c[2]==f]
    need(len(pi)==len(sites)==1,"member_source_site")
    cf,cb,cp,c=sites[0];actual=c[3+pi[0]]
    why,store,dest,skip=ix.backward(cf,cb,cp,actual,path+(n,))
    sp=cp-1-skip
    need(why=="covering_store" and dest==(actual,(),st) and store is not None and len(store)==2
         and ix.rows[sp]==(62,store) and skip==old["caller_skipped"]
         and ix.complete.get(store[1])==st and ix.defs.get(store[1])=="OpLoad" and store[1] in ix.loads,"member_source_store")
    sf,sb,lp,la=ix.loads[store[1]]
    if sf!=cf or sb!=cb or not lp<sp<cp or len(la)!=3 or la[0]!=st or ix.complete.get(la[1])!=st or ix.rows[lp]!=(61,la):
        o["decision"]="snapshot_order_barrier";return o,None
    q=ix.resolve(la[2]);pt=ix.pointee(la[2])
    if q is None or pt is None or pt[1]!=st or q[2]!=st:
        o["decision"]="snapshot_pointer_unresolved";return o,None
    sr,base,_=q
    o.update(snapshot_root_kind=ix.root_kind(sr,cf),snapshot_path_depth=len(base))
    if sr==actual or ix.roots.get(sr)!=(cf,7,"variable") or pt[0]!=7:
        o["decision"]="snapshot_root_barrier";return o,None
    o["snapshot_exact"]=True
    why,writer,dest,skip=ix.backward(cf,cb,lp,sr,base+path+(n,))
    need(why in prior.BOUNDS,"member_source_boundary")
    o.update(source_boundary=why,source_skipped=skip,decision="source_writer_barrier")
    if why!="covering_store":return o,None
    wp=lp-1-skip
    need(writer is not None and dest is not None and len(writer)==2 and ix.rows[wp]==(62,writer)
        and ix.resolve(writer[0])==dest and ix.complete.get(writer[1])==dest[2]
        and sum((ff,bb,pp,aa)==(cf,cb,wp,writer) for ff,bb,pp,aa in ix.stores)==1,"member_source_writer")
    definition=ix.defs.get(writer[1])
    o["source_definition"]=definition if definition in prior.WRITERS else "other"
    if dest!=(sr,base+path,t):
        o["decision"]="source_not_exact_member";return o,None
    o.update(source_member_exact=True,decision="exact_member_nonload")
    wid=writer[1]
    if ix.defs.get(wid)!="OpLoad" or wid not in ix.loads:return o,None
    wf,wb,wl,wa=ix.loads[wid]
    if wf!=cf or wb!=cb or not wl<wp<lp or len(wa)!=3 or wa[0]!=t or ix.complete.get(wid)!=t or ix.rows[wl]!=(61,wa):
        o["decision"]="source_load_order_barrier";return o,None
    q=ix.resolve(wa[2]);pt=ix.pointee(wa[2])
    if q is None or pt is None or pt[1]!=t or q[2]!=t or ix.roots.get(q[0],(None,None,None))[1]!=pt[0]:
        o["decision"]="source_load_pointer_barrier";return o,None
    kind=ix.root_kind(q[0],cf)
    if kind not in ("global_variable","local_variable","formal") or wid==lid:
        o["decision"]="source_load_pointer_barrier";return o,None
    o.update(source_load_storage=STORAGE.get(pt[0],"other"),source_load_root_kind=kind,source_load_path_depth=len(q[1]))
    ops={lid:(61,t,a[2:]),wid:(61,t,wa[2:])}
    probe,_=component_trace(ix.m.types,ops,{}, {},[("local",lid,0)],{(wid,n):None},{(lid,n):(wid,n)},{})
    need(probe[(wid,n)]=={("local",n)},"member_source_local_probe")
    o.update(decision="exact_member_load_lane",local_probe_exact=True)
    return o,(wid,n)


def report(ix,lanes):
    pairs=[classify(ix,i,n) for i,n in sorted(lanes)]
    rows=[o for o,k in pairs];keys={k for o,k in pairs if k is not None}
    counts=Counter(o["decision"] for o in rows);bounds=Counter(o["source_boundary"] for o in rows if o["source_boundary"] is not None)
    need(set(counts)<=DECISIONS and set(bounds)<=prior.BOUNDS and sum(counts.values())==len(lanes),"member_source_partition")
    return dict(lanes=len(lanes),loads=len({i for i,n in lanes}),partition=dict(sorted(counts.items())),
        source_partition=dict(sorted(bounds.items())),exact_snapshots=sum(o["snapshot_exact"] for o in rows),
        exact_members=sum(o["source_member_exact"] for o in rows),exact_load_lanes=counts["exact_member_load_lane"],
        unique_source_loads=len({i for i,n in keys}),unique_source_lanes=len(keys),local_probe_matches=sum(o["local_probe_exact"] for o in rows),
        groups=prior.prior.prior.prior.frontier.count_groups(rows))


EXPECTED={"vector_exact":{"exact_member_load_lane":4},"whole_struct":{"source_not_exact_member":4},
    "source_barrier":{"source_writer_barrier":4},"source_constant":{"exact_member_nonload":4},
    "source_component":{"exact_member_load_lane":3,"source_not_exact_member":1},"caller_partial":{"not_whole_snapshot":4},
    "caller_barrier":{"not_whole_snapshot":4},"callee_write":{"blocked_actual":4},"multiple_call":{"blocked_actual":4},
    "not_load":{"not_whole_snapshot":4},"callee_nonentry":{"blocked_actual":4},"private_prefix":{"exact_member_load_lane":4}}


def fixture(mode):
    if mode=="private_prefix":return fixture_source.fixture("vector_exact").replace("%300 = OpLoad","OpStore %20 %9\n%300 = OpLoad",1)
    return fixture_source.fixture(mode)


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-formal-member-source-") as d:
        for mode,want in EXPECTED.items():
            i=selection.build_index(fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            r=report(ix,{(300,n) for n in range(4)})
            need(r["partition"]==want and r["lanes"]==4 and r["local_probe_matches"]==want.get("exact_member_load_lane",0),"member_source_calibration")
            for n in range(4):
                _,key=classify(ix,300,n)
                expect=(203,n) if mode in ("vector_exact","private_prefix") or mode=="source_component" and n!=0 else None
                need(key==expect,"member_source_fixture_identity")
            cases[mode]=r
    data=dict(status="AUTHORED_PRIVATE_FORMAL_MEMBER_SOURCE_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_FORMAL_MEMBER_SOURCE_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48944751469 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"member_source_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-formal-member-source-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_FORMAL_MEMBER_SOURCE_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(EXPECTED) and not cal["original_read"] and not cal["original_edges_admitted"],"member_source_calibration")
    captures=[]
    def capture(ix,lanes):
        need(not captures,"member_source_capture");captures.append((ix,set(lanes)))
        return prior.report(ix,lanes)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"report":capture})(a)
    previous=json.loads(read(a.output.parent/"private-formal-actual-join.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"member_source_prior_replay")
    ix,keys=captures[0]
    need(join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"member_source_binary")
    need(len(keys)==3 and len({i for i,n in keys})==2,"member_source_population")
    c=report(ix,keys)
    need(read(p,1024*1024)==raw,"member_source_unchanged")
    data=dict(status="OBSERVED_ORIGINAL_PRIVATE_FORMAL_MEMBER_SOURCE",prior_run=48944751469,exact_prior_replay=True,prior_edges=60,diagnostic_overlay_edges=62,prior_exact_uniform_lanes=32,exact_input_lanes=2,private_visits=6,**c,original_binary_unchanged=True,prior_graph_unchanged=True,additional_memory_edges=0,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-formal-member-source.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_FORMAL_MEMBER_SOURCE_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--formal-member-source-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--formal-member-source-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
