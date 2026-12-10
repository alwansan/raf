"""Isolated two-edge extension of the certified 60-edge diagnostic graph."""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity import original_output_formal_member_lane_transfer as prior
from tools.gt_volumetric_unity import original_output_terminal_writer_frontier as terminal
from tools.gt_volumetric_unity import original_output_reachable_call_frontier as frontier
from tools.gt_volumetric_unity import original_output_selected_uniform_join as uniform
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import component_trace

RECEIPT=Path("clients/GT/sessions/20261210-volumetric-original-output-formal-member-lane-transfer-actual-48522431790.json")


def merge(types,ops,constants,imports,targets,edges,classes,mapping):
    need(not set(mapping)&(set(edges)|set(targets)),"overlay_collision")
    need(len(set(mapping.values()))==len(mapping),"overlay_source_collision")
    for (i,n),(j,m) in mapping.items():
        need(i in ops and j in ops and ops[i][0]==ops[j][0]==61 and ops[i][1]==ops[j][1] and 0<=n==m<frontier.width(types,ops[i][1]),"overlay_type")
        # Any supported dependency path back to any admitted formal key
        # would invalidate this deliberately acyclic one-hop composition.
        hit,_=component_trace(types,ops,constants,imports,[("local",j,0)],{k:None for k in mapping},edges,classes)
        need(not any(("local",m) in v for v in hit.values()),"overlay_cycle")
    new=dict(edges)|mapping
    need(len(new)==len(edges)+len(mapping) and all(new[k]==v for k,v in edges.items()),"overlay_preserve")
    return new


def endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes):
    reached,stats=component_trace(types,ops,constants,imports,seeds,targets,edges,classes)
    loads={(i,n) for i,(op,t,a) in ops.items() if op==61 for n in range(frontier.width(types,t)) if (i,n) not in edges and (i,n) not in targets}
    calls={(i,n) for i,(op,t,a) in ops.items() if op==57 for n in range(frontier.width(types,t)) if (i,n) not in targets}
    need(not loads&calls and len(loads)+len(calls)<=100000,"overlay_probe_bound")
    watch=dict(targets)|{k:None for k in loads|calls}
    hits,probe=component_trace(types,ops,constants,imports,seeds,watch,edges,classes)
    need(all(hits[k]==v for k,v in reached.items()) and not probe["terminal_loads"] and all(probe[k]==stats[k] for k in ("sinks","followed_loads","traversed_opcodes")),"overlay_probe")
    need(probe["frontier_opcodes"]=={k:v for k,v in stats["frontier_opcodes"].items() if k!="57"},"overlay_call_probe")
    terminal_hits={k:hits[k] for k in loads if hits[k]}
    call_hits={k:hits[k] for k in calls if hits[k]}
    counts=Counter(s+":storage:"+str(classes.get(i,"unknown")) for (i,n),v in terminal_hits.items() for s,lane in v)
    need(dict(counts)==stats["terminal_loads"] and sum(map(len,call_hits.values()))==stats["frontier_opcodes"].get("57",0),"overlay_visit_partition")
    return reached,stats,hits,terminal_hits,call_hits


def inspect(ix,types,ops,constants,imports,seeds,targets,edges,classes,stats):
    old=dict(edges);original_targets=dict(targets)
    bh,bs,probes,loads,calls=endpoint_probe(types,ops,constants,imports,seeds,targets,edges,classes)
    need(bs==stats,"overlay_baseline")
    formal={k:v for k,v in loads.items() if (lambda q:q["typed_pointer_storage"]==7 and q["root_kind"]=="formal")(frontier.load_profile(ix,k[0],{k[1]},classes))}
    private={k:v for k,v in loads.items() if (lambda q:q["typed_pointer_storage"]==6 and q["root_kind"]=="global_variable")(frontier.load_profile(ix,k[0],{k[1]},classes))}
    mapping={};blocked=Counter()
    for (i,n),sinks in sorted(formal.items()):
        dst,reason=prior.transfer(ix,i,n)
        if dst is None:blocked[reason]+=1
        else:mapping[i,n]=dst
    new=merge(types,ops,constants,imports,targets,edges,classes,mapping)
    ah,ast,ap,al,ac=endpoint_probe(types,ops,constants,imports,seeds,targets,new,classes)
    need(set(ap)==set(probes)-set(mapping),"overlay_watch_identity")
    # Independently predict each newly reachable endpoint from an old-graph
    # local probe on the source, joined to the original formal sink set.
    watch={k:None for k in ap}
    expected={k:set(probes[k]) for k in ap}
    for k,(j,n) in mapping.items():
        downstream,_=component_trace(types,ops,constants,imports,[("local",j,0)],watch,edges,classes)
        for dest,v in downstream.items():
            if ("local",n) in v:expected[dest].update(formal[k])
    need(expected==ap and all(bh[k]<=ah[k] for k in targets),"overlay_inverse")
    need(all(v<=al.get(k,set()) for k,v in private.items()) and all(v<=ac.get(k,set()) for k,v in calls.items()),"overlay_old_frontier")
    need(not set(mapping)&set(al) and len(mapping)+sum(blocked.values())==len(formal),"overlay_formal_partition")
    profiles=[]
    for j,n in sorted(set(mapping.values())):
        f,b,p,a=ix.loads[j]
        q=ix.resolve(a[2]);profile=frontier.load_profile(ix,j,{n},classes)
        row=dict(load=profile,terminal_before=bool(loads.get((j,n))),terminal_after=bool(al.get((j,n))),source_boundary=None)
        if q is not None and profile["typed_pointer_storage"] in (6,7) and profile["root_kind"] in ("global_variable","local_variable","formal"):
            row["source_boundary"]=terminal.scan(ix,f,b,p,q[0],q[1]+(n,))
        profiles.append(row)
    # Preserve the prior exact SSA Uniform projection, per call lane and
    # per target, not just the count of original matrix rows.
    exact={}
    for cid in sorted({i for i,n in calls}):
        vals=uniform.selected(ix,cid) if targets else None
        for k,(lid,n,origin) in (vals or {}).items():
            if k in calls and (lid,n) in targets:
                need(uniform.target_origin(ix,ops,(lid,n))==origin,"overlay_uniform_identity")
                exact[k]=(lid,n)
    projected={k:set(v) for k,v in bh.items()}
    projected_after={k:set(v) for k,v in ah.items()}
    for k,dst in exact.items():
        projected[dst].update(calls[k])
        projected_after[dst].update(ac[k])
    need(all(v<=projected_after[k] for k,v in projected.items()),"overlay_uniform_preserve")
    need(edges==old and targets==original_targets and component_trace(types,ops,constants,imports,seeds,targets,edges,classes)==(bh,bs),"overlay_unchanged")
    def summary(s,l,c):
        return dict(terminal_lanes=len(l),terminal_visits=sum(map(len,l.values())),
                    call_lanes=len(c),call_visits=sum(map(len,c.values())),
                    terminal_visits_by_storage=s["terminal_loads"],frontier_opcodes=s["frontier_opcodes"])
    return dict(prior_edges=len(old),added_edges=len(mapping),diagnostic_overlay_edges=len(new),
        formal_lanes=len(formal),blocked_lanes=sum(blocked.values()),blocked_partition=dict(sorted(blocked.items())),
        unique_source_lanes=len(set(mapping.values())),unique_source_loads=len({i for i,n in mapping.values()}),
        preserved_private_lanes=len(private),prior_exact_uniform_lanes=len(exact),
        preserved_uniform_target_lanes=sum(bool(v) for v in projected.values()),
        prior_edges_preserved=True,baseline_unchanged=True,endpoint_inverse_parity=True,
        supported_cycle_check_pass=True,prior_call_frontier_preserved=True,prior_uniform_projection_preserved=True,
        before=summary(bs,loads,calls),after=summary(ast,al,ac),
        source_groups=frontier.count_groups(profiles))


def calibrate(out):
    modes=("vector_exact","source_component","source_constant","source_barrier","caller_partial","caller_barrier","callee_write","formal_alias","multiple_call","whole_struct","not_load","callee_nonentry")
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-formal-member-overlay-") as d:
        for mode in modes:
            i=selection.build_index(prior.fixture(mode),Path(d),mode)
            ix=join.Refined(i.rows,i.complete,i.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (43,44,46,57,61,79,80,81,83)}
            seeds=[("position",300,0)]
            types=ix.m.types
            _,s=component_trace(types,ops,{}, {},seeds,{}, {},{})
            r=inspect(ix,types,ops,{}, {},seeds,{}, {},{},s)
            n=prior.EXPECTED[mode].get("exact_vector_load_lane",0)
            need(r["added_edges"]==r["diagnostic_overlay_edges"]==n and r["formal_lanes"]==4 and r["blocked_lanes"]==4-n,"overlay_authored_partition")
            need(r["before"]["terminal_lanes"]==r["after"]["terminal_lanes"]==4 and r["before"]["terminal_visits"]==r["after"]["terminal_visits"]==4 and r["endpoint_inverse_parity"],"overlay_authored_visits")
            if mode=="vector_exact":
                mapping={(300,0):(203,0)}
                for label,old,targets,new in (
                    ("overlay_collision",{(300,0):(203,0)},{},mapping),
                    ("overlay_collision",{}, {(300,0):None},mapping),
                    ("overlay_cycle",{(203,0):(300,0)},{},mapping),
                    ("overlay_type",{}, {},{(300,0):(203,1)}),
                    ("overlay_source_collision",{}, {},{(300,0):(203,0),(300,1):(203,0)})):
                    try:merge(types,ops,{}, {},targets,old,{},new)
                    except ValueError as exc:need(str(exc)==label,"overlay_authored_reject")
                    else:raise ValueError("overlay_authored_reject")
            cases[mode]=r
    result=dict(status="AUTHORED_FORMAL_MEMBER_EDGE_OVERLAY_PASS",controls=len(cases)+5,validated_vulkan11_modules=len(cases),cases=cases,negative_graph_controls=5,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_FORMAL_MEMBER_EDGE_OVERLAY "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48522431790 and old["conclusion"]=="success" and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"overlay_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"formal-member-edge-overlay-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_FORMAL_MEMBER_EDGE_OVERLAY_PASS" and cal["controls"]==17 and cal["validated_vulkan11_modules"]==12 and cal["negative_graph_controls"]==5 and not cal["original_read"],"overlay_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"overlay_capture")
        captures.append(args)
        return prior.inspect(*args)
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024)
    result=clone(prior.observe,{"inspect":capture})(a)
    need(len(captures)==1 and json.loads(read(a.output.parent/"formal-member-lane-transfer.json",256*1024))==old["observed"],"overlay_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes,stats=captures[0]
    need(len(edges)==60 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"overlay_binary")
    before=(dict(edges),dict(targets))
    c=inspect(*captures[0])
    need((c["prior_edges"],c["added_edges"],c["diagnostic_overlay_edges"],c["formal_lanes"],c["blocked_lanes"],c["unique_source_lanes"],c["unique_source_loads"],c["preserved_private_lanes"],c["prior_exact_uniform_lanes"],c["preserved_uniform_target_lanes"])==(60,2,62,2,0,2,1,3,32,32),"overlay_original_partition")
    need((c["before"]["terminal_lanes"],c["before"]["terminal_visits"],c["before"]["call_lanes"],c["before"]["call_visits"])==(5,14,32,80),"overlay_original_baseline")
    need((edges,targets)==before and read(p,1024*1024)==raw,"overlay_unchanged")
    report=dict(status="OBSERVED_ORIGINAL_FORMAL_MEMBER_EDGE_OVERLAY",prior_run=48522431790,exact_prior_replay=True,**c,original_binary_unchanged=True,original_edges_admitted=False,complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"formal-member-edge-overlay.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_FORMAL_MEMBER_EDGE_OVERLAY "+json.dumps(report,sort_keys=True),flush=True)
    return result


if __name__=="__main__":
    if "--formal-overlay-calibrate" in sys.argv:
        p=argparse.ArgumentParser()
        p.add_argument("--formal-overlay-calibrate",action="store_true")
        p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        def diagnosed(a):
            try:return observe(a)
            except ValueError as exc:
                msg=str(exc)
                print("GT_FORMAL_MEMBER_EDGE_OVERLAY_GATE "+(msg if msg.startswith("overlay_") and msg.replace("_","").isalnum() and len(msg)<80 else "other_value_error"),flush=True)
                raise
        clone(join.main,{"observe":diagnosed})()
