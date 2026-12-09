"""Source-free SPIR-V direct-call boundary calibration. Never admits original shaders.

Positive structural dependency only. This deliberately does not modify the
production tracer or relax its opaque call barrier.
"""
import argparse
import json
import struct
import subprocess
import tempfile
from pathlib import Path

FIXTURE = """OpCapability Shader
OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %200 "main"
OpExecutionMode %200 LocalSize 1 1 1
%1 = OpTypeVoid
%2 = OpTypeFloat 32
%3 = OpTypeVector %2 4
%4 = OpTypePointer Function %2
%5 = OpTypePointer Private %2
%7 = OpTypeFunction %1
%8 = OpTypeFunction %2 %2
%9 = OpTypeFunction %3 %3
%10 = OpTypeFunction %2 %2 %2
%11 = OpTypeFunction %2 %4
%20 = OpConstant %2 1
%21 = OpConstant %2 2
%23 = OpConstantComposite %3 %20 %21 %20 %21
%24 = OpConstantComposite %3 %21 %20 %21 %20
%30 = OpVariable %5 Private %20
%100 = OpFunction %2 None %8
%101 = OpFunctionParameter %2
%102 = OpLabel
%103 = OpFNegate %2 %101
OpReturnValue %103
OpFunctionEnd
%110 = OpFunction %3 None %9
%111 = OpFunctionParameter %3
%112 = OpLabel
%113 = OpVectorShuffle %3 %111 %111 3 1 0 2
OpReturnValue %113
OpFunctionEnd
%120 = OpFunction %2 None %10
%121 = OpFunctionParameter %2
%122 = OpFunctionParameter %2
%123 = OpLabel
%124 = OpFAdd %2 %121 %122
OpReturnValue %124
OpFunctionEnd
%130 = OpFunction %2 None %11
%131 = OpFunctionParameter %4
%132 = OpLabel
%133 = OpLoad %2 %131
OpReturnValue %133
OpFunctionEnd
%140 = OpFunction %2 None %8
%141 = OpFunctionParameter %2
%142 = OpLabel
%143 = OpLoad %2 %30
OpReturnValue %143
OpFunctionEnd
%150 = OpFunction %2 None %8
%151 = OpFunctionParameter %2
%152 = OpLabel
OpStore %30 %151
OpReturnValue %151
OpFunctionEnd
%160 = OpFunction %2 None %8
%161 = OpFunctionParameter %2
%162 = OpLabel
%163 = OpFunctionCall %2 %100 %161
OpReturnValue %163
OpFunctionEnd
%170 = OpFunction %2 None %8
%171 = OpFunctionParameter %2
%172 = OpLabel
OpBranch %173
%173 = OpLabel
OpReturnValue %171
OpFunctionEnd
%180 = OpFunction %2 None %8
%181 = OpFunctionParameter %2
%182 = OpLabel
OpReturnValue %20
OpFunctionEnd
%190 = OpFunction %3 None %9
%191 = OpFunctionParameter %3
%192 = OpLabel
%193 = OpCompositeExtract %2 %191 2
%194 = OpCompositeExtract %2 %191 0
%195 = OpCompositeConstruct %3 %193 %194 %20 %193
OpReturnValue %195
OpFunctionEnd
%300 = OpFunction %2 None %8
%301 = OpFunctionParameter %2
%302 = OpLabel
%303 = OpFRem %2 %301 %21
OpReturnValue %303
OpFunctionEnd
%200 = OpFunction %1 None %7
%201 = OpLabel
%202 = OpVariable %4 Function
OpStore %202 %20
%220 = OpFunctionCall %2 %100 %20
%221 = OpFunctionCall %3 %110 %23
%222 = OpFunctionCall %2 %120 %20 %21
%223 = OpFunctionCall %2 %130 %202
%224 = OpFunctionCall %2 %140 %20
%225 = OpFunctionCall %2 %150 %21
%226 = OpFunctionCall %2 %160 %20
%227 = OpFunctionCall %2 %170 %20
%228 = OpFunctionCall %2 %180 %20
%229 = OpFunctionCall %3 %110 %24
%230 = OpFunctionCall %3 %190 %23
%231 = OpFunctionCall %2 %300 %20
%232 = OpFunctionCall %2 %120 %220 %220
OpReturn
OpFunctionEnd
"""

def require(ok, message):
    if not ok:
        raise ValueError(message)

def instructions(raw):
    require(20 <= len(raw) <= 1024 * 1024 and len(raw) % 4 == 0, "binary_bound")
    words = struct.unpack("<" + "I" * (len(raw)//4), raw)
    require(words[0] == 0x07230203 and words[4] == 0 and 0 < words[3] < 100000, "header")
    i = 5
    rows = []
    while i < len(words):
        n, op = words[i] >> 16, words[i] & 65535
        require(n > 0 and i+n <= len(words), "instruction_bound")
        rows.append((op, tuple(words[i+1:i+n])))
        i += n
    return rows

class Module:
    # The real binary must first pass spirv-val. Malformed test mutations are
    # separately labelled as parser controls, not valid SPIR-V modules.
    def __init__(self, rows):
        self.types, self.values, self.functions, self.constants = {}, {}, {}, {}
        current = None
        typed = {41,42,43,44,46,55,57,59,61,77,79,80,81,82,83,127,129,131,133,136,140}
        for op, a in rows:
            if op in (19,20,21,22,23,24,28,29,30,32,33):
                require(bool(a) and a[0] not in self.types, "duplicate_type")
                self.types[a[0]] = (op, a[1:])
            if op in typed:
                require(len(a) >= 2 and a[1] not in self.values, "duplicate_value")
                self.values[a[1]] = a[0]
            if op == 43 and current is None and len(a) == 3:
                self.constants[a[1]] = a[0]
            if op == 54:
                require(current is None and len(a) == 4 and a[1] not in self.functions, "function_boundary")
                current = a[1]
                self.functions[current] = (a, [])
            elif op == 56:
                require(current is not None and not a, "function_end")
                current = None
            elif current is not None:
                self.functions[current][1].append((op, a))
        require(current is None, "unterminated_function")

    def width(self, t):
        op, a = self.types.get(t, (0, ()))
        if op == 22 and a == (32,):
            return 1
        if op == 23 and len(a) == 2 and a[1] in (2,3,4) and self.types.get(a[0]) == (22,(32,)):
            return a[1]
        return None

    def signature(self, fn):
        if fn not in self.functions:
            return None
        head, rows = self.functions[fn]
        ret, _, _, sig = head
        op, a = self.types.get(sig,(0,()))
        if op != 33 or not a or a[0] != ret:
            return None
        params = []
        i = 0
        while i < len(rows) and rows[i][0] == 55:
            p = rows[i][1]
            if len(p) != 2:
                return None
            params.append(p)
            i += 1
        if tuple(p[0] for p in params) != a[1:]:
            return None
        return ret, params, rows[i:]

    def summarize(self, fn):
        sig = self.signature(fn)
        if sig is None:
            return "unresolved_callee_or_signature", None
        ret, params, body = sig
        if any(self.types.get(t,(0,()))[0] == 32 for t, _ in params):
            return "pointer_parameter", None
        if self.width(ret) is None or any(self.width(t) is None for t, _ in params):
            return "unsupported_type", None
        if not body or body[0][0] != 248 or sum(op == 248 for op,_ in body) != 1 or body[-1][0] != 254:
            return "control_flow_or_return", None
        if len(body) > 256:
            return "body_bound", None
        # Map each local SSA lane to exact formal parameter lanes. Only
        # literal scalar float constants and earlier local definitions allowed.
        env = {id_: tuple(frozenset({(slot, lane)}) for lane in range(self.width(t)))
               for slot,(t,id_) in enumerate(params)}
        env.update({id_: (frozenset(),) for id_,t in self.constants.items() if self.width(t) == 1})
        def operand(id_):
            return env.get(id_)
        for op, a in body[1:-1]:
            if op == 57:
                return "nested_call", None
            if op == 61:
                return "memory_read", None
            if op == 62:
                return "memory_write", None
            if op not in (79,80,81,83,127,129,131,133,136) or len(a) < 3:
                return "unsupported_opcode", None
            t,id_,*arg = a
            w = self.width(t)
            if w is None or id_ in env:
                return "unsupported_result", None
            if op in (83,127) and len(arg) == 1 and self.values.get(arg[0]) == t and operand(arg[0]) is not None:
                value = operand(arg[0])
            elif op in (129,131,133,136) and len(arg) == 2 and all(self.values.get(x)==t and operand(x) is not None for x in arg):
                value = tuple(x|y for x,y in zip(operand(arg[0]),operand(arg[1]),strict=True))
            elif op == 79 and len(arg) == w+2 and w > 1 and all(operand(x) is not None and self.width(self.values.get(x)) in (2,3,4) for x in arg[:2]):
                pool = operand(arg[0])+operand(arg[1])
                if any(i >= len(pool) for i in arg[2:]):
                    return "unsupported_shuffle", None
                value = tuple(pool[i] for i in arg[2:])
            elif op == 80 and w > 1 and len(arg)==w and all(self.width(self.values.get(x))==1 and operand(x) is not None for x in arg):
                value = tuple(operand(x)[0] for x in arg)
            elif op == 81 and w == 1 and len(arg)==2 and operand(arg[0]) is not None and len(operand(arg[0]))>1 and arg[1]<len(operand(arg[0])):
                value = (operand(arg[0])[arg[1]],)
            else:
                return "unresolved_operand_or_shape", None
            if len(value)!=w:
                return "result_lane_shape", None
            env[id_] = value
        a = body[-1][1]
        if len(a)!=1 or self.values.get(a[0])!=ret or operand(a[0]) is None:
            return "unresolved_return", None
        return "pure_single_block", operand(a[0])

    def call(self, row):
        if len(row)<3:
            return "invalid_call", None
        ret, _, fn, *args = row
        sig = self.signature(fn)
        if sig is None:
            return "unresolved_callee_or_signature", None
        expected, params, _ = sig
        if ret != expected or len(args)!=len(params) or any(self.values.get(x)!=p[0] for x,p in zip(args,params,strict=True)):
            return "call_type_mismatch", None
        reason, formal = self.summarize(fn)
        if formal is None:
            return reason, None
        return reason, [sorted({(args[p],l) for p,l in lane}) for lane in formal]

def calibrate(raw):
    rows = instructions(raw)
    m = Module(rows)
    calls = {a[1]:a for op,a in m.functions[200][1] if op==57}
    require(set(calls)==set(range(220,233)), "authored_call_population")
    expected = {
        220: ("pure_single_block", [[(20,0)]]),
        221: ("pure_single_block", [[(23,3)],[(23,1)],[(23,0)],[(23,2)]]),
        222: ("pure_single_block", [[(20,0),(21,0)]]),
        223: ("pointer_parameter", None),
        224: ("memory_read", None),
        225: ("memory_write", None),
        226: ("nested_call", None),
        227: ("control_flow_or_return", None),
        228: ("pure_single_block", [[]]),
        229: ("pure_single_block", [[(24,3)],[(24,1)],[(24,0)],[(24,2)]]),
        230: ("pure_single_block", [[(23,2)],[(23,0)],[],[(23,2)]]),
        231: ("unsupported_opcode", None),
        232: ("pure_single_block", [[(220,0)]]),
    }
    result = {}
    for id_, exp in expected.items():
        observed = m.call(calls[id_])
        require(observed==exp, "authored_call_control_"+str(id_)+":"+repr(observed))
        result[str(id_)] = {"classification": observed[0], "argument_lane_dependencies": observed[1]}
    # Invalid inputs tested without claiming they are valid shader binaries.
    mutations = [
        ((2,999,9999,20), "unresolved_callee_or_signature"),
        ((3,999,100,20), "call_type_mismatch"),
        ((2,999,100,23), "call_type_mismatch"),
        ((2,999,120,20), "call_type_mismatch"),
        ((2,999,100,9999), "call_type_mismatch"),
        ((2,999), "invalid_call"),
    ]
    for row, exp in mutations:
        require(m.call(row)==(exp,None), "malformed_call_control")
    admitted = sum(v["classification"]=="pure_single_block" for v in result.values())
    require(admitted==7 and len(result)-admitted==6, "classification_population")
    return dict(status="AUTHORED_DIRECT_CALL_BOUNDARY_PASS", valid_binary_controls=len(expected),
                malformed_call_controls=len(mutations), admitted_pure_calls=admitted,
                rejected_valid_calls=len(result)-admitted, observations=result,
                validated_target="vulkan1.1", original_shader_read=False,
                original_tracer_changed=False, negative_nonuse_proven=False,
                runtime=False, production=False, device=False, XAPK=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="gt-call-boundary-") as d:
        src=Path(d)/"authored.spvasm"; binary=Path(d)/"authored.spv"
        src.write_text(FIXTURE,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(src),"-o",str(binary)],check=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(binary)],check=True)
        observed=calibrate(binary.read_bytes())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(observed,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_DIRECT_CALL_BOUNDARY "+json.dumps(observed,sort_keys=True))

if __name__=="__main__":
    main()
