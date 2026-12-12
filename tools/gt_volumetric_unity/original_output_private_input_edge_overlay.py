"""Compose independently replayed Private/formal/Input witnesses.

Only a separate diagnostic graph is extended. No SPIR-V rewrite, runtime
binding, value-equivalence or complete-effect claim. Aggregate counts only.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_volumetric_unity import original_output_private_formal_member_source as prior
from tools.gt_volumetric_unity import original_output_private_caller_source_load as caller
from tools.gt_volumetric_unity import original_output_private_block_entry_writer as block_entry
from tools.gt_volumetric_unity import original_output_input_interface_identity as interface
from tools.gt_volumetric_unity import original_output_formal_member_edge_overlay as overlay
from tools.gt_volumetric_unity import original_output_formal_member_lane_transfer as transfer
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-private-formal-member-source-actual-48946532162.json")
DECISIONS={"blocked_private_snapshot","blocked_formal_member","not_exact_vertex_input","exact_input_lane"}


def classify(ix,lid,n):
    a,mid=caller.classify(ix,lid,n)
    o=dict(decision="blocked_private_snapshot",load_width=a["load_width"],
        private_snapshot_exact=False,member_transfer_exact=False,interface_exact=False,
        input_stage=None,input_decoration=None,input_width=None,explicit_component=None)
    if a["decision"]!="exact_source_snapshot" or mid is None or a["source_storage"]!="Function" or a["source_root_kind"]!="formal":
        return o,None,None
    o["private_snapshot_exact"]=True
    b,dst=prior.classify(ix,*mid)
    o["decision"]="blocked_formal_member"
    if b["decision"]!="exact_member_load_lane" or dst is None:return o,None,None
    need(mid[1]==dst[1]==n and len({lid,mid[0],dst[0]})==3
        and ix.complete.get(lid)==ix.complete.get(mid[0])==ix.complete.get(dst[0]),"private_input_chain_type")
    o["member_transfer_exact"]=True
    c,identity=interface.identify(ix,*dst)
    o.update(decision="not_exact_vertex_input",input_stage=c["entry_stage"],input_decoration=c["decoration_kind"],
        input_width=c["vector_width"],explicit_component=c["explicit_component"])
    if identity is None or c["entry_stage"]!="vertex" or not c["coordinate_exact"] or not c["entry_interface_exact"]:
        return o,None,None
    o.update(decision="exact_input_lane",interface_exact=True)
    return o,dst,identity


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes):
    old=dict(edges);old_targets=dict(targets)
    bh,bs,bp,bl,bc=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    private={k:v for k,v in bl.items() if (lambda q:q["typed_pointer_storage"]==6 and q["root_kind"]=="global_variable")(frontier.load_profile(ix,k[0],{k[1]},classes))}
    mapping={};identities=set();rows=[];prior_input=set()
    for k in bl:
        q=frontier.load_profile(ix,k[0],{k[1]},classes)
        if q["typed_pointer_storage"]==1:
            o,identity=interface.identify(ix,*k)
            if identity is not None:prior_input.add(identity)
    for k in sorted(private):
        o,dst,identity=classify(ix,*k);rows.append(o)
        if dst is not None:
            need(identity is not None and dst not in edges and dst not in targets,"private_input_source_terminal")
            mapping[k]=dst;identities.add(identity)
    new=overlay.merge(types,ops,constants,imports,targets,edges,classes,mapping)
    ah,ast,ap,al,ac=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,new,classes)
    need(set(ap)==set(bp)-set(mapping),"private_input_watch_identity")
    expected={k:set(v) for k,v in bp.items() if k not in mapping}
    for src,dst in mapping.items():
        need(dst in expected,"private_input_watch_source")
        expected[dst].update(private[src])
    need(ap==expected and ah==bh and bc==ac,"private_input_sink_identity")
    need(all(k not in al for k in mapping) and all(al.get(dst)==expected[dst] for dst in mapping.values()),"private_input_terminal_identity")
    after_input=set()
    for k in al:
        q=frontier.load_profile(ix,k[0],{k[1]},classes)
        if q["typed_pointer_storage"]==1:
            o,identity=interface.identify(ix,*k)
            if identity is not None:after_input.add(identity)
    need(after_input==prior_input|identities,"private_input_coordinate_union")
    need(edges==old and targets==old_targets and all(new[k]==v for k,v in old.items())
        and component_trace(types,ops,constants,imports,seeds,targets,edges,classes)==(bh,bs),"private_input_unchanged")
    counts=Counter(o["decision"] for o in rows)
    need(set(counts)<=DECISIONS and sum(counts.values())==len(private),"private_input_partition")
    def summary(l,c):
        return dict(terminal_lanes=len(l),terminal_visits=sum(map(len,l.values())),call_lanes=len(c),
                    call_visits=sum(map(len,c.values())))
    return dict(prior_edges=len(edges),added_diagnostic_edges=len(mapping),diagnostic_overlay_edges=len(new),
        private_lanes=len(private),private_visits=sum(map(len,private.values())),
        blocked_lanes=len(private)-len(mapping),partition=dict(sorted(counts.items())),
        unique_source_lanes=len(set(mapping.values())),unique_source_loads=len({i for i,n in mapping.values()}),
        prior_input_identity_lanes=len(prior_input),new_input_identity_lanes=len(identities),
        total_input_identity_lanes=len(after_input),before=summary(bl,bc),after=summary(al,ac),
        prior_edges_preserved=True,exact_sink_identity=True,supported_cycle_check_pass=True,
        prior_target_and_call_identity=True,baseline_unchanged=True,groups=frontier.count_groups(rows))


def fixture(mode):
    source=interface.fixture({"location":"location","component":"component","partial":"partial",
        "local":"local","fragment":"builtin","private_prefix":"location","prior_call":"location"}[mode])
    anchor="%300 = OpLoad %4 %230"
    need(source.count(anchor)==1,"private_input_fixture")
    source=source.replace(anchor,anchor+"\nOpStore %22 %300\n%311 = OpFunctionCall %1 %310",1)
    source+="%310 = OpFunction %1 None %2\n%312 = OpLabel\n%320 = OpLoad %4 %22\nOpReturn\nOpFunctionEnd\n"
    if mode=="private_prefix":source=source.replace(anchor,"OpStore %20 %9\n"+anchor,1)
    if mode=="prior_call":
        source=source.replace("%311 = OpFunctionCall","%331 = OpFunctionCall %1 %330\n%311 = OpFunctionCall",1)
        source+="%330 = OpFunction %1 None %2\n%332 = OpLabel\nOpReturn\nOpFunctionEnd\n"
    return source


EXPECTED={"location":{"exact_input_lane":4},"component":{"exact_input_lane":4},
    "partial":{"exact_input_lane":3,"blocked_formal_member":1},
    "local":{"not_exact_vertex_input":4},"fragment":{"not_exact_vertex_input":4},
    "private_prefix":{"exact_input_lane":4},"prior_call":{"blocked_private_snapshot":4}}


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-input-overlay-") as d:
        for mode,want in EXPECTED.items():
            i=selection.build_index(fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            classes={i:ix.pointee(a[2])[0] for i,(f,b,p,a) in ix.loads.items() if ix.pointee(a[2]) is not None}
            r=inspect(ix,ix.m.types,ops,{}, {},[("position",320,0)],{}, {},classes)
            need(r["partition"]==want and r["private_lanes"]==r["private_visits"]==4
                and r["added_diagnostic_edges"]==want.get("exact_input_lane",0),"private_input_fixture_partition")
            for n in range(4):
                _,dst,identity=classify(ix,320,n)
                exact=mode in ("location","component","private_prefix") or mode=="partial" and n!=0
                need(dst==((203,n) if exact else None) and (identity is not None)==exact,"private_input_fixture_identity")
            cases[mode]=r
    data=dict(status="AUTHORED_PRIVATE_INPUT_EDGE_OVERLAY_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_INPUT_EDGE_OVERLAY_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48946532162 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"private_input_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-input-edge-overlay-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_INPUT_EDGE_OVERLAY_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(EXPECTED) and not cal["original_read"] and not cal["original_edges_admitted"],"private_input_calibration")
    captures=[]
    original_inspect=block_entry.inspect
    def capture_graph(*args):
        need(not captures,"private_input_capture");captures.append(args)
        return original_inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    # The existing nested replay calls the original block-entry inspect
    # exactly once through its module. Capture only in memory, restore it.
    with patch.object(block_entry,"inspect",new=capture_graph):
        result=prior.observe(a)
    previous=json.loads(read(a.output.parent/"private-formal-member-source.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"private_input_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"private_input_binary")
    _,bs,_,loads,_=overlay.endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    need(bs==stats,"private_input_base")
    mapping={}
    for i,n in sorted(loads):
        profile=frontier.load_profile(ix,i,{n},classes)
        if profile["typed_pointer_storage"]==7 and profile["root_kind"]=="formal":
            dst,_=transfer.transfer(ix,i,n)
            if dst is not None:mapping[i,n]=dst
    baseline=overlay.merge(types,ops,constants,imports,targets,edges,classes,mapping)
    need(len(mapping)==2 and len(baseline)==62,"private_input_baseline")
    c=inspect(ix,types,ops,constants,imports,seeds,targets,baseline,classes)
    need(c["private_lanes"]==3 and c["private_visits"]==6 and c["prior_input_identity_lanes"]==2
        and c["before"]==dict(terminal_lanes=5,terminal_visits=14,call_lanes=32,call_visits=80)
        and read(p,1024*1024)==raw,"private_input_population")
    data=dict(status="OBSERVED_ORIGINAL_PRIVATE_INPUT_EDGE_OVERLAY",prior_run=48946532162,exact_prior_replay=True,
        immutable_base_edges=60,prior_exact_uniform_lanes=32,**c,original_binary_unchanged=True,
        original_edges_admitted=False,complete_call_effect_proven=False,runtime_vertex_binding_verified=False,
        numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-input-edge-overlay.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_INPUT_EDGE_OVERLAY_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--private-input-overlay-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--private-input-overlay-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
