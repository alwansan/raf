"""Isolated exact Private return-to-caller lane overlay on validated modules.

No executable mutation and no production tracer change. Reconcile actual
terminal reasons and exact old wrapper identities rather than assuming the
new frontier is disjoint from them. Output only anonymous aggregate counts.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_private_return_interval as interval
from tools.gt_volumetric_unity import original_output_private_nested_body_census as nested
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_private_writer_edge_overlay_parity as parity
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side, component_trace
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges
from tools.gt_volumetric_unity.compiled_reflection import reflect, members

REASONS=("opaque_barrier_57","no_prior_same_block_store")


def candidates(index,lanes):
    previous=interval.analyze(index,lanes)
    refined=join.Refined(index.rows,index.complete,index.defs)
    widths={index.m.width(index.loads[i][3][0]):i for i,n in lanes}
    need(set(lanes)=={(i,n) for w,i in widths.items() for n in range(w)} and set(widths)=={2,4},"return_overlay_lane_scope")
    records={w:join.exact_call(index,refined,i,w) for w,i in widths.items()}
    need(records[2][0:2]==records[4][0:2] and records[2][3:]==records[4][3:] and records[2][2]!=records[4][2],"return_overlay_shared_call")
    out={};status={}
    for row in previous["rows"]:
        w=row["width"];owner,block,root,cp,call=records[w]
        fn=call[2];ret,params,body=index.m.signature(fn)
        start=[p for p,(op,a) in enumerate(index.rows) if op==54 and a[1]==fn]
        need(len(start)==1 and ret==call[0] and len(call)==3 and not params and body[0][0]==248 and body[-1]==(253,()) and sum(op==248 for op,_ in body)==1,"return_overlay_callee")
        end=start[0]+len(body)
        need(index.rows[start[0]+1:end+1]==list(body) and index.rows[end+1]==(56,()),"return_overlay_extent")
        stores=[(p,a,q) for f,b,p,a in index.stores if f==fn and a and (q:=index.resolve(a[0])) is not None and q[0]==root]
        need(len(stores)==1,"return_overlay_writer")
        wp,a,q=stores[0];lid=widths[w];load=index.loads[lid][3];lp=index.loads[lid][2]
        need(len(a)==2 and a[0]==root and q==(root,(),load[0]) and load==(load[0],lid,root) and index.complete.get(lid)==index.complete.get(a[1])==load[0] and index.m.width(load[0])==w,"return_overlay_type")
        need(start[0]<wp<end and cp<lp,"return_overlay_order")
        # Reconcile each tail operation rather than only a group summary.
        good=row["caller_interval"]["no_write_candidate"]
        counts=Counter()
        for op,words in index.rows[wp+1:end]:
            if op==62:
                k=interval.store_kind(refined,fn,root,words)
                good=good and k=="typed_disjoint_stores"
            elif op==57:
                k="calls"
                s=selection.classify_site(refined,fn,root,words)
                good=good and s["strict_selected_case_candidate"]
            elif refined.no_write(op,words):k="known_no_write"
            else:
                k="unclassified"
                good=good and nested.extra_pure(refined,op,words)
            counts[k]+=1
        need({k:counts[k] for k in interval.KEYS}==row["callee_tail"]["counts"],"return_overlay_tail")
        status[w]=bool(good)
        if good:
            for n in range(w):out[lid,n]=(a[1],n)
    need(set(out)<=set(lanes),"return_overlay_lane_scope")
    return out,status


def merge(edges,counts,cand,terminals,opaque,types,ops,expected):
    need(set(cand)==set(expected) and len(cand)==len(expected),"return_overlay_exact_scope")
    need(not (set(cand)&set(edges)) and not (set(edges)&set(opaque)),"return_overlay_disjoint")
    result=dict(edges);adjusted=dict(counts);reasons=Counter()
    for (lid,n),(writer,m) in cand.items():
        need(lid in ops and writer in ops and ops[lid][0]==61 and ops[lid][1]==ops[writer][1],"return_overlay_endpoint")
        op,a=types[ops[lid][1]]
        need(op==23 and len(a)==2 and a[1] in (2,4) and types.get(a[0])==(22,(32,)) and type(n) is int and 0<=n<a[1] and n==m,"return_overlay_endpoint")
        sc,reason=terminals.get((lid,n),(None,None))
        need(sc==6 and reason in REASONS,"return_overlay_terminal")
        reasons[reason]+=1
    for reason,n in reasons.items():
        for k in (reason,"storage_6_"+reason,"unadmitted_storage_6"):
            need(adjusted.get(k,0)>=n,"return_overlay_counts")
            adjusted[k]-=n
            if adjusted[k]==0:del adjusted[k]
    adjusted["admitted_storage_6"]=adjusted.get("admitted_storage_6",0)+len(cand)
    result.update(cand);remaining=set(opaque)-set(cand)
    need(len(result)==len(edges)+len(cand) and all(result[k]==v for k,v in edges.items()) and not(set(result)&remaining),"return_overlay_preservation")
    return result,adjusted,dict(reasons),remaining


def local_trace(types,ops,constants,imports,classes,old,new,cand):
    targets={v:None for v in cand.values()}
    seeds=[("private_probe",i,0) for i in sorted({k[0] for k in cand})]
    # Separate seed per load to independently assert lane-exact reachability.
    before=after=0
    for label,i,base in seeds:
        expected={v:{(label,n) for (lid,n),dest in cand.items() if lid==i and dest==v} for v in targets}
        r0,_=component_trace(types,ops,constants,imports,[(label,i,base)],targets,old,classes)
        r1,_=component_trace(types,ops,constants,imports,[(label,i,base)],targets,new,classes)
        need(all(not r for r in r0.values()) and r1==expected,"return_overlay_local_trace")
        before+=sum(len(r) for r in r0.values());after+=sum(len(r) for r in r1.values())
    return before,after


def fixture(mode):
    src=selection.switch.FIXTURE
    prefix,sep,_=src.partition("%900 = OpFunction")
    need(bool(sep),"return_overlay_fixture")
    anchor="%70 = OpFunction"
    declarations="%6001 = OpTypeVector %3 2\n%6002 = OpTypePointer Private %6001\n%6003 = OpTypePointer Private %4\n%6004 = OpConstantComposite %6001 %20 %21\n%6005 = OpVariable %6002 Private\n%6006 = OpVariable %6003 Private\n"
    need(prefix.count(anchor)==1,"return_overlay_fixture")
    prefix=prefix.replace(anchor,declarations+anchor,1)
    callee="%6000 = OpFunction %1 None %15\n%6007 = OpLabel\n%6008 = OpVariable %11 Function\nOpStore %6005 %6004\n"
    selector="%64" if mode=="default" else "%42"
    target="%70" if mode=="opaque_call" else "%1000"
    callee+="OpStore %6008 "+selector+"\n%6009 = OpFunctionCall %4 "+target+" %6008\n"
    if mode=="double_writer":callee+="OpStore %6005 %6004\n"
    callee+="OpStore %6006 %6009\nOpReturn\nOpFunctionEnd\n"
    main="%900 = OpFunction %1 None %15\n%901 = OpLabel\n%6101 = OpFunctionCall %1 %6000\n"
    if mode=="caller_overwrite":main+="OpStore %6006 %22\n"
    main+="%6102 = OpLoad %4 %6006\n%6103 = OpLoad %6001 %6005\nOpReturn\nOpFunctionEnd\n"
    if mode=="nested_write":prefix=prefix.replace("%1010 = OpLabel\n","%1010 = OpLabel\nOpStore %6005 %6004\n",1)
    return prefix+callee+main


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-return-edge-overlay-") as d:
        for mode in ("exact","default","opaque_call","nested_write","double_writer","caller_overwrite"):
            index=selection.build_index(fixture(mode),Path(d),mode)
            lanes={(6102,n) for n in range(4)}|{(6103,n) for n in range(2)}
            try:cand,states=candidates(index,lanes)
            except ValueError:
                need(mode in ("double_writer","caller_overwrite"),"return_overlay_unexpected_rejection")
                cases[mode]=dict(rejected=True,edges=0);continue
            need(mode not in ("double_writer","caller_overwrite"),"return_overlay_expected_rejection")
            need(len(cand)==(6 if mode=="exact" else 4),"return_overlay_authored_candidate")
            need(cand==({(6102,n):(6009,n) for n in range(4)}|({(6103,n):(6004,n) for n in range(2)} if mode=="exact" else {})),"return_overlay_authored_endpoints")
            ops={a[1]:(op,a[0],a[2:]) for op,a in index.rows if op in (43,44,57,61)}
            old={};terminal={k:(6,"opaque_barrier_57") for k in cand};opaque=set(cand)|{(99999,0)}
            counts={"opaque_barrier_57":len(opaque),"storage_6_opaque_barrier_57":len(opaque),"unadmitted_storage_6":len(opaque)}
            new,adjusted,reasons,remaining=merge(old,counts,cand,terminal,opaque,index.m.types,ops,set(cand))
            before,after=local_trace(index.m.types,ops,{}, {},{i:6 for i in (6102,6103)},old,new,cand)
            need(before==0 and after==len(cand) and remaining=={(99999,0)} and adjusted["unadmitted_storage_6"]==1 and counts["unadmitted_storage_6"]==len(opaque) and not old,"return_overlay_authored_graph")
            cases[mode]=dict(rejected=False,edges=len(new),local_before=before,local_after=after,remaining_opaque=len(remaining))
            if mode=="exact":
                invalid={
                    "missing_lane":dict(cand),
                    "changed_lane":dict(cand),
                    "existing_edge":dict(cand),
                    "wrong_terminal":dict(cand),
                }
                del invalid["missing_lane"][6103,0]
                invalid["changed_lane"][6102,0]=(6009,1)
                for k,v in invalid.items():
                    e={(6102,0):(6009,0)} if k=="existing_edge" else {}
                    t=dict(terminal)
                    if k=="wrong_terminal":t[6102,0]=(7,"opaque_barrier_57")
                    try:merge(e,counts,v,t,opaque,index.m.types,ops,set(cand))
                    except ValueError:pass
                    else:raise ValueError("return_overlay_invalid_admitted")
                    cases[k]=dict(rejected=True,edges=0)
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_RETURN_EDGE_OVERLAY_PASS",validated_vulkan11_modules=6,controls=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_RETURN_EDGE_OVERLAY "+json.dumps(result,sort_keys=True),flush=True)


def historical_graph(a,raw,rows):
    captures=[];terminal=[]
    def copied(fn,changes):
        g=dict(changes)
        if "terminal_capture" in g:
            old=g["terminal_capture"]
            def capture(*args):
                r=old(*args);need(not terminal,"return_overlay_terminal_capture")
                terminal.append(r);return r
            g["terminal_capture"]=capture
        if fn is trace_side and "same_block_memory_edges" in g and "component_trace" in g:
            old_memory=g["same_block_memory_edges"];old_component=g["component_trace"];local=[]
            def memory(ins,types,ops,variables,ptr,imports):
                r=old_memory(ins,types,ops,variables,ptr,imports);local.append((ins,r));return r
            def comp(types,ops,constants,imports,seeds,targets,edges,classes):
                need(len(local)==1,"return_overlay_graph_capture")
                r=old_component(types,ops,constants,imports,seeds,targets,edges,classes)
                if len(edges)==48:
                    need(not captures and local[0][0]==rows and local[0][1][0]==edges,"return_overlay_graph_identity")
                    captures.append((types,ops,constants,imports,seeds,targets,edges,classes,local[0][1][1],r))
                return r
            g["same_block_memory_edges"]=memory;g["component_trace"]=comp
        return parity.copy_function(fn,g)
    need(parity.observe.__globals__["copy_function"] is parity.copy_function,"return_overlay_global_identity")
    replay=clone(parity.observe,{"copy_function":copied})(a)
    old=json.loads(read(a.overlay_actual,256*1024))
    need(old["run"]==48426212793 and old["conclusion"]=="success" and replay==old["observed"] and len(captures)==len(terminal)==1 and parity.observe.__globals__["copy_function"] is parity.copy_function,"return_overlay_historical_replay")
    t,events,terminals=terminal[0]
    opaque={(lid,n) for _,sc,lid,n in events if sc==6}
    need(len(opaque)==len(events)==6 and all(terminals.get(k)==(6,"opaque_barrier_57") for k in opaque),"return_overlay_wrapper_identity")
    return captures[0],terminals,opaque,replay


def observe(a):
    receipt=json.loads(read(Path("clients/GT/sessions/20261210-volumetric-original-output-private-switch-selection-actual-48492172288.json"),256*1024))
    need(receipt["run"]==48492172288 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","plan_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"return_overlay_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"return-edge-overlay-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_RETURN_EDGE_OVERLAY_PASS" and cal["validated_vulkan11_modules"]==6 and cal["controls"]==10 and not cal["original_read"],"return_overlay_calibration")
    captures=[]
    def capture(index,lanes):
        need(not captures,"return_overlay_capture")
        r=selection.analyze(index,lanes);captures.append((index,lanes));return r
    need(selection.observe.__globals__["analyze"] is selection.analyze,"return_overlay_replay")
    previous=clone(selection.observe,{"analyze":capture})(a)
    need(len(captures)==1 and selection.observe.__globals__["analyze"] is selection.analyze and json.loads(read(a.output.parent/"switch-selection.json",256*1024))==receipt["observed"],"return_overlay_prior_exact")
    index,lanes=captures[0];p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(join.instructions(raw)==index.rows and join.typed_disassembly(p,index.rows)==index.complete and join.definitions(p,index.complete)==index.defs,"return_overlay_binary")
    cand,states=candidates(index,lanes)
    need(states=={2:True,4:True} and set(cand)==set(lanes) and len(cand)==6,"return_overlay_original_candidates")
    graph,terminals,opaque,h=historical_graph(a,raw,index.rows)
    types,ops,constants,imports,seeds,targets,edges,classes,counts,comp=graph
    need(comp[1]==h["corrected_overlay"]["component"] and len(edges)==48 and all(classes.get(i)==6 for i,n in cand),"return_overlay_original_graph")
    new,adjusted,reasons,remaining=merge(edges,counts,cand,terminals,opaque,types,ops,set(lanes))
    b,aft=local_trace(types,ops,constants,imports,classes,edges,new,cand)
    need(b==0 and aft==6,"return_overlay_original_local")
    ref=reflect(p,0);exp,_=members(ref,True);ts=[(tuple(r["descriptor"]),r["offset"],"square_mat4") for _,(r,) in sorted(exp.items())]
    checks=[]
    def memory(ins,t,o,v,ptr,imp):
        need(ins==index.rows and t==types and o==ops and imp==imports and not checks,"return_overlay_trace_identity")
        checks.append(True);return dict(new),dict(adjusted)
    old_trace=trace_side(raw,ref,ts)
    need(old_trace==h["corrected_baseline"] and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges and trace_side.__globals__["component_trace"] is component_trace,"return_overlay_baseline")
    result=clone(trace_side,{"same_block_memory_edges":memory})(raw,ref,ts)
    need(len(checks)==1 and result["typed_memory_edges"]==54 and result["memory_diagnostics"]==adjusted and result["component"]["sinks"]==h["corrected_overlay"]["component"]["sinks"],"return_overlay_result")
    for x,y in zip(h["corrected_overlay"]["rows"],result["rows"],strict=True):
        need(all(x[k]==y[k] for k in ("raw_layout_admitted","typed_load_events","typed_value_lane_count","unresolved_member_loads")) and x["reachable_load_lanes"]<=y["reachable_load_lanes"] and x["reachable_storage_elements"]<=y["reachable_storage_elements"] and set(x["position_lanes"])<=set(y["position_lanes"]) and set(x["varying_lanes"])<=set(y["varying_lanes"]),"return_overlay_monotonic")
    need(trace_side(raw,ref,ts)==old_trace and trace_side.__globals__["same_block_memory_edges"] is same_block_memory_edges and trace_side.__globals__["component_trace"] is component_trace and read(p,1024*1024)==raw,"return_overlay_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_RETURN_EDGE_OVERLAY",prior_run=48492172288,exact_prior_replay=True,old_graph_exact=True,prior_edges=48,new_edges=6,diagnostic_overlay_edges=54,
        width2_edges=2,width4_edges=4,prior_edges_preserved=True,prior_terminal_reasons=reasons,prior_opaque_wrapper_lanes=6,recertified_wrapper_lanes=len(opaque&set(cand)),remaining_opaque_wrapper_lanes=len(remaining),
        local_probe_before=b,local_probe_after=aft,baseline_unchanged=True,original_binary_unchanged=True,original_tracer_globals_unchanged=True,
        before=h["corrected_overlay"],after=result,original_edges_admitted=False,final_output_verified=False,numeric_equivalence_verified=False,production=False,device=False,XAPK=False)
    # a is the original argparse Namespace; use its output directory.
    (a.output.parent/"return-edge-overlay.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_RETURN_EDGE_OVERLAY "+json.dumps(report,sort_keys=True),flush=True)
    return previous


if __name__=="__main__":
    if "--return-edge-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--return-edge-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
