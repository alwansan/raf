"""Bounded same-function reaching-writer census for the three remaining Private lanes.

No memory edge is admitted. Only exact direct typed whole-root writers along
unique unconditional predecessor chains are candidates. Calls and ambiguity
remain barriers. A global initializer is never inferred across a helper call.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_input_interface_identity as prior
from tools.gt_volumetric_unity import original_output_formal_member_edge_overlay as overlay
from tools.gt_volumetric_unity import original_output_formal_member_lane_transfer as transfer
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import authored_private_reaching_definition as authored
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-input-interface-identity-actual-48529876342.json")
MAX_HOPS=4
WRITERS=set("OpLoad OpConstant OpConstantComposite OpConstantNull OpExtInst OpCompositeConstruct OpCompositeExtract OpCompositeInsert OpVectorShuffle OpCopyObject OpFunctionCall OpFAdd OpFSub OpFMul OpFDiv OpPhi OpSelect".split())
DECISIONS=set("unsupported_direct_private unsupported_cfg unreachable_cfg same_block_store exact_cross_block_writer partial_covering_store call_barrier opaque_instruction unsupported_store_operands unresolved_store untyped_store overlapping_store possible_alias_store root_initializer entry_without_writer entry_initializer_candidate helper_entry_boundary multiple_predecessors non_unconditional_predecessor hop_bound cycle".split())


def cfg(ix,owner):
    rows=ix.rows
    starts=[p for p,(op,a) in enumerate(rows) if op==54 and len(a)==4 and a[1]==owner]
    need(len(starts)==1,"private_cfg_function")
    start=starts[0]
    end=next((p for p in range(start+1,len(rows)) if rows[p][0]==56),None)
    need(end is not None and not any(op==54 for op,a in rows[start+1:end]),"private_cfg_extent")
    labels=[(a[0],p) for p,(op,a) in enumerate(rows[start+1:end],start+1) if op==248 and len(a)==1]
    need(labels and len({b for b,p in labels})==len(labels),"private_cfg_labels")
    if len(labels)>512:return None,"unsupported_cfg"
    blocks={b:(p,(labels[i+1][1] if i+1<len(labels) else end)-1) for i,(b,p) in enumerate(labels)}
    pred={b:set() for b in blocks};succ={}
    for b,(first,last) in blocks.items():
        if first>=last:return None,"unsupported_cfg"
        op,a=rows[last]
        if op==249 and len(a)==1:
            targets=set(a)
        elif op==250 and len(a) in (3,5):
            targets=set(a[1:3])
        elif op==251 and len(a)>=2 and (len(a)-2)%2==0:
            k,t=ix.m.types.get(ix.complete.get(a[0]),(0,()))
            if k!=21 or len(t)!=2 or t[0]!=32:return None,"unsupported_cfg"
            targets={a[1]}|set(a[3::2])
        elif (op in (252,253,255) and not a) or (op==254 and len(a)==1):
            targets=set()
        else:return None,"unsupported_cfg"
        if not targets<=blocks.keys():return None,"unsupported_cfg"
        succ[b]=targets
        for dst in targets:pred[dst].add(b)
    entry=labels[0][0]
    if pred[entry]:return None,"unsupported_cfg"
    reached=set();todo=[entry]
    while todo:
        b=todo.pop()
        if b not in reached:
            reached.add(b);todo.extend(succ[b]-reached)
    if reached!=blocks.keys():return None,"unreachable_cfg"
    return (entry,blocks,pred,succ),None


def classify(ix,lid,lane):
    owner,b,at,a=ix.loads[lid]
    t=a[0]
    w=frontier.width(ix.m.types,t)
    q=ix.resolve(a[2]) if len(a)==3 else None
    result=dict(decision="unsupported_direct_private",load_width=w,hops=0,block_count=None,
        initial_predecessors=None,initial_boundary=None,initial_skipped=None,
        owner_is_entry=None,owner_call_sites=None,initializer_declared=None,initializer_typed=None,
        writer_definition=None,writer_width=None,writer_lane_exact=False)
    if len(a)!=3 or w not in (1,2,3,4) or not 0<=lane<w or ix.complete.get(lid)!=t or q!=(a[2],(),t) or ix.pointee(a[2])!=(6,t) or ix.roots.get(a[2])!=(None,6,"variable"):
        return result
    # Restrict to float32 scalar/vector with exact global declaration.
    tk,ta=ix.m.types[t]
    if (tk==22 and ta!=(32,)) or (tk==23 and ix.m.types.get(ta[0])!=(22,(32,))) or tk not in (22,23):return result
    root=a[2];target=() if tk==22 else (lane,)
    decl=[v for op,v in ix.rows if op==59 and len(v)>=2 and v[1]==root]
    need(len(decl)==1 and len(decl[0]) in (3,4) and decl[0][2]==6 and decl[0][0]==ix.complete.get(root),"private_global_declaration")
    initial=decl[0][3] if len(decl[0])==4 else None
    entrypoints=prior.interfaces(ix.rows)
    owner_entries=[x for x in entrypoints if x[1]==owner]
    sites=[(f,bb,p,v) for f,bb,p,v in ix.calls if v[2]==owner]
    result.update(owner_is_entry=len(owner_entries)==1,owner_call_sites=len(sites),initializer_declared=initial is not None,
        initializer_typed=initial is not None and ix.complete.get(initial)==t and ix.defs.get(initial) in ("OpConstant","OpConstantComposite","OpConstantNull"))
    graph,error=cfg(ix,owner)
    if error:result["decision"]=error;return result
    entry,blocks,pred,succ=graph
    need(b in blocks and blocks[b][0]<at<blocks[b][1],"private_load_block")
    result.update(block_count=len(blocks),initial_predecessors=len(pred[b]))
    seen=set()
    while True:
        if b in seen:
            result["decision"]="cycle";return result
        seen.add(b)
        why,store,dest,skip=ix.backward(owner,b,at,root,target)
        if result["initial_boundary"] is None:
            result.update(initial_boundary=why,initial_skipped=skip)
        if why=="covering_store":
            pos=at-1-skip
            need(store is not None and dest is not None and ix.rows[pos]==(62,store) and blocks[b][0]<pos<at and sum((f,bb,p,v)==(owner,b,pos,store) for f,bb,p,v in ix.stores)==1,"private_writer_site")
            v=store[1]
            need(ix.complete.get(v)==dest[2] and ix.resolve(store[0])==dest,"private_writer_type")
            definition=ix.defs.get(v)
            result.update(writer_definition=definition if definition in WRITERS else "other",
                writer_width=frontier.width(ix.m.types,dest[2]))
            if dest!=(root,(),t):
                result["decision"]="partial_covering_store";return result
            need(ix.complete.get(v)==t and result["writer_width"]==w,"private_writer_lane")
            result.update(decision="exact_cross_block_writer" if result["hops"] else "same_block_store",writer_lane_exact=True)
            return result
        if why!="entry_without_writer":
            need(why in DECISIONS,"private_scan_boundary")
            result["decision"]=why;return result
        if not pred[b]:
            need(b==entry,"private_entry_identity")
            # A declared initializer is not a per-call reaching definition
            # in a helper. Even at the entry this is only a candidate.
            if len(owner_entries)!=1 or sites:
                result["decision"]="helper_entry_boundary"
            elif result["initializer_typed"]:
                result["decision"]="entry_initializer_candidate"
            else:
                result["decision"]="entry_without_writer"
            return result
        if len(pred[b])!=1:
            result["decision"]="multiple_predecessors";return result
        prev=next(iter(pred[b]))
        if ix.rows[blocks[prev][1]]!=(249,(b,)) or succ[prev]!={b}:
            result["decision"]="non_unconditional_predecessor";return result
        if result["hops"]>=MAX_HOPS:
            result["decision"]="hop_bound";return result
        result["hops"]+=1
        b=prev;at=blocks[b][1]


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    old=dict(edges);oldtargets=dict(targets)
    _,bs,_,loads,calls=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    need(bs==stats,"private_baseline")
    mapping={}
    for i,n in sorted(loads):
        q=frontier.load_profile(ix,i,{n},classes)
        if q["typed_pointer_storage"]==7 and q["root_kind"]=="formal":
            dst,_=transfer.transfer(ix,i,n)
            if dst is not None:mapping[i,n]=dst
    new=overlay.merge(types,ops,constants,imports,targets,edges,classes,mapping)
    _,_,_,after,ac=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,new,classes)
    private={k:v for k,v in after.items() if (lambda q:q["typed_pointer_storage"]==6 and q["root_kind"]=="global_variable")(frontier.load_profile(ix,k[0],{k[1]},classes))}
    need(all(loads.get(k)==v for k,v in private.items()) and calls==ac,"private_frontier_preservation")
    identities=set()
    for i,n in set(mapping.values()):
        o,k=prior.identify(ix,i,n)
        if k is not None:identities.add(k)
    rows=[classify(ix,i,n) for i,n in sorted(private)]
    counts=Counter(r["decision"] for r in rows)
    visits=Counter(label for v in private.values() for label,lane in v)
    need(set(counts)<=DECISIONS and sum(counts.values())==len(private),"private_partition")
    need(edges==old and targets==oldtargets and component_trace(types,ops,constants,imports,seeds,targets,edges,classes)[1]==stats,"private_unchanged")
    return dict(prior_edges=len(old),diagnostic_overlay_edges=len(new),private_loads=len({i for i,n in private}),
        private_lanes=len(private),private_visits=sum(visits.values()),visits_by_sink=dict(sorted(visits.items())),
        partition=dict(sorted(counts.items())),cross_block_writer_candidates=counts["exact_cross_block_writer"],
        entry_initializer_candidates=counts["entry_initializer_candidate"],groups=frontier.count_groups(rows),
        exact_input_lanes=len(identities),call_lanes_preserved=len(calls),call_visits_preserved=sum(map(len,calls.values())),
        terminal_lanes=len(after),terminal_visits=sum(map(len,after.values())),
        exact_frontier_identity=True,prior_graph_unchanged=True,additional_memory_edges=0)


def fixtures():
    out={k:authored.CASES[k][0] for k in ("scalar","vector","two_hops","distinct_root","latest_store","same_block","no_store","initializer_only","opaque_call","partial_alias","join","conditional_arm","loop_header","cross_function","hop_bound")}
    out["opaque_memory"]=authored.fixture(authored.chain("OpStore %20 %9","OpCopyMemory %20 %21\n"+authored.LOAD))
    header=authored.HEADER.replace("%20 = OpVariable","%40 = OpTypePointer Private %13\n%41 = OpVariable %40 Private %14\n%20 = OpVariable",1)
    out["dynamic_store"]=authored.fixture(authored.chain("OpStore %22 %11","%302 = OpLoad %13 %41\n%301 = OpAccessChain %5 %22 %302\nOpStore %301 %10\n"+authored.VLOAD)).replace(authored.HEADER,header,1)
    return out


EXPECTED={
    "scalar":{"exact_cross_block_writer":1},"vector":{"exact_cross_block_writer":4},
    "two_hops":{"exact_cross_block_writer":1},"distinct_root":{"exact_cross_block_writer":1},
    "latest_store":{"exact_cross_block_writer":1},"same_block":{"same_block_store":1},
    "no_store":{"entry_without_writer":1},"initializer_only":{"entry_initializer_candidate":1},
    "opaque_call":{"call_barrier":1},"partial_alias":{"partial_covering_store":1,"exact_cross_block_writer":3},
    "join":{"multiple_predecessors":1},"conditional_arm":{"non_unconditional_predecessor":1},
    "loop_header":{"multiple_predecessors":1},"cross_function":{"helper_entry_boundary":1},
    "hop_bound":{"hop_bound":1},"opaque_memory":{"opaque_instruction":1},"dynamic_store":{"unresolved_store":4}
}


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-entry-writer-") as d:
        for mode,source in fixtures().items():
            i=selection.build_index(source,Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            _,s=component_trace(ix.m.types,ops,{}, {},seeds,{}, {},{})
            r=inspect(ix,ix.m.types,ops,{}, {},seeds,{}, {},{},s)
            want=EXPECTED[mode]
            need(r["partition"]==want and r["private_lanes"]==r["private_visits"]==sum(want.values()),"private_authored_partition")
            if mode in ("scalar","vector","two_hops","distinct_root","latest_store","hop_bound"):
                hops=2 if mode=="two_hops" else 4 if mode=="hop_bound" else 1
                need(all(g["observation"]["hops"]==hops for g in r["groups"]),"private_authored_hops")
            if mode=="initializer_only":
                need(r["groups"][0]["observation"]["initializer_typed"] and r["groups"][0]["observation"]["owner_is_entry"],"private_authored_initializer")
            if mode=="cross_function":
                need(r["groups"][0]["observation"]["owner_call_sites"]==1 and not r["groups"][0]["observation"]["owner_is_entry"],"private_authored_helper")
            cases[mode]=r
    report=dict(status="AUTHORED_PRIVATE_BLOCK_ENTRY_WRITER_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),max_hops=MAX_HOPS,cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_BLOCK_ENTRY_WRITER "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48529876342 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"private_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-block-entry-writer-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_BLOCK_ENTRY_WRITER_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(EXPECTED) and cal["max_hops"]==MAX_HOPS and not cal["original_read"],"private_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"private_capture")
        captures.append(args)
        return prior.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"inspect":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"input-interface-identity.json",256*1024))==old["observed"],"private_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"private_binary")
    before=(dict(edges),dict(targets))
    c=inspect(*captures[0])
    need((c["prior_edges"],c["diagnostic_overlay_edges"],c["private_loads"],c["private_lanes"],c["private_visits"],c["exact_input_lanes"],c["call_lanes_preserved"],c["call_visits_preserved"],c["terminal_lanes"],c["terminal_visits"])==(60,62,2,3,6,2,32,80,5,14),"private_original_population")
    need(c["visits_by_sink"]=={"position":4,"varying":2} and (edges,targets)==before and read(p,1024*1024)==raw,"private_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_PRIVATE_BLOCK_ENTRY_WRITER",prior_run=48529876342,exact_prior_replay=True,prior_exact_uniform_lanes=32,max_hops=MAX_HOPS,**c,original_binary_unchanged=True,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-block-entry-writer.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_BLOCK_ENTRY_WRITER "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--private-entry-calibrate" in sys.argv:
        p=argparse.ArgumentParser()
        p.add_argument("--private-entry-calibrate",action="store_true")
        p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                msg=str(exc)
                print("GT_PRIVATE_BLOCK_ENTRY_WRITER_GATE "+(msg if msg.startswith("private_") and msg.replace("_","").isalnum() and len(msg)<80 else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
