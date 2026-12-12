"""Source-free same-device half attachment -> image copy -> raster sampling.

Independent expected values come from integer numerators and exact dyadic
arithmetic; no original game data, no host upload of producer payload.
The only host writes are authored shader code, push constants, and readback guards.
"""
import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path

ROOT=Path("clients/GT/sessions")
PRIOR=ROOT/"20261212-volumetric-compiled-shared-slot-edge-join-actual-49007369402.json"
HERE=Path(__file__).resolve().parent
N=8;G=32
LENGTHS=(512,512,1024,1024)
OFFSETS=(32,576,1120,2176)
TOTAL=3232
VERT="""#version 450
void main(){
  vec2 p=vec2(gl_VertexIndex==1?3.0:-1.0,gl_VertexIndex==2?3.0:-1.0);
  gl_Position=vec4(p,0.25,1.0);
}
"""
PRODUCER="""#version 450
layout(push_constant) uniform State { uint state; } pc;
layout(location=0) out vec4 color;
void main(){
  ivec2 p=ivec2(gl_FragCoord.xy);
  int k=1+p.x+8*p.y+256*int(pc.state);
  color=vec4(k,k+64,k+128,k+192)/512.0;
}
"""
CONSUMER="""#version 450
layout(push_constant) uniform Mode { uint mode; } pc;
layout(set=0,binding=0) uniform sampler2D sourceImage;
layout(location=0) out vec4 color;
void main(){
  vec2 uv=(floor(gl_FragCoord.xy)+vec2(pc.mode==0u?0.5:1.0))/8.0;
  color=textureLod(sourceImage,uv,0.0);
}
"""
FLAGS=dict(original_read=False,actual_original_modules_executed=False,
           actual_unity_compiled_candidate=False,original_pass_chain_executed=False,
           original_spatial_layout_verified=False,runtime_texture_binding_verified=False,
           runtime_pass_order_verified=False,original_resource_contents_verified=False,
           physical_android_gpu_executed=False,raw_capture_exported=False,
           production=False,game=False,device=False,XAPK=False)

def need(b,label):
    if not b:raise ValueError(label)

def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def admission():
    p=json.loads(PRIOR.read_text());q=p["observed"]
    need(p["run"]==49007369402 and p["conclusion"]=="success" and p["artifact_digest_locally_verified"]
         and p["independent_aggregate_pass"] and p["private_cleanup_pass"],"resident_prior")
    need(canonical(q)==p["canonical_slot_edge_json_digest"],"resident_prior_digest")
    need(q["matched_host_chain_slot"]==0 and q["reference_plan_indices"]==q["candidate_plan_indices"]==[0,1]
         and q["selected_host_chain_metrics"]["cross"]["exact"]==44688
         and not q["gpu_resident_chain_executed"],"resident_prior_scope")

def invoke(args,timeout=60):
    p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode:
        # Authored source only; print bounded diagnostics to classify failure.
        sys.stderr.write(p.stdout.decode(errors="replace")[-3000:])
        sys.stderr.write(p.stderr.decode(errors="replace")[-5000:])
        raise ValueError("resident_subprocess_"+Path(args[0]).name)
    return p.stdout.decode()

def numerator(x,y,c,state,reverse=False):
    if reverse:y=N-1-y
    return 1+x+N*y+64*c+256*state

def expected(state,reverse):
    half0=[];half1=[];center=[];linear=[]
    for y in range(N):
        for x in range(N):
            for c in range(4):
                a=numerator(x,y,c,state)
                b=numerator(x,y,c,state,reverse)
                half0.append(a/512);half1.append(b/512);center.append(b/512)
                s=sum(numerator(min(N-1,x+dx),min(N-1,y+dy),c,state,reverse)
                      for dy in (0,1) for dx in (0,1))
                linear.append(s/2048)
    return tuple(struct.pack("<"+fmt*256,*vals) for fmt,vals in zip("eeff",(half0,half1,center,linear),strict=True))

def partition(raw):
    need(len(raw)==TOTAL,"resident_capture_size")
    chunks=[];end=0
    for off,n in zip(OFFSETS,LENGTHS,strict=True):
        need(raw[end:off]==b"\xa5"*G,"resident_guard")
        chunks.append(raw[off:off+n]);end=off+n
    need(raw[end:]==b"\xa5"*G,"resident_final_guard")
    return tuple(chunks)

def exact(a,b,size):
    need(len(a)==len(b) and len(a)%size==0,"resident_comparison_extent")
    return sum(a[i:i+size]==b[i:i+size] for i in range(0,len(a),size))

def calibrate(work,out):
    admission()
    need(not work.exists() and not out.exists(),"resident_output_fresh")
    work.mkdir(mode=0o700,parents=True)
    for name,src in (("full.vert",VERT),("producer.frag",PRODUCER),("consumer.frag",CONSUMER)):
        (work/name).write_text(src)
        invoke(["glslangValidator","-V","--target-env","vulkan1.1","-o",work/(name+".spv"),work/name])
        invoke(["spirv-val","--target-env","vulkan1.1",work/(name+".spv")])
    invoke(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",HERE/"runner.cpp","-lvulkan","-o",work/"runner"],timeout=120)
    all_rows=[];data={}
    for state in (0,1):
        for order in ("identity","reverse"):
            exp=expected(state,order=="reverse")
            raws=[]
            for repeat in (0,1):
                file=work/f"capture-{state}-{order}-{repeat}.bin"
                log=invoke([work/"runner",work,str(state),order,file])
                need(re.fullmatch(r"validation_errors=0 validation_warnings=0\n",log) is not None,"resident_validation_log")
                raw=file.read_bytes();p=partition(raw)
                nums=[exact(a,b,s) for a,b,s in zip(p,exp,(2,2,4,4),strict=True)]
                need(nums==[256]*4,"resident_oracle")
                raws.append(raw)
            need(raws[0]==raws[1],"resident_raw_repeat")
            data[(state,order)]=partition(raws[0])
            all_rows.append(dict(state=state,order=order,submissions=2,raw_repeat_exact=True,
                                 guards_verified=10,exact_producer_half=512,exact_copied_half=512,
                                 exact_center_fp32=512,exact_midpoint_fp32=512,validation_errors=0,validation_warnings=0))
    diff={}
    for i,key in enumerate(("producer_half","copied_half","center_fp32","midpoint_fp32")):
        s=2 if i<2 else 4
        diff[key]=dict(state_changed=256-exact(data[0,"identity"][i],data[1,"identity"][i],s),
                       reversed_changed=256-exact(data[0,"identity"][i],data[0,"reverse"][i],s))
    need(all(v["state_changed"]==256 for v in diff.values()),"resident_state_perturbation")
    need([v["reversed_changed"] for v in diff.values()]==[0,256,256,224],"resident_reverse_perturbation")
    q=dict(status="AUTHORED_GPU_RESIDENT_HALF_CHAIN_PASS",prior_static_slot_run=49007369402,
           width=8,height=8,components_per_plane=256,validated_authored_spirv_modules=3,
           producer_format="VK_FORMAT_R16G16B16A16_SFLOAT",sampled_format="VK_FORMAT_R16G16B16A16_SFLOAT",
           consumer_format="VK_FORMAT_R32G32B32A32_SFLOAT",sampling_modes=["center","bilinear_midpoint"],
           copy_orders=["identity","reverse"],state_values=[0,1],runs=8,
           same_logical_device_per_run=True,single_graphics_queue_per_run=True,single_submit_per_run=True,
           gpu_resident_chain_executed=True,host_payload_reupload=False,host_readback_after_fence_only=True,
           optimal_tiling_device_local_images=True,explicit_color_transfer_shader_barriers=True,
           synchronization_validation_enabled=True,software_vulkan_cpu_device=True,
           exact_producer_half_components=2048,exact_copied_half_components=2048,
           exact_center_fp32_components=2048,exact_midpoint_fp32_components=2048,
           exact_all_components=8192,compared_all_components=8192,
           repeated_arms=4,guard_regions_verified=40,guard_bytes_per_region=32,
           validation_errors=0,validation_warnings=0,rows=all_rows,perturbations=diff,**FLAGS)
    with out.open("x") as fp:json.dump(q,fp,indent=2,sort_keys=True)
    print("GT_AUTHORED_GPU_RESIDENT_HALF_CHAIN_PASS",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--work",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();calibrate(a.work,a.output)
