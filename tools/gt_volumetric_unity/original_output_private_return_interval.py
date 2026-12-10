"""Bounded original output Private return/caller interval and nested-call census.

Only immutable validated modules and anonymous aggregates. No new edges,
transitive effect claims, executable changes or production acceptance.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

KEYS=("calls","typed_disjoint_stores","same_root_stores","opaque_stores","known_no_write","unclassified")


def store_kind(index,owner,root,a):
    if len(a)!=2:return "opaque_stores"
    relation,q=index.relation(a[0],root,(),owner)
    if q is None or index.complete.get(a[1])!=q[2]:return "opaque_stores"
    if q[0]==root:return "same_root_stores"
    if relation in ("distinct_function_variable","distinct_private_variable"):return "typed_disjoint_stores"
    return "opaque_stores"


def interval(index,owner,root,start,end):
    need(0<=start<=end<=len(index.rows),"return_interval_extent")
    counts=Counter()
    for op,a in index.rows[start:end]:
        if op==57:kind="calls"
        elif op==62:kind=store_kind(index,owner,root,a)
        elif index.no_write(op,a):kind="known_no_write"
        else:kind="unclassified"
        counts[kind]+=1
    out={k:counts[k] for k in KEYS}
    need(sum(out.values())==end-start,"return_interval_partition")
    return dict(instructions=end-start,counts=out,
        no_write_candidate=not any(out[k] for k in ("calls","same_root_stores","opaque_stores","unclassified")))


def direct_call(index,owner,root,a):
    need(len(a)>=3 and index.callers.get(a[1])==(owner,a),"return_nested_identity")
    fn=a[2];sig=index.m.signature(fn)
    need(sig is not None,"return_nested_signature")
    ret,params,body=sig
    need(ret==a[0] and len(params)==len(a[3:]) and all(index.complete.get(v)==t for v,(t,_) in zip(a[3:],params,strict=True)),"return_nested_signature")
    stores=Counter(store_kind(index,fn,root,s) for f,b,p,s in index.stores if f==fn)
    return dict(parameters=len(params),pointer_parameters=sum(index.m.types.get(t,(0,()))[0]==32 for t,_ in params),
        blocks=sum(op==248 for op,_ in body),return_shape=join.shape(index.m,ret),
        direct_calls=sum(op==57 for op,_ in body),direct_stores=sum(stores.values()),
        direct_same_root_stores=stores["same_root_stores"],direct_disjoint_stores=stores["typed_disjoint_stores"],
        direct_opaque_stores=stores["opaque_stores"])


def analyze(index,lanes):
    widths={index.m.width(index.loads[lid][3][0]):lid for lid,n in lanes}
    need(set(widths)=={2,4} and len(lanes)==6,"return_lane_population")
    refined=join.Refined(index.rows,index.complete,index.defs)
    records={w:join.exact_call(index,refined,lid,w) for w,lid in widths.items()}
    need(records[2][0:2]==records[4][0:2] and records[2][3:]==records[4][3:] and records[2][2]!=records[4][2],"return_shared_call")
    rows=[]
    for w in (2,4):
        owner,block,root,cp,call=records[w]
        fn=call[2];ret,params,body=index.m.signature(fn)
        need(not params and join.shape(index.m,ret)=="void" and body[0][0]==248 and body[-1]==(253,()) and sum(op==248 for op,_ in body)==1,"return_direct_body")
        start=[i for i,(op,a) in enumerate(index.rows) if op==54 and a[1]==fn]
        need(len(start)==1,"return_body_extent")
        end=start[0]+len(body)
        need(index.rows[start[0]+1:end+1]==list(body) and index.rows[end+1]==(56,()),"return_body_extent")
        matches=[]
        for f,b,p,a in index.stores:
            if f!=fn or not a:continue
            q=index.resolve(a[0])
            if q is not None and q[0]==root:matches.append((p,a,q))
        need(len(matches)==1,"return_writer_population")
        wp,store,q=matches[0]
        need(start[0]<wp<end and len(store)==2 and not q[1] and index.complete.get(store[1])==q[2] and index.m.width(q[2])==w,"return_writer_type")
        lp=index.loads[widths[w]][2]
        need(cp<lp and index.loads[widths[w]][0:2]==(owner,block),"return_caller_extent")
        tail=interval(refined,fn,root,wp+1,end)
        prefix=interval(refined,owner,root,cp+1,lp)
        nested=[direct_call(refined,fn,root,a) for op,a in index.rows[wp+1:end] if op==57]
        need(len(nested)==tail["counts"]["calls"],"return_nested_population")
        groups=Counter(json.dumps(x,sort_keys=True) for x in nested)
        rows.append(dict(width=w,writer_definition=index.defs.get(store[1],"unknown"),callee_tail=tail,caller_interval=prefix,
            nested_call_groups=[dict(sites=n,observation=json.loads(k)) for k,n in sorted(groups.items())],
            candidate_lanes=w if tail["no_write_candidate"] and prefix["no_write_candidate"] else 0))
    return dict(rows=rows,candidate_lanes=sum(r["candidate_lanes"] for r in rows))


def fixtures():
    f=join.fixtures()
    shared=f["shared_fma"][0]
    post=f["post_call"][0]
    needle=join.function(240,"")
    need(needle in post,"return_fixture")
    return {
        "shared_fma":shared,
        "shared_clamp":f["shared_clamp"][0],
        "post_call":post,
        "caller_disjoint":shared.replace("%300 = OpLoad %4 %22","OpStore %200 %11\n%300 = OpLoad %4 %22",1),
        "nested_same_root":post.replace(needle,join.function(240,"OpStore %24 %44")),
        "nested_distinct_root":post.replace(needle,join.function(240,"OpStore %22 %11")),
    }


def calibrate(out):
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-private-return-interval-") as d:
        for name,src in fixtures().items():
            asm=Path(d)/(name+".spvasm");binary=Path(d)/(name+".spv")
            asm.write_text(src,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=join.instructions(binary.read_bytes())
            types=join.validated_index(binary,rows)
            index=join.Index(rows,types,join.definitions(binary,types))
            results[name]=analyze(index,{(lid,n) for lid,w in ((300,4),(301,2)) for n in range(w)})
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_RETURN_INTERVAL_PASS",validated_vulkan11=len(results),cases=results,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_RETURN_INTERVAL "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    receipt=json.loads(read(Path("clients/GT/sessions/20261210-volumetric-original-output-private-call-join-actual-48481607382.json"),256*1024))
    need(receipt["run"]==48481607382 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"return_prior_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"return-interval-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_RETURN_INTERVAL_PASS" and cal["validated_vulkan11"]==6 and set(cal["cases"])==set(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"return_calibration")
    captures=[]
    def capture(index,lanes):
        need(not captures,"return_capture")
        result=join.census(index,lanes);captures.append((index,lanes));return result
    need(join.observe.__globals__["census"] is join.census,"return_prior_identity")
    previous=clone(join.observe,{"census":capture})(a)
    need(previous==receipt["observed"] and len(captures)==1 and join.observe.__globals__["census"] is join.census,"return_exact_replay")
    index,lanes=captures[0];p=a.private/"1/named.spv";before=read(p,1024*1024)
    need(join.instructions(before)==index.rows and join.typed_disassembly(p,index.rows)==index.complete and join.definitions(p,index.complete)==index.defs,"return_binary_identity")
    result=analyze(index,lanes)
    need(read(p,1024*1024)==before,"return_binary_identity")
    result.update(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_RETURN_INTERVAL",prior_run=48481607382,exact_prior_replay=True,original_binary_unchanged=True,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,complete_call_effect_proven=False,original_edges_admitted=False,final_output_verified=False,production=False,device=False,XAPK=False)
    out=a.output.parent/"return-interval.json"
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_RETURN_INTERVAL "+json.dumps(result,sort_keys=True),flush=True)
    return previous


if __name__=="__main__":
    if "--frontier-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--frontier-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
