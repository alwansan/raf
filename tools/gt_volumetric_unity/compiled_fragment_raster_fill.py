"""Execute actual fragment binaries with synthetic textures and fully initialized UBOs.

The diagnostic authored vertex is identical; no full game draw or actual
material/texture binding is claimed. All readbacks remain private.
"""
import argparse
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as abi
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from tools.gt_volumetric_unity.original_vertex_xfb.fragment_raster_compose import compose
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-compiled-fragment-execution-abi-actual-48966401350.json")
N=56
W=128
H=112
P=W*H
FILLS=("zero","dyadic","patterned")
SENTINEL=struct.unpack("<I",struct.pack("<f",-1234567.0))[0]

def prior():
    q=json.loads(read(RECEIPT,256*1024))
    need(q["run"]==48966401350 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"fraster_prior")
    d=q["observed"]
    need(d["named_resource_join_complete"] and d["named_uniform_join_complete"] and d["sample_signatures_equal"]==2 and not d["bounded_execution_abi_ready"] and d["reference_uniform"]["outside_selected_member_loads"]==20 and not d["actual_fragment_executed"],"fraster_prior_scope")
    return d

def plan(ref,act,serial,tex):
    expected,_=abi.refl.members(ref["q"],True)
    n,(u,)=next(iter(expected.items()))
    s,=serial[n]
    ac,inside=abi.binding.decode(s["words"][0],4,"ubo")
    need(inside,"fraster_ubo_domain")
    ri=abi.refl.resources(ref["q"],"separate_images")
    by_image={tuple(v[0][:2]):n for n,v in ri.items()}
    pairs=[]
    for edge in sorted(ref["edges"],key=lambda e:by_image[e[0]]):
        (iw,sw,dim),=tex[by_image[edge[0]]]
        x,ix=abi.binding.decode(iw,4,"image");y,iy=abi.binding.decode(sw,4,"sampler")
        need(ix and iy and dim==2 and (x,y) in act["edges"],"fraster_edge")
        pairs.append((edge,(x,y)))
    need(len(pairs)==2,"fraster_edge_population")
    return [(ref,tuple(u["descriptor"]),u["offset"],[p[0] for p in pairs]),(act,ac,s["offset"],[p[1] for p in pairs])]

def byte_plan(m,coord,offset):
    root,st,c,z=m["ubo"];lay=m["layout"]
    need(c==tuple(coord) and 0<=offset and offset%4==0 and offset+16<=z<=16384,"fraster_byte_plan")
    members=lay.ty(st,30);lanes=set()
    outside=0
    for path,t in m["uniform_loads"]:
        need(len(path) in (1,2) and all(type(i) is int and i>=0 for i in path) and path[0]<len(members),"fraster_uniform_path")
        mt=members[path[0]]
        off=lay.one(lay.member_decorations(st,path[0]),35,1)
        width=lay.float_width(mt)
        need(off%4==0 and 0<=off and off+width*4<=z,"fraster_uniform_bounds")
        if len(path)==1:
            need(t==mt,"fraster_uniform_type");positions=[off+i*4 for i in range(width)]
        else:
            need(path[1]<width and lay.float_width(t)==1 and width>1,"fraster_uniform_component")
            positions=[off+path[1]*4]
        lanes.update(positions)
        outside+=any(not offset<=x<offset+16 for x in positions)
    need(m["public"]["unresolved_uniform_load_events"]==0 and lanes,"fraster_all_uniform_loads_bounded")
    return dict(typed_load_events=len(m["uniform_loads"]),unique_bytes_read=len(lanes)*4,
                selected_bytes_read=4*sum(offset<=x<offset+16 for x in lanes),unselected_bytes_read=4*sum(not offset<=x<offset+16 for x in lanes),
                unselected_load_events=outside,all_loads_within_initialized_block=True)

def vectors():
    base=[0.375,0.5,0.625,0.75]
    rows=[base]
    for i in range(4):
        for v in (0.125,0.25,0.875):
            row=list(base);row[i]=v;rows.append(row)
    for i in range(N-len(rows)):
        rows.append([(1+((i*11+j*7+j*j*3)%15))/16 for j in range(4)])
    need(len(rows)==N,"fraster_cases")
    return rows

def entry_name(raw):
    _,rows=xfb.words(raw)
    a,=[a for op,a in rows if op==15 and a[0]==4]
    n=struct.pack("<"+"I"*len(a[2:]),*a[2:]).split(b"\0",1)[0].decode("ascii")
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",n) is not None,"fraster_entry")
    return n

def setup(m,coord,offset,edges,d):
    d.mkdir()
    need(len(m["input_ports"])==1 and m["input_ports"][0][1:]==(0,2) and m["output_port"]==(0,0,4),"fraster_user_interface")
    need(all(m["public"][k]==0 for k in ("builtin_input_count","builtin_output_count","discard_instructions","unresolved_output_store_events")) and not m["public"]["depth_replacing"],"fraster_interface_scope")
    need(m["public"]["sample_events"]==m["public"]["resolved_sample_events"]==2 and not m["public"]["unsupported_image_events"],"fraster_sample_scope")
    bp=byte_plan(m,coord,offset)
    z=m["ubo"][3]
    slot=lambda c:"{%d,%d}"%tuple(c)
    h="#pragma once\nstruct Slot {uint32_t set,binding;};\n"
    h+="constexpr Slot UBO="+slot(coord)+";\nconstexpr uint32_t UB_SIZE="+str(z)+";\n"
    h+="constexpr Slot IMAGE[2]={"+",".join(slot(e[0]) for e in edges)+"};\n"
    h+="constexpr Slot SAMPLER[2]={"+",".join(slot(e[1]) for e in edges)+"};\n"
    h+="constexpr const char* ENTRY="+json.dumps(entry_name(m["raw"]))+";\n"
    (d/"layout.hpp").write_text(h)
    vertex="""#version 450
layout(location=LOC) out vec2 uv;
void main(){
  vec2 p=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
  gl_Position=vec4(p*2.0-1.0,0.25,1.0);
  uv=p*1.25-0.125;
}
""".replace("LOC",str(m["input_ports"][0][0]))
    (d/"diagnostic.vert").write_text(vertex)
    xfb.run(["glslangValidator","-V","--target-env","vulkan1.1","-S","vert","-o",d/"vertex.spv",d/"diagnostic.vert"],"fraster_vertex_compile",30)
    xfb.validate(d/"vertex.spv")
    (d/"capture.spv").write_bytes(m["raw"])
    xfb.validate(d/"capture.spv")
    compose(xfb.RUNNER,d/"runner.cpp")
    xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"fraster_runner_compile")
    return bp

def bind_fill(d,z,offset,fill):
    data=bytearray()
    for i,v in enumerate(vectors()):
        row=bytearray(z)
        for j in range(z//4):
            value=0.0 if fill=="zero" else 0.125 if fill=="dyadic" else (1+((i*3+j*7)%29))/32
            struct.pack_into("<f",row,4*j,value)
        struct.pack_into("<4f",row,offset,*v)
        data.extend(row)
    need(len(data)==N*z,"fraster_uniform_bytes")
    (d/"uniform.bin").write_bytes(data)

def draw(d,arm):
    xfb.run([d/"probe",d,arm],"fraster_execution",120)
    caps=json.loads(read(d/"caps.json",16384))
    need(caps["cpu_vulkan"] and caps["raster_readback"] and caps["validation_errors"]==0,"fraster_validation")
    raw=read(d/"capture.bin",1048576)
    need(len(raw)==64+P*16 and raw[:32]==raw[-32:]==b"\xa5"*32,"fraster_guard")
    data=[tuple(map(xfb.norm,struct.unpack_from("<4I",raw,32+i*16))) for i in range(P)]
    return data,caps

def written(row):return row!=(SENTINEL,)*4
def as_float(x):return struct.unpack("<f",struct.pack("<I",x))[0]
def finite(x):return (x&0x7f800000)!=0x7f800000

def metric(a,b):
    need(len(a)==len(b)==P,"fraster_population")
    n=exact=tol=missing=nonfinite=full=0;maxabs=0.0;sq=0.0
    lanes=[0]*4
    for x,y in zip(a,b,strict=True):
        wx,wy=written(x),written(y)
        missing+=wx!=wy
        if not wx or not wy:continue
        full+=1
        for i,(p,q) in enumerate(zip(x,y,strict=True)):
            n+=1
            if not(finite(p) and finite(q)):nonfinite+=1;continue
            delta=abs(as_float(p)-as_float(q))
            exact+=p==q;lanes[i]+=p==q;tol+=delta<=1e-5
            maxabs=max(maxabs,delta);sq+=delta*delta
    return dict(joint_written_pixels=full,write_coverage_mismatch_pixels=missing,compared_components=n,finite_exact_components=exact,
        finite_abs_1e5_components=tol,nonfinite_pairs=nonfinite,per_lane_exact=lanes,max_finite_abs_difference=maxabs,finite_squared_error=sq)

def coverage(a):
    rows=[r for r in a if written(r)]
    return dict(written_pixels=len(rows),finite_pixels=sum(all(finite(x) for x in r) for r in rows),
                distinct_finite_pixels=len(set(r for r in rows if all(finite(x) for x in r))))

def execute(ref,act,serial,tex,parent,authored=False):
    plans=plan(ref,act,serial,tex)
    images={};caps={};repeat={};bounds={}
    with tempfile.TemporaryDirectory(prefix="gt-fraster-",dir=parent) as td:
        d=Path(td)
        for label,(m,coord,offset,edges) in zip(("reference","candidate"),plans,strict=True):
            p=d/label
            bounds[label]=setup(m,coord,offset,edges,p)
            for f in FILLS:
                key=label+"_"+f
                bind_fill(p,m["ubo"][3],offset,f)
                images[key],caps[key]=draw(p,"normal")
                again,c=draw(p,"normal");repeat[key]=images[key]==again and c==caps[key]
            if label=="candidate":
                bind_fill(p,m["ubo"][3],offset,"zero")
                images["candidate_swapped"],caps["candidate_swapped"]=draw(p,"swapped")
                again,c=draw(p,"swapped")
                repeat["candidate_swapped"]=images["candidate_swapped"]==again and c==caps["candidate_swapped"]
            need(read(p/"capture.spv",16*1024**2)==m["raw"],"fraster_unmodified_fragment")
        need(read(d/"reference/vertex.spv",1048576)==read(d/"candidate/vertex.spv",1048576),"fraster_same_vertex")
    cov={k:coverage(v) for k,v in images.items()}
    need(all(c["written_pixels"]>0 for c in cov.values()),"fraster_no_draw")
    cross={label:{f:metric(images[label+"_zero"],images[label+"_"+f]) for f in FILLS[1:]} for label in ("reference","candidate")}
    return dict(cases=N,width=W,height=H,pixels_per_image=P,components_per_image=P*4,fill_arms=list(FILLS),
                reference_candidate={f:metric(images["reference_"+f],images["candidate_"+f]) for f in FILLS},
                unselected_fill_cross=cross,swapped_image_negative=metric(images["candidate_zero"],images["candidate_swapped"]),
                coverage=cov,repeat_bit_exact=repeat,bounded_uniform_loads=bounds,
                validation_errors=sum(c["validation_errors"] for c in caps.values()),validation_warnings=sum(c["validation_warnings"] for c in caps.values()),
                authored_vertex_identical=True,fragment_binaries_unmodified=True,synthetic_textures=2,single_mip=True,
                independent_sampler_states=True,all_uniform_bytes_initialized=True,raw_payload_exported=False,
                actual_runtime_texture_semantics_verified=False)

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-fraster-authored-") as td:
        d=Path(td)
        for n,ref in (("reference",True),("candidate",False)):abi.compile_source(d/(n+".spv"),abi.fixture(ref))
        r=abi.census(d/"reference.spv");a=abi.census(d/"candidate.spv")
        expected,_=abi.refl.members(r["q"],True);u,=expected["Tint"]
        serial={"Tint":[dict(offset=16,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=a["ubo"][3],words=[0x08010000])]}
        tex={"imageA":[(0x08000002,0x08000000,2)],"imageB":[(0x08000003,0x08000001,2)]}
        ctl=abi.compare(r,a,serial,tex);need(ctl["bounded_execution_abi_ready"] and ctl["sample_signatures_equal"]==2,"fraster_authored_abi")
        q=execute(r,a,serial,tex,d,True)
        need(all(c["written_pixels"]==P and c["finite_pixels"]==P and c["distinct_finite_pixels"]>16 for c in q["coverage"].values()),"fraster_authored_coverage")
        need(all(m["finite_exact_components"]==P*4 and m["nonfinite_pairs"]==0 for m in q["reference_candidate"].values()),"fraster_authored_parity")
        need(all(m["finite_exact_components"]==P*4 for g in q["unselected_fill_cross"].values() for m in g.values()),"fraster_authored_fill")
        need(q["swapped_image_negative"]["finite_exact_components"]<P*4 and q["swapped_image_negative"]["max_finite_abs_difference"]>0 and all(q["repeat_bit_exact"].values()),"fraster_authored_negative")
    q.update(status="AUTHORED_FRAGMENT_RASTER_FILL_PASS",original_read=False,validated_modules=2)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_AUTHORED_FRAGMENT_RASTER_FILL_PASS",flush=True)

def actual(a):
    old=prior();current=json.loads(read(a.output.parent/"fragment-execution-abi.json",256*1024))
    need(current==old,"fraster_exact_abi_replay")
    cal=json.loads(read(a.raster_calibration,256*1024))
    need(cal["status"]=="AUTHORED_FRAGMENT_RASTER_FILL_PASS" and not cal["original_read"] and cal["swapped_image_negative"]["finite_exact_components"]<P*4,"fraster_calibration")
    def compare(r,c,serial,tex):
        q=abi.compare(r,c,serial,tex)
        need(all(old[k]==v for k,v in q.items()),"fraster_compare_replay")
        res=execute(r,c,serial,tex,a.private)
        return dict(q,**res)
    clone(abi.actual,{"compare":compare})(a)
    q=json.loads(read(a.output,256*1024))
    q.update(status="OBSERVED_COMPILED_FRAGMENT_RASTER_FILL",prior_fragment_abi_run=48966401350,exact_abi_replay=True,
             actual_fragment_executed=True,actual_unmodified_fragment_binaries_executed=True,diagnostic_vertex_only=True,
             fragment_numeric_equivalence_verified=False,final_output_verified=False,production_fix_verified=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_COMPILED_FRAGMENT_RASTER_FILL_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","authored","raster-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:
            label=str(e)
            print("GT_COMPILED_FRAGMENT_RASTER_FILL_FAILED "+(label if isinstance(e,ValueError) and re.fullmatch(r"(fraster|frag|raw|reflection|unsupported|missing_or_duplicate_decoration|uniform|descriptor)[a-z0-9_]*",label) else type(e).__name__),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
