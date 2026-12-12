"""Authenticate the caller store's exact typed OpLoad snapshot, not its value.

No edge admission, payload read, runtime inference or binary mutation.
Only anonymous storage, shape and writer-boundary counts are emitted.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_private_helper_caller_boundary as prior
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import authored_private_reaching_definition as authored
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.original_output_struct_source_load_census import STORAGE

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-private-helper-caller-boundary-actual-48940734676.json")
DECISIONS=set("no_exact_caller_writer non_load_writer source_order_barrier unsupported_load_operands unresolved_pointer unsupported_root_owner exact_source_snapshot".split())
BOUNDARIES=set("covering_store overlapping_store possible_alias_store unresolved_store untyped_store unsupported_store_operands call_barrier opaque_instruction root_initializer entry_without_writer storage_not_scanned".split())


def classify(ix,lid,lane):
    previous=prior.classify(ix,lid,lane)
    out=dict(decision="no_exact_caller_writer",load_width=previous["load_width"],caller_writer_exact=False,
        source_ssa_exact=False,source_lane_exact=False,source_order_exact=False,source_storage=None,
        source_root_kind=None,source_path_depth=None,source_pointer_form=None,source_same_destination_root=None,
        source_boundary=None,source_writer_definition=None,source_writer_path_depth=None,source_skipped=None)
    if previous["decision"]!="exact_caller_whole_root_writer":
        return out,None
    out["caller_writer_exact"]=True
    owner,_,_,load=ix.loads[lid]
    t,_,root=load
    target=() if ix.m.types[t][0]==22 else (lane,)
    sites=[(f,b,p,a) for f,b,p,a in ix.calls if len(a)>=3 and a[2]==owner]
    need(len(sites)==1,"caller_source_site")
    caller,block,at,call=sites[0]
    why,store,dest,skip=ix.backward(caller,block,at,root,target)
    pos=at-1-skip
    need(why=="covering_store" and dest==(root,(),t) and store is not None and len(store)==2
        and ix.rows[pos]==(62,store) and skip==previous["caller_skipped"] and ix.complete.get(store[1])==t
        and sum((f,b,p,a)==(caller,block,pos,store) for f,b,p,a in ix.stores)==1,"caller_source_store")
    value=store[1]
    if ix.defs.get(value)!="OpLoad" or value not in ix.loads:
        out["decision"]="non_load_writer";return out,None
    f,b,p,a=ix.loads[value]
    need(a[0]==t and a[1]==value and ix.complete.get(value)==t and ix.rows[p]==(61,a)
        and 0<=lane<out["load_width"],"caller_source_ssa")
    out["source_ssa_exact"]=True
    if f!=caller or b!=block or not p<pos<at:
        out["decision"]="source_order_barrier";return out,None
    out["source_order_exact"]=True
    if len(a)!=3 or ix.pointee(a[2]) is None or ix.pointee(a[2])[1]!=t:
        out["decision"]="unsupported_load_operands";return out,None
    pt=ix.pointee(a[2])
    out["source_storage"]=STORAGE.get(pt[0],"other")
    q=ix.resolve(a[2])
    if q is None:
        out["decision"]="unresolved_pointer";return out,None
    src,path,typ=q
    need(typ==t and src in ix.roots and ix.roots[src][1]==pt[0],"caller_source_pointer_type")
    kind=ix.root_kind(src,caller)
    out.update(source_root_kind=kind,source_path_depth=len(path),
        source_pointer_form="direct" if src==a[2] else "derived",
        source_same_destination_root=src==root)
    if kind not in ("global_variable","local_variable","formal"):
        out["decision"]="unsupported_root_owner";return out,None
    out.update(decision="exact_source_snapshot",source_lane_exact=True)
    if pt[0] not in (6,7):
        out["source_boundary"]="storage_not_scanned"
        return out,(value,lane)
    source_target=path+(() if ix.m.types[t][0]==22 else (lane,))
    why,writer,d,skipped=ix.backward(caller,block,p,src,source_target)
    need(why in BOUNDARIES,"caller_source_boundary")
    out.update(source_boundary=why,source_skipped=skipped)
    if writer is not None and d is not None:
        wp=p-1-skipped
        need(len(writer)==2 and ix.rows[wp]==(62,writer) and ix.resolve(writer[0])==d
            and ix.complete.get(writer[1])==d[2]
            and sum((ff,bb,pp,aa)==(caller,block,wp,writer) for ff,bb,pp,aa in ix.stores)==1,"caller_source_prior_writer")
        definition=ix.defs.get(writer[1])
        out.update(source_writer_definition=definition if definition in prior.prior.WRITERS else "other",
            source_writer_path_depth=len(d[1]))
    return out,(value,lane)


def report(ix,lanes):
    pairs=[classify(ix,i,n) for i,n in sorted(lanes)]
    rows=[o for o,k in pairs]
    keys={k for o,k in pairs if k is not None}
    counts=Counter(o["decision"] for o in rows)
    boundaries=Counter(o["source_boundary"] for o in rows if o["source_boundary"] is not None)
    need(set(counts)<=DECISIONS and set(boundaries)<=BOUNDARIES and sum(counts.values())==len(lanes),"caller_source_partition")
    return dict(lanes=len(lanes),loads=len({i for i,n in lanes}),partition=dict(sorted(counts.items())),
        boundary_partition=dict(sorted(boundaries.items())),exact_source_snapshots=counts["exact_source_snapshot"],
        unique_source_loads=len({i for i,n in keys}),unique_source_lanes=len(keys),
        groups=prior.prior.frontier.count_groups(rows))


def fixtures():
    call="%301 = OpFunctionCall %1 %200"
    def f(body,load=authored.LOAD,extra="",types=""):
        helper="%200 = OpFunction %1 None %2\n%201 = OpLabel\n"+load+"\nOpReturn\nOpFunctionEnd\n"
        return authored.fixture(body+"\n"+call+"\nOpReturn",helper+extra).replace("%20 = OpVariable",types+"%20 = OpVariable",1)
    scalar="%306 = OpLoad %3 %21\nOpStore %20 %306"
    vector="%306 = OpLoad %4 %24\nOpStore %22 %306"
    vector_types="%24 = OpVariable %6 Private\n"
    empty="%240 = OpFunction %1 None %2\n%241 = OpLabel\nOpReturn\nOpFunctionEnd\n"
    return {
        "scalar_private":(f("OpStore %21 %9\n"+scalar),1,"exact_source_snapshot","covering_store"),
        "vector_private":(f("OpStore %24 %11\n"+vector,authored.VLOAD,types=vector_types),4,"exact_source_snapshot","covering_store"),
        "local_scalar":(f("%305 = OpVariable %15 Function\nOpStore %305 %9\n%306 = OpLoad %3 %305\nOpStore %20 %306"),1,"exact_source_snapshot","covering_store"),
        "local_vector":(f("%305 = OpVariable %40 Function\nOpStore %305 %11\n%306 = OpLoad %4 %305\nOpStore %22 %306",authored.VLOAD,types="%40 = OpTypePointer Function %4\n"),4,"exact_source_snapshot","covering_store"),
        "component":(f("OpStore %22 %11\n%305 = OpAccessChain %5 %22 %14\n%306 = OpLoad %3 %305\nOpStore %20 %306"),1,"exact_source_snapshot","covering_store"),
        "dynamic":(f("%305 = OpLoad %13 %41\n%306 = OpAccessChain %5 %22 %305\n%307 = OpLoad %3 %306\nOpStore %20 %307",types="%40 = OpTypePointer Private %13\n%41 = OpVariable %40 Private %14\n"),1,"unresolved_pointer",None),
        "source_call":(f("OpStore %21 %9\n%304 = OpFunctionCall %1 %240\n"+scalar,extra=empty),1,"exact_source_snapshot","call_barrier"),
        "source_entry":(f(scalar),1,"exact_source_snapshot","entry_without_writer"),
        "constant":(f("OpStore %20 %9"),1,"non_load_writer",None),
        "prior_call":(f("OpStore %21 %9\n"+scalar+"\n%304 = OpFunctionCall %1 %240",extra=empty),1,"no_exact_caller_writer",None),
        "other_block":(f("OpStore %21 %9\n%306 = OpLoad %3 %21\nOpBranch %102\n%102 = OpLabel\nOpStore %20 %306"),1,"source_order_barrier",None),
        "snapshot":(f("%304 = OpFAdd %3 %9 %10\nOpStore %21 %304\n%306 = OpLoad %3 %21\nOpStore %21 %10\nOpStore %20 %306"),1,"exact_source_snapshot","covering_store"),
    }


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-private-caller-source-") as d:
        for mode,(source,w,decision,boundary) in fixtures().items():
            i=selection.build_index(source,Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            r=report(ix,{(300,n) for n in range(w)})
            need(r["partition"]=={decision:w} and r["boundary_partition"]==({boundary:w} if boundary else {}),"caller_source_authored_partition")
            if mode=="snapshot":
                need(r["groups"][0]["observation"]["source_writer_definition"]=="OpFAdd","caller_source_snapshot_identity")
            if mode=="component":
                need(r["groups"][0]["observation"]["source_path_depth"]==1,"caller_source_component")
            cases[mode]=r
    data=dict(status="AUTHORED_PRIVATE_CALLER_SOURCE_LOAD_PASS",controls=len(cases),validated_vulkan11_modules=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_CALLER_SOURCE_LOAD_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48940734676 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"caller_source_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"private-caller-source-load-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_PRIVATE_CALLER_SOURCE_LOAD_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==len(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"caller_source_calibration")
    captures=[]
    def capture(ix,lanes):
        need(not captures,"caller_source_capture");captures.append((ix,dict(lanes)))
        return prior.report(ix,lanes)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(prior.observe,{"report":capture})(a)
    previous=json.loads(read(a.output.parent/"private-helper-caller-boundary.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"caller_source_prior_replay")
    ix,lanes=captures[0]
    need(join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"caller_source_binary")
    need(len(lanes)==3 and len({i for i,n in lanes})==2 and sum(map(len,lanes.values()))==6,"caller_source_population")
    c=report(ix,lanes)
    need(all(g["observation"]["caller_writer_exact"] and g["observation"]["source_ssa_exact"] for g in c["groups"]) and read(p,1024*1024)==raw,"caller_source_unchanged")
    data=dict(status="OBSERVED_ORIGINAL_PRIVATE_CALLER_SOURCE_LOAD",prior_run=48940734676,exact_prior_replay=True,prior_edges=60,diagnostic_overlay_edges=62,prior_exact_uniform_lanes=32,exact_input_lanes=2,private_visits=6,**c,original_binary_unchanged=True,prior_graph_unchanged=True,additional_memory_edges=0,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"private-caller-source-load.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_CALLER_SOURCE_LOAD_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--caller-source-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--caller-source-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
