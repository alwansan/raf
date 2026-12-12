"""Conservative one-call boundary census for the three Private helper lanes.

No memory edge, predecessor transfer, or complete call effect is admitted.
Only aggregate categories leave the private analysis.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_private_block_entry_writer as prior
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import authored_private_reaching_definition as authored
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-private-block-entry-writer-actual-48533074048.json")
DECISIONS=set("unsupported_helper multiple_call_sites missing_call_site unsupported_signature recursive_or_unbounded_call_graph pointer_argument_barrier unsupported_cfg unreachable_cfg exact_caller_whole_root_writer partial_covering_store call_barrier opaque_instruction unsupported_store_operands unresolved_store untyped_store overlapping_store possible_alias_store root_initializer caller_entry_without_writer caller_helper_entry_boundary caller_multiple_predecessors caller_conditional_predecessor caller_unconditional_predecessor".split())


def acyclic(ix,start):
    graph={}
    for f,b,p,a in ix.calls:
        if len(a)<3:return False
        graph.setdefault(f,set()).add(a[2])
    active=set();done=set()
    def visit(f):
        if f in active or len(active)>=128 or len(done)>=4096:return False
        if f in done:return True
        active.add(f)
        if not all(visit(x) for x in graph.get(f,())):return False
        active.remove(f);done.add(f);return True
    return visit(start)


def classify(ix,lid,lane):
    old=prior.classify(ix,lid,lane)
    out=dict(decision="unsupported_helper",load_width=old["load_width"],helper_call_sites=old["owner_call_sites"],
        helper_prefix_exact=False,signature_exact=False,call_graph_acyclic=False,
        pointer_arguments=None,caller_block_count=None,caller_predecessors=None,
        caller_skipped=None,writer_width=None,writer_definition=None,writer_lane_exact=False)
    if old["decision"]!="helper_entry_boundary" or old["block_count"]!=1 or old["hops"]!=0 or old["initial_predecessors"]!=0 or old["owner_is_entry"] or old["initial_boundary"]!="entry_without_writer":
        return out
    out["helper_prefix_exact"]=True
    owner,_,_,load=ix.loads[lid]
    t,_,root=load;w=out["load_width"]
    target=() if ix.m.types[t][0]==22 else (lane,)
    sites=[(f,b,p,a) for f,b,p,a in ix.calls if len(a)>=3 and a[2]==owner]
    need(len(sites)==old["owner_call_sites"],"helper_site_census")
    if len(sites)!=1:
        out["decision"]="multiple_call_sites" if sites else "missing_call_site";return out
    caller,block,at,call=sites[0]
    sig=ix.m.signature(owner)
    if sig is None:
        out["decision"]="unsupported_signature";return out
    ret,params,body=sig
    if (ret!=call[0] or ix.callers.get(call[1])!=(caller,call) or ix.rows[at]!=(57,call)
        or len(params)!=len(call[3:]) or not all(ix.complete.get(x)==p[0] for x,p in zip(call[3:],params))
        or not body or body[0][0]!=248):
        out["decision"]="unsupported_signature";return out
    out["signature_exact"]=True
    if not acyclic(ix,caller):
        out["decision"]="recursive_or_unbounded_call_graph";return out
    out["call_graph_acyclic"]=True
    # Do not infer alias/effect safety for pointer formals.
    out["pointer_arguments"]=sum(ix.pointee(x) is not None for x in call[3:])
    if out["pointer_arguments"]:
        out["decision"]="pointer_argument_barrier";return out
    cfg,error=prior.cfg(ix,caller)
    if error:
        out["decision"]=error;return out
    entry,blocks,pred,succ=cfg
    need(block in blocks and blocks[block][0]<at<blocks[block][1],"helper_caller_site")
    out.update(caller_block_count=len(blocks),caller_predecessors=len(pred[block]))
    why,store,dest,skip=ix.backward(caller,block,at,root,target)
    out["caller_skipped"]=skip
    if why=="covering_store":
        pos=at-1-skip
        need(store is not None and dest is not None and ix.rows[pos]==(62,store) and blocks[block][0]<pos<at
            and sum((f,b,p,a)==(caller,block,pos,store) for f,b,p,a in ix.stores)==1
            and ix.resolve(store[0])==dest and ix.complete.get(store[1])==dest[2],"helper_writer_site")
        definition=ix.defs.get(store[1])
        out.update(writer_width=prior.frontier.width(ix.m.types,dest[2]),writer_definition=definition if definition in prior.WRITERS else "other")
        if dest!=(root,(),t):
            out["decision"]="partial_covering_store";return out
        need(out["writer_width"]==w and ix.complete.get(store[1])==t,"helper_writer_type")
        out.update(decision="exact_caller_whole_root_writer",writer_lane_exact=True)
        return out
    if why!="entry_without_writer":
        need(why in DECISIONS,"helper_caller_boundary")
        out["decision"]=why;return out
    if block==entry:
        entries=[x for x in prior.prior.interfaces(ix.rows) if x[1]==caller]
        out["decision"]="caller_entry_without_writer" if len(entries)==1 else "caller_helper_entry_boundary"
    elif len(pred[block])>1:out["decision"]="caller_multiple_predecessors"
    elif len(pred[block])==1:
        p=next(iter(pred[block]))
        out["decision"]="caller_unconditional_predecessor" if ix.rows[blocks[p][1]]==(249,(block,)) and succ[p]=={block} else "caller_conditional_predecessor"
    else:raise ValueError("helper_cfg_predecessor")
    return out


def report(ix,lanes):
    rows=[classify(ix,i,n) for i,n in sorted(lanes)]
    counts=Counter(x["decision"] for x in rows)
    need(set(counts)<=DECISIONS and sum(counts.values())==len(lanes),"helper_partition")
    return dict(lanes=len(lanes),loads=len({i for i,n in lanes}),partition=dict(sorted(counts.items())),
        exact_writer_candidates=counts["exact_caller_whole_root_writer"],groups=prior.frontier.count_groups(rows))


def fixtures():
    call="%301 = OpFunctionCall %1 %200"
    helper=lambda load,prefix="": "%200 = OpFunction %1 None %2\n%201 = OpLabel\n"+prefix+load+"\nOpReturn\nOpFunctionEnd\n"
    f=lambda before,load=authored.LOAD,after="",prefix="": authored.fixture(before+"\n"+call+"\n"+after+"\nOpReturn",helper(load,prefix))
    empty="%240 = OpFunction %1 None %2\n%241 = OpLabel\nOpReturn\nOpFunctionEnd\n"
    return {
        "scalar":(f("OpStore %20 %9"),1,{"exact_caller_whole_root_writer":1}),
        "vector":(f("OpStore %22 %11",authored.VLOAD),4,{"exact_caller_whole_root_writer":4}),
        "distinct":(f("OpStore %20 %9\nOpStore %21 %10"),1,{"exact_caller_whole_root_writer":1}),
        "latest":(f("OpStore %20 %9\nOpStore %20 %10"),1,{"exact_caller_whole_root_writer":1}),
        "previous_call":(f("OpStore %20 %9\n%302 = OpFunctionCall %1 %240")+empty,1,{"call_barrier":1}),
        "no_writer":(f("OpStore %21 %9"),1,{"caller_entry_without_writer":1}),
        "multiple_sites":(f("OpStore %20 %9",after="%302 = OpFunctionCall %1 %200"),1,{"multiple_call_sites":1}),
        "partial":(f("OpStore %22 %11\n%302 = OpAccessChain %5 %22 %14\nOpStore %302 %10",authored.VLOAD),4,{"partial_covering_store":1,"exact_caller_whole_root_writer":3}),
        "opaque":(f("OpStore %20 %9\nOpCopyMemory %20 %21"),1,{"opaque_instruction":1}),
        "callee_store":(f("OpStore %20 %9",prefix="OpStore %20 %10\n"),1,{"unsupported_helper":1}),
        "predecessor":(f("OpStore %20 %9\nOpBranch %102\n%102 = OpLabel"),1,{"caller_unconditional_predecessor":1}),
        "join":(f("OpStore %20 %9\nOpSelectionMerge %104 None\nOpBranchConditional %8 %102 %103\n%102 = OpLabel\nOpBranch %104\n%103 = OpLabel\nOpBranch %104\n%104 = OpLabel"),1,{"caller_multiple_predecessors":1}),
        "pointer_formal":(f("%305 = OpVariable %15 Function\nOpStore %20 %9").replace("%20 = OpVariable","%45 = OpTypeFunction %1 %15\n%20 = OpVariable",1).replace(call,call+" %305",1).replace("%200 = OpFunction %1 None %2","%200 = OpFunction %1 None %45\n%202 = OpFunctionParameter %15",1),1,{"pointer_argument_barrier":1}),
    }


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-helper-caller-") as d:
        for mode,(source,w,want) in fixtures().items():
            i=selection.build_index(source,Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            r=report(ix,{(300,n) for n in range(w)})
            need(r["partition"]==want and r["lanes"]==w,"helper_authored_partition")
            cases[mode]=r
    data=dict(status="AUTHORED_PRIVATE_HELPER_CALLER_BOUNDARY_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_HELPER_CALLER_BOUNDARY_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48533074048 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"helper_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-helper-caller-boundary-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_HELPER_CALLER_BOUNDARY_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"helper_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"helper_capture");captures.append(args)
        return prior.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"inspect":capture})(a)
    prior_report=json.loads(read(a.output.parent/"private-block-entry-writer.json",256*1024))
    need(len(captures)==1 and prior_report==old["observed"],"helper_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"helper_binary")
    before=(dict(edges),dict(targets))
    _,bs,_,loads,calls=prior.overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    need(bs==stats,"helper_baseline")
    lanes={k:v for k,v in loads.items() if (lambda q:q["typed_pointer_storage"]==6 and q["root_kind"]=="global_variable")(prior.frontier.load_profile(ix,k[0],{k[1]},classes))}
    need(len(lanes)==3 and len({i for i,n in lanes})==2 and sum(map(len,lanes.values()))==6 and all(prior.classify(ix,i,n)["decision"]=="helper_entry_boundary" for i,n in lanes),"helper_population")
    c=report(ix,lanes)
    need((edges,targets)==before and read(p,1024*1024)==raw,"helper_unchanged")
    data=dict(status="OBSERVED_ORIGINAL_PRIVATE_HELPER_CALLER_BOUNDARY",prior_run=48533074048,exact_prior_replay=True,prior_edges=60,diagnostic_overlay_edges=62,prior_exact_uniform_lanes=32,exact_input_lanes=2,private_visits=6,**c,original_binary_unchanged=True,prior_graph_unchanged=True,additional_memory_edges=0,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-helper-caller-boundary.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_HELPER_CALLER_BOUNDARY_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--helper-caller-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--helper-caller-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
