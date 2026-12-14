#!/usr/bin/env python3
"""Entry-function structural control-flow census of exact rank1 fragment candidates.
No dynamic feasibility, call effects, memory reaching definitions or runtime proof.
"""
import argparse,contextlib,json,re,traceback
from collections import Counter,deque
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_alpha_order as order
need=order.need
FIELDS=order.FIELDS
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
ALPHA=BASE/"p05-top-fragment-alpha-order-actual-49179224894.json"
MESH=BASE/"p05-top-mesh-varying-draw-actual-49185852704.json"
EXIT={"OpReturn","OpReturnValue","OpKill","OpTerminateInvocation","OpUnreachable"}
TERM=EXIT|{"OpBranch","OpBranchConditional","OpSwitch"}
PAT=re.compile(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$')
STORAGE={"Input","Uniform","UniformConstant","Private","Function","PushConstant","StorageBuffer","Output"}

def previous():
    a=json.loads(ALPHA.read_text());q=a["observed"]
    need(a["run"]==49179224894 and a["head"]=="dd46109324aae9b9626f824a4bdbe7193c68536c" and a["conclusion"]=="success" and a["independent_aggregate_pass"] and a["cleanup_pass"] and q["source_routes"]==16 and q["exact_alpha_source_replay"],"alpha_receipt")
    m=json.loads(MESH.read_text());v=m["observed"]
    need(m["run"]==49185852704 and m["head"]=="2a12c4ce93f71eeb6100049ffa20733dd700f839" and m["conclusion"]=="success" and m["independent_aggregate_pass"] and m["cleanup_pass"] and m["editor_phase"]["complete"] and not m["visual_repair_verified"] and v["draw_count"]==114 and v["source_stage"]["source_fixed_route_ordinals"]==[2,5] and v["fixed_route_new_rgb_coverage_views"]=={"fixed2":0,"fixed5":0} and v["native_new_rgb_coverage_views"]==0 and all(r["positive_control_valid"] for r in v["views"]),"mesh_receipt")
    return q

def analyze(text):
    defs={};loc={};entry=[];functions={};fn=None;block=None
    for line in text.splitlines():
        m=PAT.match(line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if ident:
            need(ident not in defs and len(defs)<200000,"module_bound")
            defs[ident]=(op,a)
        if op=="OpEntryPoint":
            need(len(a)>=2 and a[0]=="Fragment","entry")
            entry.append(a[1])
        if op=="OpDecorate" and len(a)==3 and a[1]=="Location":loc[a[0]]=a[2]
        if op=="OpFunction":
            need(fn is None and ident,"function")
            fn=ident;functions[fn]={};block=None
        elif op=="OpLabel":
            need(fn and ident and ident not in functions[fn],"block")
            block=ident;functions[fn][block]=[]
        elif op=="OpFunctionEnd":
            need(fn,"function");fn=None;block=None
        elif fn is not None and block is not None:
            functions[fn][block].append((ident,op,a))
    need(len(entry)==1 and fn is None and entry[0] in functions,"entry")
    blocks=functions[entry[0]];need(0<len(blocks)<=8192,"block_bound")
    outs=[k for k,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and loc.get(k)=="0"]
    need(len(outs)==1,"color0");out=outs[0]

    def root(x):
        seen=set()
        while x in defs and x not in seen:
            seen.add(x);op,a=defs[x]
            if op=="OpVariable" and len(a)>=2:return x,a[1]
            if op in {"OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyObject"} and len(a)>=2:x=a[1];continue
            return None,"unresolved"
        return None,"unresolved"

    def ancestry(value):
        pending=[value];seen=set();kinds=set()
        while pending:
            k=pending.pop()
            if k in seen:continue
            seen.add(k);need(len(seen)<=100000,"ancestry_bound")
            if k not in defs:kinds.add("unresolved");continue
            op,a=defs[k]
            if op=="OpLoad" and len(a)>=2:
                _,storage=root(a[1]);kinds.add(storage if storage in STORAGE else "unresolved")
                # The address expression may have dependencies beyond its root.
                pending.append(a[1])
                if storage in {"Private","Function"}:kinds.add("memory_value_unresolved")
                continue
            if op=="OpVariable":
                if len(a)>=2:kinds.add(a[1] if a[1] in STORAGE else "unresolved")
                continue
            if op=="OpFunctionCall":kinds.add("call_value_unresolved");pending.extend(x for x in a[2:] if x.startswith("%"));continue
            if op=="OpFunctionParameter":kinds.add("parameter_unresolved");continue
            if op.startswith("OpType"):continue
            if op.startswith("OpConstant") or op.startswith("OpSpecConstant"):
                kinds.add("specialization" if op.startswith("OpSpec") else "constant")
                pending.extend(x for x in a[1:] if x.startswith("%"));continue
            if op=="OpUndef":kinds.add("undefined");continue
            if op.startswith("OpImage") or op=="OpSampledImage":kinds.add("image_operation")
            if op=="OpPhi":
                kinds.add("phi");operands=a[1::2]
            elif op=="OpExtInst":operands=a[3:]
            else:operands=a[1:]
            pending.extend(x for x in operands if x.startswith("%"))
        return kinds

    edges={};stores={};terms={};conditional={};calls={};demotes={};unresolved={}
    for label,rows in blocks.items():
        need(bool(rows),"empty_block")
        terminal=[(i,op,a) for i,(_,op,a) in enumerate(rows) if op in TERM]
        need(len(terminal)==1 and terminal[0][0]==len(rows)-1,"terminator")
        _,op,a=terminal[0];terms[label]=op
        if op=="OpBranch":
            need(len(a)==1,"branch");edges[label]=a
        elif op=="OpBranchConditional":
            need(len(a) in (3,5),"branch");edges[label]=a[1:3];conditional[label]=a[0]
        elif op=="OpSwitch":
            need(len(a)>=2 and (len(a)-2)%2==0,"switch");edges[label]=[a[1],*a[3::2]];conditional[label]=a[0]
        else:edges[label]=[]
        need(all(v in blocks for v in edges[label]),"edge_target")
        stores[label]=sum(o=="OpStore" and len(v)>=2 and root(v[0])[0]==out for _,o,v in rows)
        unresolved[label]=sum(o in {"OpStore","OpCopyMemory","OpCopyMemorySized"} and bool(v) and (root(v[0])[0] is None or (o!="OpStore" and root(v[0])[0]==out)) for _,o,v in rows)
        calls[label]=sum(o=="OpFunctionCall" for _,o,v in rows)
        demotes[label]=sum(o in {"OpDemoteToHelperInvocation","OpDemoteToHelperInvocationEXT"} for _,o,v in rows)
    # Abstract path existence: both outcomes of conditional branches are admitted,
    # independent of values. State tracks only a syntactic direct color0 store.
    seen=set();todo=deque([(next(iter(blocks)),False)]);ends=set()
    while todo:
        label,wrote=todo.popleft()
        if (label,wrote) in seen:continue
        seen.add((label,wrote));wrote=wrote or stores[label]>0
        if terms[label] in EXIT:ends.add((terms[label],wrote))
        else:todo.extend((n,wrote) for n in edges[label])
    reach={x for x,_ in seen};classes=Counter()
    for label,value in conditional.items():
        if label in reach:classes.update(ancestry(value))
    return dict(entry_blocks=len(blocks),reachable_blocks=len(reach),reachable_direct_color0_stores=sum(stores[b] for b in reach),
        reachable_unresolved_memory_writes=sum(unresolved[b] for b in reach),reachable_calls=sum(calls[b] for b in reach),
        reachable_demotes=sum(demotes[b] for b in reach),reachable_conditional_blocks=sum(b in reach for b in conditional),
        conditional_ancestry_counts=dict(sorted(classes.items())),return_with_direct_store=any(o in {"OpReturn","OpReturnValue"} and w for o,w in ends),
        return_without_direct_store=any(o in {"OpReturn","OpReturnValue"} and not w for o,w in ends),
        terminating_discard_path=any(o in {"OpKill","OpTerminateInvocation"} for o,w in ends),
        unreachable_exit_path=any(o=="OpUnreachable" for o,w in ends),entry_only=True,structural_paths_not_dynamic_feasibility=True)

def separate_paths(q):
    # The original/raw fragment cache shares dict objects across routes.
    # Never remove an extension from an aliased proof object.
    rows=[];baseline_rows=[]
    for row in q["rows"]:
        x=dict(route_ordinal=row["route_ordinal"],projected=row["projected"])
        b=dict(x)
        for k in FIELDS:
            c=row[k];need("exit_paths" in c,"missing_exit_paths")
            x[k]=c["exit_paths"]
            b[k]={n:v for n,v in c.items() if n!="exit_paths"}
        rows.append(x);baseline_rows.append(b)
    return rows,dict(q,rows=baseline_rows)

def actual(a):
    expected=previous();old=order.inspect_order
    def inspect(text):
        q=old(text);q["exit_paths"]=analyze(text);return q
    with patch.object(order,"inspect_order",side_effect=inspect):q=order.actual(a)
    rows,baseline=separate_paths(q)
    need(baseline==expected,"exact_alpha_order_replay")
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_EXIT_PATHS",prior_alpha_order_run=49179224894,prior_mesh_run=49185852704,
        exact_alpha_order_replay=True,source_routes=16,focused_route_ordinals=[2,5],rows=rows,
        static_only=True,actual_fragment_invocation_verified=False,actual_branch_feasibility_verified=False,
        actual_resource_binding_verified=False,actual_output_value_verified=False,original_runtime_cause_verified=False,
        selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();order.selftest()
    text='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','%5 = OpVariable %4 Output','%6 = OpVariable %4 Uniform','%1 = OpFunction %2 None %3','%10 = OpLabel','%11 = OpLoad %12 %6','OpBranchConditional %11 %13 %14','%13 = OpLabel','OpStore %5 %15','OpReturn','%14 = OpLabel','OpKill','OpFunctionEnd'])
    q=analyze(text);need(q["return_with_direct_store"] and not q["return_without_direct_store"] and q["terminating_discard_path"] and q["conditional_ancestry_counts"]=={"Uniform":1},"fixture")
    q=analyze(text.replace("OpKill","OpReturn"));need(q["return_without_direct_store"] and not q["terminating_discard_path"],"fixture")
    q=analyze(text.replace("OpStore %5 %15","OpStore %6 %15"));need(not q["return_with_direct_store"] and q["return_without_direct_store"],"fixture")
    for bad in (text.replace("%13 %14","%13 %99"),text.replace("OpKill","OpStore %5 %15"),text.replace("OpEntryPoint Fragment","OpEntryPoint Vertex")):
        try:analyze(bad)
        except ValueError:pass
        else:raise AssertionError("invalid graph admitted")
    shared={"exit_paths":{"return_with_direct_store":True},"output_write_count":1}
    fixture={"rows":[dict(route_ordinal=i,projected=bool(i),**{k:shared for k in FIELDS}) for i in range(2)]}
    before=json.dumps(fixture,sort_keys=True)
    rows,baseline=separate_paths(fixture)
    need(json.dumps(fixture,sort_keys=True)==before and len(rows)==len(baseline["rows"])==2 and all(r[k]=={"return_with_direct_store":True} for r in rows for k in FIELDS) and all(r[k]=={"output_write_count":1} for r in baseline["rows"] for k in FIELDS),"alias_fixture")
    try:separate_paths(baseline)
    except ValueError as e:need(str(e)=="missing_exit_paths","alias_fixture")
    else:raise AssertionError("missing extension admitted")
    print("GT_P05_TOP_FRAGMENT_EXIT_PATHS_ALIAS_CONTROLS_PASS")
    print("GT_P05_TOP_FRAGMENT_EXIT_PATHS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-exit-paths-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_EXIT_PATHS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"alpha_receipt","mesh_receipt","module_bound","entry","function","block","block_bound","color0","ancestry_bound","empty_block","terminator","branch","switch","edge_target","exact_alpha_order_replay","missing_exit_paths","paths"}
        print("GT_P05_TOP_FRAGMENT_EXIT_PATHS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        # Only bounded authored source frame locations, never private values or messages.
        allowed_frames={"gt_p05_top_fragment_exit_paths.py","gt_p05_top_fragment_alpha_order.py","gt_p05_top_fragment_alpha_source.py","gt_p05_top_fragment_output_contract.py","gt_p05_top_fragment_termination_audit.py"}
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in allowed_frames]
        print("GT_P05_TOP_FRAGMENT_EXIT_PATHS_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
