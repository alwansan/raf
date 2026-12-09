"""Source-free ordered Function pointer effect calibration, not original tracing."""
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
%7 = OpTypeInt 32 0
%8 = OpTypeFunction %1
%9 = OpTypeFunction %1 %4 %2
%10 = OpTypeFunction %2 %4
%11 = OpTypeFunction %2 %4 %4 %2
%12 = OpTypeFunction %2 %4 %4 %2 %2
%13 = OpTypeFunction %3 %5 %3
%14 = OpTypeFunction %2 %5
%20 = OpConstant %2 1
%21 = OpConstant %2 2
%22 = OpConstant %7 0
%23 = OpConstantComposite %3 %20 %21 %20 %21
%30 = OpVariable %6 Private %20
%100 = OpFunction %1 None %9
%101 = OpFunctionParameter %4
%102 = OpFunctionParameter %2
%103 = OpLabel
OpStore %101 %102
OpReturn
OpFunctionEnd
%110 = OpFunction %2 None %10
%111 = OpFunctionParameter %4
%112 = OpLabel
%113 = OpLoad %2 %111
OpReturnValue %113
OpFunctionEnd
%120 = OpFunction %2 None %11
%121 = OpFunctionParameter %4
%122 = OpFunctionParameter %4
%123 = OpFunctionParameter %2
%124 = OpLabel
OpStore %121 %123
%125 = OpLoad %2 %122
OpReturnValue %125
OpFunctionEnd
%130 = OpFunction %2 None %12
%131 = OpFunctionParameter %4
%132 = OpFunctionParameter %4
%133 = OpFunctionParameter %2
%134 = OpFunctionParameter %2
%135 = OpLabel
OpStore %131 %133
OpStore %132 %134
%136 = OpLoad %2 %131
OpReturnValue %136
OpFunctionEnd
%140 = OpFunction %3 None %13
%141 = OpFunctionParameter %5
%142 = OpFunctionParameter %3
%143 = OpLabel
OpStore %141 %142
%144 = OpLoad %3 %141
OpReturnValue %144
OpFunctionEnd
%150 = OpFunction %2 None %10
%151 = OpFunctionParameter %4
%152 = OpLabel
%153 = OpLoad %2 %30
OpReturnValue %153
OpFunctionEnd
%160 = OpFunction %2 None %10
%161 = OpFunctionParameter %4
%162 = OpLabel
%163 = OpFunctionCall %2 %110 %161
OpReturnValue %163
OpFunctionEnd
%170 = OpFunction %2 None %10
%171 = OpFunctionParameter %4
%172 = OpLabel
OpBranch %173
%173 = OpLabel
%174 = OpLoad %2 %171
OpReturnValue %174
OpFunctionEnd
%180 = OpFunction %2 None %10
%181 = OpFunctionParameter %4
%182 = OpLabel
%183 = OpLoad %2 %181
%184 = OpFNegate %2 %183
OpReturnValue %184
OpFunctionEnd
%190 = OpFunction %2 None %14
%191 = OpFunctionParameter %5
%192 = OpLabel
%193 = OpAccessChain %4 %191 %22
%194 = OpLoad %2 %193
OpReturnValue %194
OpFunctionEnd
%200 = OpFunction %1 None %8
%201 = OpLabel
%202 = OpVariable %4 Function
%203 = OpVariable %4 Function
%204 = OpVariable %5 Function
OpStore %202 %20
OpStore %203 %21
OpStore %204 %23
%220 = OpFunctionCall %1 %100 %202 %20
%221 = OpFunctionCall %2 %110 %202
%222 = OpFunctionCall %2 %120 %202 %202 %21
%223 = OpFunctionCall %2 %120 %202 %203 %21
%224 = OpFunctionCall %2 %130 %202 %202 %20 %21
%225 = OpFunctionCall %2 %130 %202 %203 %20 %21
%226 = OpFunctionCall %3 %140 %204 %23
%227 = OpFunctionCall %2 %150 %202
%228 = OpFunctionCall %2 %160 %202
%229 = OpFunctionCall %2 %170 %202
%230 = OpFunctionCall %2 %180 %202
%231 = OpFunctionCall %2 %190 %204
OpReturn
OpFunctionEnd
"""


def classify(m, caller, call):
    """Exact whole Function variable roots only. No caller state is assumed.

    Each initial lane is symbolic at call entry. The ordered operations
    produce positive value provenance, not numerical or runtime evidence.
    No summary may cross unknown pointer, subobject, nested call or CFG.
    """
    def reject(reason):
        return {"classification":reason,"effect":None}
    if len(call)<3:
        return reject("invalid_call")
    ret, call_id, fn, *args = call
    sig = m.signature(fn)
    if sig is None or caller not in m.functions:
        return reject("unresolved_signature")
    rt, params, body = sig
    if ret != rt or len(args)!=len(params) or any(m.values.get(x)!=t for x,(t,_) in zip(args,params,strict=True)):
        return reject("call_type_mismatch")
    caller_rows=m.functions[caller][1]
    sites=[i for i,(op,a) in enumerate(caller_rows) if op==57 and a[1]==call_id and tuple(a)==tuple(call)]
    if len(sites)!=1:
        return reject("call_site_unresolved")
    local_roots={a[1]:a[0] for op,a in caller_rows[:sites[0]] if op==59 and len(a)==3 and a[2]==7}
    is_void=m.types.get(ret)==(19,())
    if not is_void and m.width(ret) is None:
        return reject("unsupported_return_type")
    if not body or body[0][0]!=248 or sum(op==248 for op,_ in body)!=1 or body[-1][0]!=(253 if is_void else 254) or len(body)>256:
        return reject("control_flow_or_return")
    ptrs={}; memory={}; env={}; writes={}; events=[]
    for actual,(t,formal) in zip(args,params,strict=True):
        op,a=m.types.get(t,(0,()))
        if op==32:
            if len(a)!=2 or a[0]!=7 or m.width(a[1]) is None:
                return reject("unsupported_pointer_type")
            if local_roots.get(actual)!=t:
                return reject("unsupported_actual_pointer_root")
            ptrs[formal]=(actual,a[1])
            memory.setdefault(actual, [["initial",actual,i] for i in range(m.width(a[1]))])
        elif m.width(t) is not None:
            env[formal]=(t,[["argument",actual,i] for i in range(m.width(t))])
        else:
            return reject("unsupported_parameter_type")
    for op,a in body[1:-1]:
        if op==57:
            return reject("nested_call")
        if op in (65,66,67,70):
            return reject("subobject_pointer")
        if op==61:
            if len(a)!=3 or a[2] not in ptrs:
                return reject("unknown_or_global_load")
            t,id_,p=a;root,pt=ptrs[p]
            if t!=pt or id_ in env:
                return reject("load_type_or_id")
            env[id_]=(t,memory[root])
            events.append(["read",root])
        elif op==62:
            if len(a)!=2 or a[0] not in ptrs:
                return reject("unknown_or_global_store")
            p,x=a;root,pt=ptrs[p]
            if x not in env or env[x][0]!=pt:
                return reject("store_type_or_value")
            memory[root]=env[x][1]
            writes[root]=memory[root]
            events.append(["write",root])
        else:
            return reject("unsupported_opcode")
    tail=body[-1][1]
    if is_void:
        if tail:return reject("invalid_void_return")
        result=None
    elif len(tail)!=1 or tail[0] not in env or env[tail[0]][0]!=ret:
        return reject("unresolved_return")
    else:
        result=env[tail[0]][1]
    return {"classification":"ordered_whole_function_root","effect":{
        "events":events,"final_written_roots":{str(k):v for k,v in sorted(writes.items())},
        "return_lanes":result,"alias_count":len(ptrs)-len(memory)}}


def calibrate(raw):
    m=Module(instructions(raw))
    calls={a[1]:a for op,a in m.functions[200][1] if op==57}
    require(set(calls)==set(range(220,232)),"call_population")
    def arg(x,n=1):return [["argument",x,i] for i in range(n)]
    def init(x):return [["initial",x,0]]
    def accepted(events,writes,ret,alias=0):
        return {"classification":"ordered_whole_function_root","effect":{
            "events":events,"final_written_roots":writes,"return_lanes":ret,"alias_count":alias}}
    expected={
        220:accepted([["write",202]],{"202":arg(20)},None),
        221:accepted([["read",202]],{},init(202)),
        222:accepted([["write",202],["read",202]],{"202":arg(21)},arg(21),1),
        223:accepted([["write",202],["read",203]],{"202":arg(21)},init(203)),
        224:accepted([["write",202],["write",202],["read",202]],{"202":arg(21)},arg(21),1),
        225:accepted([["write",202],["write",203],["read",202]],{"202":arg(20),"203":arg(21)},arg(20)),
        226:accepted([["write",204],["read",204]],{"204":arg(23,4)},arg(23,4)),
    }
    for id_,reason in {227:"unknown_or_global_load",228:"nested_call",229:"control_flow_or_return",
                       230:"unsupported_opcode",231:"subobject_pointer"}.items():
        expected[id_]={"classification":reason,"effect":None}
    out={}
    for id_,row in calls.items():
        got=classify(m,200,row)
        require(got==expected[id_],"fixture_"+str(id_)+":"+repr(got))
        out[str(id_)]=got
    # Invalid input mutations are not shader validation claims.
    negatives=[((1,220,9999,202,20),"unresolved_signature"),
               ((2,221,110,203),"call_site_unresolved"),
               ((2,221,110,204),"call_type_mismatch"),
               ((2,221,110),"call_type_mismatch"),
               ((2,221),"invalid_call")]
    for row,reason in negatives:
        require(classify(m,200,row)=={"classification":reason,"effect":None},"malformed_control")
    return dict(status="AUTHORED_FUNCTION_POINTER_EFFECT_PASS",valid_calls=12,malformed_controls=5,
                admitted=7,rejected=5,observations=out,target="vulkan1.1",
                original_read=False,original_tracer_changed=False,barrier_relaxation=False,
                runtime=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="gt-function-pointer-") as d:
        s=Path(d)/"fixture.spvasm"; b=Path(d)/"fixture.spv"
        s.write_text(FIXTURE,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(s),"-o",str(b)],check=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(b)],check=True)
        o=calibrate(b.read_bytes())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_FUNCTION_POINTER_EFFECT "+json.dumps(o,sort_keys=True))

if __name__=="__main__":
    main()
