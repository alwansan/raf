#!/usr/bin/env python3
"""Source-only ForwardBase fragment control-flow and image instruction census.

Recreate the exact admitted rank1 candidate. Compare original translated
SPIR-V, raw HLSL roundtrip, and named combined host HLSL for every route.
Static instructions are not evidence of their execution or runtime causation.
"""
import argparse,contextlib,json,re,subprocess,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_native_routes as native
need=native.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
DIAG=BASE/"p05-top-mesh-stage-split-actual-49135580862.json"
NATIVE=BASE/"p05-top-weighted-residual-native-routes-actual-49090239032.json"
TERMINATION={"OpKill","OpTerminateInvocation","OpDemoteToHelperInvocation","OpDemoteToHelperInvocationEXT"}
def prior():
    d=json.loads(DIAG.read_text());q=d["observed"]
    n=json.loads(NATIVE.read_text());u=n["observed"]
    need(d["run"]==49135580862 and d["head"]=="b9154e960fc8fb27d970de3ce3fde76a137e1d0c" and d["conclusion"]=="success" and d["independent_aggregate_pass"] and d["cleanup_pass"] and q["draw_count"]==42 and q["all_staged_files_unchanged"],"diagnostic_receipt")
    need(len(q["views"])==3 and all(v["positive_control_valid"] and v["classification"]=="source_vertex_visible_with_marker" and v["arms"]["b"]["covered"]==v["arms"]["direct-state"]["covered"]==0 and v["arms"]["vertex-marker"]["marker"]>=32 for v in q["views"]),"diagnostic_scope")
    need(n["run"]==49090239032 and n["conclusion"]=="success" and n["independent_aggregate_pass"] and n["cleanup_pass"] and u["both_full_exact"] and u["equal_debug_stripped_module_sets"]==58 and u["different_debug_stripped_module_sets"]==0,"native_receipt")
    return u["source_stage"]

def census(text):
    # SPIRV-Tools disassembly: strip only leading result-id assignment.
    # Ignore debug strings and names; count parsed opcodes, never substrings.
    rows=[]
    for line in text.splitlines():
        m=re.match(r"^\s*(?:%\w+\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s|$)",line)
        if m:rows.append(m[1])
    need(len(rows)>0 and len(re.findall(r"(?m)^\s*OpEntryPoint\s+Fragment\s+",text))==1 and rows.count("OpEntryPoint")==1,"fragment_model")
    c=Counter(rows)
    return dict(termination=sum(c[x] for x in TERMINATION),kill=c["OpKill"],terminate=c["OpTerminateInvocation"],demote=c["OpDemoteToHelperInvocation"]+c["OpDemoteToHelperInvocationEXT"],image_samples=sum(v for k,v in c.items() if k.startswith(("OpImageSample","OpImageSparseSample"))),image_fetches=c["OpImageFetch"]+c["OpImageSparseFetch"],image_gathers=c["OpImageGather"]+c["OpImageDrefGather"]+c["OpImageSparseGather"]+c["OpImageSparseDrefGather"],image_reads=c["OpImageRead"]+c["OpImageSparseRead"],conditional_branches=c["OpBranchConditional"],switches=c["OpSwitch"],stores=c["OpStore"])

def run(args):
    p=subprocess.run(args,capture_output=True,timeout=120)
    need(p.returncode==0,"tool_exit")
    return p.stdout
def inspect(path):
    need(path.is_file() and 0<path.stat().st_size<=16*1024*1024,"module_extent")
    run(["spirv-val","--target-env","vulkan1.1",str(path)])
    return census(run(["spirv-dis","--raw-id",str(path)]).decode("utf-8"))
def actual(a):
    expected=prior();captured=[]
    compose=native.compose
    def capture(private):
        shaders,req=compose(private)
        m=json.loads((private/"original-private-variant-manifest.json").read_text())
        names=m["original_shader_ParsedForm_full_private"]["m_KeywordNames"];pairs=m["paired"]
        mapped={}
        def add(v,f,projected):
            key=tuple(sorted(native.orphan.keywords(v,names)))
            need(key not in mapped,"route_duplicate")
            mapped[key]=(f["program_ref"],projected)
        for p in pairs:
            if p["pass"]==0:add(p["vs"],p["fs"],False)
        for o in m["unpaired"]:
            z=native.orphan.projection(o,pairs,names);p=z["candidate"]
            need(z["kind"]=="unique_one_bit_subset" and p is not None and o["pass"]==p["pass"]==0,"projection")
            add(o["variant"],p["fs"],True)
        routes=req["passes"][0]["routes"]
        need(len(mapped)==len(routes)==16 and set(mapped)=={tuple(r["keywords"]) for r in routes},"route_scope")
        need(len({v[0] for v in mapped.values()})==6,"fragment_population")
        blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",shaders[1].decode("utf-8"))
        need(len(blocks)==3,"candidate_blocks")
        body=re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[0])
        rows=[];cache={}
        with tempfile.TemporaryDirectory(prefix="gt-fragment-audit-",dir=private) as td:
            src=Path(td)/"route.hlsl";out=Path(td)/"route.spv";src.write_text(body)
            for i,r in enumerate(routes):
                ref,projected=mapped[tuple(r["keywords"])]
                need(projected==r["projected"] and re.fullmatch(r"program-\d{3}",ref) is not None,"route_identity")
                if ref not in cache:
                    cache[ref]=[inspect(private/ref/"original.spv"),inspect(private/ref/"roundtrip.spv")]
                original,roundtrip=cache[ref]
                out.unlink(missing_ok=True)
                run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","frag","-e","gt_fs_main","-DSHADER_STAGE_FRAGMENT=1",*[f"-D{k}=1" for k in r["keywords"]],"-o",str(out),str(src)])
                candidate=inspect(out)
                rows.append(dict(route_ordinal=i,projected=projected,original_translated=original,raw_hlsl_roundtrip=roundtrip,named_combined_host=candidate))
        captured.append(rows)
        return shaders,req
    with patch.object(native,"compose",side_effect=capture):
        stage=native.stage(a)
    need(stage==expected and len(captured)==1,"exact_native_stage_replay")
    rows=captured[0];need(len(rows)==16 and sum(r["projected"] for r in rows)==8,"route_scope")
    fields=("original_translated","raw_hlsl_roundtrip","named_combined_host")
    counts={f:dict(routes_with_termination=sum(r[f]["termination"]>0 for r in rows),routes_with_image_samples=sum(r[f]["image_samples"]>0 for r in rows),total_static_termination=sum(r[f]["termination"] for r in rows)) for f in fields}
    return dict(status="OBSERVED_P05_TOP_FRAGMENT_TERMINATION_AUDIT",prior_diagnostic_run=49135580862,prior_native_run=49090239032,exact_native_stage_replay=True,source_forwardbase_routes=16,exact_routes=8,projected_routes=8,distinct_source_fragments=6,rows=rows,counts=counts,termination_presence_changes_raw=sum(bool(r[fields[0]]["termination"])!=bool(r[fields[1]]["termination"]) for r in rows),termination_presence_changes_named=sum(bool(r[fields[0]]["termination"])!=bool(r[fields[2]]["termination"]) for r in rows),static_only=True,unity_executed=False,selected_runtime_route_verified=False,termination_execution_verified=False,texture_payload_or_runtime_binding_verified=False,original_runtime_cause_verified=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    prior();native.selftest()
    sample='OpEntryPoint Fragment %1 "main"\nOpName %2 "OpKill"\n%3 = OpImageSampleImplicitLod %4 %5 %6\nOpBranchConditional %7 %8 %9\nOpKill\nOpReturn\n'
    a=census(sample);need(a["termination"]==a["kill"]==a["image_samples"]==a["conditional_branches"]==1 and a["terminate"]==a["demote"]==0,"census_control")
    need(census(sample.replace("\nOpKill\n","\nOpDemoteToHelperInvocationEXT\n"))["demote"]==1,"demote_control")
    need(census(sample.replace("\nOpKill\n","\n"))["termination"]==0,"no_termination_control")
    for bad in (sample.replace("Fragment","Vertex"),sample+sample):
        try:census(bad)
        except ValueError:pass
        else:raise AssertionError("wrong execution model admitted")
    print("GT_P05_TOP_FRAGMENT_TERMINATION_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-top-fragment-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FRAGMENT_TERMINATION_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"diagnostic_receipt","diagnostic_scope","native_receipt","fragment_model","tool_exit","module_extent","route_duplicate","projection","route_scope","fragment_population","candidate_blocks","route_identity","exact_native_stage_replay","paths"}
        print("GT_P05_TOP_FRAGMENT_TERMINATION_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
