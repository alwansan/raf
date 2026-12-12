"""Replay prior host chain then test GPU-resident transfer on the same device.
Actual and authored arms both use the exact previously executed shader binaries,
uniforms, vertices and synthetic inputs. No host upload of slot0 in resident arm.
Two ordered queue submissions per arm; no physical Android GPU claim.
"""
import argparse,json,math,re,shutil,struct,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_shared_pass3_pass12_host_chain as host
from tools.gt_volumetric_unity import compiled_shared_contiguous_compose as bridge
from tools.gt_volumetric_unity import compiled_shared_resident_chain as old_resident
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

P=host.producer;F=host.F
ROOT=Path("clients/GT/sessions")
SLOT=ROOT/"20261212-volumetric-compiled-shared-slot-edge-join-actual-49007369402.json"
RESIDENT=ROOT/"20261212-volumetric-gpu-resident-half-chain-actual-49010387818.json"
CHAIN=ROOT/"20261212-volumetric-compiled-shared-pass3-pass12-host-chain-actual-49002112712.json"
KEYS=[s+"_"+k for s in host.SIDES for k in host.STATES]
FLAGS=dict(original_spatial_layout_verified=False,runtime_texture_binding_verified=False,
           runtime_pass_order_verified=False,original_resource_contents_verified=False,
           original_pass_chain_executed=False,physical_android_gpu_executed=False,
           private_names_coordinates_or_payload_exported=False,
           production=False,game=False,device=False,XAPK=False)

def prior():
    def load(path,run,key):
        r=json.loads(read(path,256*1024))
        need(r["run"]==run and r["conclusion"]=="success" and r["artifact_digest_locally_verified"]
             and r["independent_aggregate_pass"] and r["private_cleanup_pass"],"resident_prior")
        if key:need(P.base.prev.canonical(r["observed"])==r[key],"resident_prior_digest")
        return r
    slot=load(SLOT,49007369402,"canonical_slot_edge_json_digest")["observed"]
    cal=load(RESIDENT,49010387818,"canonical_observed_json_digest")["observed"]
    need(slot["matched_host_chain_slot"]==0 and slot["reference_plan_indices"]==slot["candidate_plan_indices"]==[0,1]
         and not slot["gpu_resident_chain_executed"],"resident_slot_prior")
    need(cal["exact_all_components"]==cal["compared_all_components"]==8192
         and cal["synchronization_validation_enabled"] and not cal["host_payload_reupload"],"resident_cal_prior")
    return load(CHAIN,49002112712,None)

def snapshot(d,target,producer):
    target.mkdir()
    names=["runner.cpp","layout.hpp","capture.spv","vertex.spv","vertex.bin","texture-mask.bin","texture1.bin"]
    names+=sorted(p.name for p in d.glob("uniform[0-9].bin"))
    need(sum(n.startswith("uniform") for n in names) in (2,3),"resident_uniform_count")
    if producer:names.append("texture0.bin")
    else:names.append("chain-slot.bin")
    for n in names:
        data=read(d/n,16*1024**2)
        (target/n).write_bytes(data)
    need(producer or not (target/"texture0.bin").exists(),"resident_no_slot0_file")

CAL=ROOT/"20261212-volumetric-native-extent-half-chain-actual-49019714886.json"
SCENE=ROOT/"20261212-volumetric-managed-camera-scene-join-actual-49018726201.json"
EXTENT=ROOT/"20261212-volumetric-managed-shared-extent-actual-49016662510.json"
BRIDGE=ROOT/"20261212-volumetric-compiled-shared-resident-chain-actual-49012604074.json"
N=bridge.CW*bridge.CH
def admission():
    h=prior()
    for path,run in ((CAL,49019714886),(SCENE,49018726201),(EXTENT,49016662510),(BRIDGE,49012604074)):
        r=json.loads(read(path,256*1024));q=r["observed"]
        need(r["run"]==run and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"],"contiguous_prior")
        if path==CAL:
            need(P.base.prev.canonical(q)==r["canonical_observed_json_digest"] and q["exact_half_components"]==10240 and q["within_bound_full_components"]==42816 and not q["synthetic_gather"],"contiguous_prior_cal")
        if path==SCENE:need(q["rect_counts"]==[0,1,0,0] and q["target_counts"]==[0,1,0] and q["owner_counts"][-1]==1,"contiguous_prior_scene")
        if path==EXTENT:need(q["scale_categories"]==[2,2] and q["reason_categories"]==[0,0],"contiguous_prior_extent")
        if path==BRIDGE:need(q["static_slot"]==0 and q["exact_consumer_host_baseline_components"]==44688 and q["copy_regions_per_run"]==64,"contiguous_prior_bridge")
    return h

def normalized(raw):
    need(len(raw)==bridge.SIZE and raw[:32]==raw[-32:]==b"\xa5"*32,"contiguous_producer_guard")
    sentinel=struct.pack("<4H",*([P.CLEAR]*4));chunks=[];written=0
    for i in range(F.P):
        b=raw[32+8*i:40+8*i]
        if b==sentinel:chunks.append(bytes(8))
        else:
            need(all(math.isfinite(v) for v in struct.unpack("<4e",b)),"contiguous_producer_finite")
            chunks.append(b);written+=1
    need(0<written<F.P and len(set(chunks))>16,"contiguous_producer_coverage")
    return b"".join(chunks),written

def full_read(d):
    raw=read(d/"capture.bin",1048576)
    need(len(raw)==N*16+64 and raw[:32]==raw[-32:]==b"\xa5"*32,"contiguous_consumer_guard")
    caps=json.loads(read(d/"caps.json",16384))
    need(caps["cpu_vulkan"] and caps["raster_readback"] and caps["validation_errors"]==caps["validation_warnings"]==0,"contiguous_caps")
    data=[tuple(map(P.base.xfb.norm,struct.unpack_from("<4I",raw,32+i*16))) for i in range(N)]
    cov=F.coverage(data)
    need(cov["written_pixels"]==cov["finite_pixels"]>0 and cov["distinct_finite_pixels"]>16,"contiguous_consumer_coverage")
    return raw,data,cov["written_pixels"]

def metric(a,b):return clone(F.metric,{"P":N})(a,b)

def run(a):
    old=admission()
    if not a.calibrate:
        c=json.loads(read(a.resident_calibration,256*1024))
        need(c["status"]=="AUTHORED_CONTIGUOUS_COMPILED_CHAIN" and c["all_raw_repeats_exact"] and not c["original_read"],"contiguous_calibration")
    with tempfile.TemporaryDirectory(prefix="gt-contiguous-chain-",dir=None if a.calibrate else a.private) as td:
        root=Path(td);producers={};consumers={};pcalls=0
        def collect(rv,av,pos,plans,parent,authored,half):
            nonlocal pcalls
            if not half:return P.collect(rv,av,pos,plans,parent,authored,half)
            pcalls+=1
            if pcalls!=(1 if a.calibrate else 2):return P.collect(rv,av,pos,plans,parent,authored,half)
            i=0
            def draw(d,arm):
                nonlocal i
                k=P.KEYS[i//2];first=i%2==0;i+=1
                img,caps,raw=P.half_draw(d,arm)
                if first and k in KEYS:
                    target=root/("p-"+k);snapshot(d,target,True)
                    producers[k]=(target,arm,raw)
                return img,caps,raw
            q,rows=clone(P.collect,{"half_draw":draw})(rv,av,pos,plans,parent,authored,half)
            need(i==2*len(P.KEYS) and set(producers)==set(KEYS),"contiguous_producer_snapshots")
            return q,rows
        def chain(rv,av,rf,af,pairs,plans,parent,tex,authored=False,expected=None):
            i=0;keys=[(s,slot,state,fmt) for s in host.SIDES for slot in (0,1) for state in host.STATES for fmt in host.FORMATS]
            def draw(d,arm):
                nonlocal i
                side,slot,state,fmt=keys[i//2];first=i%2==0;i+=1
                img,caps=F.draw(d,arm)
                if first and slot==0 and fmt=="half":
                    k=side+"_"+state;target=root/("c-"+k)
                    snapshot(d,target,False)
                    consumers[k]=(target,arm)
                return img,caps
            q=clone(host.chain,{"F":SimpleNamespace(**dict(vars(F),draw=draw))})(rv,av,rf,af,pairs,plans,parent,tex,authored,expected)
            need(i==2*len(keys) and set(consumers)==set(KEYS),"contiguous_consumer_snapshots")
            return q
        proxy=SimpleNamespace(**dict(vars(P),collect=collect))
        clone(host.run,{"producer":proxy,"chain":chain})(a)
        q=json.loads(read(a.chain_output,256*1024))
        digest=old["canonical_chain_calibration_json_digest" if a.calibrate else "canonical_chain_json_digest"]
        need(P.base.prev.canonical(q)==digest,"contiguous_host_chain_replay")
        need(set(producers)==set(consumers)==set(KEYS),"contiguous_capture_population")
        rows=[];images={};writes=[]
        for k in KEYS:
            p,pa,praw=producers[k];c,ca=consumers[k]
            tex,written=normalized(praw);writes.append(written)
            need(not (c/"texture0.bin").exists(),"contiguous_no_upload_file")
            # Control is a separate process/directory with full host-mediated linear slot0.
            b=root/("host-"+k);shutil.copytree(c,b)
            (b/"texture0.bin").write_bytes(tex)
            (b/"runner.cpp").write_text(bridge.host_consumer_text((b/"runner.cpp").read_text()))
            P.base.xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",b/"runner.cpp","-lvulkan","-o",b/"probe"],"contiguous_host_compile",120)
            baseline=[]
            for _ in (0,1):
                P.base.xfb.run([b/"probe",b,ca],"contiguous_host_execution",120)
                baseline.append(full_read(b))
            need(baseline[0]==baseline[1],"contiguous_host_repeat")
            # Exact private shader/UBO/input byte identity across both arms.
            for f in c.iterdir(): 
                if f.name!="runner.cpp":need(f.read_bytes()==(b/f.name).read_bytes(),"contiguous_consumer_input_identity")
            source=root/("bridge-"+k+".cpp");binary=root/("bridge-"+k)
            bridge.compose(p,c,source)
            P.base.xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",source,"-lvulkan","-o",binary],"contiguous_compile",120)
            repeats=[]
            for _ in (0,1):
                P.base.xfb.run([binary,p,pa,c,ca],"contiguous_execution",120)
                a0=read(p/"capture.bin",1048576);a1=read(p/"gather.bin",1048576);a2,img,cw=full_read(c)
                need(a0==a1==praw[:32]+tex+praw[-32:],"contiguous_producer_and_copy_exact")
                need(a2==baseline[0][0] and img==baseline[0][1] and cw==baseline[0][2],"contiguous_consumer_raw_exact")
                need(not (c/"texture0.bin").exists(),"contiguous_no_upload_file")
                caps=json.loads(read(p/"caps.json",16384))
                need(caps["cpu_vulkan"] and caps["validation_errors"]==caps["validation_warnings"]==0,"contiguous_producer_caps")
                repeats.append((a0,a1,a2))
            need(repeats[0]==repeats[1],"contiguous_repeat")
            images[k]=img;m=metric(img,baseline[0][1])
            need(m["finite_exact_components"]==m["compared_components"]>0 and m["nonfinite_pairs"]==m["write_coverage_mismatch_pixels"]==0,"contiguous_metric")
            side,state=k.split("_",1)
            rows.append(dict(side=side,state=state,resident_executions=2,host_control_executions=2,original_written_producer_pixels=written,diagnostic_zero_clear_pixels=F.P-written,full_half_copy_exact_components=F.P*4,copy_regions=1,guard_regions=16,raw_repeat_exact=True,consumer_raw_exact=True,metric=m))
        cross=[dict(state=s,metric=metric(images["reference_"+s],images["candidate_"+s])) for s in host.STATES]
        perturb=[dict(side=s,metric=metric(images[s+"_"+host.STATES[0]],images[s+"_"+host.STATES[1]])) for s in host.SIDES]
        need(all(x["metric"]["compared_components"]>0 and x["metric"]["nonfinite_pairs"]==0 for x in cross+perturb),"contiguous_metrics")
        need(all(x["metric"]["max_finite_abs_difference"]>0 for x in perturb),"contiguous_perturbation")
        total=sum(x["metric"]["compared_components"] for x in rows)
        report=dict(status="AUTHORED_CONTIGUOUS_COMPILED_CHAIN" if a.calibrate else "OBSERVED_CONTIGUOUS_COMPILED_CHAIN",
                    prior_runs=[49019714886,49018726201,49016662510,49012604074,49002112712],
                    original_read=not a.calibrate,actual_unity_compiled_candidate=not a.calibrate,producer_ordinal=None if a.calibrate else 3,consumer_ordinal=None if a.calibrate else 12,
                    static_slot=0,producer_extent=[128,112],consumer_extent=[256,224],diagnostic_tile_grid=[8,7],synthetic_gather=False,diagnostic_zero_clear=True,
                    producer_attachment_format=P.HALF_FORMAT,consumer_sampled_format=P.HALF_FORMAT,consumer_attachment_format=P.FULL_FORMAT,
                    exact_prior_host_chain_replay=True,all_raw_repeats_exact=True,resident_executions=8,separate_host_control_executions=8,ordered_submissions_per_resident_run=2,
                    same_device_and_graphics_queue_per_resident_run=True,optimal_tiling_device_local_bridge=True,host_payload_reupload=False,separate_control_host_upload=True,
                    synchronization_validation_enabled=True,gpu_resident_chain_executed=True,raw_full_copy_exact=True,
                    exact_full_half_copy_components=4*F.P*8,guard_regions_verified=64,exact_consumer_host_control_components=total,compared_consumer_host_control_components=total,
                    original_fullscreen_geometry_verified=False,original_clear_value_verified=False,original_uv_contract_verified=False,validation_errors=0,validation_warnings=0,rows=rows,cross=cross,perturbation=perturb,**FLAGS)
        with a.resident_output.open("x") as f:json.dump(report,f,sort_keys=True,indent=2)
        print("GT_CONTIGUOUS_COMPILED_CHAIN_OBSERVED",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("packet","private","bundle","decoder","baseline","output","fragment-output","fragment-calibration",
              "offset-calibration","offset-output","vertex-calibration","vertex-output","linked23-calibration",
              "linked23-output","half-calibration","half-output","consumer-calibration",
              "consumer-linked-calibration","chain-calibration","chain-output","resident-output","resident-calibration"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:run(a)
    except Exception as e:
        if a.calibrate:
            import traceback;traceback.print_exc()
        else:
            label=str(e);safe=label if isinstance(e,ValueError) and re.fullmatch(r"contiguous_[a-z0-9_]{1,100}",label) else type(e).__name__
            print("GT_CONTIGUOUS_COMPILED_CHAIN_INCONCLUSIVE "+safe,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
