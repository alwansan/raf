"""Bounded writer/caller census for the actual remaining terminal SSA lanes.

No graph admission. All original identifiers and pointer paths stay private.
A caller-side candidate does not prove a formal's value inside the callee.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_selected_uniform_join as uniform
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_writer_census as writer
from tools.gt_volumetric_unity import original_output_struct_source_load_census as source
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-selected-uniform-join-actual-48507197321.json")
BOUNDARIES=set("unresolved_pointer unsupported_root_owner unsupported_store_operands unresolved_store untyped_store covering_store overlapping_store possible_alias_store call_barrier root_initializer entry_without_writer opaque_instruction".split())


def scan(ix,owner,block,at,root,path):
    row,store,q=writer.scan(ix,owner,block,at,root,path)
    need(row["first_boundary"] in BOUNDARIES,"terminal_boundary")
    if row["first_boundary"]=="covering_store":
        need(store is not None and q is not None and ix.complete.get(store[1])==q[2] and q[0]==root and path[:len(q[1])]==q[1],"terminal_store_identity")
    row["call"]=None
    if row["first_boundary"]=="call_barrier":
        pos=at-1-row["skipped_instructions"]
        op,a=ix.rows[pos]
        need(op==57 and ix.callers.get(a[1])==(owner,a),"terminal_call_site")
        ret,params,body=ix.m.signature(a[2])
        need(ret==a[0] and len(params)==len(a[3:]) and all(ix.complete.get(v)==t for v,(t,_) in zip(a[3:],params,strict=True)),"terminal_call_type")
        row["call"]=dict(parameters=len(params),pointer_parameters=sum(ix.m.types.get(t,(0,()))[0]==32 for t,_ in params),blocks=sum(op==248 for op,_ in body),direct_calls=sum(op==57 for op,_ in body),direct_stores=sum(op==62 for op,_ in body))
    return row


def formal_sites(ix,owner,root,path):
    _,params,_=ix.m.signature(owner)
    matches=[n for n,(t,i) in enumerate(params) if i==root]
    need(len(matches)==1 and ix.complete.get(root)==params[matches[0]][0],"terminal_formal")
    n=matches[0]
    sites=[]
    for f,b,p,a in ix.calls:
        if a[2]!=owner:continue
        need(ix.callers.get(a[1])==(f,a) and len(a[3:])==len(params) and all(ix.complete.get(v)==t for v,(t,_) in zip(a[3:],params,strict=True)),"terminal_actual_type")
        actual=a[3+n];q=ix.resolve(actual);pt=ix.pointee(actual)
        need(pt==ix.pointee(root),"terminal_formal_type")
        item=dict(actual_root_kind="unresolved",actual_path_depth=None,other_pointer_alias_or_unknown=None,caller_scan=None)
        if q is not None:
            r,base,t=q
            kind=ix.root_kind(r,f)
            item.update(actual_root_kind=kind,actual_path_depth=len(base))
            other=[ix.resolve(v) for j,v in enumerate(a[3:]) if j!=n and ix.pointee(v) is not None]
            item["other_pointer_alias_or_unknown"]=sum(x is None or x[0]==r or ix.root_kind(x[0],f) not in ("local_variable","global_variable") for x in other)
            if kind in ("local_variable","global_variable","formal"):
                # The callee's exact typed member path is appended to its actual
                # pointer's constant path, but no across-call transfer is admitted.
                item["caller_scan"]=scan(ix,f,b,p,r,base+path)
        sites.append(item)
    need(len(sites)<=4096,"terminal_site_bound")
    return frontier.count_groups(sites)


def lane(ix,lid,n,classes):
    f,b,p,a=ix.loads[lid]
    w=frontier.width(ix.m.types,a[0])
    need(len(a)==3 and w>0 and 0<=n<w and ix.complete.get(lid)==a[0],"terminal_load_type")
    pt=ix.pointee(a[2]);need(pt is not None and pt[1]==a[0],"terminal_pointer_type")
    q=ix.resolve(a[2])
    result=dict(load=frontier.load_profile(ix,lid,{n},classes),load_width=w,scan=None,formal_sites=[])
    if q is None:return result
    root,path,t=q
    need(t==a[0] and ix.roots[root][1]==pt[0],"terminal_root")
    target=path+((n,) if w>1 else ())
    kind=ix.root_kind(root,f)
    if kind not in ("local_variable","global_variable","formal"):return result
    result["scan"]=scan(ix,f,b,p,root,target)
    if kind=="formal":result["formal_sites"]=formal_sites(ix,f,root,target)
    return result


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    before,actual=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    need(actual==stats,"terminal_baseline")
    keys={(i,n) for i,(op,t,a) in ops.items() if op==61 for n in range(frontier.width(types,t)) if (i,n) not in edges and (i,n) not in targets}
    need(len(keys)<=100000,"terminal_probe_bound")
    hits,probe=component_trace(types,ops,constants,imports,seeds,dict(targets)|{k:None for k in keys},edges,classes)
    need(all(hits[k]==v for k,v in before.items()),"terminal_target_preservation")
    loads={k:v for k,v in hits.items() if k in keys and v}
    counts=Counter()
    for (i,n),sinks in loads.items():
        for label,_ in sinks:counts[label+":storage:"+str(classes.get(i,"unknown"))]+=1
    need(dict(counts)==stats["terminal_loads"] and not probe["terminal_loads"] and all(probe[k]==stats[k] for k in ("sinks","followed_loads","traversed_opcodes","frontier_opcodes")),"terminal_probe_parity")
    rows=[lane(ix,i,n,classes) for i,n in sorted(loads)]
    return dict(unique_loads=len({i for i,n in loads}),unique_lanes=len(loads),visits=sum(counts.values()),visits_by_sink_storage=dict(sorted(counts.items())),groups=frontier.count_groups(rows),exact_probe_parity=True,additional_memory_edges=0)


def calibrate(out):
    tests={"direct":"covering_store","distinct_local":"covering_store","component":"covering_store","call":"call_barrier","formal_alias":"possible_alias_store","dynamic":None,"private_call":"call_barrier"}
    summaries={}
    with tempfile.TemporaryDirectory(prefix="gt-terminal-writer-") as d:
        for name,expect in tests.items():
            src=join.fixtures()["shared_fma"][0] if name=="private_call" else source.fixtures()[name][0]
            i=selection.build_index(src,Path(d),name)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            classes={300:ix.pointee(ix.loads[300][3][2])[0]}
            _,stats=component_trace(ix.m.types,ops,{}, {},seeds,{}, {},classes)
            r=inspect(ix,ix.m.types,ops,{}, {},seeds,{}, {},classes,stats)
            need(r["unique_loads"]==1 and r["unique_lanes"]==r["visits"]==4,"terminal_authored_population")
            for g in r["groups"]:
                o=g["observation"];s=o["scan"]
                need((None if s is None else s["first_boundary"])==expect,"terminal_authored_boundary")
                if name=="formal_alias":
                    need(len(o["formal_sites"])==1 and o["formal_sites"][0]["count"]==1,"terminal_authored_formal")
                    q=o["formal_sites"][0]["observation"]
                    need(q["other_pointer_alias_or_unknown"]==1 and q["caller_scan"]["first_boundary"]=="covering_store","terminal_authored_alias")
            summaries[name]=r
    report=dict(status="AUTHORED_OUTPUT_TERMINAL_WRITER_FRONTIER_PASS",controls=len(tests),validated_vulkan11_modules=len(tests),cases=summaries,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_TERMINAL_WRITER_FRONTIER "+json.dumps(report,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48507197321 and old["actual_observed"] and old["independent_original_verification"]=="PASS" and old["private_cleanup"]=="PASS","terminal_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"terminal-writer-frontier-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_TERMINAL_WRITER_FRONTIER_PASS" and cal["controls"]==cal["validated_vulkan11_modules"]==7 and not cal["original_read"],"terminal_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"terminal_capture")
        captures.append(args)
        return uniform.compose(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(uniform.observe,{"compose":capture})(a)
    need(len(captures)==1,"terminal_capture")
    previous=json.loads(read(a.output.parent/"selected-uniform-join.json",256*1024))
    fields=("diagnostic_overlay_edges","call_visits","unique_call_lanes","selected_uniform_lanes","unique_uniform_source_lanes","partition","distinct_exact_target_load_lanes","exact_target_call_visits","target_rows","exact_probe_parity","inverse_probe_parity","additional_memory_edges","original_binary_unchanged")
    need(all(previous[k]==old[k] for k in fields),"terminal_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"terminal_binary")
    copies=(dict(edges),dict(targets))
    census=inspect(*captures[0])
    need((census["unique_loads"],census["unique_lanes"],census["visits"])==(3,5,14),"terminal_original_population")
    kinds=Counter()
    for g in census["groups"]:
        o=g["observation"]["load"];kinds[(o["typed_pointer_storage"],o["root_kind"])]+=g["count"]
    need(kinds=={(6,"global_variable"):3,(7,"formal"):2},"terminal_original_root_partition")
    need((edges,targets)==copies and read(p,1024*1024)==raw and uniform.observe.__globals__["compose"] is uniform.compose,"terminal_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_OUTPUT_TERMINAL_WRITER_FRONTIER",prior_run=48507197321,exact_prior_replay=True,diagnostic_overlay_edges=60,prior_exact_uniform_lanes=32,**census,original_binary_unchanged=True,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"terminal-writer-frontier.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_TERMINAL_WRITER_FRONTIER "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--terminal-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--terminal-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                safe=set("terminal_boundary terminal_store_identity terminal_call_site terminal_call_type terminal_formal terminal_actual_type terminal_formal_type terminal_site_bound terminal_load_type terminal_pointer_type terminal_root terminal_baseline terminal_probe_bound terminal_target_preservation terminal_probe_parity terminal_authored_population terminal_authored_boundary terminal_authored_formal terminal_authored_alias terminal_receipt terminal_calibration terminal_capture terminal_prior_replay terminal_binary terminal_original_population terminal_original_root_partition terminal_unchanged".split())
                print("GT_TERMINAL_WRITER_FRONTIER_GATE "+(str(exc) if str(exc) in safe else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
