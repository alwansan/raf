"""Census exact nested-call pointer arguments and every leaf-body instruction.

Strictly bounded to validated SPIR-V; all unknowns remain barriers. The
historical interval and all graph/executable bytes remain untouched. A
read-only body candidate is a static classification, not value equivalence.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity import original_output_private_return_interval as prior
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

CATEGORIES=("typed_load","control","known_no_write","root_store","disjoint_store","opaque_store","explicit_memory_or_sync","call","unknown")
STORAGE={0:"UniformConstant",1:"Input",2:"Uniform",3:"Output",4:"Workgroup",5:"CrossWorkgroup",6:"Private",7:"Function",8:"Generic",9:"PushConstant",10:"AtomicCounter",11:"Image",12:"StorageBuffer"}
# Numeric core opcodes only; new or extension instructions fail closed.
MEMORY={63,64,99,224,225,*range(227,243),318,319}
FLOAT_BINARY={129,131,133,136,140,141}
GLSL_FLOAT={37:2,40:2,43:3,46:3,50:3,69:1}


def detail(index,op,a):
    out=dict(opcode=op,operand_words=len(a),result_shape=None,glsl_opcode=None,operand_shapes=[])
    if op==12 and len(a)>=4 and index.complete.get(a[1])==a[0] and index.defs.get(a[1])=="OpExtInst":
        out["result_shape"]=join.shape(index.m,a[0])
        if index.imports.get(a[2]) is True:
            out["glsl_opcode"]=a[3]
            out["operand_shapes"]=[join.shape(index.m,index.complete.get(v)) for v in a[4:]]
    elif op in FLOAT_BINARY and len(a)==4 and index.complete.get(a[1])==a[0]:
        out["result_shape"]=join.shape(index.m,a[0])
        out["operand_shapes"]=[join.shape(index.m,index.complete.get(v)) for v in a[2:]]
    return out


def extra_pure(index,op,a):
    # A deliberately short allowlist of same-type float32 scalar/vector
    # operations, not an assumption that every extended opcode is pure.
    if op in FLOAT_BINARY and len(a)==4:operands=a[2:]
    elif op==12 and len(a)>=4 and index.imports.get(a[2]) is True and a[3] in GLSL_FLOAT and len(a)==4+GLSL_FLOAT[a[3]]:
        operands=a[4:]
    else:return False
    return index.m.width(a[0]) is not None and index.complete.get(a[1])==a[0] and all(index.complete.get(v)==a[0] for v in operands)


def control(index,op,a,labels,ret):
    if op==248:return len(a)==1 and a[0] in labels
    if op==249:return len(a)==1 and a[0] in labels
    if op==250:return len(a) in (3,5) and index.m.types.get(index.complete.get(a[0]),(0,()))[0]==20 and all(x in labels for x in a[1:3])
    if op==251:
        return len(a)>=2 and len(a)%2==0 and index.m.types.get(index.complete.get(a[0])) in ((21,(32,0)),(21,(32,1))) and a[1] in labels and all(x in labels for x in a[3::2])
    if op==247:return len(a)==2 and a[0] in labels
    if op==253:return not a and join.shape(index.m,ret)=="void"
    if op==254:return len(a)==1 and index.complete.get(a[0])==ret
    if op==245:
        return len(a)>=4 and len(a)%2==0 and index.complete.get(a[1])==a[0] and index.m.types.get(a[0],(0,()))[0]!=32 and all(index.complete.get(v)==a[0] for v in a[2::2]) and all(x in labels for x in a[3::2])
    return False


def pointer(index,owner,p,root):
    t=index.pointee(p)
    if t is None:return dict(storage="not_pointer",pointee_shape="unknown_or_other",root_kind="unresolved",path_depth=None,direct=False,relation="unresolved")
    q=index.resolve(p)
    out=dict(storage=STORAGE.get(t[0],"other"),pointee_shape=join.shape(index.m,t[1]),root_kind="unresolved",path_depth=None,direct=False,relation="unresolved")
    if q is None:return out
    r,path,typ=q
    need(typ==t[1],"nested_pointer_type")
    relation,_=index.relation(p,root,(),owner)
    out.update(root_kind=index.root_kind(r,owner),path_depth=len(path),direct=p==r,relation=relation)
    return out


def groups(items):
    c=Counter(json.dumps(x,sort_keys=True) for x in items)
    return [dict(count=n,observation=json.loads(k)) for k,n in sorted(c.items())]


def body_profile(index,fn,root):
    sig=index.m.signature(fn);need(sig is not None,"nested_body_signature")
    ret,params,body=sig
    labels={a[0] for op,a in body if op==248 and len(a)==1}
    need(body and body[0][0]==248 and labels and len(labels)==sum(op==248 for op,a in body),"nested_body_labels")
    counts=Counter();opcodes=Counter();unknown=[];loads=[]
    for op,a in body:
        opcodes[str(op)]+=1
        if op==57:kind="call"
        elif op==62:kind={"same_root_stores":"root_store","typed_disjoint_stores":"disjoint_store","opaque_stores":"opaque_store"}[prior.store_kind(index,fn,root,a)]
        elif op in MEMORY:kind="explicit_memory_or_sync"
        elif op==61 and index.no_write(op,a):
            kind="typed_load";loads.append(pointer(index,fn,a[2],root))
        elif control(index,op,a,labels,ret):kind="control"
        elif index.no_write(op,a) or extra_pure(index,op,a):kind="known_no_write"
        else:kind="unknown";unknown.append(detail(index,op,a))
        counts[kind]+=1
    c={k:counts[k] for k in CATEGORIES}
    need(sum(c.values())==sum(opcodes.values())==len(body),"nested_body_partition")
    return dict(blocks=len(labels),instructions=len(body),opcode_counts=dict(sorted(opcodes.items())),categories=c,unknown_groups=groups(unknown),load_groups=groups(loads),
        strict_read_only_body_candidate=not any(c[k] for k in ("root_store","disjoint_store","opaque_store","explicit_memory_or_sync","call","unknown")))


def site(index,owner,root,a):
    structural=prior.direct_call(index,owner,root,a)
    ret,params,body=index.m.signature(a[2])
    args=[]
    for v,(t,formal) in zip(a[3:],params,strict=True):
        if index.m.types.get(t,(0,()))[0]==32:
            need(index.pointee(v)==index.pointee(formal) and index.roots.get(formal)==(a[2],index.pointee(formal)[0],"formal"),"nested_argument_type")
            args.append(pointer(index,owner,v,root))
    need(len(args)==structural["pointer_parameters"],"nested_argument_count")
    profile=body_profile(index,a[2],root)
    need(profile["blocks"]==structural["blocks"] and profile["categories"]["call"]==structural["direct_calls"] and sum(profile["categories"][k] for k in ("root_store","disjoint_store","opaque_store"))==structural["direct_stores"],"nested_body_reconcile")
    return dict(structural=structural,pointer_arguments=args,body=profile)


def analyze(index,lanes):
    old=prior.analyze(index,lanes)
    widths={index.m.width(index.loads[lid][3][0]):lid for lid,n in lanes}
    refined=join.Refined(index.rows,index.complete,index.defs)
    owner,block,root,cp,call=join.exact_call(index,refined,widths[2],2)
    fn=call[2];ret,params,body=index.m.signature(fn)
    start=[i for i,(op,a) in enumerate(index.rows) if op==54 and a[1]==fn]
    need(len(start)==1 and not params and body[-1]==(253,()),"nested_outer_extent")
    end=start[0]+len(body)
    stores=[p for f,b,p,a in index.stores if f==fn and a and (q:=index.resolve(a[0])) is not None and q[0]==root]
    need(len(stores)==1 and start[0]<stores[0]<end and index.rows[start[0]+1:end+1]==list(body),"nested_outer_store")
    sites=[];callees=set();unknown=[];recognized=0
    for op,a in index.rows[stores[0]+1:end]:
        if op==57:
            sites.append(site(refined,fn,root,a));callees.add(a[2])
        elif op!=62 and not refined.no_write(op,a):
            z=detail(refined,op,a);z["new_typed_no_write"]=extra_pure(refined,op,a)
            unknown.append(z);recognized+=int(z["new_typed_no_write"])
    tail=old["rows"][0]["callee_tail"]["counts"]
    need(len(sites)==tail["calls"] and len(unknown)==tail["unclassified"],"nested_tail_reconcile")
    # Keep a distinct body-read-only candidate, never infer a numeric value.
    good=sum(s["body"]["strict_read_only_body_candidate"] for s in sites)
    concrete=sum(all(p["storage"]=="Function" and p["root_kind"]=="local_variable" and p["relation"]=="distinct_function_variable" and p["path_depth"]==0 for p in s["pointer_arguments"]) for s in sites)
    candidate=bool(good==concrete==len(sites) and recognized==len(unknown) and not tail["same_root_stores"] and not tail["opaque_stores"] and old["rows"][0]["caller_interval"]["no_write_candidate"])
    return dict(call_sites=len(sites),distinct_callees=len(callees),site_groups=groups(sites),strict_read_only_call_sites=good,concrete_argument_call_sites=concrete,
        historical_unknown_tail_count=len(unknown),new_typed_no_write_tail_count=recognized,unknown_tail_groups=groups(unknown),
        two_lane_bounded_candidate= candidate,prior_four_lane_interval_candidates=old["rows"][1]["candidate_lanes"])


def fixtures():
    base=prior.fixtures()["post_call"]
    base=base.replace("%20 = OpVariable","%45 = OpTypeFunction %4 %42\n%20 = OpVariable",1)
    base=base.replace("%221 = OpLabel\n","%221 = OpLabel\n%223 = OpVariable %42 Function\nOpStore %223 %11\n",1)
    base=base.replace("%231 = OpFunctionCall %1 %240","%231 = OpFunctionCall %4 %240 %223",1)
    needle=join.function(240,"")
    need(needle in base,"nested_fixture")
    head="%240 = OpFunction %4 None %45\n%241 = OpFunctionParameter %42\n%242 = OpLabel\n"
    tail="\nOpReturnValue %243\nOpFunctionEnd\n"
    load="%243 = OpLoad %4 %241"
    def with_body(body,extra=""):return base.replace(needle,head+body+tail+extra,1)
    def with_outer(op):return with_body(load).replace("%231 = OpFunctionCall %4 %240 %223",op+"\n%231 = OpFunctionCall %4 %240 %223",1)
    switch=load+"\nOpSelectionMerge %246 None\nOpSwitch %14 %244 1 %245\n%244 = OpLabel\nOpBranch %246\n%245 = OpLabel\nOpBranch %246\n%246 = OpLabel\n%247 = OpPhi %4 %243 %244 %11 %245"
    return {
        "read_only_switch":with_body(switch),
        "formal_store":with_body("OpStore %241 %11\n"+load),
        "same_root_store":with_body("OpStore %24 %44\n"+load),
        "copy_memory":with_body("%248 = OpVariable %42 Function\nOpStore %248 %11\nOpCopyMemory %241 %248\n"+load),
        "nested_call":with_body("%249 = OpFunctionCall %1 %260\n"+load,join.function(260,"")),
        "opaque_body":with_body("%250 = OpExtInst %4 %90 Sin %11\n"+load),
        "typed_tail_clamp":with_outer("%234 = OpExtInst %4 %90 FClamp %11 %11 %12"),
        "opaque_tail":with_outer("%234 = OpExtInst %4 %90 Sin %11"),
    }


def calibrate(out):
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-nested-body-") as d:
        for name,src in fixtures().items():
            asm=Path(d)/(name+".spvasm");binary=Path(d)/(name+".spv")
            asm.write_text(src,encoding="ascii")
            subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
            rows=join.instructions(binary.read_bytes());types=join.validated_index(binary,rows)
            index=join.Index(rows,types,join.definitions(binary,types))
            cases[name]=analyze(index,{(lid,n) for lid,w in ((300,4),(301,2)) for n in range(w)})
    result=dict(status="AUTHORED_OUTPUT_PRIVATE_NESTED_BODY_CENSUS_PASS",validated_vulkan11=len(cases),cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_OUTPUT_PRIVATE_NESTED_BODY_CENSUS "+json.dumps(result,sort_keys=True),flush=True)


def observe(a):
    receipt=json.loads(read(Path("clients/GT/sessions/20261210-volumetric-original-output-private-return-interval-actual-48485361954.json"),256*1024))
    need(receipt["run"]==48485361954 and receipt["conclusion"]=="success" and all(receipt[k] for k in ("runner_guard_pass","plan_guard_pass","independent_aggregate_pass","authored_calibration_independent_pass","private_cleanup_pass")),"nested_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"nested-body-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_OUTPUT_PRIVATE_NESTED_BODY_CENSUS_PASS" and cal["validated_vulkan11"]==8 and set(cal["cases"])==set(fixtures()) and not cal["original_read"] and not cal["original_edges_admitted"],"nested_calibration")
    captures=[]
    def capture(index,lanes):
        need(not captures,"nested_capture")
        r=prior.analyze(index,lanes);captures.append((index,lanes));return r
    need(prior.observe.__globals__["analyze"] is prior.analyze,"nested_replay")
    previous=clone(prior.observe,{"analyze":capture})(a)
    need(len(captures)==1 and prior.observe.__globals__["analyze"] is prior.analyze,"nested_capture")
    need(json.loads(read(a.output.parent/"return-interval.json",256*1024))==receipt["observed"],"nested_prior_exact")
    index,lanes=captures[0];p=a.private/"1/named.spv";raw=read(p,1024*1024)
    need(join.instructions(raw)==index.rows and join.typed_disassembly(p,index.rows)==index.complete and join.definitions(p,index.complete)==index.defs,"nested_binary")
    result=analyze(index,lanes)
    need(read(p,1024*1024)==raw,"nested_binary")
    result.update(status="OBSERVED_ORIGINAL_OUTPUT_PRIVATE_NESTED_BODY_CENSUS",prior_run=48485361954,exact_prior_replay=True,original_binary_unchanged=True,diagnostic_overlay_edges=48,opaque_wrapper_lanes=6,additional_edges_applied=0,complete_call_effect_proven=False,original_edges_admitted=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"nested-body.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_OUTPUT_PRIVATE_NESTED_BODY_CENSUS "+json.dumps(result,sort_keys=True),flush=True)
    return previous


if __name__=="__main__":
    if "--nested-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--nested-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
