"""Authored bounded diamond CFG pointer-effect calibration. No original assets.

Explore both outcomes of an exact typed by-value bool parameter without
assuming its value. Admit only equal complete final whole-root write maps
and return lane provenance. No Phi, loops, nested calls, subobjects or
unknown memory. Keep the original tracer unchanged.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import Module, instructions, require

FIXTURE = """OpCapability Shader
OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %200 "main"
OpExecutionMode %200 LocalSize 1 1 1
%1 = OpTypeVoid
%2 = OpTypeFloat 32
%3 = OpTypeVector %2 4
%4 = OpTypePointer Function %2
%5 = OpTypePointer Function %3
%6 = OpTypePointer Private %2
%7 = OpTypeBool
%8 = OpTypeFunction %1
%9 = OpTypeFunction %2 %4 %2 %2 %7
%10 = OpTypeFunction %2 %4 %4 %2 %7
%11 = OpTypeFunction %3 %5 %3 %7
%12 = OpTypeFunction %2 %4
%20 = OpConstant %2 1
%21 = OpConstant %2 2
%23 = OpConstantComposite %3 %20 %21 %20 %21
%24 = OpConstantTrue %7
%25 = OpConstantFalse %7
%30 = OpVariable %6 Private %20
%500 = OpFunction %2 None %12
%501 = OpFunctionParameter %4
%502 = OpLabel
%503 = OpLoad %2 %501
OpReturnValue %503
OpFunctionEnd
%100 = OpFunction %2 None %9
%101 = OpFunctionParameter %4
%102 = OpFunctionParameter %2
%103 = OpFunctionParameter %2
%104 = OpFunctionParameter %7
%110 = OpLabel
OpSelectionMerge %113 None
OpBranchConditional %104 %111 %112
%111 = OpLabel
OpStore %101 %102
OpBranch %113
%112 = OpLabel
OpStore %101 %102
OpBranch %113
%113 = OpLabel
%117 = OpLoad %2 %101
OpReturnValue %117
OpFunctionEnd
%120 = OpFunction %2 None %9
%121 = OpFunctionParameter %4
%122 = OpFunctionParameter %2
%123 = OpFunctionParameter %2
%124 = OpFunctionParameter %7
%130 = OpLabel
OpSelectionMerge %133 None
OpBranchConditional %124 %131 %132
%131 = OpLabel
OpStore %121 %122
OpBranch %133
%132 = OpLabel
OpStore %121 %123
OpBranch %133
%133 = OpLabel
%137 = OpLoad %2 %121
OpReturnValue %137
OpFunctionEnd
%140 = OpFunction %2 None %9
%141 = OpFunctionParameter %4
%142 = OpFunctionParameter %2
%143 = OpFunctionParameter %2
%144 = OpFunctionParameter %7
%150 = OpLabel
OpSelectionMerge %153 None
OpBranchConditional %144 %151 %152
%151 = OpLabel
OpStore %141 %142
OpBranch %153
%152 = OpLabel
OpBranch %153
%153 = OpLabel
%157 = OpLoad %2 %141
OpReturnValue %157
OpFunctionEnd
%160 = OpFunction %2 None %9
%161 = OpFunctionParameter %4
%162 = OpFunctionParameter %2
%163 = OpFunctionParameter %2
%164 = OpFunctionParameter %7
%170 = OpLabel
OpSelectionMerge %173 None
OpBranchConditional %164 %171 %172
%171 = OpLabel
%174 = OpLoad %2 %161
OpBranch %173
%172 = OpLabel
OpBranch %173
%173 = OpLabel
%177 = OpLoad %2 %161
OpReturnValue %177
OpFunctionEnd
%180 = OpFunction %2 None %10
%181 = OpFunctionParameter %4
%182 = OpFunctionParameter %4
%183 = OpFunctionParameter %2
%184 = OpFunctionParameter %7
%190 = OpLabel
OpSelectionMerge %193 None
OpBranchConditional %184 %191 %192
%191 = OpLabel
OpStore %181 %183
OpBranch %193
%192 = OpLabel
OpStore %182 %183
OpBranch %193
%193 = OpLabel
%197 = OpLoad %2 %181
OpReturnValue %197
OpFunctionEnd
%220 = OpFunction %2 None %9
%221 = OpFunctionParameter %4
%222 = OpFunctionParameter %2
%223 = OpFunctionParameter %2
%224 = OpFunctionParameter %7
%230 = OpLabel
OpSelectionMerge %233 None
OpBranchConditional %224 %231 %232
%231 = OpLabel
OpStore %221 %222
OpBranch %233
%232 = OpLabel
OpStore %221 %223
OpBranch %233
%233 = OpLabel
OpStore %221 %222
%237 = OpLoad %2 %221
OpReturnValue %237
OpFunctionEnd
%240 = OpFunction %2 None %9
%241 = OpFunctionParameter %4
%242 = OpFunctionParameter %2
%243 = OpFunctionParameter %2
%244 = OpFunctionParameter %7
%250 = OpLabel
OpSelectionMerge %253 None
OpBranchConditional %244 %251 %252
%251 = OpLabel
%254 = OpFunctionCall %2 %500 %241
OpBranch %253
%252 = OpLabel
OpBranch %253
%253 = OpLabel
%257 = OpLoad %2 %241
OpReturnValue %257
OpFunctionEnd
%260 = OpFunction %2 None %9
%261 = OpFunctionParameter %4
%262 = OpFunctionParameter %2
%263 = OpFunctionParameter %2
%264 = OpFunctionParameter %7
%270 = OpLabel
OpSelectionMerge %273 None
OpBranchConditional %264 %271 %272
%271 = OpLabel
OpStore %30 %262
OpBranch %273
%272 = OpLabel
OpBranch %273
%273 = OpLabel
%277 = OpLoad %2 %261
OpReturnValue %277
OpFunctionEnd
%280 = OpFunction %2 None %9
%281 = OpFunctionParameter %4
%282 = OpFunctionParameter %2
%283 = OpFunctionParameter %2
%284 = OpFunctionParameter %7
%290 = OpLabel
OpSelectionMerge %293 None
OpBranchConditional %284 %291 %292
%291 = OpLabel
%294 = OpLoad %2 %281
OpBranch %293
%292 = OpLabel
%295 = OpLoad %2 %281
OpBranch %293
%293 = OpLabel
%296 = OpPhi %2 %294 %291 %295 %292
OpReturnValue %296
OpFunctionEnd
%300 = OpFunction %3 None %11
%301 = OpFunctionParameter %5
%302 = OpFunctionParameter %3
%303 = OpFunctionParameter %7
%310 = OpLabel
OpSelectionMerge %313 None
OpBranchConditional %303 %311 %312
%311 = OpLabel
OpStore %301 %302
OpBranch %313
%312 = OpLabel
OpStore %301 %302
OpBranch %313
%313 = OpLabel
%317 = OpLoad %3 %301
OpReturnValue %317
OpFunctionEnd
%340 = OpFunction %2 None %9
%341 = OpFunctionParameter %4
%342 = OpFunctionParameter %2
%343 = OpFunctionParameter %2
%344 = OpFunctionParameter %7
%345 = OpLabel
OpBranch %346
%346 = OpLabel
%347 = OpLoad %2 %341
OpReturnValue %347
OpFunctionEnd
%200 = OpFunction %1 None %8
%201 = OpLabel
%202 = OpVariable %4 Function
%203 = OpVariable %4 Function
%204 = OpVariable %5 Function
OpStore %202 %20
OpStore %203 %21
OpStore %204 %23
%400 = OpFunctionCall %2 %100 %202 %20 %21 %24
%401 = OpFunctionCall %2 %120 %202 %20 %21 %24
%402 = OpFunctionCall %2 %140 %202 %20 %21 %24
%403 = OpFunctionCall %2 %160 %202 %20 %21 %24
%404 = OpFunctionCall %2 %180 %202 %202 %20 %24
%405 = OpFunctionCall %2 %180 %202 %203 %20 %24
%406 = OpFunctionCall %2 %220 %202 %20 %21 %24
%407 = OpFunctionCall %2 %240 %202 %20 %21 %24
%408 = OpFunctionCall %2 %260 %202 %20 %21 %24
%409 = OpFunctionCall %2 %340 %202 %20 %21 %24
%410 = OpFunctionCall %2 %280 %202 %20 %21 %24
%411 = OpFunctionCall %3 %300 %204 %23 %25
%412 = OpFunctionCall %2 %120 %202 %20 %21 %25
OpReturn
OpFunctionEnd
"""

def classify(m, caller, call):
    def reject(reason):
        return dict(classification=reason,effect=None)
    if len(call)<3:
        return reject("invalid_call")
    ret, call_id, fn, *args=call
    sig=m.signature(fn)
    if sig is None or caller not in m.functions:
        return reject("unresolved_signature")
    rt,params,body=sig
    if ret!=rt or len(args)!=len(params) or any(m.values.get(x)!=t for x,(t,_) in zip(args,params,strict=True)):
        return reject("call_type_mismatch")
    cr=m.functions[caller][1]
    sites=[i for i,(op,a) in enumerate(cr) if op==57 and a[1]==call_id and tuple(a)==tuple(call)]
    if len(sites)!=1:return reject("call_site_unresolved")
    roots={a[1]:a[0] for op,a in cr[:sites[0]] if op==59 and len(a)==3 and a[2]==7}
    if m.width(ret) is None or len(body)>256:return reject("unsupported_return_or_bound")
    blocks={}
    label=None
    for op,a in body:
        if op==248:
            if len(a)!=1 or a[0] in blocks:return reject("invalid_label")
            label=a[0];blocks[label]=[]
        elif label is None:return reject("missing_label")
        else:blocks[label].append((op,a))
    if len(blocks)!=4:return reject("not_bounded_diamond")
    entry=next(iter(blocks)); start=blocks[entry]
    if len(start)<2 or start[-2][0]!=247 or start[-1][0]!=250:
        return reject("not_bounded_diamond")
    merge_op,cond_op=start[-2][1],start[-1][1]
    if len(merge_op)!=2 or merge_op[1]!=0 or len(cond_op)!=3:return reject("unsupported_selection")
    merge=merge_op[0];cond,left,right=cond_op
    if len({entry,merge,left,right})!=4 or set(blocks)!={entry,merge,left,right}:
        return reject("not_bounded_diamond")
    bools={id_ for t,id_ in params if m.types.get(t)==(20,())}
    if cond not in bools:return reject("unknown_condition")
    if any(not blocks[k] or blocks[k][-1]!=(249,(merge,)) for k in (left,right)):
        return reject("not_bounded_diamond")
    tail=blocks[merge]
    if not tail or tail[-1][0]!=254 or len(tail[-1][1])!=1:return reject("unsupported_return")
    ptrs={};initial={};values={}
    for actual,(t,formal) in zip(args,params,strict=True):
        op,a=m.types.get(t,(0,()))
        if op==32:
            if len(a)!=2 or a[0]!=7 or m.width(a[1]) is None:
                return reject("unsupported_pointer_type")
            if roots.get(actual)!=t:return reject("unsupported_actual_pointer_root")
            ptrs[formal]=(actual,a[1])
            initial.setdefault(actual,[["initial",actual,i] for i in range(m.width(a[1]))])
        elif op==20 and not a:
            pass  # exact bool formal only; both outcomes are explored
        elif m.width(t) is not None:
            values[formal]=(t,[["argument",actual,i] for i in range(m.width(t))])
        else:return reject("unsupported_parameter_type")
    def simulate(arm):
        memory=dict(initial);env=dict(values);writes={};events=[]
        # Only typed whole-root reads/stores; no execution or numeric inference.
        for op,a in start[:-2]+blocks[arm][:-1]+tail[:-1]:
            if op==57:return "nested_call",None
            if op in (65,66,67,70):return "subobject_pointer",None
            if op==245:return "unsupported_phi",None
            if op==61:
                if len(a)!=3 or a[2] not in ptrs:return "unknown_or_global_load",None
                t,id_,p=a;root,pt=ptrs[p]
                if t!=pt or id_ in env:return "load_type_or_id",None
                env[id_]=(t,memory[root]);events.append(["read",root])
            elif op==62:
                if len(a)!=2 or a[0] not in ptrs:return "unknown_or_global_store",None
                p,x=a;root,pt=ptrs[p]
                if x not in env or env[x][0]!=pt:return "store_type_or_value",None
                memory[root]=env[x][1];writes[str(root)]=memory[root];events.append(["write",root])
            else:return "unsupported_opcode",None
        result=env.get(tail[-1][1][0])
        if result is None or result[0]!=ret:return "unresolved_return",None
        return None,dict(final_written_roots=writes,return_lanes=result[1],events=events)
    e,l=simulate(left)
    if e:return reject(e)
    e,r=simulate(right)
    if e:return reject(e)
    if l["final_written_roots"]!=r["final_written_roots"] or l["return_lanes"]!=r["return_lanes"]:
        return reject("divergent_merge_effect")
    return dict(classification="equal_diamond_effect",effect={
        "final_written_roots":l["final_written_roots"],"return_lanes":l["return_lanes"],
        "path_events":[l["events"],r["events"]],"alias_count":len(ptrs)-len(initial),
        "alternatives_checked":2})


def calibrate(raw):
    m=Module(instructions(raw))
    calls={a[1]:a for op,a in m.functions[200][1] if op==57}
    require(set(calls)==set(range(400,413)),"call_population")
    def arg(x,n=1):return [["argument",x,i] for i in range(n)]
    def init(x):return [["initial",x,0]]
    def yes(writes,ret,paths,alias=0):
        return dict(classification="equal_diamond_effect",effect=dict(
            final_written_roots=writes,return_lanes=ret,path_events=paths,
            alias_count=alias,alternatives_checked=2))
    wr=[["write",202],["read",202]]
    exp={
        400:yes({"202":arg(20)},arg(20),[wr,wr]),
        403:yes({},init(202),[[["read",202],["read",202]],[["read",202]]]),
        404:yes({"202":arg(20)},arg(20),[wr,wr],1),
        406:yes({"202":arg(20)},arg(20),[[["write",202],["write",202],["read",202]]]*2),
        411:yes({"204":arg(23,4)},arg(23,4),[[["write",204],["read",204]]]*2),
    }
    for id_,reason in {401:"divergent_merge_effect",402:"divergent_merge_effect",
                       405:"divergent_merge_effect",407:"nested_call",408:"unknown_or_global_store",
                       409:"not_bounded_diamond",410:"unsupported_phi",412:"divergent_merge_effect"}.items():
        exp[id_]=dict(classification=reason,effect=None)
    out={}
    for id_,row in calls.items():
        got=classify(m,200,row)
        require(got==exp[id_],"fixture_"+str(id_)+":"+repr(got))
        out[str(id_)]=got
    negatives=[((2,400,9999,202,20,21,24),"unresolved_signature"),
               ((2,400,100,204,20,21,24),"call_type_mismatch"),
               ((2,400,100,202,20,21,25),"call_site_unresolved"),
               ((2,400),"invalid_call")]
    for row,reason in negatives:
        require(classify(m,200,row)==dict(classification=reason,effect=None),"malformed_control")
    return dict(status="AUTHORED_FUNCTION_POINTER_BRANCH_EFFECT_PASS",valid_calls=13,malformed_controls=4,
                admitted=5,rejected=8,observations=out,target="vulkan1.1",
                original_read=False,original_tracer_changed=False,barrier_relaxation=False,
                runtime=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="gt-function-pointer-branch-") as d:
        s=Path(d)/"fixture.spvasm";b=Path(d)/"fixture.spv"
        s.write_text(FIXTURE,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(s),"-o",str(b)],check=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(b)],check=True)
        o=calibrate(b.read_bytes())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_FUNCTION_POINTER_BRANCH_EFFECT "+json.dumps(o,sort_keys=True))

if __name__=="__main__":
    main()
