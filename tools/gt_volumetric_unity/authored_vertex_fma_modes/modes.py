#!/usr/bin/env python3
"""Source-free Fma execution-mode differential using the accepted Xfb transport."""
import argparse
import ctypes
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"authored_vertex_xfb"))
import fixture as base

ARMS=("legacy_fma","decorated_fma","explicit_split")
N=56
R=3
CATS=("common","fused_only","split_only","mixed_policy","outside_models")
CAP_KEYS={"cpu_vulkan","transform_feedback","rte_float32_supported","signed_zero_inf_nan_float32_supported",
          "denorm_preserve_float32_supported","denorm_flush_float32_supported","validation_errors","validation_warnings"}

def need(v,label):
    if not v:raise ValueError(label)

def vectors():
    rows=[]
    eps=2**-23
    # Four independently varying cancellation patterns at each of seven steps.
    # Exactly one term is nonzero, all other steps must preserve the result.
    for step in range(1,8):
        for pattern in range(4):
            v=[0.0]*37
            v[4]=(step*4+pattern+1)/32
            for lane in range(4):
                k=1+((step*5+pattern*7+lane*3)%31)
                sign=-1 if (pattern+lane)%2 else 1
                v[lane]=sign*(1+k*eps)
                v[5+lane]=-sign
                v[5+step*4+lane]=1-k*eps
            rows.append(("single",step,v))
    # Exactly representable dyadic controls exercise the same bound inputs.
    for v in base.vectors()[:12]:
        rows.append(("exact",0,v))
    # Multiple nonzero terms permit distinct per-step rounding decisions.
    for n in range(16):
        v=[0.0]*37
        v[4]=(n+1)/16
        for lane in range(4):
            k=1+((n*3+lane*5)%31)
            sign=-1 if (n+lane)%2 else 1
            v[lane]=sign*(1+k*eps)
            v[5+lane]=-sign
            terms=[1-k*eps,0.5,-0.5,1-(k+1)*eps,-1,0.25,-0.25]
            # Vary the order of the exact cancelling half/quarter pairs.
            if n%2:terms[1],terms[2]=terms[2],terms[1]
            if n%4>=2:terms[5],terms[6]=terms[6],terms[5]
            for i,t in enumerate(terms,1):v[5+i*4+lane]=t
        rows.append(("multi",0,v))
    need(len(rows)==N,"case count")
    return rows

def asm(arm):
    text=base.assembly()
    anchor="OpDecorate %separate_mul NoContraction\n"
    need(text.count(anchor)==1,"decoration anchor")
    if arm=="legacy_fma":return text
    decorations=[]
    for i in range(1,8):
        prev="%term0" if i==1 else f"%sum{i-1}"
        old=f"%sum{i} = OpExtInst %v4 %glsl Fma %term{i} %a {prev}\n"
        need(text.count(old)==1,"fma anchor")
        decorations.append(f"OpDecorate %sum{i} NoContraction\n")
        if arm=="explicit_split":
            decorations.append(f"OpDecorate %mul{i} NoContraction\n")
            text=text.replace(old,f"%mul{i} = OpFMul %v4 %term{i} %a\n%sum{i} = OpFAdd %v4 %mul{i} {prev}\n")
        else:need(arm=="decorated_fma","arm")
    return text.replace(anchor,"".join(decorations)+anchor)

def host_fma():
    f=ctypes.CDLL("libm.so.6").fmaf
    f.argtypes=[ctypes.c_float]*3;f.restype=ctypes.c_float
    return f

def split(a,b,c):
    prod=base.rounded(base.value(a)*base.value(b))
    add=base.rounded(base.value(prod)+base.value(c))
    hp=base.normalized(base.bits(base.flt(a)*base.flt(b)))
    ha=base.normalized(base.bits(base.flt(hp)+base.flt(c)))
    need((prod,add)==(hp,ha),"host split oracle disagreement")
    return add

def fused(a,b,c,host):
    q=base.rounded(base.value(a)*base.value(b)+base.value(c))
    need(q==base.normalized(base.bits(host(base.flt(a),base.flt(b),base.flt(c)))),"host fused oracle disagreement")
    return q

def model(v,u,host):
    f=list(u[:4]);s=list(f);possible=[{x} for x in f]
    for i in range(1,8):
        for lane in range(4):
            a=u[i*4+lane];b=v[lane]
            f[lane]=fused(a,b,f[lane],host)
            s[lane]=split(a,b,s[lane])
            possible[lane]={y for c in possible[lane] for y in (fused(a,b,c,host),split(a,b,c))}
            need(len(possible[lane])<=128,"rounding state bound")
    other=[base.normalized(v[4]),split(u[4],v[0],u[0])]
    need(tuple(f+other)==base.oracle(v,u,host),"prior fused oracle parity")
    return [(f[i],s[i],possible[i]) for i in range(4)]+[(x,x,{x}) for x in other]

def inputs():
    vs=bytearray();us=bytearray()
    for c,(_,_,v) in enumerate(vectors()):
        for r in range(R):vs.extend(struct.pack("<8f",*v[:4],-123.0-r,v[4],77.0+r,511.0+c))
        us.extend(struct.pack("<36f",91.0,-37.0,123.0,-11.0,*v[5:]))
    return bytes(vs),bytes(us)

def expected(vs,us):
    host=host_fma();result=[]
    for i,(group,step,vector) in enumerate(vectors()):
        a=struct.unpack_from("<8I",vs,i*R*32)
        v=(*a[:4],a[5]);u=struct.unpack_from("<32I",us,i*144+16)
        need(v==tuple(base.bits(x) for x in vector[:5]) and u==tuple(base.bits(x) for x in vector[5:]),"fixture input identity")
        values=model(v,u,host)
        if group=="single":
            for f,s,p in values[:4]:need(f!=s and s==0 and p=={f,s},"single-step cancellation control")
        if group=="exact":
            need(all(f==s and p=={f} for f,s,p in values),"exact dyadic control")
        for r in range(R):
            a=struct.unpack_from("<8I",vs,(i*R+r)*32)
            need((*a[:4],a[5])==v,"repeat identity")
        result.append((group,step,values))
    return result

def prepare(d):
    vs,us=inputs()
    expected(vs,us)
    for arm in ARMS:
        p=d/arm;p.mkdir(parents=True,exist_ok=True)
        (p/"vertex.bin").write_bytes(vs);(p/"uniform.bin").write_bytes(us);(p/"capture.spvasm").write_text(asm(arm))
    print("GT_AUTHORED_FMA_MODE_FIXTURES_READY")

def classify(got,f,s,possible):
    if got==f==s:return "common"
    if got==f:return "fused_only"
    if got==s:return "split_only"
    if got in possible:return "mixed_policy"
    return "outside_models"

def empty():
    return {k:0 for k in CATS}

def verify(d,prior,out):
    prior=json.loads(prior.read_text())
    o=prior["observed"]
    need(prior["run"]==48956383374 and prior["status"]=="ACTUAL_AUTHORED_VERTEX_XFB_NEGATIVE_FUSED_CALIBRATION","prior run")
    need(prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"] and prior["plan_guard_pass"],"prior evidence")
    need((o["output_matches"],o["output_comparisons"],o["fused_cancellation_matches"],o["unfused_cancellation_matches"])==(1005,1008,0,3) and not o["authored_capture_pass"],"prior negative")
    vs,us=inputs();expect=expected(vs,us);arms={};raws={};all_caps=[]
    for arm in ARMS:
        p=d/arm;raw=(p/"capture.bin").read_bytes();caps=json.loads((p/"caps.json").read_text())
        need(set(caps)==CAP_KEYS and caps["cpu_vulkan"] and caps["transform_feedback"] and caps["validation_errors"]==0,"native caps")
        need((p/"vertex.bin").read_bytes()==vs and (p/"uniform.bin").read_bytes()==us,"same inputs")
        need(len(raw)==48+N*R*24 and raw[:24]==raw[-24:]==b"\xa5"*24,"guard")
        total=empty();single=empty();per_step=[empty() for _ in range(7)];group_counts={g:empty() for g in ("single","exact","multi")}
        fused_matches=split_matches=0;varying_matches=0;stable=True;records=[]
        for i,(group,step,values) in enumerate(expect):
            first=None
            for r in range(R):
                got=tuple(base.normalized(x) for x in struct.unpack_from("<6I",raw,24+(i*R+r)*24))
                if first is None:first=got
                if got!=first:stable=False
                records.append(got)
                for lane,(g,(f,s,possible)) in enumerate(zip(got,values)):
                    category=classify(g,f,s,possible)
                    total[category]+=1;group_counts[group][category]+=1
                    fused_matches+=g==f;split_matches+=g==s
                    if lane>=4:varying_matches+=g==f==s
                    if group=="single" and lane<4:
                        single[category]+=1;per_step[step-1][category]+=1
        need(sum(total.values())==1008 and sum(single.values())==336 and all(sum(x.values())==48 for x in per_step),"partition")
        arms[arm]=dict(categories=total,groups=group_counts,single_position=single,per_step=per_step,
                       fused_model_matches=fused_matches,split_model_matches=split_matches,
                       varying_matches=varying_matches,repeat_stable=stable,guard_bytes_intact=True,
                       capabilities=caps)
        raws[arm]=records;all_caps.append(caps)
    cross={}
    for i,a in enumerate(ARMS):
        for b in ARMS[i+1:]:
            cross[a+"__"+b]=sum(x==y for l,r in zip(raws[a],raws[b]) for x,y in zip(l,r))
    split_ok=arms["explicit_split"]["split_model_matches"]==1008
    transport_ok=all(a["varying_matches"]==336 and a["groups"]["exact"]["common"]==216 and a["repeat_stable"] for a in arms.values())
    # Outside-model outputs remain negative observations rather than being relabelled as equivalent.
    result=dict(status="AUTHORED_VERTEX_FMA_MODES_OBSERVED",prior_run=48956383374,
                arms=arms,cross_arm_bit_matches=cross,cases_per_arm=56,single_cases=28,exact_cases=12,
                multistep_cases=16,vertices_per_arm=168,output_comparisons_per_arm=1008,
                total_output_comparisons=3024,single_position_comparisons_per_arm=336,
                explicit_split_control_pass=split_ok,transport_controls_pass=transport_ok,
                matching_capabilities=all(x==all_caps[0] for x in all_caps),
                signed_zero_normalized=True,finite_normal_or_zero_only=True,
                exact_host_rational_parity=True,original_source_acquired=False,original_spirv_executed=False,
                original_numeric_equivalence_verified=False,device_float_controls_verified=False,
                production=False,game=False,device=False,XAPK=False)
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_VERTEX_FMA_MODES_OBSERVED")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["prepare","verify"])
    p.add_argument("--dir",type=Path,required=True);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.mode=="prepare":prepare(a.dir)
    else:verify(a.dir,a.prior,a.out)
