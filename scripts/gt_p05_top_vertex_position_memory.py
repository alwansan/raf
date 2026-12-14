#!/usr/bin/env python3
"""Conservative entry-CFG reaching-store data ancestry for host vertex Position.
Not path feasibility, lane liveness, control dependence, or runtime values."""
import argparse,contextlib,json
from collections import Counter,deque
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_vertex_position_audit as old

need=old.need
PROOF=old.prior.BASE/"p05-top-vertex-position-audit-actual-49231730192.json"
MEM={"Private","Function","Output"}
LIMIT=2000000

def previous():
    old.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49231730192 and r["head"]=="5089238b326d105cae2cb0fd743e72594a98cfdd" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"receipt")
    need(len(q["dynamic_rows"])==q["source_routes"]==16 and len(q["focused_rows"])==4 and all(x["fixed_marker_module_equal"] and x["dynamic_module_byte_equal"] and x["dynamic_position_summary_equal"] for x in q["focused_rows"]),"prior_parity")
    need(all(r["observation"]["direct_position_stores"]==1 and r["observation"]["position_ancestry"]["storage_classes"]==["Private"] and r["observation"]["position_ancestry"]["unresolved_boundaries"]==["memory_value"] for r in q["dynamic_rows"]),"prior_boundary")
    return q

def analyze_memory(text):
    defs={};decor={};entries=[];functions={};fn=None;b=None
    for line in text.splitlines():
        m=old.PAT.match(line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if ident:
            need(ident not in defs and len(defs)<200000,"defs");defs[ident]=(op,a)
        if op=="OpDecorate" and len(a)==3 and a[1] in ("BuiltIn","Location","DescriptorSet","Binding"):
            d=decor.setdefault(a[0],{});need(a[1] not in d,"decor");d[a[1]]=a[2]
        if op=="OpEntryPoint":
            need(len(a)>=3 and a[0]=="Vertex","entry");entries.append((a[1],set(a[3:])))
        if op=="OpFunction":
            need(fn is None and ident,"function");fn=ident;functions[fn]={};b=None
        elif op=="OpLabel":
            need(fn and ident and ident not in functions[fn],"block");b=ident;functions[fn][b]=[]
        elif op=="OpFunctionEnd":
            need(fn,"function");fn=None;b=None
        elif fn is not None and b is not None:functions[fn][b].append((ident,op,a))
    need(len(entries)==1 and fn is None and entries[0][0] in functions,"entry")
    entry,iface=entries[0];blocks=functions[entry];need(0<len(blocks)<=8192,"block_bound")
    # Exact prior population is direct BuiltIn Position, not a struct member.
    pos=[v for v,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and v in iface and decor.get(v,{}).get("BuiltIn")=="Position"]
    need(len(pos)==1,"direct_position");pos=pos[0]
    def constant(k):
        op,a=defs.get(k,("",[]))
        if op=="OpConstant" and len(a)==2:
            try:return int(a[1],10)
            except ValueError:pass
        return None
    def root(k):
        seen=set();path=[]
        while k in defs and k not in seen:
            seen.add(k);op,a=defs[k]
            if op=="OpVariable" and len(a)>=2:return k,a[1],tuple(path)
            if op in {"OpAccessChain","OpInBoundsAccessChain"} and len(a)>=2:
                path=[constant(x) for x in a[2:]]+path;k=a[1];continue
            if op=="OpCopyObject" and len(a)==2:k=a[1];continue
            return None,"unresolved",()
        return None,"unresolved",()
    edges={};positions={};events={};values={}
    for b,rows in blocks.items():
        ts=[(i,op,a) for i,(_,op,a) in enumerate(rows) if op in old.TERMS]
        need(len(ts)==1 and ts[0][0]==len(rows)-1,"terminator")
        _,op,a=ts[0]
        if op=="OpBranch":need(len(a)==1,"branch");edges[b]=a
        elif op=="OpBranchConditional":need(len(a) in (3,5),"branch");edges[b]=a[1:3]
        elif op=="OpSwitch":need(len(a)>=2 and (len(a)-2)%2==0,"switch");edges[b]=[a[1],*a[3::2]]
        else:edges[b]=[]
        need(all(x in blocks for x in edges[b]),"edge")
        events[b]=[];values[b]=[]
        for i,(k,op,a) in enumerate(rows):
            if k:positions[k]=(b,i)
            if op=="OpFunctionCall" or op.startswith("OpAtomic"):
                events[b].append((i,None,(),None,"unknown_effect"));continue
            if op not in {"OpStore","OpCopyMemory","OpCopyMemorySized"} or not a:continue
            r,s,path=root(a[0])
            if r==pos and op=="OpStore" and path==() and len(a)>=2:values[b].append(a[1])
            if r is None:events[b].append((i,None,(),None,"unknown_pointer"))
            elif s in MEM:
                events[b].append((i,r,path,a[1] if op=="OpStore" and len(a)>=2 else None,"store" if op=="OpStore" else "copy_memory"))
    start=next(iter(blocks));reach=set();todo=[start]
    while todo:
        b=todo.pop()
        if b in reach:continue
        reach.add(b);todo.extend(edges[b])
    preds={b:set() for b in reach}
    for b in reach:
        for v in edges[b]:preds[v].add(b)
    out=[v for b in reach for v in values[b]]
    need(len(out)==1,"position_population")
    # Compare constant access paths. A whole-root/ancestor store covers a
    # descendant read. Partial or dynamic overlapping writes never kill.
    def relation(write,read):
        for x,y in zip(write,read):
            if x is not None and y is not None and x!=y:return "disjoint"
        if None in write or None in read:return "dynamic_overlap"
        if len(write)<=len(read):return "covers"
        return "partial"
    states=0;scan_events=0;budget=False;all_store_events=set();memory_rows={}
    def reaching(k,r,path):
        nonlocal states,scan_events,budget
        if k in memory_rows:return memory_rows[k]
        possible=set();found=set();issues=set();init=False
        if k not in positions or positions[k][0] not in reach:
            issues.add("load_location")
        else:
            todo=[positions[k]];seen=set()
            while todo:
                b,stop=todo.pop()
                if (b,stop) in seen:continue
                seen.add((b,stop));states+=1
                if states>LIMIT:
                    budget=True;issues.add("analysis_budget");break
                killed=False
                for i,target,wp,val,kind in reversed(events[b]):
                    if i>=stop:continue
                    scan_events+=1
                    if scan_events>4*LIMIT:
                        budget=True;issues.add("analysis_budget");break
                    if target is None:
                        issues.add(kind);continue
                    if target!=r:continue
                    rel=relation(wp,path)
                    if rel=="disjoint":continue
                    if val is not None:
                        possible.add(val);found.add((b,i))
                    if kind!="store":
                        issues.add(kind);continue
                    if rel=="covers":
                        killed=True;break
                    issues.add(rel)
                if budget:break
                if killed:continue
                # Include the function-entry path even if the entry block
                # has an incoming backedge in the abstract graph.
                if b==start:
                    op,a=defs[r]
                    if op=="OpVariable" and len(a)==3:
                        possible.add(a[2]);init=True
                    else:issues.add("no_explicit_reaching_definition")
                todo.extend((p,len(blocks[p])) for p in preds[b])
        if not possible:issues.add("no_traced_value")
        all_store_events.update(found)
        row=(possible,found,issues,init)
        memory_rows[k]=row
        return row
    todo=list(out);seen=set();roots=set();inputs=set();storage=set();memroots=set();unknown=set();undef=set();ops=Counter()
    while todo:
        k=todo.pop()
        if k in seen:continue
        seen.add(k);need(len(seen)<=100000,"ancestry_bound")
        if k not in defs:unknown.add("undefined_id");continue
        op,a=defs[k];ops[op]+=1
        if op=="OpLoad" and len(a)>=2:
            r,s,path=root(a[1])
            if r is None:unknown.add("pointer_root")
            else:
                storage.add(s)
                if s in old.DESCRIPTOR:roots.add(r)
                if s=="Input":inputs.add(r)
                if s in MEM:
                    memroots.add(r);possible,found,issues,init=reaching(k,r,path)
                    unknown.update(issues);todo.extend(possible)
            todo.append(a[1]);continue
        if op=="OpVariable":
            if len(a)>=2:
                s=a[1];storage.add(s)
                if s in old.DESCRIPTOR:roots.add(k)
                if s=="Input":inputs.add(k)
            continue
        if op=="OpFunctionCall":unknown.add("call_value");todo.extend(x for x in a[2:] if x.startswith("%"));continue
        if op=="OpFunctionParameter":unknown.add("parameter");continue
        if op.startswith("OpType"):continue
        if op=="OpUndef":undef.add(k);continue
        if op=="OpPhi":operands=a[1::2]
        elif op=="OpExtInst":operands=a[3:]
        else:operands=a[1:]
        todo.extend(x for x in operands if x.startswith("%"))
    pairs=Counter((decor[r]["DescriptorSet"],decor[r]["Binding"]) for r in roots if {"DescriptorSet","Binding"}<=set(decor.get(r,{})))
    counts=Counter(x for _,_,issues,_ in memory_rows.values() for x in issues)
    return dict(entry_blocks=len(blocks),reachable_blocks=len(reach),direct_position_stores=len(out),memory_loads=len(memory_rows),memory_loads_with_traced_values=sum(bool(v) for v,_,_,_ in memory_rows.values()),memory_loads_without_reported_boundary=sum(not u for _,_,u,_ in memory_rows.values()),memory_loads_with_initializer=sum(i for _,_,_,i in memory_rows.values()),memory_roots=len(memroots),distinct_reaching_store_events=len(all_store_events),memory_load_issue_counts=dict(sorted(counts.items())),input_roots=len(inputs),input_roots_with_location=sum("Location" in decor.get(r,{}) for r in inputs),descriptor_roots=len(roots),descriptor_roots_by_storage=dict(sorted(Counter(root(r)[1] for r in roots).items())),descriptor_roots_with_set_binding=sum(pairs.values()),distinct_set_binding_pairs=len(pairs),set_binding_collision_groups=sum(v>1 for v in pairs.values()),storage_classes=sorted(storage),undef_nodes=len(undef),unresolved_boundaries=sorted(unknown),ssa_nodes=len(seen),operation_counts=dict(sorted(ops.items())),backward_states=states,scanned_write_events=scan_events,analysis_budget_reached=budget,entry_only=True,conservative_data_ancestry_only=True,control_dependence_not_traced=True,lane_liveness_not_proved=True,dynamic_values_not_proved=True)

def actual(a):
    expected=previous();original=old.analyze;observations=[]
    def capture(text):
        q=original(text)
        observations.append((q,analyze_memory(text)))
        return q
    with patch.object(old,"analyze",side_effect=capture):q=old.actual(a)
    need(q==expected and len(observations)==27,"exact_prior_replay")
    need(observations[0][0]==q["authored_matrix_fixture"],"fixture_replay")
    fixture=observations[0][1];need(fixture["memory_loads"]==0 and fixture["input_roots"]==fixture["descriptor_roots"]==1,"matrix_fixture")
    rows=[]
    for i,r in enumerate(q["dynamic_rows"]):
        before,after=observations[i+1];need(before==r["observation"],"dynamic_replay")
        rows.append(dict(route_ordinal=i,projected=r["projected"],observation=after))
    focus=[];cursor=17
    for r in q["focused_rows"]:
        before,after=observations[cursor];marker=observations[cursor+1];cursor+=2
        need(before==r["fixed"] and marker==(before,after),"marker_replay")
        if r["pinned"]:
            d=observations[cursor];cursor+=1
        else:d=observations[r["route_ordinal"]+1]
        need(d[0]==r["matching_dynamic"] and d[1]==after,"dynamic_replay")
        focus.append(dict(route_ordinal=r["route_ordinal"],pinned=r["pinned"],exact_marker_and_dynamic_memory_summary=True,observation=after))
    need(cursor==len(observations),"population")
    return dict(status="OBSERVED_P05_TOP_VERTEX_POSITION_MEMORY",prior_position_run=49231730192,exact_prior_position_replay=True,source_routes=16,authored_matrix_fixture=fixture,dynamic_rows=rows,focused_rows=focus,host_vulkan11=True,actual_clip_values_verified=False,actual_uniform_binding_verified=False,actual_route_execution_verified=False,actual_visibility_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();old.selftest()
    # Authored textual CFG fixtures test overwrite, branch join and a missing
    # reaching definition. No authored fixture is a source runtime witness.
    t='\n'.join(['OpEntryPoint Vertex %1 "main" %5 %6 %7','OpDecorate %5 BuiltIn Position','OpDecorate %6 Location 0','OpDecorate %7 Location 1','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%8 = OpTypePointer Input %3','%9 = OpTypePointer Private %3','%5 = OpVariable %4 Output','%6 = OpVariable %8 Input','%7 = OpVariable %8 Input','%20 = OpVariable %9 Private','%1 = OpFunction %30 None %31','%10 = OpLabel','%11 = OpLoad %3 %6','%12 = OpLoad %3 %7','OpStore %20 %11','OpStore %20 %12','%13 = OpLoad %3 %20','OpStore %5 %13','OpReturn','OpFunctionEnd'])
    x=analyze_memory(t);need(x["memory_loads"]==x["memory_loads_without_reported_boundary"]==x["distinct_reaching_store_events"]==x["input_roots"]==1,"overwrite_fixture")
    join=t.replace("OpStore %20 %11\nOpStore %20 %12","OpBranchConditional %40 %41 %42\n%41 = OpLabel\nOpStore %20 %11\nOpBranch %43\n%42 = OpLabel\nOpStore %20 %12\nOpBranch %43\n%43 = OpLabel")
    x=analyze_memory(join);need(x["distinct_reaching_store_events"]==x["input_roots"]==2 and x["memory_loads_without_reported_boundary"]==1,"join_fixture")
    x=analyze_memory(join.replace("OpStore %20 %12\n",""));need(x["distinct_reaching_store_events"]==x["input_roots"]==1 and x["memory_load_issue_counts"]=={"no_explicit_reaching_definition":1},"missing_fixture")
    x=analyze_memory(t.replace("OpStore %20 %11\nOpStore %20 %12\n",""));need(x["memory_loads_with_traced_values"]==0 and x["memory_load_issue_counts"]=={"no_explicit_reaching_definition":1,"no_traced_value":1},"no_value_fixture")
    x=analyze_memory(t.replace("%13 = OpLoad","OpStore %99 %11\n%13 = OpLoad"));need(x["memory_load_issue_counts"]=={"unknown_pointer":1} and x["memory_loads_without_reported_boundary"]==0,"unknown_fixture")
    print("GT_P05_TOP_VERTEX_POSITION_MEMORY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","actual"))
    for k in ("candidate","pinned-candidate","native-request","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.candidate,a.pinned_candidate,a.native_request,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-vertex-position-memory-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VERTEX_POSITION_MEMORY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"receipt","prior_parity","prior_boundary","defs","decor","entry","function","block","block_bound","direct_position","terminator","branch","switch","edge","position_population","ancestry_bound","exact_prior_replay","fixture_replay","matrix_fixture","dynamic_replay","marker_replay","population","paths"}
        print("GT_P05_TOP_VERTEX_POSITION_MEMORY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
