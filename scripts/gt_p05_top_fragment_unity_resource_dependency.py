#!/usr/bin/env python3
"""Bounded syntactic descriptor ancestry of emitted Unity fragment kill guards and color stores.
No dynamic values, lane liveness, reaching-memory definition or actual binding proof.
"""
import argparse,contextlib,json,re,traceback
from collections import Counter,deque
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_unity_exit_paths as prior
need=prior.need
BASE=prior.BASE
PROOF=BASE/"p05-top-fragment-unity-exit-paths-actual-49204811424.json"
PAT=prior.exitpaths.PAT
KILLS={"OpKill","OpTerminateInvocation"}
EXITS=prior.exitpaths.EXIT
TERMS=prior.exitpaths.TERM
STORAGE={"Input","Uniform","UniformConstant","StorageBuffer","PushConstant","Private","Function","Output"}
DESCRIPTOR={"Uniform","UniformConstant","StorageBuffer"}

def previous():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49204811424 and r["head"]=="5d1dacf07533e30b4efff38c9eb2388309f12a64" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["exact_unity_interface_replay"] and q["source_routes"]==16 and len(q["arms"])==2,"prior_receipt")
    for a in q["arms"]:
        need(a["analyzed_route_count"]==16 and a["focused_routes_fully_analyzed"] and len(a["rows"])==16 and all(x["fragment_modules"]==x["analyzed_modules"]==x["structural_flag_matches"]==1 and x["blocked_modules"]==0 and x["modules"][0]["observation"]["terminating_discard_path"] for x in a["rows"]),"prior_scope")
    return q

def analyze(text,expected):
    defs={};decor={};entry=[];functions={};fn=None;block=None
    for line in text.splitlines():
        m=PAT.match(line)
        if not m:continue
        ident,op,tail=m.groups();a=(tail or "").split()
        if ident:
            need(ident not in defs and len(defs)<200000,"module_bound");defs[ident]=(op,a)
        if op=="OpDecorate" and len(a)==3 and a[1] in ("Location","Binding","DescriptorSet"):
            d=decor.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2]
        if op=="OpEntryPoint":
            need(len(a)>=2 and a[0]=="Fragment","entry");entry.append(a[1])
        if op=="OpFunction":
            need(fn is None and ident,"function");fn=ident;functions[fn]={};block=None
        elif op=="OpLabel":
            need(fn and ident and ident not in functions[fn],"block");block=ident;functions[fn][block]=[]
        elif op=="OpFunctionEnd":
            need(fn,"function");fn=None;block=None
        elif fn is not None and block is not None:
            functions[fn][block].append((ident,op,a))
    need(len(entry)==1 and fn is None and entry[0] in functions,"entry")
    blocks=functions[entry[0]];need(0<len(blocks)<=8192,"block_bound")
    out=[k for k,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Output" and decor.get(k,{}).get("Location")=="0"]
    need(len(out)==1,"color0");out=out[0]
    def root(k):
        seen=set()
        while k in defs and k not in seen:
            seen.add(k);op,a=defs[k]
            if op=="OpVariable" and len(a)>=2:return k,a[1]
            if op in {"OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyObject"} and len(a)>=2:k=a[1];continue
            return None,"unresolved"
        return None,"unresolved"
    def ancestry(value):
        todo=[value];seen=set();roots=set();kinds=set();unresolved=set();images=set();undef=set()
        while todo:
            k=todo.pop()
            if k in seen:continue
            seen.add(k);need(len(seen)<=100000,"ancestry_bound")
            if k not in defs:unresolved.add("undefined_id");continue
            op,a=defs[k]
            if op=="OpLoad" and len(a)>=2:
                r,s=root(a[1])
                if r is None:unresolved.add("pointer_root")
                else:
                    kinds.add(s if s in STORAGE else "other_storage")
                    if s in DESCRIPTOR:roots.add(r)
                    if s in {"Private","Function","Output"}:unresolved.add("memory_value")
                todo.append(a[1]);continue
            if op=="OpVariable":
                if len(a)>=2:
                    s=a[1];kinds.add(s if s in STORAGE else "other_storage")
                    if s in DESCRIPTOR:roots.add(k)
                    if s in {"Private","Function","Output"}:unresolved.add("memory_value")
                continue
            if op=="OpFunctionCall":
                unresolved.add("call_value");todo.extend(x for x in a[2:] if x.startswith("%"));continue
            if op=="OpFunctionParameter":unresolved.add("parameter");continue
            if op.startswith("OpType"):continue
            if op=="OpUndef":undef.add(k);continue
            if op.startswith("OpImage") or op=="OpSampledImage":images.add(k)
            if op=="OpPhi":operands=a[1::2]
            elif op=="OpExtInst":operands=a[3:]
            else:operands=a[1:]
            todo.extend(x for x in operands if x.startswith("%"))
        return roots,kinds,unresolved,images,undef
    def merge(values):
        ans=[set() for _ in range(5)]
        for v in values:
            for t,s in zip(ans,ancestry(v),strict=True):t.update(s)
        return ans
    def summary(a):
        roots,kinds,unresolved,images,undef=a
        by=Counter(root(k)[1] for k in roots);pairs=Counter()
        for k in roots:
            d=decor.get(k,{})
            if "DescriptorSet" in d and "Binding" in d:pairs[(d["DescriptorSet"],d["Binding"])]+=1
        return dict(storage_classes=sorted(kinds),descriptor_roots=len(roots),descriptor_roots_by_storage=dict(sorted(by.items())),descriptor_roots_with_set_binding=sum(pairs.values()),distinct_set_binding_pairs=len(pairs),set_binding_collision_groups=sum(n>1 for n in pairs.values()),image_ssa_nodes=len(images),undef_ssa_nodes=len(undef),unresolved_boundaries=sorted(unresolved))
    edges={};term={};cond={};stores={}
    for b,rows in blocks.items():
        ts=[(i,op,a) for i,(_,op,a) in enumerate(rows) if op in TERMS]
        need(len(ts)==1 and ts[0][0]==len(rows)-1,"terminator")
        _,op,a=ts[0];term[b]=op
        if op=="OpBranch":
            need(len(a)==1,"branch");edges[b]=a
        elif op=="OpBranchConditional":
            need(len(a) in (3,5),"branch");edges[b]=a[1:3];cond[b]=a[0]
        elif op=="OpSwitch":
            need(len(a)>=2 and (len(a)-2)%2==0,"switch");edges[b]=[a[1],*a[3::2]];cond[b]=a[0]
        else:edges[b]=[]
        need(all(v in blocks for v in edges[b]),"edge_target")
        stores[b]=[a[1] for _,op,a in rows if op=="OpStore" and len(a)>=2 and root(a[0])[0]==out]
    reach=set();todo=[next(iter(blocks))]
    while todo:
        b=todo.pop()
        if b in reach:continue
        reach.add(b);todo.extend(edges[b])
    rev={b:set() for b in blocks}
    for b,edges_ in edges.items():
        for n in edges_:rev[n].add(b)
    kills={b for b in reach if term[b] in KILLS}
    can_kill=set(kills);todo=list(kills)
    while todo:
        b=todo.pop()
        for p in rev[b]&reach:
            if p not in can_kill:can_kill.add(p);todo.append(p)
    # A guard is structural only: at least one successor can reach a kill
    # terminator and at least one cannot. No branch polarity/feasibility claim.
    guards=[b for b in cond if b in reach and any(n in can_kill for n in edges[b]) and any(n not in can_kill for n in edges[b])]
    immediate=[b for b in cond if b in reach and any(n in kills for n in edges[b]) and any(n not in kills for n in edges[b])]
    values=[v for b in reach for v in stores[b]]
    need(len(reach)==expected["reachable_blocks"] and len(values)==expected["reachable_direct_color0_stores"] and bool(kills)==expected["terminating_discard_path"] and len(set(cond)&reach)==expected["reachable_conditional_blocks"],"prior_graph_replay")
    ga=merge([cond[b] for b in guards]);ia=merge([cond[b] for b in immediate]);oa=merge(values)
    return dict(reachable_kill_blocks=len(kills),kill_separating_branch_blocks=len(guards),immediate_kill_branch_blocks=len(immediate),direct_color0_stores=len(values),kill_separating_guard_ancestry=summary(ga),immediate_guard_ancestry=summary(ia),color_store_ancestry=summary(oa),shared_guard_color_descriptor_roots=len(ga[0]&oa[0]),guard_only_descriptor_roots=len(ga[0]-oa[0]),color_only_descriptor_roots=len(oa[0]-ga[0]),syntactic_ssa_only=True,lane_liveness_not_verified=True,memory_reaching_definitions_not_verified=True)

def stage(a):
    q=previous();s=prior.stage(a);need(s==q["source_stage"],"stage_replay");return s

def verify(a):
    expected=previous();old=prior.classify
    def classify(text):
        r=old(text)
        if r["state"]=="analyzed":r=dict(r,resource_dependency=analyze(text,r["observation"]))
        return r
    with patch.object(prior,"classify",side_effect=classify):q=prior.verify(a)
    baseline=dict(q);arms=[];dep=[]
    for a in q["arms"]:
        rows=[];out=[]
        for r in a["rows"]:
            mods=r["modules"];need(len(mods)==1 and mods[0]["state"]=="analyzed" and "resource_dependency" in mods[0],"module_population")
            rows.append(dict(r,modules=[{k:v for k,v in m.items() if k!="resource_dependency"} for m in mods]))
            out.append(dict(route_ordinal=r["route_ordinal"],projected=r["projected"],observation=mods[0]["resource_dependency"]))
        arms.append(dict(a,rows=rows));dep.append(dict(arm=a["arm"],rows=out))
    baseline["arms"]=arms;need(baseline==expected,"exact_prior_exit_path_replay")
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_UNITY_RESOURCE_DEPENDENCY",prior_unity_exit_run=49204811424,exact_prior_exit_path_replay=True,source_stage=q["source_stage"],unity_version=q["unity_version"],android_vulkan_only=True,source_routes=16,focused_route_ordinals=[2,5],arms=dep,static_only=True,actual_fragment_invocation_verified=False,actual_resource_binding_verified=False,actual_branch_feasibility_verified=False,actual_output_value_verified=False,actual_visibility_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prior.selftest()
    t='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','OpDecorate %6 DescriptorSet 0','OpDecorate %6 Binding 1','OpDecorate %7 DescriptorSet 0','OpDecorate %7 Binding 2','%5 = OpVariable %4 Output','%6 = OpVariable %4 Uniform','%7 = OpVariable %4 UniformConstant','%1 = OpFunction %2 None %3','%10 = OpLabel','%11 = OpLoad %12 %6','OpBranchConditional %11 %13 %14','%13 = OpLabel','OpKill','%14 = OpLabel','%15 = OpLoad %12 %7','%16 = OpImageSampleImplicitLod %12 %15 %15','OpStore %5 %16','OpReturn','OpFunctionEnd'])
    q=analyze(t,prior.exitpaths.analyze(t))
    need(q["kill_separating_branch_blocks"]==q["immediate_kill_branch_blocks"]==1 and q["guard_only_descriptor_roots"]==q["color_only_descriptor_roots"]==1 and q["shared_guard_color_descriptor_roots"]==0 and q["color_store_ancestry"]["image_ssa_nodes"]==1,"fixture")
    x=t.replace("OpStore %5 %16","OpStore %5 %11")
    q=analyze(x,prior.exitpaths.analyze(x));need(q["shared_guard_color_descriptor_roots"]==1 and q["color_only_descriptor_roots"]==0,"shared_fixture")
    x=t.replace("OpDecorate %7 Binding 2\n","")
    q=analyze(x,prior.exitpaths.analyze(x));need(q["color_store_ancestry"]["descriptor_roots_with_set_binding"]==0,"missing_binding_fixture")
    x=t.replace("OpKill","OpReturn")
    q=analyze(x,prior.exitpaths.analyze(x));need(q["kill_separating_branch_blocks"]==q["reachable_kill_blocks"]==0,"no_kill_fixture")
    print("GT_P05_TOP_FRAGMENT_UNITY_RESOURCE_DEPENDENCY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-fragment-unity-resource-dependency-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_UNITY_RESOURCE_DEPENDENCY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","module_bound","duplicate_decoration","entry","function","block","block_bound","color0","ancestry_bound","terminator","branch","switch","edge_target","prior_graph_replay","stage_replay","module_population","exact_prior_exit_path_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_UNITY_RESOURCE_DEPENDENCY_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_top_fragment_unity_resource_dependency.py","gt_p05_top_fragment_unity_exit_paths.py","gt_p05_top_varying_unity_verify_retry.py","gt_p05_top_fragment_exit_paths.py"}]
        print("GT_P05_TOP_FRAGMENT_UNITY_RESOURCE_DEPENDENCY_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
