#!/usr/bin/env python3
"""Exact host versus actual Unity Android emitted vertex descriptor census.
Only static module declarations and conservative Position data ancestry."""
import argparse,contextlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_p05_top_vertex_position_memory as memory
from scripts import gt_p05_top_varying_unity_verify_retry as unity
need=memory.need
BASE=memory.old.prior.BASE
HOST=BASE/"p05-top-vertex-position-memory-actual-49233188292.json"
UNITY=BASE/"p05-top-varying-unity-verify-retry-actual-49184470751.json"

def previous():
    memory.previous()
    h=json.loads(HOST.read_text());q=h["observed"]
    need(h["run"]==49233188292 and h["head"]=="b5fb76f4e9fbd102d158d285bba1ed98a5a53621" and h["conclusion"]=="success" and h["independent_aggregate_pass"] and h["cleanup_pass"] and h["artifact_api_and_upload_log_digest_agree"],"host_receipt")
    need(q["exact_prior_position_replay"] and len(q["dynamic_rows"])==16 and sum(r["observation"]["memory_loads"] for r in q["dynamic_rows"])==136 and all(r["observation"]["set_binding_collision_groups"]==1 and not r["observation"]["unresolved_boundaries"] for r in q["dynamic_rows"]),"host_scope")
    r=json.loads(UNITY.read_text());u=r["observed"]
    need(r["run"]==49184470751 and r["head"]=="40c7f6a4d3aab608a02347825b1b7bfea6652e82" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and u["actual_unity_emitted_two_route_type_repair_verified"] and u["corrected_route_ordinals"]==[2,5] and u["untouched_debug_stripped_module_sets_equal"]==54,"unity_receipt")
    return q,u

def descriptors(text):
    defs={};decs={};blocks=defaultdict(set);entry=[]
    for line in text.splitlines():
        m=memory.old.PAT.match(line)
        if not m:continue
        k,op,tail=m.groups();a=(tail or "").split()
        if k:
            need(k not in defs and len(defs)<200000,"descriptor_defs");defs[k]=(op,a)
        if op=="OpEntryPoint":
            need(len(a)>=3 and a[0]=="Vertex","descriptor_entry");entry.append(a[1])
        if op=="OpDecorate":
            if len(a)==3 and a[1] in ("Binding","DescriptorSet"):
                d=decs.setdefault(a[0],{});need(a[1] not in d,"descriptor_decoration");d[a[1]]=a[2]
            elif len(a)==2 and a[1] in ("Block","BufferBlock"):blocks[a[0]].add(a[1])
    need(len(entry)==1,"descriptor_entry")
    def kind(v):
        _,a=defs[v];s=a[1];p=defs.get(a[0],("",[]))
        if p[0]!="OpTypePointer" or len(p[1])!=2 or p[1][0]!=s:return "unresolved_pointer"
        t=p[1][1];seen=set();array=False
        while t not in seen:
            seen.add(t);op,a=defs.get(t,("",[]))
            if op in ("OpTypeArray","OpTypeRuntimeArray") and a:t=a[0];array=True;continue
            break
        tag="unresolved_type"
        if s=="Uniform" and op=="OpTypeStruct":
            if blocks[t]=={"Block"}:tag="uniform_buffer"
            elif blocks[t]=={"BufferBlock"}:tag="storage_buffer_legacy"
        elif s=="StorageBuffer" and op=="OpTypeStruct":tag="storage_buffer"
        elif s=="UniformConstant":
            if op=="OpTypeSampler":tag="sampler"
            elif op=="OpTypeSampledImage":tag="combined_image_sampler"
            elif op=="OpTypeImage" and len(a)>=7:
                if a[1]=="SubpassData":tag="input_attachment"
                elif a[1]=="Buffer":tag="uniform_texel_buffer" if a[5]=="1" else "storage_texel_buffer" if a[5]=="2" else "texel_buffer_unknown"
                else:tag="sampled_image" if a[5]=="1" else "storage_image" if a[5]=="2" else "image_unknown"
        return tag+("_array" if array else "")
    roots=[v for v,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1] in memory.old.DESCRIPTOR]
    types={v:kind(v) for v in roots};pairs=defaultdict(list)
    for v in roots:
        d=decs.get(v,{})
        if {"DescriptorSet","Binding"}<=set(d):pairs[d["DescriptorSet"],d["Binding"]].append(types[v])
    groups=sorted(sorted(g) for g in pairs.values() if len(g)>1)
    return dict(descriptor_declarations=len(roots),descriptor_type_counts=dict(sorted(Counter(types.values()).items())),declarations_with_set_binding=sum(map(len,pairs.values())),distinct_set_binding_pairs=len(pairs),collision_group_count=len(groups),anonymous_collision_group_types=groups,heterogeneous_type_groups=sum(len(set(g))>1 for g in groups),unknown_type_declarations=sum(v.startswith(("unresolved","image_unknown","texel_buffer_unknown")) for v in types.values()),module_declarations_only=True)

def host_summary(a,expected):
    captured=[];orig=memory.analyze_memory
    def capture(text):
        q=orig(text);d=descriptors(text)
        need(d["collision_group_count"]>=q["set_binding_collision_groups"] and d["descriptor_declarations"]>=q["descriptor_roots"],"host_descriptor_scope")
        captured.append(d);return q
    with patch.object(memory,"analyze_memory",side_effect=capture):q=memory.actual(a)
    need(q==expected and len(captured)==27,"host_replay")
    def row(r,d):
        x=r["observation"]
        return dict(route_ordinal=r["route_ordinal"],module_declarations=d,position_descriptor_roots=x["descriptor_roots"],position_collision_groups=x["set_binding_collision_groups"],single_group_identity_inferred_from_population=d["collision_group_count"]==x["set_binding_collision_groups"]==1)
    rows=[dict(row(r,captured[i+1]),projected=r["projected"]) for i,r in enumerate(q["dynamic_rows"])]
    focus=[];cursor=17
    for r in q["focused_rows"]:
        d=captured[cursor];need(d==captured[cursor+1],"host_marker_replay");cursor+=2
        if r["pinned"]:need(d==captured[cursor],"host_dynamic_replay");cursor+=1
        else:need(d==captured[r["route_ordinal"]+1],"host_dynamic_replay")
        focus.append(dict(row(r,d),pinned=r["pinned"]))
    need(cursor==27 and captured[0]["descriptor_declarations"]==1 and captured[0]["collision_group_count"]==0,"host_population")
    return dict(status="OBSERVED_P05_TOP_VERTEX_HOST_DESCRIPTOR_GROUPS",prior_memory_run=49233188292,exact_host_memory_replay=True,fixture=captured[0],rows=rows,focus=focus)

def stage(a):
    h,u=previous();s=unity.stage(a);need(s==u["source_stage"],"unity_stage_replay")
    q=host_summary(SimpleNamespace(candidate=a.project/"Assets/GTNative0.shader",pinned_candidate=a.project/"Assets/GTNative1.shader",native_request=a.project/"GTNativeRequests.json",out=a.out),h)
    with a.host.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
    return s

def summarize(text):
    d=descriptors(text)
    try:p=dict(state="analyzed",observation=memory.analyze_memory(text))
    except ValueError as e:
        known={"defs","decor","entry","function","block","block_bound","direct_position","terminator","branch","switch","edge","position_population","ancestry_bound"}
        p=dict(state="blocked",code=str(e) if str(e) in known else "unclassified")
    return dict(descriptors=d,position=p)

def verify(a):
    _,u=previous();host=json.loads(a.host.read_text())
    need(host["status"]=="OBSERVED_P05_TOP_VERTEX_HOST_DESCRIPTOR_GROUPS" and host["exact_host_memory_replay"] and len(host["rows"])==16 and len(host["focus"])==4,"host_stage")
    captured=[];inspect=unity.inspect_arm_retry;run=unity.run_tool
    def capture(blob,name,request,decoder,tmp,interfaces):
        modules={};nbytes=0
        def audited(args):
            nonlocal nbytes
            result=run(args)
            if args[0]=="spirv-dis" and "--raw-id" in args:
                text=result.decode("utf-8")
                if re.search(r'(?m)^\s*OpEntryPoint Vertex\s',text):
                    stripped=Path(args[-1]).parent/"nodebug.spv"
                    need(stripped.is_file(),"module_strip")
                    key=unity.sha(stripped.read_bytes())
                    if key not in modules:
                        nbytes+=len(result);need(nbytes<=128*1024*1024,"module_bound")
                        modules[key]=text
            return result
        with patch.object(unity,"run_tool",side_effect=audited):rows,by,n=inspect(blob,name,request,decoder,tmp,interfaces)
        reports=[];cache={}
        for i,r in enumerate(request["passes"][0]["routes"]):
            hashes=by.get((0,i,0),set());need(0<len(hashes)<=16 and hashes<=set(modules),"module_route_scope")
            for key in hashes:
                if key not in cache:cache[key]=summarize(modules[key])
            items=sorted((cache[key] for key in hashes),key=lambda x:json.dumps(x,sort_keys=True))
            reports.append(dict(route_ordinal=i,projected=r["projected"],vertex_modules=len(items),modules=items,modules_with_declared_collision=sum(x["descriptors"]["collision_group_count"]>0 for x in items),position_analyzed_modules=sum(x["position"]["state"]=="analyzed" for x in items)))
        captured.append(reports);return rows,by,n
    with patch.object(unity,"inspect_arm_retry",side_effect=capture):q=unity.verify(a)
    need(q==u and len(captured)==2,"exact_unity_replay")
    arms=[dict(arm=i,rows=rows,route_count=len(rows),routes_with_declared_collision=sum(r["modules_with_declared_collision"]>0 for r in rows),routes_position_analyzed=sum(r["position_analyzed_modules"]==r["vertex_modules"] for r in rows)) for i,rows in enumerate(captured)]
    return dict(status="OBSERVED_P05_TOP_VERTEX_UNITY_DESCRIPTOR_AUDIT",prior_host_memory_run=49233188292,prior_unity_run=49184470751,exact_host_memory_replay=True,exact_unity_interface_replay=True,source_stage=q["source_stage"],unity_version=q["unity_version"],android_vulkan_only=True,source_routes=16,host=host,arms=arms,static_only=True,actual_descriptor_layout_compatibility_verified=False,actual_uniform_binding_verified=False,actual_clip_values_verified=False,actual_runtime_route_verified=False,actual_visibility_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();memory.selftest();unity.selftest()
    t='\n'.join(['OpEntryPoint Vertex %1 "main"','OpDecorate %5 DescriptorSet 0','OpDecorate %5 Binding 1','OpDecorate %6 DescriptorSet 0','OpDecorate %6 Binding 1','%2 = OpTypeFloat 32','%3 = OpTypeImage %2 2D 0 0 0 1 Unknown','%4 = OpTypeSampler','%7 = OpTypePointer UniformConstant %3','%8 = OpTypePointer UniformConstant %4','%5 = OpVariable %7 UniformConstant','%6 = OpVariable %8 UniformConstant'])
    q=descriptors(t);need(q["descriptor_type_counts"]=={"sampled_image":1,"sampler":1} and q["collision_group_count"]==q["heterogeneous_type_groups"]==1 and q["anonymous_collision_group_types"]==[["sampled_image","sampler"]],"collision_fixture")
    q=descriptors(t.replace("OpDecorate %6 Binding 1","OpDecorate %6 Binding 2"));need(q["collision_group_count"]==0 and q["distinct_set_binding_pairs"]==2,"separate_fixture")
    q=descriptors(t.replace("OpDecorate %6 Binding 1\n",""));need(q["declarations_with_set_binding"]==1 and q["descriptor_declarations"]==2,"missing_fixture")
    q=descriptors(t.replace("%4 = OpTypeSampler","%4 = OpTypeImage %2 2D 0 0 0 1 Unknown"));need(q["collision_group_count"]==1 and q["heterogeneous_type_groups"]==0,"homogeneous_fixture")
    print("GT_P05_TOP_VERTEX_UNITY_DESCRIPTOR_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder","host"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.project,a.out,a.host)) and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-vertex-unity-descriptor-audit-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VERTEX_UNITY_DESCRIPTOR_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"host_receipt","host_scope","unity_receipt","descriptor_defs","descriptor_entry","descriptor_decoration","host_descriptor_scope","host_replay","host_marker_replay","host_dynamic_replay","host_population","unity_stage_replay","host_stage","module_strip","module_bound","module_route_scope","exact_unity_replay","paths"}
        print("GT_P05_TOP_VERTEX_UNITY_DESCRIPTOR_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
