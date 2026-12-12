"""Unmodified vertex raster A/B with explicit viewport-sign alternatives.

The fragment stage is an authored diagnostic varying visualization, not an
original/replacement game fragment shader. No private pixels are published.
"""
import argparse
import json
import re
import struct
import sys
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as ab
from tools.gt_volumetric_unity import compiled_vertex_y_sign as ys
from tools.gt_volumetric_unity.original_vertex_xfb import replay as xfb
from tools.gt_volumetric_unity.original_vertex_xfb.raster_compose import compose
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

RECEIPT=Path("clients/GT/sessions/20261212-volumetric-compiled-vertex-y-sign-actual-48963630850.json")
N=56
TILE=32
W=256
H=224
PIXELS=W*H
SIGNS=("positive","negative")

def prior():
    q=json.loads(read(RECEIPT,256*1024))
    need(q["run"]==48963630850 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"raster_prior")
    o=q["observed"]
    need(o["all_y_negated"] and o["all_diagnostic_corrected_outputs_match"] and o["candidate_position_census"]["bounded_direct_y_negation_admitted"] and not o["reference_position_census"]["bounded_direct_y_negation_admitted"] and not o["unity_projection_convention_verified"],"raster_prior_scope")
    return o

def vectors():
    # 56 distinct asymmetric triangles. Exact dyadic positions and colors.
    # Two identity-based matrices; positive W and in-range Z are checked
    # indirectly through actual coverage, not assumed as a shader property.
    cases=[]
    for i in range(N):
        dx=((i%7)-3)/64
        dy=((i//7)-3)/64
        points=[(-.75+dx,-.625+dy),(.625+dx,-.375+dy),(-.25+dx,.75+dy)]
        color=(.25+(i%7)/16,.25+(i//7)/16)
        v=[(x,y,.25,1.0,*color) for x,y in points]
        a=[float(j//4==j%4) for j in range(16)]
        b=list(a)
        if i%4==1:a[0]=.75
        if i%4==2:b[5]=.75
        if i%4==3:a[3]=.125;b[7]=-.125
        cases.append((v,a+b))
    return cases

def setup(m,d,mp,cases):
    d.mkdir()
    xfb.header(d,[x[0] for x in m["inputs"]],[u[:3] for u in m["ubos"]],m["entry_name"])
    loc=[o for o in m["outs"] if o[0]=="location"]
    need(len(loc)==1 and loc[0][2]==0 and loc[0][3]==2,"raster_fragment_interface")
    # Intentionally diagnostic: visible UV as red/green, alpha coverage.
    frag="#version 450\nlayout(location="+str(loc[0][1])+") in vec2 v;\nlayout(location=0) out vec4 c;\nvoid main(){c=vec4(clamp(v,vec2(0),vec2(1)),0.5,1.0);}\n"
    (d/"diagnostic.frag").write_text(frag)
    xfb.run(["glslangValidator","-V","--target-env","vulkan1.1","-S","frag","-o",d/"fragment.spv",d/"diagnostic.frag"],"raster_fragment_compile",30)
    xfb.validate(d/"fragment.spv")
    vp=[16*i+4*(c+k) for i,(_,c,w) in enumerate(m["inputs"]) for k in range(w)]
    need(len(vp)==len(set(vp))==6,"raster_input_alias")
    sizes=[u[2] for u in m["ubos"]]
    vs=bytearray();ubs=[bytearray(),bytearray()]
    for vertices,mat in cases:
        need(len(vertices)==3 and len(mat)==32,"raster_triangle_shape")
        for values in vertices:
            vb=bytearray(32)
            for off,value in zip(vp,values,strict=True):struct.pack_into("<f",vb,off,value)
            vs.extend(vb)
        u=[bytearray(n) for n in sizes]
        for (j,off),value in zip(mp,mat,strict=True):struct.pack_into("<f",u[j],off,value)
        for j in range(2):ubs[j].extend(u[j])
    (d/"vertex.bin").write_bytes(vs)
    for j in range(2):(d/f"uniform{j}.bin").write_bytes(ubs[j])
    # The actual validated vertex modules are executed byte-for-byte.
    (d/"capture.spv").write_bytes(m["raw"])
    xfb.validate(d/"capture.spv")
    compose(xfb.RUNNER,d/"runner.cpp")
    xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"raster_runner_compile")

def draw(d,sign):
    xfb.run([d/"probe",d,sign],"raster_execution",120)
    caps=json.loads(read(d/"caps.json",16384))
    need(caps["cpu_vulkan"] and caps["raster_readback"] and caps["validation_errors"]==0,"raster_validation")
    data=read(d/"capture.bin",1048576)
    need(len(data)==48+PIXELS*4 and data[:24]==data[-24:]==b"\xa5"*24,"raster_guard")
    data=data[24:-24]
    need(all(a in (0,255) for a in data[3::4]),"raster_alpha")
    need(all(data[i:i+4]==b"\0\0\0\0" for i in range(0,len(data),4) if data[i+3]==0),"raster_clear")
    return data,caps

def coverage(data):
    tiles=[0]*N
    for y in range(H):
        for x in range(W):
            if data[(y*W+x)*4+3]:
                tiles[(y//TILE)*8+x//TILE]+=1
    return dict(covered_pixels=sum(tiles),nonempty_tiles=sum(n>0 for n in tiles),min_tile_coverage=min(tiles),max_tile_coverage=max(tiles))

def compare_pixels(a,b):
    equal=coverage_equal=joint=joint_equal=0
    maxdiff=0;mae=0
    for i in range(0,len(a),4):
        x=a[i:i+4];y=b[i:i+4]
        equal+=int(x==y);coverage_equal+=int(bool(x[3])==bool(y[3]))
        if x[3] and y[3]:
            joint+=1;joint_equal+=int(x==y)
            for p,q in zip(x,y,strict=True):
                diff=abs(p-q);maxdiff=max(maxdiff,diff);mae+=diff
    return dict(exact_rgba_pixels=equal,coverage_equal_pixels=coverage_equal,joint_covered_pixels=joint,joint_exact_rgba_pixels=joint_equal,
                joint_max_abs_channel_difference=maxdiff,joint_abs_channel_difference_sum=mae)

def mirror(data):
    # Vertical reflection within each 32-pixel tile (not across tile rows).
    out=bytearray(len(data));stride=W*4
    for y in range(H):
        sy=(y//TILE)*TILE+TILE-1-y%TILE
        out[y*stride:(y+1)*stride]=data[sy*stride:(sy+1)*stride]
    return bytes(out)

def compare(ref,act,pairs,parent,orientation,tag):
    need(ref["inputs"]==act["inputs"] and ref["outs"]==act["outs"],"raster_interfaces")
    rp,cp,tp=ab.mapped_positions(ref,act,pairs);mp=ab.positions(cp,tp,orientation)
    cases=vectors();caps={};images={};repeat={}
    with tempfile.TemporaryDirectory(prefix="gt-raster-"+tag+"-",dir=parent) as td:
        d=Path(td)
        setup(ref,d/"reference",rp,cases);setup(act,d/"candidate",mp,cases)
        need(read(d/"reference/fragment.spv",1048576)==read(d/"candidate/fragment.spv",1048576),"raster_same_diagnostic_fragment")
        for label in ("reference","candidate"):
            for s in SIGNS:
                key=label+"_"+s
                images[key],caps[key]=draw(d/label,s)
                again,c=draw(d/label,s)
                repeat[key]=again==images[key] and c==caps[key]
        for label,m in (("reference",ref),("candidate",act)):
            need(read(d/label/"capture.spv",1048576)==m["raw"],"raster_unmodified_binary")
    cov={k:coverage(v) for k,v in images.items()}
    # Refuse a vacuous all-clear result. Actual per-tile visibility preserved.
    need(all(x["nonempty_tiles"]>0 and x["covered_pixels"]>0 for x in cov.values()),"raster_no_coverage")
    pair={}
    for r in SIGNS:
        for c in SIGNS:
            pair[r+"_"+c]=compare_pixels(images["reference_"+r],images["candidate_"+c])
    mirrored={l:compare_pixels(mirror(images[l+"_positive"]),images[l+"_negative"]) for l in ("reference","candidate")}
    return dict(cases=N,tile_size=TILE,width=W,height=H,pixels_per_image=PIXELS,draws_per_image=N,
                comparisons=pair,coverage=cov,within_shader_tile_mirror=mirrored,repeat_bit_exact=repeat,
                validation_errors=sum(c["validation_errors"] for c in caps.values()),validation_warnings=sum(c["validation_warnings"] for c in caps.values()),
                same_diagnostic_fragment=True,vertex_binaries_unmodified=True,raw_pixel_payload_exported=False,
                culling_disabled=True,depth_test_disabled=True,synthetic_uniforms=True,actual_original_fragment_executed=False)

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-raster-cal-") as td:
        d=Path(td);modules={}
        for mode in ("reference","unchanged","negative_y"):
            p=d/(mode+".spvasm");p.write_text(ys.assembly(mode))
            xfb.run(["spirv-as","--target-env","vulkan1.1",p,"-o",d/(mode+".spv")],"raster_assemble",30)
            modules[mode]=ab.module(d/(mode+".spv"))
        pairs=[((0,3),16,(1,2),16),((2,1),32,(1,3),32)]
        results={mode:compare(modules["reference"],modules[mode],pairs,d,"transpose_transpose",mode) for mode in ("unchanged","negative_y")}
        for mode,r in results.items():
            need(all(r["repeat_bit_exact"].values()) and r["validation_errors"]==0 and all(c["nonempty_tiles"]==N and c["min_tile_coverage"]>0 for c in r["coverage"].values()),"raster_authored_nontrivial")
            matching=("positive_positive","negative_negative") if mode=="unchanged" else ("positive_negative","negative_positive")
            for k,v in r["comparisons"].items():
                if k in matching:
                    need(v["exact_rgba_pixels"]==PIXELS and v["joint_covered_pixels"]>0,"raster_authored_positive")
                else:need(v["coverage_equal_pixels"]<PIXELS,"raster_authored_negative")
    q=dict(status="AUTHORED_VERTEX_RASTER_CONVENTION_PASS",original_read=False,validated_vertex_modules=3,results=results)
    out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_AUTHORED_VERTEX_RASTER_CONVENTION_PASS",flush=True)

def actual(a):
    old=prior()
    cal=json.loads(read(a.raster_calibration,256*1024))
    need(cal["status"]=="AUTHORED_VERTEX_RASTER_CONVENTION_PASS" and not cal["original_read"],"raster_calibration")
    def replay(ref,act,pairs,parent,authored=False):
        need(not authored,"raster_actual_scope")
        for tag,rows in (("baseline",ab.vectors()),("adversarial",ys.adversarial_vectors())):
            q=ys.capture_pair(ref,act,pairs,parent,"copy_copy",rows,tag)
            need(q==old[tag],"raster_exact_sign_replay")
        rc=ys.position_census(ref);ac=ys.position_census(act)
        need(rc==old["reference_position_census"] and ac==old["candidate_position_census"],"raster_writer_replay")
        q=compare(ref,act,pairs,parent,"copy_copy","actual")
        return dict(prior_y_sign_exact_replay=True,reference_position_census=rc,candidate_position_census=ac,**q)
    clone(ab.actual,{"compare":replay})(a)
    q=json.loads(read(a.output,256*1024))
    q.update(status="OBSERVED_COMPILED_VERTEX_RASTER_CONVENTION",prior_y_sign_run=48963630850,
             instrumented_copies_only=False,unmodified_vertex_binaries_executed=True,
             original_numeric_equivalence_verified=False,final_output_verified=False,
             diagnostic_fragment_only=True,unity_runtime_viewport_verified=False,
             unity_projection_convention_verified=False,production_fix_verified=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print("GT_COMPILED_VERTEX_RASTER_CONVENTION_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","calibration","authored","raster-calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        label=str(e)
        print("GT_COMPILED_VERTEX_RASTER_CONVENTION_FAILED "+(label if isinstance(e,ValueError) and re.fullmatch(r"(raster|ys|ab|xfb|missing_or_duplicate_decoration|unsupported|raw|uniform|reflection|member|array|matrix)[a-z0-9_]*",label) else type(e).__name__),file=sys.stderr,flush=True)
        raise SystemExit(1) from None
