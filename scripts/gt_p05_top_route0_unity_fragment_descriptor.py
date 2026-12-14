#!/usr/bin/env python3
"""Actual Unity Android route0 fragment module declarations and bounded static ancestry.
Compare host aggregate only; no actual draw, source-value or descriptor compatibility claim.
"""
import argparse,contextlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_vertex_unity_descriptor_audit as vertex
from scripts import gt_p05_top_route0_kill_frontier as kill
from scripts import gt_p05_top_route0_output_provenance as provenance
memory,unity,need=vertex.memory,vertex.unity,vertex.need
BASE=vertex.BASE
KILL=BASE/"p05-top-route0-kill-frontier-actual-49371626891.json"
VERTEX=BASE/"p05-top-vertex-unity-descriptor-audit-actual-49234756732.json"

def previous():
    k=json.loads(KILL.read_text());q=k["observed"]
    need(k["run"]==49371626891 and k["head"]=="f1dbf68cc600a76e0a589f32f7d61586871ab959" and k["conclusion"]=="success" and k["actual_observed"] and k["independent_aggregate_pass"] and k["cleanup_pass"] and k["artifact_api_and_upload_log_digest_agree"],"kill_receipt")
    need(q["exact_prior_provenance_replay"] and q["structural_only"] and q["rows"][0]["structural_kill_frontier_conditionals"]==1 and q["rows"][0]["frontier_data"]["sample_results"]==1 and q["rows"][0]["color_descriptors"]["resource_roots"]==7 and q["rows"][0]["color_descriptors"]["distinct_set_binding_pairs"]==1,"kill_scope")
    _,u=vertex.previous()
    v=json.loads(VERTEX.read_text());x=v["observed"]
    need(v["run"]==49234756732 and v["conclusion"]=="success" and v["actual_observed"] and v["independent_aggregate_pass"] and v["cleanup_pass"] and x["exact_unity_interface_replay"] and x["source_stage"]==u["source_stage"] and all(a["route_count"]==16 and a["routes_with_declared_collision"]==0 for a in x["arms"]),"vertex_receipt")
    need(all(a["forwardbase"][0]["route_ordinal"]==0 and not a["forwardbase"][0]["projected"] and a["forwardbase"][0]["fragment_module_count"]==1 for a in u["arms"]),"route0_scope")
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
            need(len(a)>=3 and a[0]=="Fragment","descriptor_entry");entry.append(a[1])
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


def host_report(q):
    r=q["rows"][0]
    return dict(status="OBSERVED_P05_TOP_ROUTE0_HOST_FRAGMENT_REFERENCE",prior_kill_run=49371626891,
                route_ordinal=0,color_descriptors=r["color_descriptors"],frontier_descriptors=r["frontier_descriptors"],
                frontier_data=r["frontier_data"],sample_count=len(r["samples"]),
                direct_kill_conditionals=r["direct_kill_target_conditionals"],host_compiler_only=True)

def stage(a):
    q,u=previous();s=unity.stage(a);need(s==u["source_stage"],"unity_stage_replay")
    with a.host.open("x") as f:json.dump(host_report(q),f,sort_keys=True,indent=2);f.write("\n")
    return s

def summarize(text):
    d=descriptors(text)
    # An independent descriptor census survives even if the conservative
    # source-only data or CFG parser cannot resolve Unity's representation.
    try:
        g=provenance.graph(text)
    except ValueError:
        g=None
    if g is None:
        return dict(descriptors=d,data_graph=dict(state="blocked",code="data_graph_shape"),kill_frontier=dict(state="blocked",code="data_graph_shape"))
    public={k:g[k] for k in ("color_location0_stores","other_output_stores","image_read_or_sample_results","branch_or_switch_predicates","kill_instructions","color_data","all_branch_predicate_data","unknown_load_roots","unknown_store_roots","unsupported_categories","conservative_same_root_store_union","exact_lane_or_path_dependency_verified")}
    if g["unsupported_categories"] or g["unknown_load_roots"] or g["unknown_store_roots"]:
        return dict(descriptors=d,data_graph=dict(state="limited",observation=public),kill_frontier=dict(state="blocked",code="data_graph_unsupported"))
    try:
        k=kill.analyze(text,g)
    except ValueError:
        return dict(descriptors=d,data_graph=dict(state="analyzed",observation=public),kill_frontier=dict(state="blocked",code="cfg_shape_or_reconciliation"))
    return dict(descriptors=d,data_graph=dict(state="analyzed",observation=public),kill_frontier=dict(state="analyzed",observation=k))

def verify(a):
    h,u=previous();host=json.loads(a.host.read_text());need(host==host_report(h),"host_stage")
    captures=[];inspect=unity.inspect_arm_retry;run=unity.run_tool
    def capture(blob,name,request,decoder,tmp,interfaces):
        modules={};nbytes=0
        def audited(args):
            nonlocal nbytes
            result=run(args)
            if args[0]=="spirv-dis" and "--raw-id" in args:
                text=result.decode("utf-8")
                if re.search(r'(?m)^\s*OpEntryPoint Fragment\s',text):
                    stripped=Path(args[-1]).parent/"nodebug.spv";need(stripped.is_file(),"module_strip")
                    key=unity.sha(stripped.read_bytes())
                    if key not in modules:
                        nbytes+=len(result);need(nbytes<=128*1024*1024,"module_bound");modules[key]=text
            return result
        with patch.object(unity,"run_tool",side_effect=audited):
            rows,by,n=inspect(blob,name,request,decoder,tmp,interfaces)
        hashes=by.get((0,0,4),set())
        need(len(hashes)==1 and hashes<=set(modules) and not request["passes"][0]["routes"][0]["projected"],"module_route_scope")
        summary=summarize(modules[next(iter(hashes))])
        captures.append((hashes,summary))
        return rows,by,n
    with patch.object(unity,"inspect_arm_retry",side_effect=capture):q=unity.verify(a)
    need(q==u and len(captures)==2,"exact_unity_replay")
    equal=captures[0][0]==captures[1][0]
    need(equal and captures[0][1]==captures[1][1],"untouched_route0_parity")
    arms=[dict(arm=i,route_ordinal=0,projected=False,fragment_modules=1,**r) for i,(_,r) in enumerate(captures)]
    return dict(status="OBSERVED_P05_TOP_ROUTE0_UNITY_FRAGMENT_DESCRIPTOR",prior_kill_run=49371626891,prior_vertex_run=49234756732,prior_unity_run=49184470751,exact_unity_interface_replay=True,source_stage=q["source_stage"],unity_version=q["unity_version"],android_vulkan_only=True,host=host,arms=arms,route0_debug_stripped_module_sets_equal=equal,static_only=True,actual_descriptor_layout_compatibility_verified=False,actual_runtime_binding_verified=False,actual_discard_execution_verified=False,zero_output_cause_verified=False,game=False,device=False,production=False,XAPK=False)

def selftest():
    previous();vertex.selftest()
    t='\n'.join(['OpEntryPoint Fragment %1 "main"','OpDecorate %5 DescriptorSet 0','OpDecorate %5 Binding 1','OpDecorate %6 DescriptorSet 0','OpDecorate %6 Binding 1','%2 = OpTypeFloat 32','%3 = OpTypeImage %2 2D 0 0 0 1 Unknown','%4 = OpTypeSampler','%7 = OpTypePointer UniformConstant %3','%8 = OpTypePointer UniformConstant %4','%5 = OpVariable %7 UniformConstant','%6 = OpVariable %8 UniformConstant'])
    d=descriptors(t);need(d["descriptor_type_counts"]=={"sampled_image":1,"sampler":1} and d["collision_group_count"]==1,"fragment_collision_fixture")
    d=descriptors(t.replace("OpDecorate %6 Binding 1","OpDecorate %6 Binding 2"));need(d["collision_group_count"]==0 and d["distinct_set_binding_pairs"]==2,"fragment_separate_fixture")
    try:descriptors(t.replace("OpEntryPoint Fragment","OpEntryPoint Vertex"))
    except ValueError:pass
    else:raise AssertionError("wrong stage accepted")
    a=summarize(t);need(a["data_graph"]["state"]=="blocked" and a["descriptors"]["descriptor_declarations"]==2,"partial_graph_fixture")
    print("GT_P05_TOP_ROUTE0_UNITY_FRAGMENT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder","host"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.project,a.out,a.host)) and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-route0-unity-fragment-descriptor-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_UNITY_FRAGMENT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"kill_receipt","kill_scope","vertex_receipt","route0_scope","descriptor_defs","descriptor_entry","descriptor_decoration","unity_stage_replay","host_stage","module_strip","module_bound","module_route_scope","exact_unity_replay","untouched_route0_parity","paths"}
        print("GT_P05_TOP_ROUTE0_UNITY_FRAGMENT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
