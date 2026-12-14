#!/usr/bin/env python3
"""Static host vertex Position audit after a negative fixed-route raster witness.
No actual clip values, Unity draw, original binding, or runtime cause inferred."""
import argparse,contextlib,json,re,tempfile
from collections import Counter,deque
from pathlib import Path
from scripts import gt_p05_top_mesh_fixed_route_marker_draw as prior

mesh=prior.mesh
need=prior.need
PROOF=prior.BASE/"p05-top-mesh-fixed-route-marker-draw-actual-49226461168.json"
PAT=re.compile(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$')
DESCRIPTOR={"Uniform","UniformConstant","StorageBuffer"}
TERMS={"OpReturn","OpReturnValue","OpUnreachable","OpBranch","OpBranchConditional","OpSwitch"}
FIXTURE="""cbuffer Fixture : register(b0) { float4x4 gt_fixture_matrix; };
float4 gt_fixture_vs(float4 p : POSITION) : SV_POSITION { return mul(gt_fixture_matrix,p); }
"""

def previous():
    prior.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49226461168 and r["head"]=="8ff4a9a34cbe6aa106afbd1b00787da15ee2c369" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and r["editor_phase"]["complete"] and not r["visual_repair_verified"],"receipt")
    need(q["draw_count"]==114 and q["original_mesh_material_object_identity_verified"] and q["all_staged_files_unchanged"] and q["fixed_vertex_marker_visible_views"]==dict.fromkeys(("marker2a","marker2b","marker5a","marker5b"),0),"scope")
    need(len(q["views"])==3 and all(v["positive_control_valid"] and v["repeated_readbacks_byte_exact"] and all(m["classification"]=="no_marker_coverage" for m in v["markers"].values()) for v in q["views"]),"negative_scope")
    return q

def analyze(text):
    defs={};decor={};members={};entries=[];functions={};fn=None;block=None
    for line in text.splitlines():
        m=PAT.match(line)
        if not m:continue
        k,op,tail=m.groups();a=(tail or "").split()
        if k:
            need(k not in defs and len(defs)<200000,"module_bound");defs[k]=(op,a)
        if op=="OpDecorate" and len(a)==3 and a[1] in ("BuiltIn","Location","Binding","DescriptorSet"):
            d=decor.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2]
        if op=="OpMemberDecorate" and len(a)==4 and a[2]=="BuiltIn" and a[3]=="Position":
            need(a[1].isdigit(),"member_index");members.setdefault(a[0],[]).append(int(a[1]))
        if op=="OpEntryPoint":
            need(len(a)>=3 and a[0]=="Vertex","vertex_entry");entries.append((a[1],set(x for x in a[3:] if x.startswith("%"))))
        if op=="OpFunction":
            need(fn is None and k,"function");fn=k;functions[fn]={};block=None
        elif op=="OpLabel":
            need(fn and k and k not in functions[fn],"block");block=k;functions[fn][block]=[]
        elif op=="OpFunctionEnd":
            need(fn,"function");fn=None;block=None
        elif fn is not None and block is not None:
            functions[fn][block].append((k,op,a))
    need(len(entries)==1 and fn is None and entries[0][0] in functions,"vertex_entry")
    entry,interface=entries[0];blocks=functions[entry];need(0<len(blocks)<=8192,"block_bound")
    def pointer_type(v):
        op,a=defs.get(v,("",[]))
        if not a:return None
        op,t=defs.get(a[0],("",[]))
        return t[1] if op=="OpTypePointer" and len(t)==2 else None
    def float4(t):
        op,a=defs.get(t,("",[]))
        return op=="OpTypeVector" and len(a)==2 and a[1]=="4" and defs.get(a[0])==("OpTypeFloat",["32"])
    positions=[]
    for v,(op,a) in defs.items():
        if op!="OpVariable" or len(a)<2 or a[1]!="Output" or v not in interface:continue
        t=pointer_type(v)
        if decor.get(v,{}).get("BuiltIn")=="Position":positions.append((v,None,t))
        for i in members.get(t,[]):
            sop,sa=defs.get(t,("",[]));need(sop=="OpTypeStruct" and i<len(sa),"position_member");positions.append((v,i,sa[i]))
    need(len(positions)==1 and float4(positions[0][2]),"position_interface")
    pos,member,ptype=positions[0]
    def integer(k):
        op,a=defs.get(k,("",[]))
        if op=="OpConstant" and len(a)==2 and re.fullmatch(r"\d+",a[1]):return int(a[1])
        return None
    def root(k):
        seen=set();path=[]
        while k in defs and k not in seen:
            seen.add(k);op,a=defs[k]
            if op=="OpVariable" and len(a)>=2:return k,a[1],tuple(path)
            if op in {"OpAccessChain","OpInBoundsAccessChain"} and len(a)>=2:path=[integer(x) for x in a[2:]]+path;k=a[1];continue
            if op=="OpCopyObject" and len(a)==2:k=a[1];continue
            return None,"unresolved",()
        return None,"unresolved",()
    def ancestry(values):
        todo=list(values);seen=set();storage=set();roots=set();inputs=set();unknown=set();undef=set();ops=Counter()
        while todo:
            v=todo.pop()
            if v in seen:continue
            seen.add(v);need(len(seen)<=100000,"ancestry_bound")
            if v not in defs:unknown.add("undefined_id");continue
            op,a=defs[v];ops[op]+=1
            if op=="OpLoad" and len(a)>=2:
                r,s,_=root(a[1])
                if r is None:unknown.add("pointer_root")
                else:
                    storage.add(s)
                    if s in DESCRIPTOR:roots.add(r)
                    if s=="Input":inputs.add(r)
                    if s in {"Private","Function","Output"}:unknown.add("memory_value")
                todo.append(a[1]);continue
            if op=="OpVariable":
                if len(a)>=2:
                    s=a[1];storage.add(s)
                    if s in DESCRIPTOR:roots.add(v)
                    if s=="Input":inputs.add(v)
                    if s in {"Private","Function","Output"}:unknown.add("memory_value")
                continue
            if op=="OpFunctionCall":unknown.add("call_value");todo.extend(x for x in a[2:] if x.startswith("%"));continue
            if op=="OpFunctionParameter":unknown.add("parameter");continue
            if op.startswith("OpType"):continue
            if op=="OpUndef":undef.add(v);continue
            if op=="OpPhi":operands=a[1::2]
            elif op=="OpExtInst":operands=a[3:]
            else:operands=a[1:]
            todo.extend(x for x in operands if x.startswith("%"))
        pairs=Counter((decor[r]["DescriptorSet"],decor[r]["Binding"]) for r in roots if {"DescriptorSet","Binding"}<=set(decor.get(r,{})))
        # Only counts and anonymous operation categories leave the runner.
        return dict(storage_classes=sorted(storage),input_roots=len(inputs),input_roots_with_location=sum("Location" in decor.get(r,{}) for r in inputs),descriptor_roots=len(roots),descriptor_roots_by_storage=dict(sorted(Counter(root(r)[1] for r in roots).items())),descriptor_roots_with_set_binding=sum(pairs.values()),distinct_set_binding_pairs=len(pairs),set_binding_collision_groups=sum(n>1 for n in pairs.values()),undef_nodes=len(undef),unresolved_boundaries=sorted(unknown),ssa_nodes=len(seen),operation_counts=dict(sorted(ops.items())))
    edges={};term={};stores={};ambiguous={};calls={}
    for label,rows in blocks.items():
        ts=[(i,op,a) for i,(_,op,a) in enumerate(rows) if op in TERMS]
        need(len(ts)==1 and ts[0][0]==len(rows)-1,"terminator")
        _,op,a=ts[0];term[label]=op
        if op=="OpBranch":need(len(a)==1,"branch");edges[label]=a
        elif op=="OpBranchConditional":need(len(a) in (3,5),"branch");edges[label]=a[1:3]
        elif op=="OpSwitch":need(len(a)>=2 and (len(a)-2)%2==0,"switch");edges[label]=[a[1],*a[3::2]]
        else:edges[label]=[]
        need(all(x in blocks for x in edges[label]),"edge_target")
        stores[label]=[];ambiguous[label]=0;calls[label]=0
        for _,op,a in rows:
            if op=="OpFunctionCall":calls[label]+=1
            if op not in {"OpStore","OpCopyMemory","OpCopyMemorySized"} or not a:continue
            r,s,path=root(a[0])
            if r is None:ambiguous[label]+=1;continue
            if r!=pos:continue
            exact=path==(() if member is None else (member,))
            if op=="OpStore" and exact and len(a)>=2:
                v=a[1];need(v in defs and defs[v][1] and defs[v][1][0]==ptype,"position_store_type");stores[label].append(v)
            else:
                if member is None or not path or path[0] is None or path[0]==member:ambiguous[label]+=1
    todo=deque([(next(iter(blocks)),False)]);seen=set();ends=set()
    while todo:
        b,w=todo.popleft()
        if (b,w) in seen:continue
        seen.add((b,w));w=w or bool(stores[b])
        if edges[b]:todo.extend((n,w) for n in edges[b])
        else:ends.add((term[b],w))
    reach={b for b,_ in seen};values=[v for b in reach for v in stores[b]]
    return dict(position_interface_float32x4=True,position_member=member is not None,entry_blocks=len(blocks),reachable_blocks=len(reach),direct_position_stores=len(values),ambiguous_memory_writes=sum(ambiguous[b] for b in reach),reachable_calls=sum(calls[b] for b in reach),return_with_direct_position_store=any(t in ("OpReturn","OpReturnValue") and w for t,w in ends),return_without_direct_position_store=any(t in ("OpReturn","OpReturnValue") and not w for t,w in ends),position_ancestry=ancestry(values),entry_only=True,syntactic_not_runtime=True)

def compile_code(code,keywords,root,entry="gt_vs_main"):
    run=prior.old.value.frag.run
    src=root/"route.hlsl";out=root/"route.spv";strip=root/"route-stripped.spv"
    src.write_text(code);out.unlink(missing_ok=True);strip.unlink(missing_ok=True)
    run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","vert","-e",entry,"-DSHADER_STAGE_VERTEX=1",*[f"-D{k}=1" for k in keywords],"-o",str(out),str(src)])
    run(["spirv-val","--target-env","vulkan1.1",str(out)])
    run(["spirv-opt","--strip-debug",str(out),"-o",str(strip)])
    return strip.read_bytes(),analyze(run(["spirv-dis","--raw-id",str(strip)]).decode("utf-8"))

def program(raw):
    b=mesh.block0(raw.decode()).group()
    return re.sub(r"(?m)^#pragma [^\n]*\n","",b[len("HLSLPROGRAM\n"):-len("\nENDHLSL")])

def actual(a):
    p=previous();s=p["source_stage"];request=json.loads(a.native_request.read_bytes())
    state,pinned,fixed=mesh.state_candidates(a.candidate.read_bytes(),a.pinned_candidate.read_bytes(),request)
    need(mesh.sha(state)==s["fixed_host_preflight"]["state_sha256"] and mesh.sha(pinned)==s["fixed_host_preflight"]["pinned_state_sha256"] and [mesh.sha(x) for x in fixed]==s["fixed_host_preflight"]["fixed_sha256"],"source_replay")
    clones=prior.clones(fixed);need([mesh.sha(x) for x in clones]==s["marker_shader_sha256"],"marker_replay")
    dynamic=mesh.split.vertex_marker(state);reference=mesh.split.reference_marker()
    need(b"UnityObjectToClipPos(vertex)" in reference and b'#include "UnityCG.cginc"' in reference,"reference_source")
    routes=request["passes"][0]["routes"];need(len(routes)==16,"route_scope")
    rows=[];focus=[];dynamic_modules={}
    with tempfile.TemporaryDirectory(prefix="gt-vertex-pos-",dir=a.out.parent) as td:
        root=Path(td)
        fixture=compile_code(FIXTURE,[],root,"gt_fixture_vs")[1]
        need(fixture["direct_position_stores"]==1 and fixture["return_with_direct_position_store"] and fixture["position_ancestry"]["input_roots"]==fixture["position_ancestry"]["descriptor_roots"]==1,"compiled_fixture")
        for i,r in enumerate(routes):
            b,o=compile_code(program(dynamic),r["keywords"],root)
            dynamic_modules[i]=(b,o)
            rows.append(dict(route_ordinal=i,projected=r["projected"],observation=o))
        for i,(raw,mark) in enumerate(zip(fixed,clones,strict=True)):
            route=prior.ROUTES[i//2];pin=bool(i%2)
            b,o=compile_code(program(raw),[],root)
            c,m=compile_code(program(mark),[],root)
            need(b==c and o==m,"fixed_marker_module_replay")
            d,z=dynamic_modules[route] if not pin else compile_code(program(pinned),routes[route]["keywords"],root)
            focus.append(dict(route_ordinal=route,pinned=pin,fixed_marker_module_equal=True,dynamic_module_byte_equal=b==d,dynamic_position_summary_equal=o==z,fixed=o,matching_dynamic=z))
    return dict(status="OBSERVED_P05_TOP_VERTEX_POSITION_AUDIT",prior_negative_run=49226461168,exact_fixed_source_and_marker_hash_replay=True,source_routes=16,dynamic_marker_route_identity_runtime_unknown=True,source_marker_positive_control_prior_only=True,reference_unity_source_authenticated=True,reference_unity_module_not_compiled=True,authored_matrix_fixture=fixture,dynamic_rows=rows,focused_rows=focus,host_vulkan11=True,actual_clip_values_verified=False,actual_uniform_binding_verified=False,actual_route_execution_verified=False,actual_visibility_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prior.selftest()
    direct='\n'.join(['OpEntryPoint Vertex %1 "main" %5 %6','OpDecorate %5 BuiltIn Position','OpDecorate %6 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%7 = OpTypePointer Input %3','%5 = OpVariable %4 Output','%6 = OpVariable %7 Input','%1 = OpFunction %9 None %8','%10 = OpLabel','%11 = OpLoad %3 %6','OpStore %5 %11','OpReturn','OpFunctionEnd'])
    q=analyze(direct);need(q["direct_position_stores"]==1 and q["return_with_direct_position_store"] and not q["return_without_direct_position_store"] and q["position_ancestry"]["input_roots"]==1,"direct_fixture")
    q=analyze(direct.replace("OpStore %5 %11\n",""));need(q["return_without_direct_position_store"] and not q["direct_position_stores"],"missing_store_fixture")
    member=direct.replace("OpDecorate %5 BuiltIn Position","OpMemberDecorate %20 0 BuiltIn Position").replace("%4 = OpTypePointer Output %3","%20 = OpTypeStruct %3\n%4 = OpTypePointer Output %20\n%21 = OpTypePointer Output %3\n%22 = OpTypeInt 32 0\n%23 = OpConstant %22 0").replace("OpStore %5 %11","%24 = OpAccessChain %21 %5 %23\nOpStore %24 %11")
    q=analyze(member);need(q["position_member"] and q["direct_position_stores"]==1,"member_fixture")
    for bad in (direct.replace("BuiltIn Position","BuiltIn PointSize"),direct.replace("OpEntryPoint Vertex","OpEntryPoint Fragment"),direct.replace("OpTypeVector %2 4","OpTypeVector %2 3")):
        try:analyze(bad)
        except ValueError:pass
        else:raise AssertionError("invalid position interface admitted")
    print("GT_P05_TOP_VERTEX_POSITION_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","actual"))
    for k in ("candidate","pinned-candidate","native-request","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.candidate,a.pinned_candidate,a.native_request,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-vertex-position-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VERTEX_POSITION_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"receipt","scope","negative_scope","module_bound","duplicate_decoration","member_index","vertex_entry","function","block","block_bound","position_member","position_interface","ancestry_bound","terminator","branch","switch","edge_target","position_store_type","source_replay","marker_replay","reference_source","route_scope","compiled_fixture","fixed_marker_module_replay","paths"}
        print("GT_P05_TOP_VERTEX_POSITION_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
