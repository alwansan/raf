#!/usr/bin/env python3
"""Static fragment output contract audit after the exact no-coverage discard probe.
No original shader modification, Unity run, full export or runtime cause claim.
"""
import argparse,contextlib,json,re,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_fragment_termination_audit as frag
from scripts import gt_p05_top_mesh_discard_diagnostic as discard
native=frag.native
need=frag.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PROOF=BASE/"p05-top-mesh-discard-diagnostic-actual-49161164139.json"
TERMINATION=BASE/"p05-top-fragment-termination-audit-actual-49146351807.json"
FIELDS=("original_translated","raw_hlsl_roundtrip","named_combined_host")
MODES={"OriginUpperLeft","OriginLowerLeft","EarlyFragmentTests","DepthReplacing","DepthGreater","DepthLess","DepthUnchanged","PostDepthCoverage","PixelCenterInteger"}
BUILTINS={"FragDepth","SampleMask","FragStencilRefEXT","FragStencilRefKHR"}
PTR_OPS={"OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyObject"}

def previous():
    expected=frag.prior()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"];p=r["preflight"]
    need(r["run"]==49161164139 and r["head"]=="22f89d5c971a915574fb9df8f82cfc467a7de843" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["draw_count"]==48 and q["all_staged_files_unchanged"] and q["original_mesh_material_object_identity_verified"] and q["linux_editor_not_android"] and q["discard_bypass_coverage_views"]==0 and not q["restored_original_shader_visibility_verified"] and not q["original_runtime_cause_verified"] and s["original_vertex_body_preserved"] and s["state_control_forwardbase_only"],"prior_scope")
    need(len(q["views"])==3 and all(v["classification"]=="discard_bypass_no_coverage" and v["positive_control_valid"] and v["prior_invisibility_reproduced"] and all(v["repeats_byte_exact"].values()) and v["arms"]["discard-bypass"]["covered"]==v["arms"]["direct-state"]["covered"]==0 and v["arms"]["vertex-marker"]["covered"]>0 for v in q["views"]),"prior_views")
    need(p==s["preflight"] and p["original_routes_with_kill"]==p["routes"]==16 and p["bypass_routes_with_termination"]==0 and p["original_image_samples"]==p["bypass_image_samples"],"prior_preflight")
    t=json.loads(TERMINATION.read_text());need(t["run"]==49146351807 and t["conclusion"]=="success" and t["independent_aggregate_pass"] and t["cleanup_pass"],"termination_receipt")
    return expected,p,t["observed"]

def contract(text):
    # Numeric raw IDs only. Never report names, code, constants or private identifiers.
    defs={};decor=defaultdict(dict);entry=[];modes=[];stores=[]
    member_decor=Counter()
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$',line)
        if not m:continue
        ident,op,tail=m.groups();args=(tail or "").split()
        if ident:
            need(ident not in defs,"duplicate_result");defs[ident]=(op,args)
        if op=="OpEntryPoint":
            em=re.match(r'^Fragment\s+(%\d+)\s+"[^"]*"(?:\s+(.*))?$',tail or "")
            need(em is not None,"fragment_model")
            entry.append((em[1],(em[2] or "").split()))
        elif op=="OpExecutionMode" and len(args)>=2:modes.append((args[0],args[1]))
        elif op=="OpDecorate" and len(args)>=3 and args[1] in ("Location","Component","Index","BuiltIn"):
            need(args[1] not in decor[args[0]],"decoration_duplicate");decor[args[0]][args[1]]=args[2]
        elif op=="OpMemberDecorate" and len(args)>=4 and args[2] in ("Location","Component","Index","BuiltIn"):
            member_decor[args[0]]+=1
        elif op in ("OpStore","OpCopyMemory","OpCopyMemorySized") and args:stores.append((op,args[0]))
    need(len(entry)==1 and len(defs)>0,"fragment_model")
    eid,interfaces=entry[0];need(len(interfaces)==len(set(interfaces)) and all(re.fullmatch(r"%\d+",x) for x in interfaces),"interface_ids")
    def storage(ptr):
        if ptr not in defs:return None
        op,a=defs[ptr]
        return a[0] if op=="OpTypePointer" and len(a)==2 else None
    def typ(t):
        op,a=defs.get(t,("",[]))
        if op=="OpTypeVector" and len(a)==2:
            inner=typ(a[0]);return dict(kind="vector",scalar=inner["scalar"],bits=inner["bits"],lanes=int(a[1]))
        if op=="OpTypeFloat":return dict(kind="scalar",scalar="float",bits=int(a[0]),lanes=1)
        if op=="OpTypeInt":return dict(kind="scalar",scalar="signed_int" if a[1]=="1" else "unsigned_int",bits=int(a[0]),lanes=1)
        if op=="OpTypeBool":return dict(kind="scalar",scalar="bool",bits=1,lanes=1)
        return dict(kind="aggregate_or_unresolved",scalar="unknown",bits=None,lanes=None)
    output={}
    for ident,(op,a) in defs.items():
        if op!="OpVariable" or len(a)<2 or a[1]!="Output":continue
        need(storage(a[0])=="Output","output_pointer_type")
        t=defs[a[0]][1][1];d=decor[ident]
        def number(k):
            if k not in d:return None
            need(d[k].isdigit() and int(d[k])<=65535,"output_decoration")
            return int(d[k])
        builtin=d.get("BuiltIn")
        if builtin is not None and builtin not in BUILTINS:builtin="other_builtin"
        output[ident]=dict(entry_interface=ident in interfaces,location=number("Location"),component=number("Component"),index=number("Index"),builtin=builtin,member_decorations=member_decor[t],value_type=typ(t),direct_store=0,derived_store=0,copy_memory=0)
    def root(ptr):
        seen=set()
        while ptr not in output:
            if ptr in seen or ptr not in defs:return None
            seen.add(ptr);op,a=defs[ptr]
            if op not in PTR_OPS or len(a)<2:return None
            ptr=a[1]
        return ptr
    unresolved=0
    for op,ptr in stores:
        ident=root(ptr)
        if ident is None:
            if ptr in defs and defs[ptr][1] and storage(defs[ptr][1][0])=="Output":unresolved+=1
            continue
        row=output[ident]
        if op=="OpStore":row["direct_store" if ptr==ident else "derived_store"]+=1
        else:row["copy_memory"]+=1
    rows=sorted(output.values(),key=lambda r:json.dumps(r,sort_keys=True))
    em=[m for i,m in modes if i==eid]
    return dict(outputs=rows,entry_output_count=sum(r["entry_interface"] for r in rows),
        color0_count=sum(r["entry_interface"] and r["location"]==0 and r["index"] in (None,0) and r["builtin"] is None for r in rows),
        nonzero_color_location_count=sum(r["entry_interface"] and r["location"] not in (None,0) for r in rows),
        depth_output_count=sum(r["entry_interface"] and r["builtin"]=="FragDepth" for r in rows),
        samplemask_output_count=sum(r["entry_interface"] and r["builtin"]=="SampleMask" for r in rows),
        unclassified_output_count=sum(r["location"] is None and r["builtin"] is None for r in rows),
        unresolved_output_pointer_stores=unresolved,execution_modes=sorted(m for m in em if m in MODES),other_execution_mode_count=sum(m not in MODES for m in em))

def signature(c):
    return sorted([dict((k,v) for k,v in r.items() if k not in ("direct_store","derived_store","copy_memory")) for r in c["outputs"]],key=lambda r:json.dumps(r,sort_keys=True))

def actual(a):
    expected,p,prior=previous();original_inspect=frag.inspect
    def inspect(path):
        q=original_inspect(path)
        q["output_contract"]=contract(frag.run(["spirv-dis","--raw-id",str(path)]).decode("utf-8"))
        return q
    with patch.object(frag,"inspect",side_effect=inspect):observed=frag.actual(a)
    stripped=dict(observed)
    stripped["rows"]=[dict(route_ordinal=r["route_ordinal"],projected=r["projected"],**{k:{n:v for n,v in r[k].items() if n!="output_contract"} for k in FIELDS}) for r in observed["rows"]]
    need(stripped==prior,"exact_prior_termination_replay")
    raw=(a.project/"Assets/GTNative1.shader").read_bytes()
    req=(a.project/"GTNativeRequests.json").read_bytes()
    need(native.old.sha(raw)==expected["shader_sha256"][1] and native.old.sha(req)==expected["request_sha256"],"native_identity")
    state=discard.vis.state_clone(raw);bypass=discard.bypass(state);marker=discard.split.vertex_marker(state)
    need(native.old.sha(state)==p["source_state_sha256"] and native.old.sha(bypass)==p["diagnostic_shader_sha256"],"exact_discard_replay")
    routes=json.loads(req)["passes"][0]["routes"]
    need(len(routes)==16 and len(observed["rows"])==16,"route_scope")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-fragment-output-",dir=a.work) as td:
        root=Path(td);src=root/"route.hlsl";out=root/"route.spv"
        for i,(r,route) in enumerate(zip(observed["rows"],routes,strict=True)):
            need(r["route_ordinal"]==i and r["projected"]==route["projected"],"route_identity")
            row=dict(route_ordinal=i,projected=r["projected"],**{k:r[k]["output_contract"] for k in FIELDS})
            for label,shader,entry in (("discard_bypass_host",bypass,"gt_fs_main"),("visible_marker_host",marker,"gt_visibility_marker_fs")):
                blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",shader.decode("utf-8"))
                need(len(blocks)==3,"candidate_blocks")
                src.write_text(re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[0]))
                out.unlink(missing_ok=True)
                frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","frag","-e",entry,"-DSHADER_STAGE_FRAGMENT=1",*[f"-D{k}=1" for k in route["keywords"]],"-o",str(out),str(src)])
                x=inspect(out);need(x["termination"]==0,"diagnostic_termination")
                if label=="discard_bypass_host":need(x["image_samples"]==p["bypass_image_samples"][i],"exact_bypass_samples")
                row[label]=x["output_contract"]
            rows.append(row)
    fields=FIELDS+("discard_bypass_host","visible_marker_host")
    comparisons={k:sum(signature(r[k])!=signature(r["original_translated"]) for r in rows) for k in fields[1:]}
    totals={k:dict(routes_with_color0=sum(r[k]["color0_count"]>0 for r in rows),routes_with_depth_output=sum(r[k]["depth_output_count"]>0 for r in rows),routes_with_samplemask_output=sum(r[k]["samplemask_output_count"]>0 for r in rows),routes_with_unresolved_output=sum(r[k]["unclassified_output_count"]>0 or r[k]["unresolved_output_pointer_stores"]>0 for r in rows)) for k in fields}
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_OUTPUT_CONTRACT",prior_discard_run=49161164139,prior_termination_run=49146351807,exact_prior_termination_replay=True,exact_discard_candidate_replay=True,source_routes=16,exact_routes=8,projected_routes=8,rows=rows,totals=totals,output_signature_differences_from_original=comparisons,static_only=True,host_compiler_only=True,output_value_equivalence_verified=False,original_runtime_cause_verified=False,selected_runtime_route_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();frag.selftest()
    fixture='OpEntryPoint Fragment %1 "main" %5 %8\nOpExecutionMode %1 OriginUpperLeft\nOpExecutionMode %1 DepthReplacing\nOpDecorate %5 Location 0\nOpDecorate %8 BuiltIn FragDepth\n%2 = OpTypeFloat 32\n%3 = OpTypeVector %2 4\n%4 = OpTypePointer Output %3\n%5 = OpVariable %4 Output\n%6 = OpTypePointer Output %2\n%8 = OpVariable %6 Output\n%9 = OpAccessChain %6 %5 %10\nOpStore %5 %11\nOpStore %9 %12\nOpStore %8 %13\n'
    q=contract(fixture);need(q["entry_output_count"]==2 and q["color0_count"]==q["depth_output_count"]==1 and q["samplemask_output_count"]==q["unresolved_output_pointer_stores"]==0,"fixture")
    c=next(x for x in q["outputs"] if x["location"]==0);need(c["direct_store"]==c["derived_store"]==1 and c["value_type"]==dict(kind="vector",scalar="float",bits=32,lanes=4),"fixture")
    need(signature(q)==signature(contract(fixture.replace("OpStore %9 %12\n",""))),"fixture")
    for bad in (fixture.replace("Fragment","Vertex"),fixture+"OpDecorate %5 Location 1\n",fixture.replace("Output %3","Private %3")):
        try:contract(bad)
        except ValueError:pass
        else:raise AssertionError("invalid fragment contract admitted")
    print("GT_P05_TOP_FRAGMENT_OUTPUT_CONTRACT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-output-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_OUTPUT_CONTRACT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","prior_views","prior_preflight","termination_receipt","duplicate_result","fragment_model","decoration_duplicate","interface_ids","output_pointer_type","output_decoration","exact_prior_termination_replay","native_identity","exact_discard_replay","route_scope","route_identity","candidate_blocks","diagnostic_termination","exact_bypass_samples","tool_exit","module_extent","paths"}
        print("GT_P05_TOP_FRAGMENT_OUTPUT_CONTRACT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
