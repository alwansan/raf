"""Census the exact shared Private root writer-to-reader interval.

Preserve the accepted historical census, classifiers, and executable bytes.
Reconcile the same two loads and exact shadow view. Count intervening
instructions and classify a deliberately narrow no-write interval. Even
an admitted interval is a hypothetical candidate, not a tracer edge.
"""
import argparse
import json
import sys
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from types import FunctionType
from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_private_vector_boundary import classify_vector, composite_kind
from tools.gt_volumetric_unity.authored_private_arithmetic_boundary import import_index, arithmetic_kind
from tools.gt_volumetric_unity.authored_switch_uniform_accessor import SwitchModule
from tools.gt_volumetric_unity.authored_switch_shadow_memory import shadow_view
from tools.gt_volumetric_unity.original_direct_call_census import typed_disassembly
from tools.gt_volumetric_unity.original_private_root_writer_profile_census import (
    observe as prior_observe, capture_frontier, unchanged_globals)
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"


def positions(rows):
    fn=block=None
    variables={};loads={};stores=[];calls=[];entries=set();first={}
    for pos,(op,a) in enumerate(rows):
        if op==15:entries.add(a[1])
        elif op==54:fn=a[1];block=None
        elif op==56:fn=block=None
        elif op==248:
            block=a[0]
            first.setdefault(fn,block)
        elif op==59:variables[a[1]]=(fn,a)
        elif op==61:loads[a[1]]=(fn,block,pos,a)
        elif op==62:stores.append((fn,block,pos,a))
        elif op==57:calls.append((fn,block,pos,a))
    return variables,loads,stores,calls,entries,first


def interval(rows,complete,root,start,end):
    """Observe all instructions; admit only known no-write operations."""
    m=SwitchModule(rows)
    types=m.types
    variables,_,_,_,_,_=positions(rows)
    imports=import_index(rows)
    allowed=Counter();blocked=Counter()
    for op,a in rows[start:end]:
        kind=None
        if op in (0,317) and not a:kind="no_op"
        elif op==8 and len(a)==3:kind="line"
        elif op==61 and len(a)==3:
            t=types.get(complete.get(a[2]),(0,()))
            if t[0]==32 and len(t[1])==2 and t[1][1]==a[0] and complete.get(a[1])==a[0]:kind="typed_load"
        elif op==83 and len(a)==3 and complete.get(a[1])==complete.get(a[2])==a[0]:kind="copy_object"
        elif op in (65,66) and len(a)>=4 and types.get(a[0],(0,()))[0]==32 and complete.get(a[1])==a[0]:kind="pointer_chain"
        elif op==62 and len(a)==2 and a[0]!=root and a[0] in variables:
            var=variables[a[0]][1];t=types.get(var[0],(0,()))
            if len(var) in (3,4) and var[2] in (6,7) and t[0]==32 and t[1]==(var[2],complete.get(a[1])) and complete.get(a[0])==var[0]:kind="distinct_direct_store"
        else:
            kind=arithmetic_kind(op,a,types,imports,complete) or composite_kind(op,a,types,complete)
        if kind is None:blocked[str(op)]+=1
        else:allowed[kind]+=1
    return dict(instructions=end-start,allowed=dict(sorted(allowed.items())),blocked=dict(sorted(blocked.items())),
                no_write_interval_certified=not blocked)


def capture_views(rows,replay):
    """Reconcile exact prior profile census and observe its shadow rows.

    Historical capture_frontier has no global substitution; this wrapper
    invokes it unchanged, with a nested replay callable that uses its active
    profile. The extra view is captured in an independent profile callback
    that delegates every event to the original callback.
    """
    need(sys.getprofile() is None and sys.gettrace() is None,"profile_available")
    from tools.gt_volumetric_unity.original_private_vector_boundary_census import observe as vector_observe
    seen=[];overflow=False
    def wrapped():
        original=sys.getprofile()
        need(original is not None,"profile_available")
        def hook(frame,event,arg):
            nonlocal overflow
            original(frame,event,arg)
            if event=="return" and frame.f_code is classify_vector.__code__:
                if len(seen)>=8:overflow=True
                else:seen.append((frame.f_locals.get("rows"),frame.f_locals.get("load_id"),arg))
        sys.setprofile(hook)
        try:return replay()
        finally:sys.setprofile(original)
    historical,ids=capture_frontier(rows,wrapped)
    need(not overflow and len(seen)==8,"profile_population")
    shadow=[v for v,i,r in seen if v!=rows]
    need(len(shadow)==4 and all(v==shadow[0] for v in shadow),"shadow_identity")
    need({i for v,i,r in seen if v==rows}==ids=={i for v,i,r in seen if v!=rows},"profile_pairing")
    return historical,ids,shadow[0]


def classify(rows,view,complete,ids,expected_removed=None):
    need(len(rows)==len(view),"view_length")
    changed=[(i,a[1]) for i,((op,a),b) in enumerate(zip(rows,view,strict=True)) if (op,a)!=b and op==57 and b==(317,())]
    need(len(changed)==sum(a!=b for a,b in zip(rows,view,strict=True)),"view_delta")
    removed={cid for _,cid in changed}
    if expected_removed is not None:need(len(removed)==expected_removed,"certified_population")
    variables,loads,stores,calls,entries,first=positions(rows)
    need(len(ids)==2 and ids<=loads.keys(),"load_scope")
    target=[loads[i] for i in sorted(ids)]
    need(len({(f,a[2],a[0]) for f,b,p,a in target})==1,"shared_root")
    owner,_,_,a=target[0];t,_,root=a
    need(root in variables and variables[root][0] is None and variables[root][1][2]==6,"target_root")
    own_calls=[x for x in calls if x[3][2]==owner]
    direct_writers=[x for x in stores if x[3][0]==root]
    need(len(own_calls)==len(direct_writers)==1,"unique_pair")
    cf,cb,cp,ca=own_calls[0];wf,wb,wp,wa=direct_writers[0]
    need((cf,cb)==(wf,wb) and wp<cp and len(wa)==2 and complete.get(wa[1])==t,"writer_order")
    need(all(b==first[owner] and len(a)==3 and a[2]==root for f,b,p,a in target),"entry_load_scope")
    need(ca[1] not in removed,"reader_call_preserved")
    raw_interval=interval(rows,complete,root,wp+1,cp)
    shadow_interval=interval(view,complete,root,wp+1,cp)
    caller_removed=sum(wp<i<cp for i,_ in changed)
    raw_calls=sum(op==57 for op,a in rows[wp+1:cp])
    need(raw_calls-caller_removed==sum(op==57 for op,a in view[wp+1:cp]),"caller_call_partition")
    prefix=[]
    for f,b,p,a in target:
        entry=next(i for i in range(p-1,-1,-1) if rows[i][0]==248)
        need(rows[entry][1][0]==b,"prefix_block")
        raw=interval(rows,complete,root,entry+1,p)
        shadow=interval(view,complete,root,entry+1,p)
        prefix.append(dict(lanes=4,raw=raw,shadow=shadow,
            removed_certified_calls=sum(entry<i<p for i,_ in changed)))
    # Raw call-graph analysis is not a value proof. A shadow candidate is
    # reported only if both caller and load prefix pass this strict scan.
    candidate=sum(g["lanes"] for g in prefix if shadow_interval["no_write_interval_certified"] and g["shadow"]["no_write_interval_certified"])
    return dict(shared_root=True,unique_direct_caller_store_pair=True,writer_whole_typed=True,
        load_owner_entry_block=True,reader_call_preserved=True,writer_value_float32_vec4=True,
        removed_certified_calls_total=len(removed),caller_removed_certified_calls=caller_removed,
        caller_raw_call_count=raw_calls,caller_raw=raw_interval,caller_shadow=shadow_interval,
        load_prefixes=sorted(prefix,key=lambda x:json.dumps(x,sort_keys=True)),
        shadow_interval_candidate_lanes=candidate)


def calibrate(output):
    global phase
    phase="authored_interval_calibration"
    cases={
        "empty":("",True,8),
        "distinct_store":("OpStore %20 %9\n",True,8),
        "typed_arithmetic":("%3010 = OpFMul %4 %11 %12\n",True,8),
        "opaque_call":("%111 = OpFunctionCall %1 %210\n",False,0),
        "derived_store":("%3010 = OpAccessChain %5 %22 %14\nOpStore %3010 %9\n",False,0),
    }
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-caller-interval-authored-") as d:
        tmp=Path(d)
        for name,(body,admitted,lanes) in cases.items():
            source=HEADER+function(100,"OpStore %22 %11\n"+body+"%110 = OpFunctionCall %1 %200")+function(200,"%300 = OpLoad %4 %22\n%301 = OpLoad %4 %22")+function(210,"")
            asm=tmp/(name+".spvasm");binary=tmp/(name+".spv")
            asm.write_text(source,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=instructions(binary.read_bytes());index=validated_index(binary,rows)
            r=classify(rows,rows,index,{300,301},0)
            need(r["caller_raw"]["no_write_interval_certified"] is admitted and r["shadow_interval_candidate_lanes"]==lanes,"authored_interval_case")
            results[name]=r
    o=dict(status="AUTHORED_PRIVATE_CALLER_INTERVAL_PASS",validated_vulkan11=len(results),cases=results,
           original_read=False,original_edges_admitted=False,production=False,device=False,XAPK=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PRIVATE_CALLER_INTERVAL "+json.dumps(o,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    actual=json.loads(read(a.root_actual,256*1024))
    cal=json.loads(read(a.interval_calibration,256*1024))
    need(actual["run"]==48417436918 and actual["conclusion"]=="success" and actual["independent_aggregate_pass"] and
         actual["authored_profile_control_independent_pass"] and actual["private_cleanup_pass"],"root_actual")
    expected=actual["observed"]
    need(expected["distinct_loads"]==2 and expected["distinct_private_roots"]==1 and expected["distinct_load_owners"]==1 and
         expected["explicit_private_stores_with_unresolved_origin"]==0 and len(expected["groups"])==1,"root_population")
    o=expected["groups"][0]["observation"]
    need(expected["groups"][0]["loads"]==2 and not o["root_has_initializer"] and o["load_owner_call_sites"]==1 and
         o["distinct_direct_callers"]==1 and o["same_block_prior_direct_caller_store_pairs"]==1 and
         o["direct_or_derived_store_count"]==1 and o["derived_pointer_defs"]==0 and
         o["root_or_derived_pointer_call_arguments"]==o["extended_pointer_operand_mentions"]==0 and
         not o["other_explicit_memory_destination_opcodes"] and o["store_groups"]==[
         dict(pointer_relation="direct",function_relation="caller_ancestor",whole_typed_store=True,stores=1)],"root_exact")
    need(cal["status"]=="AUTHORED_PRIVATE_CALLER_INTERVAL_PASS" and cal["validated_vulkan11"]==5 and
         not cal["original_read"] and not cal["original_edges_admitted"],"interval_calibration")
    phase="exact_prior_replay"
    p=a.private/"1/named.spv";raw=read(p,1024*1024);rows=instructions(raw)
    captured=[]
    def wrapper(r,replay):
        need(r==rows and not captured,"capture_scope")
        hist,ids,view=capture_views(rows,replay)
        captured.append((ids,view))
        return hist,ids
    g=dict(prior_observe.__globals__)
    need(g["capture_frontier"] is capture_frontier,"capture_identity")
    g["capture_frontier"]=wrapper
    cloned=FunctionType(prior_observe.__code__,g,prior_observe.__name__,prior_observe.__defaults__,prior_observe.__closure__)
    need(cloned(a)==expected and len(captured)==1,"root_exact_replay")
    need(prior_observe.__globals__["capture_frontier"] is capture_frontier,"capture_identity")
    unchanged_globals()
    phase="interval_census"
    ids,view=captured[0];complete=typed_disassembly(p,rows)
    m=SwitchModule(rows)
    need(all(complete.get(i)==t for i,t in m.values.items()),"typed_index")
    m.values.update(complete)
    removed={a[1] for (op,a),v in zip(rows,view,strict=True) if op==57 and v==(317,())}
    reconstructed,_,allowed=shadow_view(rows,m,removed)
    need(reconstructed==view and allowed==removed and len(allowed)==8,"shadow_recertified")
    census=classify(rows,view,complete,ids,8)
    need(read(p,1024*1024)==raw,"original_bytes")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_CALLER_INTERVAL_CENSUS",prior_run=48417436918,
        prior_exact=True,original_shadow_recertified=True,validated_original_replayed=True,
        classifier_globals_unchanged=True,distinct_loads=2,terminal_lanes=8,**census,
        previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_census_only=True,complete_alias_analysis=False,call_order_or_reaching_definition_proven=False,
        original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,
        negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","diagnostic-failure","profile-control","root-actual","interval-calibration","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    labels=set("root_actual root_population root_exact interval_calibration capture_scope capture_identity root_exact_replay shadow_recertified shadow_identity view_length view_delta certified_population load_scope shared_root target_root unique_pair writer_order entry_load_scope reader_call_preserved caller_call_partition prefix_block authored_interval_case".split())
    try:
        if a.calibrate:
            calibrate(a.output)
            return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"interval_calibration")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in labels else safe_failure(exc)
        print("GT_ORIGINAL_PRIVATE_CALLER_INTERVAL_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_CALLER_INTERVAL_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
