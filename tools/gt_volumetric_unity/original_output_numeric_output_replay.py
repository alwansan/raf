"""Finite synthetic binary32 replay of the certified symbolic output graph.

Two numerical paths: exact rational rounding on the DAG, and independently
decoded original instruction lanes with host libm fmaf. Shared inputs are
only authenticated memory/selected-return/interface witnesses. This does not
execute the original SPIR-V, measure device float controls, or validate a
rebuilt shader. Signed zero is deliberately normalized; nonfinite results
are rejected. Only aggregate test counts leave the private runner.
"""
import argparse
import ctypes
import ctypes.util
import json
import math
import random
import struct
import sys
import tempfile
from fractions import Fraction
from pathlib import Path
from tools.gt_volumetric_unity import original_output_symbolic_output_dag as symbolic
from tools.gt_volumetric_unity import original_output_private_input_edge_overlay as prior
from tools.gt_volumetric_unity import original_output_selected_uniform_join as uniform
from tools.gt_volumetric_unity import original_output_input_interface_identity as interface
from tools.gt_volumetric_unity import original_output_private_call_join as join
from tools.gt_volumetric_unity import original_output_private_switch_selection as selection
from tools.gt_volumetric_unity import authored_switch_uniform_accessor as switch
from tools.gt_volumetric_unity.audit import need, read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-original-output-symbolic-output-dag-actual-48948390311.json")
ALIASES={"memory","copy","shuffle","selected_uniform","construct","extract","insert"}
ALLOWED=ALIASES|{"input","uniform","literal","fadd","fsub","fmul","fma","fdiv","negate","vector_scalar"}


def unpack(bits):
    need(type(bits) is int and 0<=bits<2**32 and bits&0x7f800000!=0x7f800000,"numeric_finite")
    return struct.unpack("<f",struct.pack("<I",bits))[0]


def pack(x):
    need(math.isfinite(x),"numeric_finite")
    b=struct.unpack("<I",struct.pack("<f",x))[0]
    need(b&0x7f800000!=0x7f800000,"numeric_finite")
    return 0 if b==0x80000000 else b


def rational(bits):
    sign=-1 if bits>>31 else 1
    exponent=(bits>>23)&255
    need(exponent!=255,"numeric_finite")
    significand=(bits&0x7fffff)|(0x800000 if exponent else 0)
    e=(exponent-127 if exponent else -126)-23
    return sign*Fraction(significand)*(Fraction(2)**e)


def nearest(x):
    """Round finite rational to binary32, round-to-nearest ties-even."""
    if not x:return 0
    sign=0x80000000 if x<0 else 0
    x=abs(x);n,d=x.numerator,x.denominator
    e=n.bit_length()-d.bit_length()
    if x<Fraction(2)**e:e-=1
    shift=23-max(e,-126)
    scaled=x*Fraction(2)**shift
    q,r=divmod(scaled.numerator,scaled.denominator)
    if 2*r>scaled.denominator or 2*r==scaled.denominator and q%2:q+=1
    if e<-126:
        need(q<=0x800000,"numeric_subnormal")
        return sign|q if q else 0
    if q==0x1000000:e+=1;q>>=1
    need(-126<=e<=127 and 0x800000<=q<0x1000000,"numeric_round_bound")
    return sign|((e+127)<<23)|(q-0x800000)


class Host:
    def __init__(self):
        path=ctypes.util.find_library("m");need(bool(path),"numeric_libm")
        self.lib=ctypes.CDLL(path);self.fmaf=self.lib.fmaf
        self.fmaf.argtypes=[ctypes.c_float]*3;self.fmaf.restype=ctypes.c_float

    def calc(self,tag,bits):
        v=[unpack(b) for b in bits]
        if tag=="fma":return pack(self.fmaf(*v))
        if tag=="fadd":return pack(v[0]+v[1])
        if tag=="fsub":return pack(v[0]-v[1])
        if tag in ("fmul","vector_scalar"):return pack(v[0]*v[1])
        if tag=="fdiv":return pack(v[0]/v[1])
        if tag=="negate":return pack(-v[0])
        raise ValueError("numeric_host_opcode")


def exact(tag,bits):
    v=[rational(x) for x in bits]
    if tag=="fma":return nearest(v[0]*v[1]+v[2])
    if tag=="fadd":return nearest(v[0]+v[1])
    if tag=="fsub":return nearest(v[0]-v[1])
    if tag in ("fmul","vector_scalar"):return nearest(v[0]*v[1])
    if tag=="fdiv":return nearest(v[0]/v[1])
    if tag=="negate":return nearest(-v[0])
    raise ValueError("numeric_exact_opcode")


def leaf_key(tag,leaf):
    if tag=="input":return ("input",leaf[2])
    if tag=="uniform":return ("uniform",leaf[2])
    raise ValueError("numeric_leaf_kind")


def eval_dag(d,k,values,memo):
    if k in memo:return memo[k]
    tag,children,leaf=d.nodes[k]
    need(tag in ALLOWED and d.float32(k[0]),"numeric_dag_unsupported")
    if tag in ("input","uniform"):
        b=values[leaf_key(tag,leaf)]
    elif tag=="literal":
        b=pack(unpack(leaf[2]))
    else:
        args=[eval_dag(d,x,values,memo) for x in children]
        if tag in ALIASES:
            need(len(args)==1,"numeric_alias_arity");b=args[0]
        else:b=exact(tag,args)
    memo[k]=b
    return b


class Raw:
    """Decode the typed instruction operands separately, without DAG nodes."""
    def __init__(self,ix,types,ops,constants,imports,targets,edges,values,host):
        self.ix,self.types,self.ops,self.constants,self.imports,self.targets,self.edges=ix,types,ops,constants,imports,targets,edges
        self.values=values;self.host=host;self.memo={};self.active=set();self.returns={}

    def width(self,i):
        return self.ix.m.width(self.ops[i][1]) if i in self.ops else 0

    def eval(self,k):
        if k in self.memo:return self.memo[k]
        need(k not in self.active and len(self.active)<256 and len(self.memo)<100000,"numeric_raw_bound")
        self.active.add(k)
        i,n=k;op,t,a=self.ops[i];w=self.width(i)
        tp,ta=self.types[t];scalar=ta[0] if tp==23 else t
        need(self.types[scalar]==(22,(32,)) and w in (1,2,3,4) and 0<=n<w,"numeric_raw_type")
        get=lambda v,j:self.eval((v,j))
        if k in self.targets:
            identity=uniform.target_origin(self.ix,self.ops,k);b=self.values["uniform",identity]
        elif op==61:
            if k in self.edges:b=self.eval(self.edges[k])
            else:
                o,identity=interface.identify(self.ix,i,n)
                need(identity is not None and o["entry_stage"]=="vertex","numeric_raw_input")
                b=self.values["input",identity]
        elif op==57:
            if i not in self.returns:self.returns[i]=uniform.selected(self.ix,i) or {}
            j,m,origin=self.returns[i][k]
            need((j,m) in self.targets and uniform.target_origin(self.ix,self.ops,(j,m))==origin,"numeric_raw_call")
            b=get(j,m)
        elif op==43 and w==1 and len(a)==1:b=pack(unpack(a[0]))
        elif op==46 and not a:b=0
        elif op==44 and len(a)==w:b=get(a[n],0)
        elif op==83 and len(a)==1:b=get(a[0],n)
        elif op==127 and len(a)==1:b=self.host.calc("negate",[get(a[0],n)])
        elif op in (129,131,133,136) and len(a)==2:
            b=self.host.calc({129:"fadd",131:"fsub",133:"fmul",136:"fdiv"}[op],[get(a[0],n),get(a[1],n)])
        elif op==142 and len(a)==2:b=self.host.calc("vector_scalar",[get(a[0],n),get(a[1],0)])
        elif op==12 and len(a)==5 and self.imports.get(a[0])=="GLSL.std.450" and a[1]==50:
            b=self.host.calc("fma",[get(a[2],n),get(a[3],n),get(a[4],n)])
        elif op==79 and len(a)==2+w:
            selector=a[2+n];left=self.width(a[0]);right=self.width(a[1])
            need(0<=selector<left+right,"numeric_raw_shuffle")
            b=get(a[0],selector) if selector<left else get(a[1],selector-left)
        elif op==80:
            j=n
            for v in a:
                width=self.width(v)
                if j<width:b=get(v,j);break
                j-=width
            else:raise ValueError("numeric_raw_construct")
        elif op in (77,81) and len(a)==2 and w==1:
            j=a[1] if op==81 else self.constants.get(a[1])
            need(type(j) is int,"numeric_raw_extract");b=get(a[0],j)
        elif op==82 and len(a)==3:
            b=get(a[0],0) if n==a[2] else get(a[1],n)
        else:raise ValueError("numeric_raw_unsupported")
        self.active.remove(k);self.memo[k]=b
        return b


def vectors(keys):
    yield {k:0 for k in keys}
    yield {k:pack(1.0) for k in keys}
    yield {k:pack(-1.0 if i%2 else 1.0) for i,k in enumerate(keys)}
    for chosen in keys:yield {k:pack(1.0) if k==chosen else 0 for k in keys}
    rng=random.Random(20261212)
    for _ in range(16):yield {k:pack(rng.randint(-127,127)/16) for k in keys}


def replay(ix,types,ops,constants,imports,seeds,targets,edges,classes):
    d=symbolic.Dag(ix,types,ops,constants,imports,targets,edges)
    sinks=[(i,n) for label,i,base in seeds for n in range(d.width(i))]
    need(sinks and len(set(sinks))==len(sinks),"numeric_sinks")
    for k in sinks:d.walk(k)
    need(all(tag in ALLOWED and d.float32(k[0]) for k,(tag,_,_) in d.nodes.items()),"numeric_dag_unsupported")
    keys=sorted({leaf_key(tag,leaf) for tag,_,leaf in d.nodes.values() if tag in ("input","uniform")})
    need(keys and len(keys)<=100000,"numeric_keys")
    host=Host();cases=0;node_matches=0;output_matches=0
    for values in vectors(keys):
        memo={};raw=Raw(ix,types,ops,constants,imports,targets,edges,values,host)
        for k in sinks:
            need(eval_dag(d,k,values,memo)==raw.eval(k),"numeric_sink_mismatch");output_matches+=1
        need(set(memo)==set(raw.memo)==set(d.nodes) and memo==raw.memo,"numeric_node_mismatch")
        node_matches+=len(memo);cases+=1
    return dict(synthetic_cases=cases,basis_cases=len(keys),mixed_cases=19,
        input_identities=sum(k[0]=="input" for k in keys),uniform_identities=sum(k[0]=="uniform" for k in keys),
        sink_lanes=len(sinks),unique_nodes=len(d.nodes),diagnostic_edges=len(edges),
        output_comparisons=cases*len(sinks),output_matches=output_matches,
        node_comparisons=cases*len(d.nodes),node_matches=node_matches,
        exact_rounding_host_parity=True,independent_raw_operand_decode=True,finite_only=True,signed_zero_normalized=True)


def calibrate(out):
    host=Host()
    tests=[
        ("fadd",[0x3f800000,0x33800000],0x3f800000),
        ("fadd",[0x3f800001,0x33800000],0x3f800002),
        ("fmul",[0x3fc00000,0xc0000000],0xc0400000),
        ("fma",[0x3f800001,0x3f7ffffe,0xbf800000],0xa8800000),
        ("fma",[0x40000000,0x40400000,0x3f800000],0x40e00000),
        ("fmul",[0x00800000,0x3f000000],0x00400000),
        ("fadd",[0x3f800000,0xbf800000],0),
        ("fsub",[0x40800000,0x3f800000],0x40400000),
    ]
    for tag,bits,want in tests:need(exact(tag,bits)==host.calc(tag,bits)==want,"numeric_primitive_control")
    a,b,c=tests[3][1]
    need(host.calc("fadd",[host.calc("fmul",[a,b]),c])==0 and host.calc("fma",[a,b,c])!=0,"numeric_fused_control")
    cases={}
    with tempfile.TemporaryDirectory(prefix="gt-numeric-output-") as d:
        for mode in ("location","fma","uniform"):
            if mode=="uniform":
                s=switch.FIXTURE;seed=920
                targets={(i,0):(0,(2,n)) for n,i in enumerate((1075,1077,1079,1081))}
            else:
                s=prior.fixture("location");seed=320;targets={}
                if mode=="fma":
                    s=s.replace("OpMemoryModel Logical GLSL450","%500 = OpExtInstImport \"GLSL.std.450\"\nOpMemoryModel Logical GLSL450",1)
                    s=s.replace("%320 = OpLoad %4 %22","%320 = OpLoad %4 %22\n%321 = OpVectorShuffle %4 %320 %320 0 0 0 0\n%322 = OpExtInst %4 %500 Fma %320 %321 %320\n%323 = OpFAdd %4 %322 %320",1);seed=323
            x=selection.build_index(s,Path(d),mode);ix=join.Refined(x.rows,x.complete,x.defs)
            ops={a[1]:(op,a[0],a[2:]) for op,a in ix.rows if op in (1,12,43,44,45,46,57,61,77,79,80,81,82,83,127,129,131,133,136,142)}
            classes={i:ix.pointee(a[2])[0] for i,(f,b,p,a) in ix.loads.items() if ix.pointee(a[2]) is not None}
            imports={500:"GLSL.std.450"} if mode=="fma" else {}
            seeds=[("position",seed,0)]
            edges=symbolic.private_graph(ix,ix.m.types,ops,{},imports,seeds,targets,{},classes)
            r=replay(ix,ix.m.types,ops,{},imports,seeds,targets,edges,classes)
            need(r["sink_lanes"]==4 and r["synthetic_cases"]==23 and r["output_matches"]==92
                and r["basis_cases"]==4,"numeric_fixture_population")
            cases[mode]=r
            # Separately check known arithmetic and leaf assignment.
            graph=symbolic.Dag(ix,ix.m.types,ops,{},imports,targets,edges)
            for n in range(4):graph.walk((seed,n))
            keys={leaf_key(tag,leaf) for tag,_,leaf in graph.nodes.values() if tag in ("input","uniform")}
            values={k:pack(2.0) for k in keys}
            want=pack(8.0 if mode=="fma" else 2.0)
            for n in range(4):need(eval_dag(graph,(seed,n),values,{})==want,"numeric_known_fixture")
    data=dict(status="AUTHORED_NUMERIC_OUTPUT_REPLAY_PASS",controls=11,primitive_controls=8,validated_vulkan11_modules=3,
        fused_cancellation_distinguished=True,cases=cases,original_read=False,original_edges_admitted=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_NUMERIC_OUTPUT_REPLAY_PASS",flush=True)


def observe(a):
    old=json.loads(read(RECEIPT,256*1024))
    need(old["run"]==48948390311 and old["conclusion"]=="success" and old["artifact_digest_locally_verified"]
        and all(old[k] for k in ("authored_calibration_independent_pass","independent_aggregate_pass","private_cleanup_pass","runner_guard_pass","plan_guard_pass")),"numeric_receipt")
    cal=json.loads(read(a.private_call_join_calibration.parent/"numeric-output-replay-calibration.json",256*1024))
    need(cal["status"]=="AUTHORED_NUMERIC_OUTPUT_REPLAY_PASS" and cal["controls"]==11 and cal["validated_vulkan11_modules"]==3 and cal["fused_cancellation_distinguished"] and not cal["original_read"],"numeric_calibration")
    captures=[]
    def capture(*args):
        need(not captures,"numeric_capture");captures.append(args)
        return symbolic.inspect(*args)
    p=a.private/"1/named.spv";raw=read(p,1024*1024)
    result=clone(symbolic.observe,{"inspect":capture})(a)
    previous=json.loads(read(a.output.parent/"symbolic-output-dag.json",256*1024))
    need(len(captures)==1 and previous==old["observed"],"numeric_prior_replay")
    ix,types,ops,constants,imports,seeds,targets,edges,classes=captures[0]
    need(len(edges)==65 and join.instructions(raw)==ix.rows and join.typed_disassembly(p,ix.rows)==ix.complete and join.definitions(p,ix.complete)==ix.defs,"numeric_binary")
    before=(dict(edges),dict(targets))
    c=replay(*captures[0])
    need((c["input_identities"],c["uniform_identities"],c["sink_lanes"],c["unique_nodes"],c["synthetic_cases"],c["output_matches"],c["node_matches"])==(5,32,6,176,56,336,9856)
        and (edges,targets)==before and read(p,1024*1024)==raw,"numeric_original_population")
    data=dict(status="OBSERVED_ORIGINAL_NUMERIC_OUTPUT_REPLAY",prior_run=48948390311,exact_prior_replay=True,
        **c,original_binary_unchanged=True,original_edges_admitted=False,original_spirv_executed=False,
        runtime_vertex_binding_verified=False,device_float_controls_verified=False,rebuilt_shader_compared=False,
        complete_call_effect_proven=False,numeric_equivalence_verified=False,final_output_verified=False,production=False,device=False,XAPK=False)
    (a.output.parent/"numeric-output-replay.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_NUMERIC_OUTPUT_REPLAY_PASS",flush=True)
    return result


if __name__=="__main__":
    if "--numeric-output-calibrate" in sys.argv:
        p=argparse.ArgumentParser();p.add_argument("--numeric-output-calibrate",action="store_true");p.add_argument("--output",type=Path,required=True)
        calibrate(p.parse_args().output)
    else:
        clone(join.main,{"observe":observe})()
