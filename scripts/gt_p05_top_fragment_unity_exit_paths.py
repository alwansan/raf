#!/usr/bin/env python3
"""Inspect actual emitted Android Vulkan fragment modules for the exact previous A/B.
Static structural observations, not actual invocation, material binding or visibility.
"""
import argparse,contextlib,json,re,traceback
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_varying_unity_verify_retry as prior
from scripts import gt_p05_top_fragment_exit_paths as exitpaths
need=prior.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
UNITY=BASE/"p05-top-varying-unity-verify-retry-actual-49184470751.json"
HOST=BASE/"p05-top-fragment-exit-paths-actual-49203569272.json"
FOCUS=[2,5]
FLAGS=("return_with_direct_store","return_without_direct_store","terminating_discard_path","unreachable_exit_path")
KNOWN={"module_bound","entry","function","block","block_bound","color0","ancestry_bound","empty_block","terminator","branch","switch","edge_target"}

def previous():
    r=json.loads(UNITY.read_text());q=r["observed"]
    need(r["run"]==49184470751 and r["head"]=="40c7f6a4d3aab608a02347825b1b7bfea6652e82" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["actual_unity_emitted_two_route_type_repair_verified"] and q["corrected_route_ordinals"]==FOCUS and q["untouched_debug_stripped_module_sets_equal"]==54,"unity_receipt")
    h=json.loads(HOST.read_text());v=h["observed"]
    need(h["run"]==49203569272 and h["head"]=="b146eccf09d841226fab72afb8f633a17643da87" and h["conclusion"]=="success" and h["independent_aggregate_pass"] and h["cleanup_pass"] and h["alias_regression_controls_pass"] and v["exact_alpha_order_replay"] and v["source_routes"]==len(v["rows"])==16 and v["focused_route_ordinals"]==FOCUS,"host_receipt")
    need(all(r["named_combined_host"]["terminating_discard_path"] and r["discard_bypass_host"]["return_with_direct_store"] and not r["discard_bypass_host"]["terminating_discard_path"] for r in v["rows"]),"host_scope")
    return q,v

def stage(a):
    q,_=previous();s=prior.stage(a)
    need(s==q["source_stage"],"stage_replay")
    return s

def classify(text):
    try:return {"state":"analyzed","observation":exitpaths.analyze(text)}
    except ValueError as e:
        return {"state":"blocked","code":str(e) if str(e) in KNOWN else "unclassified"}

def collect(by,modules,host):
    rows=[];cache={}
    for i,r in enumerate(host["rows"]):
        hashes=by.get((0,i,4),set())
        need(r["route_ordinal"]==i and 0<len(hashes)<=16 and hashes<=set(modules),"module_route_scope")
        for h in hashes:
            if h not in cache:cache[h]=classify(modules[h])
        reports=sorted((cache[h] for h in hashes),key=lambda x:json.dumps(x,sort_keys=True))
        old=r["named_combined_host"]
        baseline={k:old[k] for k in FLAGS}
        analyzed=[x["observation"] for x in reports if x["state"]=="analyzed"]
        rows.append(dict(route_ordinal=i,projected=r["projected"],fragment_modules=len(hashes),analyzed_modules=len(analyzed),blocked_modules=len(reports)-len(analyzed),host_named_flags=baseline,
            modules=reports,structural_flag_matches=sum(all(t[k]==baseline[k] for k in FLAGS) for t in analyzed)))
    return rows

def verify(a):
    expected,host=previous();captured=[]
    inspect=prior.inspect_arm_retry;run=prior.run_tool
    def capture(blob,name,request,decoder,tmp,interfaces):
        modules={};byte_count=0
        def audited(args):
            nonlocal byte_count
            result=run(args)
            if args[0]=="spirv-dis" and "--raw-id" in args:
                text=result.decode("utf-8")
                if re.search(r'(?m)^\s*OpEntryPoint Fragment\s',text):
                    stripped=Path(args[-1]).parent/"nodebug.spv"
                    need(stripped.is_file(),"module_strip")
                    key=prior.sha(stripped.read_bytes())
                    if key not in modules:
                        byte_count+=len(result);need(byte_count<=128*1024*1024,"disassembly_bound")
                        modules[key]=text
            return result
        with patch.object(prior,"run_tool",side_effect=audited):
            rows,by,n=inspect(blob,name,request,decoder,tmp,interfaces)
        captured.append(collect(by,modules,host))
        return rows,by,n
    with patch.object(prior,"inspect_arm_retry",side_effect=capture):q=prior.verify(a)
    need(q==expected and len(captured)==2,"exact_unity_replay")
    arms=[dict(arm=i,rows=rows,route_count=len(rows),analyzed_route_count=sum(r["blocked_modules"]==0 for r in rows),focused_routes_fully_analyzed=all(rows[j]["blocked_modules"]==0 for j in FOCUS)) for i,rows in enumerate(captured)]
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_UNITY_EXIT_PATHS",prior_unity_run=49184470751,prior_host_run=49203569272,exact_unity_interface_replay=True,source_stage=q["source_stage"],unity_version=q["unity_version"],android_vulkan_only=True,source_routes=16,focused_route_ordinals=FOCUS,arms=arms,static_only=True,actual_fragment_invocation_verified=False,actual_branch_feasibility_verified=False,actual_resource_binding_verified=False,actual_output_value_verified=False,actual_runtime_route_verified=False,actual_visibility_verified=False,original_runtime_cause_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prior.selftest();exitpaths.selftest()
    fixture='\n'.join(['OpEntryPoint Fragment %1 "main" %5','OpDecorate %5 Location 0','%5 = OpVariable %4 Output','%1 = OpFunction %2 None %3','%10 = OpLabel','OpStore %5 %15','OpReturn','OpFunctionEnd'])
    obs=exitpaths.analyze(fixture)
    h={"rows":[dict(route_ordinal=i,projected=bool(i%2),named_combined_host=obs) for i in range(16)]}
    by={(0,i,4):{"shared"} for i in range(16)}
    rows=collect(by,{"shared":fixture},h)
    need(len(rows)==16 and all(r["analyzed_modules"]==r["structural_flag_matches"]==1 for r in rows),"shared_route_fixture")
    rows=collect(by,{"shared":fixture.replace("OpReturn","OpKill")},h)
    need(all(r["analyzed_modules"]==1 and r["structural_flag_matches"]==0 for r in rows),"different_path_fixture")
    rows=collect(by,{"shared":fixture.replace("OpEntryPoint Fragment","OpEntryPoint Vertex")},h)
    need(all(r["blocked_modules"]==1 and r["analyzed_modules"]==0 for r in rows),"blocked_fixture")
    try:collect(by,{},h)
    except ValueError as e:need(str(e)=="module_route_scope","missing_fixture")
    else:raise AssertionError("missing module admitted")
    print("GT_P05_TOP_FRAGMENT_UNITY_EXIT_PATHS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-fragment-unity-exit-paths-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_UNITY_EXIT_PATHS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"unity_receipt","host_receipt","host_scope","stage_replay","module_route_scope","module_strip","disassembly_bound","exact_unity_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_UNITY_EXIT_PATHS_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_top_fragment_unity_exit_paths.py","gt_p05_top_varying_unity_verify_retry.py","gt_p05_top_fragment_exit_paths.py"}]
        print("GT_P05_TOP_FRAGMENT_UNITY_EXIT_PATHS_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
