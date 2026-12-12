"""Position.Y-only differential; readback sign normalization is diagnostic only."""
import argparse
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as ab
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-compiled-vertex-xfb-ab-actual-48962688454.json")
FILLS=ab.FILLS
LANES=6
N=56
R=3

def prior():
    q=json.loads(read(RECEIPT,256*1024))
    need(q["run"]==48962688454 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"ys_prior")
    o=q["observed"]
    need(o["actual_unity_compiled_candidate"] and o["orientation_candidates"]==[] and o["arms"]["copy_copy"]["both_fill_matches"]==1680 and all(o["arms"]["copy_copy"][f]["per_lane_matches"]==[168,0,168,168,168,168] for f in FILLS),"ys_prior_population")
    return q

def float32(x):
    return xfb.norm(struct.unpack("<I",struct.pack("<f",x))[0])

def value(x):
    return struct.unpack("<f",struct.pack("<I",x))[0]

def neg(x):
    return xfb.norm(x ^ 0x80000000)

def finite(x):
    return x&0x7f800000 != 0x7f800000

def classify(ref,act):
    need(len(ref)==len(act)==N*R,"ys_population")
    raw=ab.metrics(ref,act)
    corrected=[];y=dict(same=0,negated=0,w_minus_y=0,negative_w_minus_y=0,zero_reference=0,zero_candidate=0,nonfinite=0,positive_reference=0,negative_reference=0)
    for a,b in zip(ref,act,strict=True):
        x,z=a[1],b[1]
        if not (finite(x) and finite(z) and finite(a[3])):
            y["nonfinite"]+=1
        else:
            y["same"]+=int(x==z);y["negated"]+=int(neg(x)==z)
            y["w_minus_y"]+=int(float32(value(a[3])-value(x))==z)
            y["negative_w_minus_y"]+=int(float32(value(x)-value(a[3]))==z)
            y["zero_reference"]+=int(x==0);y["zero_candidate"]+=int(z==0)
            y["positive_reference"]+=int(value(x)>0);y["negative_reference"]+=int(value(x)<0)
        corrected.append((b[0],neg(b[1]),*b[2:]))
    fixed=ab.metrics(ref,corrected)
    need(raw["matches"]-raw["per_lane_matches"][1]==fixed["matches"]-fixed["per_lane_matches"][1] and fixed["per_lane_matches"][1]==y["negated"],"ys_non_y_unchanged")
    return dict(raw=raw,diagnostic_negated_candidate_y=fixed,y=y,repeat_stable=ab.stable(ref) and ab.stable(act))

def adversarial_vectors():
    # Additional exact dyadic inputs distinguish both signs, zero, W-dependent
    # alternatives and different nonsymmetric matrices. No game input claim.
    out=[]
    for i in range(56):
        if i<8:
            v=[0.0,0.0,0.0,0.0,0.125,-0.375]
            v[i%4]=(-1.0 if i<4 else 1.0)
            m=[float(j//4==j%4) for j in range(16)]
            v+=m+m
        elif i<16:
            v=[0.5,-0.75,1.0,1.25,0.25,-0.5]
            m=[float(j//4==j%4) for j in range(16)]
            # Independent row or column perturbation of each matrix.
            v+=m+m
            v[6+((i-8)//4)*16+((i-8)%4)*4+1]=(-2.0 if i%2 else 0.0)
        elif i<24:
            v=[0.5,-0.75,1.0,1.25,0.25,-0.5]+[0.0]*32
            v[6+(i-16)*3]=(-1.0 if i%2 else 1.0)
        else:
            v=[((i*11+j*17+j*j*5)%67-33)/32 for j in range(38)]
            if i%4==0:v[1]=0.0
            if i%5==0:v[3]=0.0
        need(len(v)==38,"ys_vector_width");out.append(v)
    return out

def position_census(m):
    """Bounded direct raw SPIR-V writer proof; unsupported paths stay opaque."""
    _,rows=xfb.words(m["raw"]);layout=m["layout"]
    port=[p for p in m["ports"] if p[3]==0]
    need(len(port)==1,"ys_position_port")
    root,st,prefix,_=port[0]
    ptrs={};defs={};constants={};stores=[];fn=block=None
    for idx,(op,a) in enumerate(rows):
        if op==54:fn=a[1];block=None
        elif op==248:block=a[0]
        elif op==56:fn=block=None
        if op in (43,46) and len(a)>=2:
            if layout.types.get(a[0]) in ((21,(32,0)),(21,(32,1))):
                if op==46 and len(a)==2:constants[a[1]]=0
                elif op==43 and len(a)==3 and a[2]<2**31:constants[a[1]]=a[2]
        if op in (65,66) and len(a)>=4:ptrs[a[1]]=(a[2],tuple(constants.get(x) for x in a[3:]))
        elif op==83 and len(a)==3:ptrs[a[1]]=(a[2],())
        if op in (61,81,83,127) and len(a)>=2:defs[a[1]]=(idx,fn,block,op,a)
        if op==62 and len(a)>=2:stores.append((idx,fn,block,a))
    def resolve(p,seen=()):
        if p in seen or len(seen)>=32:return None
        if p in layout.variables:return (p,())
        if p not in ptrs:return None
        base,path=ptrs[p];q=resolve(base,seen+(p,))
        return None if q is None else (q[0],q[1]+path)
    out=[];unresolved_output_pointer_stores=0
    for idx,fn,b,a in stores:
        q=resolve(a[0])
        if q is None:
            # Only classify a known Output pointer type as unresolved; a
            # separate unknown-pointer count keeps this bounded.
            unresolved_output_pointer_stores+=1
            continue
        if q[0]!=root:continue
        path=q[1]
        if path[:len(prefix)]!=prefix:continue
        out.append((idx,fn,b,a,path[len(prefix):]))
    whole=[x for x in out if x[4]==()]
    y=[x for x in out if x[4]==(1,)]
    other=len(out)-len(whole)-len(y)
    direct=False;source="not_admitted";negate=False;ordered=False;no_barrier=False
    if len(whole)==len(y)==1 and other==0:
        wi,wf,wb,wa,_=whole[0];yi,yf,yb,ya,_=y[0]
        ordered=bool(wf==yf==m["entry"] and wb==yb and wi<yi and len(wa)==len(ya)==2)
        n=defs.get(ya[1])
        if ordered and n and n[1:3]==(yf,yb) and n[3]==127 and len(n[4])==3 and layout.types.get(n[4][0])==(22,(32,)) and wi<n[0]<yi:
            negate=True
            operand=n[4][2]
            d=defs.get(operand)
            if d and d[1:3]==(yf,yb) and d[0]<n[0]:
                if d[3]==61 and len(d[4])==3 and layout.types.get(d[4][0])==(22,(32,)) and wi<d[0] and resolve(d[4][2])==(root,prefix+(1,)):
                    source="load_same_y"
                elif d[3]==81 and len(d[4])==4 and d[4][3]==1 and layout.types.get(d[4][0])==(22,(32,)):
                    if d[4][2]==wa[1]:source="extract_whole_store_value"
                    else:
                        load=defs.get(d[4][2])
                        if load and load[1:3]==(yf,yb) and load[3]==61 and len(load[4])==3 and wi<load[0]<d[0] and resolve(load[4][2])==(root,prefix):
                            source="extract_same_position_load"
            no_barrier=not any(op in (57,62,63,64,249,250,251,252,253,254) for op,a in rows[wi+1:yi])
            direct=source!="not_admitted" and no_barrier and unresolved_output_pointer_stores==0
    return dict(position_store_events=len(out),whole_position_stores=len(whole),y_component_stores=len(y),other_position_stores=other,
                unresolved_pointer_stores=unresolved_output_pointer_stores,whole_then_y_same_entry_block=ordered,
                terminal_y_fnegate=negate,negate_operand=source,no_intervening_barrier=no_barrier,
                bounded_direct_y_negation_admitted=direct)

def capture_pair(ref,act,pairs,parent,orientation,rows,tag):
    need(ref["inputs"]==act["inputs"] and ref["outs"]==act["outs"],"ys_interfaces")
    rp,cp,tp=ab.mapped_positions(ref,act,pairs)
    mp=ab.positions(cp,tp,orientation)
    caps={};refs={};acts={}
    with tempfile.TemporaryDirectory(prefix="gt-y-sign-"+tag+"-",dir=parent) as td:
        d=Path(td)
        for label,m in (("reference",ref),("candidate",act)):
            p=d/label;p.mkdir()
            xfb.header(p,[x[0] for x in m["inputs"]],[u[:3] for u in m["ubos"]],m["entry_name"])
            xfb.compile_runner(p)
        for f in FILLS:
            fill=0.0 if f=="zero" else 0.125
            refs[f],caps["ref_"+f]=ab.capture(ref,d/("ref-"+f),rp,fill,rows,d/"reference/probe")
            acts[f],caps["act_"+f]=ab.capture(act,d/("act-"+f),mp,fill,rows,d/"candidate/probe")
    need(all(c["validation_errors"]==0 and c["cpu_vulkan"] and c["transform_feedback"] for c in caps.values()),"ys_validation")
    return dict(fills={f:classify(refs[f],acts[f]) for f in FILLS},
        reference_fill_cross=ab.metrics(refs["zero"],refs["dyadic"]),candidate_fill_cross=ab.metrics(acts["zero"],acts["dyadic"]),
        validation_errors=sum(c["validation_errors"] for c in caps.values()),validation_warnings=sum(c["validation_warnings"] for c in caps.values()),
        same_float_capabilities=all(c==caps["ref_zero"] for c in caps.values()))

def assembly(mode):
    src=ab.assembly(mode=="reference")
    if mode=="negative_y":
        a="%out2 = OpTypePointer Output %v2"
        need(src.count(a)==1,"ys_authored_type")
        src=src.replace(a,a+"\n%out1 = OpTypePointer Output %float")
        a="OpStore %vary %u\n"
        need(src.count(a)==1,"ys_authored_anchor")
        src=src.replace(a,"%yp = OpAccessChain %out1 %pos %i1\n%yl = OpLoad %float %yp\n%yn = OpFNegate %float %yl\nOpStore %yp %yn\n"+a)
    return src

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-y-sign-cal-") as td:
        d=Path(td);modules={}
        for mode in ("reference","unchanged","negative_y"):
            p=d/(mode+".spvasm");p.write_text(assembly(mode))
            xfb.run(["spirv-as","--target-env","vulkan1.1",p,"-o",d/(mode+".spv")],"ys_assemble",30)
            modules[mode]=ab.module(d/(mode+".spv"))
        pairs=[((0,3),16,(1,2),16),((2,1),32,(1,3),32)]
        rows=adversarial_vectors()
        ref=modules["reference"];results={}
        for mode in ("unchanged","negative_y"):
            act=modules[mode];r=capture_pair(ref,act,pairs,d,"transpose_transpose",rows,mode)
            results[mode]=dict(**r,position_census=position_census(act))
        pos=results["negative_y"];ctl=results["unchanged"]
        for f in FILLS:
            a=pos["fills"][f];b=ctl["fills"][f]
            need(a["y"]["negated"]==168 and a["diagnostic_negated_candidate_y"]["matches"]==1008 and a["raw"]["matches"]<1008,"ys_positive")
            need(b["raw"]["matches"]==1008 and b["y"]["negated"]<168 and b["diagnostic_negated_candidate_y"]["matches"]<1008,"ys_negative")
            need(a["y"]["positive_reference"]>0 and a["y"]["negative_reference"]>0 and a["y"]["zero_reference"]>0 and a["y"]["w_minus_y"]<168,"ys_sign_discrimination")
        need(pos["position_census"]["bounded_direct_y_negation_admitted"] and not ctl["position_census"]["bounded_direct_y_negation_admitted"],"ys_writer_control")
        q=dict(status="AUTHORED_VERTEX_Y_SIGN_PASS",original_read=False,validated_modules=3,cases=56,results=results,reference_position_census=position_census(ref))
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_AUTHORED_VERTEX_Y_SIGN_PASS",flush=True)

def actual(a):
    rec=prior();old=rec["observed"]
    cal=json.loads(read(a.sign_calibration,256*1024))
    need(cal["status"]=="AUTHORED_VERTEX_Y_SIGN_PASS" and cal["validated_modules"]==3 and not cal["original_read"] and cal["results"]["negative_y"]["position_census"]["bounded_direct_y_negation_admitted"],"ys_calibration")
    def compare(ref,act,pairs,parent,authored=False):
        need(not authored,"ys_actual_scope")
        baseline=capture_pair(ref,act,pairs,parent,"copy_copy",ab.vectors(),"baseline")
        for f in FILLS:
            want=dict(old["arms"]["copy_copy"][f]);repeat=want.pop("repeat_stable")
            need(baseline["fills"][f]["raw"]==want and baseline["fills"][f]["repeat_stable"]==repeat,"ys_prior_raw_replay")
        need(baseline["reference_fill_cross"]==old["reference_fill_cross_arm"] and baseline["candidate_fill_cross"]==old["arms"]["copy_copy"]["fill_cross_arm"],"ys_prior_fill_replay")
        new=capture_pair(ref,act,pairs,parent,"copy_copy",adversarial_vectors(),"adversarial")
        return dict(prior_copy_copy_exact_replay=True,cases_per_population=56,populations=2,repeats=3,fills_per_population=2,
            total_output_comparisons=4032,total_y_comparisons=672,baseline=baseline,adversarial=new,
            reference_position_census=position_census(ref),candidate_position_census=position_census(act),
            sign_diagnostic_only=True,original_binary_mutated=False,candidate_binary_mutated=False)
    clone(ab.actual,{"compare":compare})(a)
    q=json.loads(read(a.output,256*1024))
    q.update(status="OBSERVED_COMPILED_VERTEX_Y_SIGN",prior_ab_run=48962688454,
             all_y_negated=all(q[p]["fills"][f]["y"]["negated"]==168 for p in ("baseline","adversarial") for f in FILLS),
             all_diagnostic_corrected_outputs_match=all(q[p]["fills"][f]["diagnostic_negated_candidate_y"]["matches"]==1008 for p in ("baseline","adversarial") for f in FILLS),
             production_fix_verified=False,unity_projection_convention_verified=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_COMPILED_VERTEX_Y_SIGN_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","calibration","authored","sign-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        label=str(e)
        print("GT_COMPILED_VERTEX_Y_SIGN_FAILED "+(label if isinstance(e,ValueError) and re.fullmatch(r"(ys|ab|xfb|missing_or_duplicate_decoration|unsupported|raw|uniform|reflection|member|array|matrix)[a-z0-9_]*",label) else type(e).__name__),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
