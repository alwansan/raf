"""Diagnostic-only exact aggregate member to returned SSA load mapping."""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_private_return_edge_overlay as prior
from tools.gt_volumetric_unity import original_output_struct_source_load_census as source
from tools.gt_volumetric_unity import original_output_struct_local_writer_census as local
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side, component_trace
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-private-return-edge-overlay-actual-48495156556.json")
REASON="unsupported_overlapping_store"


class CallerIndex(source.Index):
    """Only skip typed stores to concrete global Output roots while
    scanning a concrete Function local. Other alias rules stay unchanged."""
    def __init__(self,rows,complete,defs):
        super().__init__(rows,complete,defs)
        self.output_skips=0

    def relation(self,p,root,target,owner):
        relation,q=super().relation(p,root,target,owner)
        if relation=="possible_alias" and q is not None and q[0]!=root:
            if self.roots[root]==(owner,7,"variable") and self.roots[q[0]]==(None,3,"variable") and self.pointee(p)==(3,q[2]):
                self.output_skips+=1
                return "distinct_output",q
        return relation,q


def certify(index,keys):
    mapped={};endpoints={};blocked=Counter()
    caller=CallerIndex(index.rows,index.complete,index.defs)
    for lid,lane in sorted(keys):
        owner,block,at,a=index.loads[lid]
        lt=a[0];w=index.m.width(lt)
        need(len(a)==3 and w in (2,4) and 0<=lane<w and index.complete.get(lid)==lt,"member_seed")
        q=index.resolve(a[2])
        if q is None or len(q[1])!=1 or q[2]!=lt or index.root_kind(q[0],owner)!="local_variable":
            blocked["caller_pointer"]+=1;continue
        root,path,_=q;member=path[0];pt=index.pointee(root)
        if pt is None or pt[0]!=7 or index.m.types.get(pt[1],(0,()))[0]!=30 or index.m.child(pt[1],member)!=lt:
            blocked["caller_type"]+=1;continue
        st=pt[1];why,store,dest,_=caller.backward(owner,block,at,root,path+(lane,))
        if why!="covering_store":
            blocked["caller_"+why]+=1;continue
        if dest!=(root,(),st) or store[0]!=root or index.complete.get(store[1])!=st or store[1] not in index.callers:
            blocked["caller_not_whole_call_store"]+=1;continue
        co,call=index.callers[store[1]];sig=index.m.signature(call[2])
        if co!=owner or call[0]!=st or sig is None:
            blocked["call_signature"]+=1;continue
        ret,params,body=sig
        if ret!=st or len(params)!=len(call[3:]) or not all(index.complete.get(arg)==t for arg,(t,_) in zip(call[3:],params,strict=True)):
            blocked["call_signature"]+=1;continue
        cp=[p for f,b,p,x in index.calls if f==owner and b==block and x==call]
        sp=[p for f,b,p,x in index.stores if f==owner and b==block and x==store and p<at]
        if len(cp)!=1 or len(sp)!=1 or not cp[0]<sp[0]<at:
            blocked["caller_order"]+=1;continue
        if not body or len(body)>20000 or sum(op==248 for op,_ in body)!=1 or sum(op==254 for op,_ in body)!=1 or body[-1][0]!=254 or len(body[-1][1])!=1:
            blocked["return_shape"]+=1;continue
        rv=body[-1][1][0]
        if rv not in index.loads or index.complete.get(rv)!=st:
            blocked["return_not_reload"]+=1;continue
        fn,bb,rp,ra=index.loads[rv];qr=index.resolve(ra[2])
        if fn!=call[2] or len(ra)!=3 or ra[0]!=st or qr is None or qr[1]!=() or qr[2]!=st or index.root_kind(qr[0],fn)!="local_variable" or index.pointee(qr[0])!=(7,st):
            blocked["return_pointer"]+=1;continue
        why,writer,wr,_=index.backward(fn,bb,rp,qr[0],(member,lane))
        if why!="covering_store":
            blocked["return_"+why]+=1;continue
        if wr!=(qr[0],(member,),lt) or index.complete.get(writer[1])!=lt:
            blocked["return_not_direct_member"]+=1;continue
        sid=writer[1]
        if sid not in index.loads or index.defs.get(sid)!="OpLoad":
            blocked["return_not_source_load"]+=1;continue
        sf,sb,spos,sa=index.loads[sid]
        wp=[p for f,b,p,x in index.stores if f==fn and b==bb and x==writer and p<rp]
        if sf!=fn or sb!=bb or sa[0]!=lt or len(wp)!=1 or not spos<wp[0]<rp:
            blocked["return_source_order"]+=1;continue
        mapped[lid,lane]=(sid,lane);endpoints[lid,lane]=(root,path,store)
    need(len(mapped)+sum(blocked.values())==len(keys),"member_partition")
    return mapped,endpoints,dict(sorted(blocked.items())),caller.output_skips


def fixture(mode):
    s=local.authored(mode if mode in ("whole","call_after","call_before","missing_member") else "members")
    if mode!="whole":
        a="%203 = OpVariable %42 Function\n"
        need(s.count(a)==1,"member_fixture")
        s=s.replace(a,a+"%205 = OpVariable %43 Function\n%206 = OpVariable %44 Function\nOpStore %205 %11\nOpStore %206 %47\n%213 = OpLoad %4 %205\n%214 = OpLoad %40 %206\n",1)
        s=s.replace("OpStore %210 %11","OpStore %210 %213").replace("OpStore %211 %47","OpStore %211 %214")
    if mode=="caller_overwrite":
        s=s.replace("%300 = OpLoad %4 %320","OpStore %320 %11\n%300 = OpLoad %4 %320",1)
    if mode=="caller_call":
        s=s.replace("OpStore %310 %110\n","OpStore %310 %110\n%312 = OpFunctionCall %1 %220\n",1)+function(220,"")
    if mode=="caller_distinct":
        s=s.replace("%310 = OpVariable %42 Function\n","%310 = OpVariable %42 Function\n%311 = OpVariable %42 Function\n",1).replace("OpStore %310 %110\n","OpStore %310 %110\nOpStore %311 %110\n",1)
    if mode=="caller_output":
        s=s.replace('OpEntryPoint GLCompute %100 "main"\nOpExecutionMode %100 LocalSize 1 1 1\n','OpEntryPoint Vertex %100 "main" %400\nOpDecorate %400 BuiltIn Position\n',1)
        s=s.replace("%20 = OpVariable","%401 = OpTypePointer Output %4\n%400 = OpVariable %401 Output\n%20 = OpVariable",1)
        s=s.replace("%300 = OpLoad %4 %320\n","%300 = OpLoad %4 %320\nOpStore %400 %300\n",1)
    return s


def calibrate(out):
    expected={"exact":6,"whole":0,"call_after":0,"call_before":6,"missing_member":4,"caller_overwrite":2,"caller_call":0,"caller_distinct":6,"caller_output":6}
    cases={};keys={(i,n) for i,w in ((300,4),(301,2)) for n in range(w)}
    with tempfile.TemporaryDirectory(prefix="gt-member-overlay-") as d:
        tmp=Path(d)
        for mode,count in expected.items():
            asm=tmp/(mode+".spvasm");binary=tmp/(mode+".spv")
            asm.write_text(fixture(mode),encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=source.instructions(binary.read_bytes());types=source.validated_index(binary,rows)
            ix=source.Index(rows,types,source.definitions(binary,types))
            m,e,r,skips=certify(ix,keys)
            need(skips==(2 if mode=="caller_output" else 0),"member_authored_output_skip")
            correct={(i,n):(j,n) for i,j,w in ((300,213,4),(301,214,2)) for n in range(w)}
            need(len(m)==count and all(correct[k]==v for k,v in m.items()),"member_authored_count")
            if count==6:need(ix.source_lanes(e)==m,"member_authored_replay")
            if mode=="missing_member":need(set(m)=={(300,n) for n in range(4)},"member_missing")
            if mode=="caller_overwrite":need(set(m)=={(301,n) for n in range(2)},"member_overwrite")
            cases[mode]=dict(mapped_lanes=len(m),blocked_lanes=6-len(m),reasons=r,output_store_lane_skips=skips)
    result=dict(status="AUTHORED_OUTPUT_STRUCT_MEMBER_EDGE_OVERLAY_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_STRUCT_MEMBER_EDGE_OVERLAY "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    actual=json.loads(read(RECEIPT,256*1024))
    need(actual["run"]==48495156556 and actual["conclusion"]=="success" and all(actual[k] for k in ("independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"member_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"struct-member-overlay-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_STRUCT_MEMBER_EDGE_OVERLAY_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==9 and not cal["original_read"],"member_calibration")
    cs=[];gs=[]
    def candidates(index,lanes):
        r=prior.candidates(index,lanes);need(not cs,"member_capture");cs.append((index,set(lanes),r));return r
    def historical(a,raw,rows):
        r=prior.historical_graph(a,raw,rows);need(not gs,"member_graph_capture");gs.append(r);return r
    result=clone(prior.observe,{"candidates":candidates,"historical_graph":historical})(a)
    need(len(cs)==len(gs)==1 and json.loads(read(a.output.parent/"return-edge-overlay.json",256*1024))==actual["observed"],"member_prior_exact")
    ix,private_lanes,(pc,states)=cs[0]
    graph,terminals,opaque,h=gs[0]
    types,ops,constants,imports,seeds,targets,edges,classes,counts,comp=graph
    old,adjusted,_,remaining=prior.merge(edges,counts,pc,terminals,opaque,types,ops,private_lanes)
    need(len(old)==54 and not remaining and adjusted==actual["observed"]["after"]["memory_diagnostics"],"member_old_overlay")
    labels={}
    for label,lid,base in seeds:
        need(label in ("position","varying") and base==0 and classes.get(lid)==7,"member_seed_identity")
        for n in range(ix.m.width(ix.complete[lid])):
            need((lid,n) not in labels,"member_seed_duplicate");labels[lid,n]=label
    need(Counter(labels.values())=={"position":4,"varying":2},"member_sink_scope")
    keys=set(labels)
    need(not keys&set(old) and all(terminals.get(k)==(7,REASON) for k in keys),"member_terminal")
    mapping,endpoints,blocked,skips=certify(ix,keys)
    safe=set("caller_pointer caller_type caller_not_whole_call_store call_signature caller_order return_shape return_not_reload return_pointer return_not_direct_member return_not_source_load return_source_order".split()) | {side+"_"+reason for side in ("caller","return") for reason in ("unsupported_store_operands","unresolved_store","untyped_store","overlapping_store","possible_alias_store","call_barrier","root_initializer","entry_without_writer","opaque_instruction")}
    need(set(blocked)<=safe and sum(blocked.values())+len(mapping)==6,"member_partition_safe")
    print("GT_ORIGINAL_STRUCT_MEMBER_BOUNDARY "+json.dumps(dict(mapped_lanes=len(mapping),blocked_lanes=sum(blocked.values()),reasons=blocked,output_store_lane_skips=skips),sort_keys=True),flush=True)
    need(not blocked and set(mapping)==keys and ix.source_lanes(endpoints)==mapping and set(mapping.values())==private_lanes,"member_mapping")
    for (lid,n),(sid,m) in mapping.items():
        need(n==m and ops[lid][0]==ops[sid][0]==61 and ops[lid][1]==ops[sid][1] and classes[lid]==7 and classes[sid]==6,"member_edge_type")
    new=dict(old);new.update(mapping);nc=dict(adjusted)
    for k in (REASON,"storage_7_"+REASON,"unadmitted_storage_7"):
        need(nc.get(k,0)>=6,"member_count");nc[k]-=6
        if not nc[k]:del nc[k]
    nc["admitted_storage_7"]=nc.get("admitted_storage_7",0)+6
    need(len(new)==60 and all(new[k]==v for k,v in old.items()),"member_preservation")
    before,_=component_trace(types,ops,constants,imports,seeds,{k:None for k in private_lanes},old,classes)
    after,_=component_trace(types,ops,constants,imports,seeds,{k:None for k in private_lanes},new,classes)
    expect={v:{(labels[k],k[1]) for k,z in mapping.items() if z==v} for v in private_lanes}
    need(all(not x for x in before.values()) and after==expect,"member_sink_probe")
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    ref=prior.reflect(p,0);exp,_=prior.members(ref,True);ts=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    base=trace_side(raw,ref,ts);need(base==h["corrected_baseline"],"member_baseline")
    def run_overlay(e,c):
        seen=[]
        def memory(ins,t,o,v,ptr,imp):
            need(ins==ix.rows and t==types and o==ops and imp==imports and not seen,"member_trace_identity")
            seen.append(True);return dict(e),dict(c)
        r=clone(trace_side,{"same_block_memory_edges":memory})(raw,ref,ts)
        need(len(seen)==1 and r["typed_memory_edges"]==len(e) and r["memory_diagnostics"]==c,"member_trace")
        return r
    ot=run_overlay(old,adjusted);nt=run_overlay(new,nc)
    need(ot==actual["observed"]["after"] and nt["component"]["sinks"]==ot["component"]["sinks"],"member_trace_replay")
    for x,y in zip(ot["rows"],nt["rows"],strict=True):
        need(all(x[k]==y[k] for k in ("raw_layout_admitted","typed_load_events","typed_value_lane_count","unresolved_member_loads")) and x["reachable_load_lanes"]<=y["reachable_load_lanes"] and x["reachable_storage_elements"]<=y["reachable_storage_elements"] and set(x["position_lanes"])<=set(y["position_lanes"]) and set(x["varying_lanes"])<=set(y["varying_lanes"]),"member_monotonic")
    need(read(p,1024*1024)==raw and trace_side(raw,ref,ts)==base and trace_side.__globals__["same_block_memory_edges"] is prior.same_block_memory_edges and trace_side.__globals__["component_trace"] is component_trace,"member_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_STRUCT_MEMBER_EDGE_OVERLAY",prior_run=48495156556,exact_prior_replay=True,prior_edges=54,new_edges=6,diagnostic_overlay_edges=60,position_lanes=4,varying_lanes=2,exact_source_probe_before=0,exact_source_probe_after=6,blocked_lanes=0,output_store_lane_skips=skips,prior_edges_preserved=True,baseline_unchanged=True,original_binary_unchanged=True,before=ot,after=nt,original_edges_admitted=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"struct-member-overlay.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_STRUCT_MEMBER_EDGE_OVERLAY "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--member-edge-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--member-edge-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:
                return observe(a)
            except ValueError as exc:
                gates=set("member_authored_count member_authored_output_skip member_authored_replay member_baseline member_calibration member_capture member_count member_edge_type member_fixture member_graph_capture member_mapping member_missing member_monotonic member_old_overlay member_overwrite member_partition member_partition_safe member_preservation member_prior_exact member_receipt member_seed member_seed_duplicate member_seed_identity member_sink_probe member_sink_scope member_terminal member_trace member_trace_identity member_trace_replay member_unchanged".split())
                print("GT_STRUCT_MEMBER_GATE "+(str(exc) if str(exc) in gates else "other_value_error"),flush=True)
                raise
        clone(prior.join.main,{"observe":diagnosed})()
