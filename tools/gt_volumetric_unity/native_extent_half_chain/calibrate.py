"""Authored contiguous half-resolution producer to full-size consumer.
No original modules, no host payload upload. Pinned static source contract.
"""
import argparse,hashlib,json,math,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path("clients/GT/sessions")
HERE=Path(__file__).resolve().parent
CASES=((16,16),(16,12),(17,13))
G=32
FLAGS=dict(original_read=False,actual_original_modules_executed=False,actual_unity_compiled_candidate=False,original_pass_chain_executed=False,original_spatial_layout_verified=False,runtime_texture_binding_verified=False,runtime_pass_order_verified=False,original_resource_contents_verified=False,physical_android_gpu_executed=False,raw_capture_exported=False,production=False,game=False,device=False,XAPK=False)

def need(b,label):
    if not b:raise ValueError(label)

def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def admission():
    files=(("20261212-volumetric-managed-camera-scene-join-actual-49018726201.json",49018726201),("20261212-volumetric-managed-shared-extent-actual-49016662510.json",49016662510),("20261212-volumetric-compiled-shared-resident-chain-actual-49012604074.json",49012604074),("20261212-volumetric-gpu-resident-half-chain-actual-49010387818.json",49010387818))
    out=[]
    for file,run in files:
        p=json.loads((ROOT/file).read_text())
        need(p["run"]==run and p["conclusion"]=="success" and p["artifact_digest_locally_verified"] and p["independent_aggregate_pass"] and p["private_cleanup_pass"],"extent_prior")
        out.append(p)
    scene,extent,bridge,auth=out
    s=scene["observed"];e=extent["observed"]
    need(canonical(s)==scene["canonical_scene_join_digest"],"extent_scene_digest")
    need(s["authenticated_scenes"]==40 and s["owner_counts"]==[0,0,0,0,0,1] and s["rect_counts"]==[0,1,0,0] and s["target_counts"]==[0,1,0] and scene["component_receiver"]["exact_this_getcomponent_stores"]==1,"extent_scene")
    need(e["getter_categories"]==[1,2] and e["operation_categories"]==[1,1] and e["scale_categories"]==[2,2] and e["reason_categories"]==[0,0],"extent_formula")
    need(bridge["observed"]["static_slot"]==0 and bridge["observed"]["synthetic_gather_extent"]==[8,8] and not bridge["observed"]["host_payload_reupload"],"extent_bridge")
    need(auth["observed"]["exact_all_components"]==8192 and not auth["observed"]["host_payload_reupload"],"extent_auth")

def invoke(args,timeout=90):
    p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode:
        sys.stderr.write(p.stdout.decode(errors="replace")[-3000:])
        sys.stderr.write(p.stderr.decode(errors="replace")[-5000:])
        raise ValueError("extent_subprocess_"+Path(args[0]).name)
    return p.stdout.decode()

def shaders(w,h,fw,fh):
    n=w*h
    v="""#version 450
void main(){vec2 p=vec2(gl_VertexIndex==1?3.0:-1.0,gl_VertexIndex==2?3.0:-1.0);gl_Position=vec4(p,0.25,1.0);}
"""
    p=f"""#version 450
layout(push_constant) uniform State {{ uint state; }} pc;
layout(location=0) out vec4 color;
void main(){{
  ivec2 p=ivec2(gl_FragCoord.xy);
  int k=1+p.x+{w}*p.y+{4*n}*int(pc.state);
  color=vec4(k,k+{n},k+{2*n},k+{3*n})/512.0;
}}
"""
    c=f"""#version 450
layout(push_constant) uniform Mode {{ uint mode; }} pc;
layout(set=0,binding=0) uniform sampler2D sourceImage;
layout(location=0) out vec4 color;
void main(){{
  vec2 uv=gl_FragCoord.xy/vec2({fw}.0,{fh}.0);
  if(pc.mode==1u)uv.x=1.0-uv.x;
  color=textureLod(sourceImage,uv,0.0);
}}
"""
    return (("full.vert",v),("producer.frag",p),("consumer.frag",c))

def partition(raw,w,h,fw,fh):
    lengths=(w*h*8,w*h*8,fw*fh*16,fw*fh*16)
    need(len(raw)==sum(lengths)+5*G,"extent_capture_size")
    out=[];at=0
    for n in lengths:
        need(raw[at:at+G]==b"\xa5"*G,"extent_guard")
        at+=G;out.append(raw[at:at+n]);at+=n
    need(raw[at:]==b"\xa5"*G,"extent_guard")
    return out

def numerator(x,y,lane,state,w,h,reverse=False):
    n=w*h
    return 1+x+w*(h-1-y if reverse else y)+n*lane+4*n*state

def expected_half(w,h,state,reverse):
    vals=[numerator(x,y,c,state,w,h,reverse)/512 for y in range(h) for x in range(w) for c in range(4)]
    return struct.pack("<"+"e"*len(vals),*vals)

def expected_samples(w,h,fw,fh,state,reverse,flip):
    for y in range(fh):
        sy=(y+.5)*h/fh-.5;iy=math.floor(sy);dy=sy-iy
        for x in range(fw):
            sx=(fw-x-.5 if flip else x+.5)*w/fw-.5;ix=math.floor(sx);dx=sx-ix
            for c in range(4):
                s=0.0
                for oy,wy in ((0,1-dy),(1,dy)):
                    for ox,wx in ((0,1-dx),(1,dx)):
                        tx=min(w-1,max(0,ix+ox));ty=min(h-1,max(0,iy+oy))
                        s+=wx*wy*numerator(tx,ty,c,state,w,h,reverse)/512
                yield s

def check(raw,w,h,fw,fh,state,order):
    a,b,c,d=partition(raw,w,h,fw,fh)
    reverse=order=="reverse"
    need(a==expected_half(w,h,state,False) and b==expected_half(w,h,state,reverse),"extent_raw_half")
    # Odd extents have non-dyadic normalized coordinates. Do not assume
    # exact sampler arithmetic. Conservative bound for 4-bit subtexel precision.
    bound=2e-6 if (fw,fh)==(2*w,2*h) else (w+1)/512/16+2e-6
    errors=[]
    for raw_plane,flip in ((c,False),(d,True)):
        vals=struct.unpack("<"+"f"*(fw*fh*4),raw_plane)
        diffs=[abs(x-y) for x,y in zip(vals,expected_samples(w,h,fw,fh,state,reverse,flip),strict=True)]
        need(all(math.isfinite(x) and x<=bound for x in diffs),"extent_sample_oracle")
        errors.append(max(diffs))
    return errors

def run(work,out):
    admission();need(not work.exists() and not out.exists(),"extent_fresh");work.mkdir(mode=0o700,parents=True)
    results=[];total_half=total_full=guards=0
    for fw,fh in CASES:
        w,h=fw//2,fh//2;d=work/f"{fw}x{fh}";d.mkdir(mode=0o700)
        for name,src in shaders(w,h,fw,fh):
            (d/name).write_text(src)
            invoke(["glslangValidator","-V","--target-env","vulkan1.1","-o",d/(name+".spv"),d/name])
            invoke(["spirv-val","--target-env","vulkan1.1",d/(name+".spv")])
        invoke(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",f"-DPW={w}",f"-DPH={h}",f"-DCW={fw}",f"-DCH={fh}",HERE/"runner.cpp","-lvulkan","-o",d/"runner"],120)
        seen={};metrics=[]
        for state in (0,1):
            for order in ("identity","reverse"):
                raw=[];errs=[]
                for repeat in (0,1):
                    f=d/f"capture-{state}-{order}-{repeat}.bin"
                    log=invoke([d/"runner",d,str(state),order,f]);need(re.fullmatch(r"validation_errors=0 validation_warnings=0\n",log) is not None,"extent_validation")
                    data=f.read_bytes();errs.append(check(data,w,h,fw,fh,state,order));raw.append(data)
                need(raw[0]==raw[1] and errs[0]==errs[1],"extent_repeat")
                seen[state,order]=partition(raw[0],w,h,fw,fh)
                metrics.append(dict(state=state,order=order,repeats=2,max_normalized_error=errs[0][0],max_flipped_error=errs[0][1]))
        # Both states and wrong mapping must be visible in full consumer.
        a=seen[0,"identity"];b=seen[1,"identity"];c=seen[0,"reverse"]
        need(a[0]==c[0] and a[1]!=c[1] and a[2]!=c[2] and a[2]!=b[2] and a[2]!=a[3],"extent_perturbation")
        half=w*h*4*2*8;full=fw*fh*4*2*8
        total_half+=half;total_full+=full;guards+=40
        results.append(dict(camera_extent=[fw,fh],producer_extent=[w,h],runs=8,exact_half_components=half,within_bound_full_components=full,raw_repeat_arms=4,guard_regions=40,identity_copy_regions=1,reverse_copy_regions=h,metrics=metrics,perturbation_detected=True))
    q=dict(status="AUTHORED_CONTIGUOUS_HALF_TO_FULL_EXTENT_PASS",prior_runs=[49018726201,49016662510,49012604074,49010387818],cases=results,case_count=len(CASES),runs=24,validated_authored_modules=9,exact_half_components=total_half,within_bound_full_components=total_full,guard_regions_verified=guards,raw_repeat_arms=12,validation_errors=0,validation_warnings=0,contiguous_identity_copy=True,synthetic_gather=False,host_payload_reupload=False,same_device_per_run=True,single_submission_per_run=True,synchronization_validation_enabled=True,software_vulkan_cpu_device=True,**FLAGS)
    with out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_AUTHORED_CONTIGUOUS_HALF_TO_FULL_EXTENT_PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--work",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();run(a.work,a.output)
