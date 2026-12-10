"""Resolve exact leaf switch return sites and inventory the Fma input definitions.

Use the already calibrated switch grammar unchanged, and independently
verify its literal selector writer. No identifiers, raw selector literals,
shader paths or numerical values are exported from the reference module.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_nested_body_census as prior
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone


def selector_check(index,owner,call):
    if len(call)!=4:return "unsupported_actual",None
    p=call[3];pt=index.pointee(p)
    if pt is None or pt[0]!=7 or not index.m.int32(pt[1]) or index.roots.get(p)!=(owner,7,"variable"):
        return "unsupported_actual",None
    matches=[pos for f,b,pos,a in index.calls if f==owner and a==call]
    need(len(matches)==1,"switch_site")
    at=matches[0]
    for op,a in reversed(index.rows[:at]):
        if op==248:break
        if op==62:
            if len(a)!=2:return "barrier",None
            rel,q=index.relation(a[0],p,(),owner)
            if q is None or index.complete.get(a[1])!=q[2]:return "barrier",None
            if rel=="covers" and q==(p,(),pt[1]):
                c=index.m.int_constants.get(a[1])
                return ("literal",c[1]) if c is not None and c[0]==pt[1] else ("nonliteral",None)
            if rel!="distinct_local":return "barrier",None
        elif not index.no_write(op,a):return "barrier",None
    return "no_writer",None


def classify_site(index,owner,root,call):
    p=prior.site(index,owner,root,call)
    result=switch.classify(index.m,owner,call)
    o=result["observation"];s,bits=selector_check(index,owner,call)
    out=dict(blocks=p["body"]["blocks"],classification=result["classification"],selector_check=s,selector_evidence="not_classified",
        selected_kind="not_classified",case_count=None,all_switch_targets_return=False,merge_only_unreachable=False,
        leaf_no_write=False,literal_agreement=False,selected_return_lanes=0,selected_uniform_lanes=0,selected_constant_lanes=0,
        strict_selected_case_candidate=False)
    if o is None:return out
    need(o["block_count"]==p["body"]["blocks"],"switch_body_reconcile")
    selected=o["selected_return_lanes"] or []
    check=bits is not None and o["selector_bits"] is not None and bits==o["selector_bits"]
    if o["selector_bits"] is not None:need(check,"switch_literal_agreement")
    leaf=o["callee_memory_write_free_in_whitelist"]
    unknown=p["body"]["unknown_groups"]
    only_merge=bool(o["all_switch_targets_return"] and p["body"]["categories"]["unknown"]==1 and len(unknown)==1 and unknown[0]["count"]==1 and unknown[0]["observation"]["opcode"]==255)
    candidate=bool(leaf and check and only_merge and o["selected_kind"]=="case" and len(selected)==4)
    out.update(selector_evidence=o["selector_evidence"],selected_kind=o["selected_kind"],case_count=o["case_count"],
        all_switch_targets_return=o["all_switch_targets_return"],merge_only_unreachable=only_merge,leaf_no_write=leaf,literal_agreement=check,
        selected_return_lanes=len(selected),selected_uniform_lanes=sum(x[0]=="uniform" for x in selected),
        selected_constant_lanes=sum(x[0]=="constant" for x in selected),strict_selected_case_candidate=candidate)
    return out


def definition(index,fn,value,limit):
    matches=[]
    owner=None
    for pos,(op,a) in enumerate(index.rows[:limit]):
        if op==54:owner=a[1]
        elif op==56:owner=None
        elif len(a)>=2 and a[1]==value and index.complete.get(value)==a[0]:
            # Confirm result-bearing instructions via the complete definition
            # index, not the occurrence of an operand at word position 1.
            expected={"OpFunctionCall":57,"OpVectorShuffle":79,"OpLoad":61,"OpExtInst":12,
                "OpConstantComposite":44,"OpConstant":43,"OpConstantNull":46}.get(index.defs.get(value))
            if op==expected:matches.append((owner,pos,op,a))
    need(len(matches)==1 and matches[0][0] in (None,fn),"switch_fma_definition")
    return matches[0]


def fma_operands(index,fn,root,wp,store):
    owner,pos,op,a=definition(index,fn,store[1],wp)
    need(owner==fn and op==12 and len(a)==7 and index.imports.get(a[2]) is True and a[3]==50 and index.m.width(a[0])==4,"switch_fma")
    out=[]
    for value in a[4:]:
        own,at,kind,words=definition(index,fn,value,pos)
        need(index.complete.get(value)==a[0],"switch_fma_type")
        z=dict(definition=index.defs[value],width=4,local_same_block_definition=own==fn,
            call_parameters=None,call_pointer_parameters=None,call_blocks=None,call_switch_candidate=None,
            shuffle_input_widths=None,shuffle_defined_lanes=None,shuffle_distinct_input_lanes=None,
            load_storage=None,load_root_kind=None,load_boundary=None,load_writer_definition=None)
        if kind==57:
            s=prior.site(index,fn,root,words)
            z.update(call_parameters=s["structural"]["parameters"],call_pointer_parameters=s["structural"]["pointer_parameters"],call_blocks=s["body"]["blocks"])
            z["call_switch_candidate"]=classify_site(index,fn,root,words)["strict_selected_case_candidate"]
        elif kind==79:
            need(len(words)==8 and words[0]==a[0],"switch_fma_shuffle")
            widths=[index.m.width(index.complete.get(v)) for v in words[2:4]]
            need(all(w in (2,3,4) for w in widths),"switch_fma_shuffle_type")
            chosen=[v for v in words[4:] if v!=4294967295]
            need(all(v<sum(widths) for v in chosen),"switch_fma_shuffle_range")
            z.update(shuffle_input_widths=widths,shuffle_defined_lanes=len(chosen),shuffle_distinct_input_lanes=len(set(chosen)))
        elif kind==61:
            f,b,p,load=index.loads[value];need(f==fn and p==at,"switch_fma_load")
            q=index.resolve(load[2]) if len(load)==3 else None
            pt=index.pointee(load[2]);need(pt is not None,"switch_fma_load_type")
            z.update(load_storage=prior.STORAGE.get(pt[0],"other"),load_root_kind="unresolved",load_boundary="unresolved_pointer")
            if q is not None:
                r,path,t=q
                reason,writer,_,_=index.backward(fn,b,at,r,path)
                z.update(load_root_kind=index.root_kind(r,fn),load_boundary=reason,load_writer_definition=index.defs.get(writer[1],"unknown") if writer is not None else None)
        out.append(z)
    return out


def analyze(index,lanes):
    old=prior.analyze(index,lanes);refined=join.Refined(index.rows,index.complete,index.defs)
    widths={index.m.width(index.loads[lid][3][0]):lid for lid,n in lanes}
    owner,block,root,cp,call=join.exact_call(index,refined,widths[2],2)
    _,_,four_root,_,four_call=join.exact_call(index,refined,widths[4],4)
    need(call==four_call,"switch_shared_call")
    fn=call[2];ret,params,body=index.m.signature(fn)
    start=[i for i,(op,a) in enumerate(index.rows) if op==54 and a[1]==fn]
    need(len(start)==1 and not params and body[-1]==(253,()),"switch_extent")
    end=start[0]+len(body)
    def writer(r):
        events=[(p,a) for f,b,p,a in index.stores if f==fn and a and (q:=index.resolve(a[0])) is not None and q[0]==r]
        need(len(events)==1 and start[0]<events[0][0]<end,"switch_writer")
        return events[0]
    p2,_=writer(root);p4,s4=writer(four_root)
    sites=[classify_site(refined,fn,root,a) for op,a in index.rows[p2+1:end] if op==57]
    need(len(sites)==old["call_sites"],"switch_population")
    good=sum(x["strict_selected_case_candidate"] for x in sites)
    fma=fma_operands(refined,fn,four_root,p4,s4)
    return dict(call_sites=len(sites),site_groups=prior.groups(sites),selected_case_candidates=good,
        literal_agreement_sites=sum(x["literal_agreement"] for x in sites),
        merge_only_unreachable_sites=sum(x["merge_only_unreachable"] for x in sites),
        selected_return_lanes=sum(x["selected_return_lanes"] for x in sites),
        selected_uniform_lanes=sum(x["selected_uniform_lanes"] for x in sites),
        selected_constant_lanes=sum(x["selected_constant_lanes"] for x in sites),
        two_lane_bounded_candidate=bool(good==len(sites) and old["concrete_argument_call_sites"]==len(sites) and old["historical_unknown_tail_count"]==old["new_typed_no_write_tail_count"]),
        fma_operands=fma,prior_four_lane_interval_candidates=old["prior_four_lane_interval_candidates"])


def build_index(src,tmp,name):
    asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
    asm.write_text(src,encoding="ascii")
    subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
    rows=join.instructions(binary.read_bytes());types=join.validated_index(binary,rows)
    return join.Index(rows,types,join.definitions(binary,types))


def calibrate(out):
    with tempfile.TemporaryDirectory(prefix="gt-output-switch-selection-") as d:
        tmp=Path(d)
        src=switch.FIXTURE.replace("%31 = OpVariable %12 Private %20","%31 = OpVariable %12 Private %20",1)
        index=build_index(src,tmp,"switch")
        refined=join.Refined(index.rows,index.complete,index.defs)
        calls={a[1]:a for f,b,p,a in index.calls if f==900}
        need(set(calls)==set(range(920,935)),"switch_authored_population")
        cases={str(i):classify_site(refined,900,31,calls[i]) for i in sorted(calls)}
        shared=join.fixtures()["shared_fma"][0]
        shared=shared.replace("%20 = OpVariable","%45 = OpTypeFunction %4\n%20 = OpVariable",1)
        shared=shared.replace("%221 = OpLabel\n","%221 = OpLabel\n%223 = OpVariable %42 Function\nOpStore %223 %11\n",1)
        shared=shared.replace("%230 = OpExtInst %4 %90 Fma %11 %12 %11","%232 = OpFunctionCall %4 %260\n%233 = OpVectorShuffle %4 %11 %12 0 5 2 7\n%234 = OpLoad %4 %223\n%230 = OpExtInst %4 %90 Fma %232 %233 %234",1)
        shared+="%260 = OpFunction %4 None %45\n%261 = OpLabel\nOpReturnValue %11\nOpFunctionEnd\n"
        idx=build_index(shared,tmp,"fma")
        r=join.Refined(idx.rows,idx.complete,idx.defs)
        wp,store=next((p,a) for f,b,p,a in idx.stores if f==220 and a[0]==22)
        fma=fma_operands(r,220,22,wp,store)
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_SWITCH_SELECTION_PASS",validated_vulkan11_modules=2,validated_switch_sites=len(cases),cases=cases,fma_operands=fma,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_SWITCH_SELECTION "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    receipt=json.loads(read(Path("clients/GT/sessions/20261210-volumetric-original-output-private-nested-body-census-actual-48489480495.json"),256*1024))
    need(receipt["run"]==48489480495 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","plan_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"switch_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"switch-selection-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_SWITCH_SELECTION_PASS" and cal["validated_switch_sites"]==15 and cal["validated_vulkan11_modules"]==2 and not cal["original_read"] and not cal["original_edges_admitted"],"switch_calibration")
    captures=[]
    def capture(index,lanes):
        need(not captures,"switch_capture")
        result=prior.analyze(index,lanes);captures.append((index,lanes));return result
    need(prior.observe.__globals__["analyze"] is prior.analyze,"switch_replay")
    previous=clone(prior.observe,{"analyze":capture})(a)
    need(len(captures)==1 and prior.observe.__globals__["analyze"] is prior.analyze,"switch_capture")
    need(json.loads(read(a.output.parent/"nested-body.json",256*1024))==receipt["observed"],"switch_prior_exact")
    index,lanes=captures[0];p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(join.instructions(raw)==index.rows and join.typed_disassembly(p,index.rows)==index.complete and join.definitions(p,index.complete)==index.defs,"switch_binary")
    result=analyze(index,lanes);need(read(p,1024*1024)==raw,"switch_binary")
    result.update(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_SWITCH_SELECTION",prior_run=48489480495,exact_prior_replay=True,original_binary_unchanged=True,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,complete_call_effect_proven=False,original_edges_admitted=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"switch-selection.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_SWITCH_SELECTION "+json.dumps(result,sort_keys=True),flush=True)
    return previous


if __name__=="__main__":
    if "--selection-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--selection-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
