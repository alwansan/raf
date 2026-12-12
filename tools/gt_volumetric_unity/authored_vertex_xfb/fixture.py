#!/usr/bin/env python3
"""Authored-only six-lane vertex transform-feedback fixture; no original data."""
import argparse
import ctypes
from fractions import Fraction
import json
from pathlib import Path
import struct

CASES=56
REPEATS=3
VERTEX_STRIDE=32
UBO_SIZE=144
XFB_STRIDE=24
GUARD=24

def need(v,label):
    if not v: raise ValueError(label)

def bits(v):
    return struct.unpack("<I",struct.pack("<f",v))[0]

def flt(v):
    return struct.unpack("<f",struct.pack("<I",v))[0]

def normalized(v):
    return 0 if (v & 0x7fffffff)==0 else v

def rounded(q):
    if not q: return 0
    sign=0x80000000 if q<0 else 0
    q=abs(q)
    n,d=q.numerator,q.denominator
    e=n.bit_length()-d.bit_length()
    if (n<(d<<e) if e>=0 else (n<<(-e))<d): e-=1
    s=23-e
    if s>=0: n <<= s
    else: d <<= -s
    m,r=divmod(n,d)
    if 2*r>d or (2*r==d and m&1): m+=1
    if m==(1<<24): m>>=1; e+=1
    need(-126<=e<=127 and (1<<23)<=m<(1<<24),"non-normal oracle")
    return sign|((e+127)<<23)|(m-(1<<23))

def value(b):
    return Fraction(flt(b))

def vectors():
    base=[1.0]*5+[float(i+1)/32 for i in range(32)]
    out=[]
    for k in range(37):
        v=list(base);v[k]+=0.25;out.append(v)
    out.append(base)
    v=[0.0]*37
    v[:5]=[1+2**-23,1,1,1,0.75]
    v[5]=-1
    v[9]=1-2**-23
    out.append(v)
    for c in range(17):
        out.append([((c*19+k*13+k*k*3)%41-20)/16 for k in range(37)])
    need(len(out)==CASES,"fixture case count")
    return out

def assembly():
    # Capture actual BuiltIn Position and the Location=0 vec2; no SSBO mirror.
    lines=[
        'OpCapability Shader','OpCapability TransformFeedback',
        '%glsl = OpExtInstImport "GLSL.std.450"','OpMemoryModel Logical GLSL450',
        'OpEntryPoint Vertex %main "main" %attr %extra %position %varying',
        'OpExecutionMode %main Xfb',
        'OpDecorate %attr Location 2','OpDecorate %extra Location 5',
        'OpDecorate %extra Component 1',
        'OpDecorate %position BuiltIn Position',
        'OpDecorate %position XfbBuffer 0','OpDecorate %position XfbStride 24',
        'OpDecorate %position Offset 0',
        'OpDecorate %varying Location 0','OpDecorate %varying XfbBuffer 0',
        'OpDecorate %varying XfbStride 24','OpDecorate %varying Offset 16',
        'OpDecorate %arr ArrayStride 16','OpDecorate %params Block',
        'OpMemberDecorate %params 0 Offset 16',
        'OpDecorate %ubo DescriptorSet 0','OpDecorate %ubo Binding 3',
        'OpDecorate %separate_mul NoContraction','OpDecorate %separate_add NoContraction',
        '%void = OpTypeVoid','%fn = OpTypeFunction %void','%float = OpTypeFloat 32',
        '%v4 = OpTypeVector %float 4','%v2 = OpTypeVector %float 2','%uint = OpTypeInt 32 0',
    ]
    lines += ['%%i%d = OpConstant %%uint %d'%(i,i) for i in range(9)]
    lines += [
        '%arr = OpTypeArray %v4 %i8','%params = OpTypeStruct %arr',
        '%in4 = OpTypePointer Input %v4','%in1 = OpTypePointer Input %float',
        '%out4 = OpTypePointer Output %v4','%out2 = OpTypePointer Output %v2',
        '%up = OpTypePointer Uniform %params','%u4 = OpTypePointer Uniform %v4',
        '%attr = OpVariable %in4 Input','%extra = OpVariable %in1 Input',
        '%position = OpVariable %out4 Output','%varying = OpVariable %out2 Output',
        '%ubo = OpVariable %up Uniform','%main = OpFunction %void None %fn',
        '%entry = OpLabel','%a = OpLoad %v4 %attr','%b = OpLoad %float %extra',
    ]
    for i in range(8):
        lines += [f'%ptr{i} = OpAccessChain %u4 %ubo %i0 %i{i}',
                  f'%term{i} = OpLoad %v4 %ptr{i}']
    prev='%term0'
    for i in range(1,8):
        lines.append(f'%sum{i} = OpExtInst %v4 %glsl Fma %term{i} %a {prev}')
        prev=f'%sum{i}'
    lines += [
        '%ax = OpCompositeExtract %float %a 0',
        '%t1x = OpCompositeExtract %float %term1 0',
        '%t0x = OpCompositeExtract %float %term0 0',
        '%separate_mul = OpFMul %float %ax %t1x',
        '%separate_add = OpFAdd %float %separate_mul %t0x',
        '%pair = OpCompositeConstruct %v2 %b %separate_add',
        'OpStore %position %sum7','OpStore %varying %pair','OpReturn','OpFunctionEnd',
    ]
    return "\n".join(lines)+"\n"

def prepare(d):
    d.mkdir(parents=True,exist_ok=True)
    vertices=bytearray();uniforms=bytearray()
    for c,v in enumerate(vectors()):
        for r in range(REPEATS):
            vertices.extend(struct.pack("<8f",*v[:4],-123.0-r,v[4],77.0+r,511.0+c))
        uniforms.extend(struct.pack("<36f",91.0,-37.0,123.0,-11.0,*v[5:]))
    need(len(vertices)==CASES*REPEATS*VERTEX_STRIDE,"vertex bytes")
    need(len(uniforms)==CASES*UBO_SIZE,"uniform bytes")
    (d/"vertex.bin").write_bytes(vertices)
    (d/"uniform.bin").write_bytes(uniforms)
    (d/"capture.spvasm").write_text(assembly())

def oracle(v,u,host):
    # Independent host libm and exact rational round-to-nearest-even.
    p=list(u[:4]);hostp=list(p)
    for i in range(1,8):
        for k in range(4):
            t=u[i*4+k]
            p[k]=rounded(value(t)*value(v[k])+value(p[k]))
            hostp[k]=normalized(bits(host(flt(t),flt(v[k]),flt(hostp[k]))))
            need(p[k]==hostp[k],"host fmaf disagreement")
    prod=rounded(value(u[4])*value(v[0]))
    sep=rounded(value(prod)+value(u[0]))
    hp=bits(flt(u[4])*flt(v[0]))
    hs=normalized(bits(flt(hp)+flt(u[0])))
    need(sep==hs,"host separate disagreement")
    return tuple(p+[normalized(v[4]),sep])

def verify(d,prior,out):
    r=json.loads(prior.read_text())
    need(r["run"]==48949238182 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"],"prior receipt")
    old=r["observed"]
    need((old["output_matches"],old["node_matches"],old["synthetic_cases"],old["diagnostic_edges"])==(336,9856,56,65),"prior numeric population")
    need(all(r[k] is True for k in ("independent_aggregate_pass","private_cleanup_pass","plan_guard_pass","runner_guard_pass")),"prior guards")
    need(all(old[k] is False for k in ("original_spirv_executed","device","XAPK","production")),"prior scope")
    raw=(d/"capture.bin").read_bytes()
    vs=(d/"vertex.bin").read_bytes()
    us=(d/"uniform.bin").read_bytes()
    caps=json.loads((d/"caps.json").read_text())
    need(set(caps)=={"cpu_vulkan","transform_feedback","rte_float32_supported","signed_zero_inf_nan_float32_supported","denorm_preserve_float32_supported","denorm_flush_float32_supported","validation_errors","validation_warnings"},"capability schema")
    need(caps["cpu_vulkan"] and caps["transform_feedback"] and caps["validation_errors"]==0,"native capability")
    need(len(vs)==CASES*REPEATS*VERTEX_STRIDE and len(us)==CASES*UBO_SIZE,"input lengths")
    need(len(raw)==2*GUARD+CASES*REPEATS*XFB_STRIDE,"capture length")
    need(raw[:GUARD]==raw[-GUARD:]==b"\xa5"*GUARD,"guard corruption")
    host=ctypes.CDLL("libm.so.6").fmaf
    host.argtypes=[ctypes.c_float]*3;host.restype=ctypes.c_float
    expected=[]
    matches=0;per_lane=[0]*6;fused_match=0;separate_match=0
    for c in range(CASES):
        u=struct.unpack_from("<32I",us,c*UBO_SIZE+16)
        vv=vectors()[c]
        need(tuple(bits(x) for x in vv[5:])==u,"uniform fixture mismatch")
        first=None
        for rep in range(REPEATS):
            a=struct.unpack_from("<8I",vs,(c*REPEATS+rep)*VERTEX_STRIDE)
            v=(*a[:4],a[5])
            need(tuple(bits(x) for x in vv[:5])==v,"vertex fixture mismatch")
            want=oracle(v,u,host)
            if first is None:first=want;expected.append(want)
            need(first==want,"repeat expected")
            got=tuple(normalized(x) for x in struct.unpack_from("<6I",raw,GUARD+(c*REPEATS+rep)*XFB_STRIDE))
            for k,(g,w) in enumerate(zip(got,want)):
                if g==w:matches+=1;per_lane[k]+=1
            if c==38:
                need(want[0]==bits(-2**-46) and want[5]==0,"fused oracle distinction")
                fused_match+=got[0]==want[0];separate_match+=got[5]==0
    need(all(expected[k]!=expected[37] for k in range(37)),"basis endpoint visibility")
    # Check that an observed capture cannot pass by merely copying the baseline,
    # collapsing the Fma to two operations, or retaining the fill sentinel.
    need(expected[38][0]!=expected[38][5] and all(x!=0xa5a5a5a5 for row in expected for x in row),"negative controls")
    result=dict(status="AUTHORED_VERTEX_XFB_OBSERVED",prior_run=48949238182,cases=CASES,
        basis_cases=37,mixed_cases=19,vertices=CASES*REPEATS,position_lanes=4,varying_lanes=2,
        output_comparisons=CASES*REPEATS*6,output_matches=matches,per_lane_matches=per_lane,
        fused_cancellation_matches=fused_match,unfused_cancellation_matches=separate_match,
        exact_host_rational_parity=True,guard_bytes_intact=True,signed_zero_normalized=True,
        finite_normal_or_zero_only=True,authored_capture_pass=(matches==CASES*REPEATS*6 and fused_match==separate_match==REPEATS),
        explicit_float_execution_modes=False,original_source_acquired=False,original_spirv_executed=False,
        original_vertex_binding_verified=False,device_float_controls_verified=False,production=False,game=False,device=False,XAPK=False,**caps)
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_VERTEX_XFB_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["prepare","verify"])
    p.add_argument("--dir",type=Path,required=True)
    p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.mode=="prepare":prepare(a.dir)
    else:verify(a.dir,a.prior,a.out)
