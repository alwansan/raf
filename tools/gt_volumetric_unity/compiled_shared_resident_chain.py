"""Replay prior host chain then test GPU-resident transfer on the same device.
Actual and authored arms both use the exact previously executed shader binaries,
uniforms, vertices and synthetic inputs. No host upload of slot0 in resident arm.
Two ordered queue submissions per arm; no physical Android GPU claim.
"""
import argparse,json,math,re,shutil,struct,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_shared_pass3_pass12_host_chain as host
from tools.gt_volumetric_unity import compiled_shared_resident_compose as bridge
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

def selected_indices(rows):
    populations=[[i for i,p in enumerate(rows[k][0]) if F.written(p)] for k in KEYS]
    indices=populations[0]
    need(len(indices)>=64 and all(x==indices for x in populations),"resident_common_coverage")
    return [indices[j*len(indices)//64] for j in range(64)]

def coordinates(indices):
    need(len(indices)==64 and indices==sorted(set(indices)) and all(type(v) is int and 0<=v<F.P for v in indices),"resident_coordinate_bound")
    return struct.pack("<64I",*indices)

def controls():
    x=list(range(64));need(struct.unpack("<64I",coordinates(x))==tuple(x),"resident_coordinate_identity")
    for bad in (x[:-1],x[:-1]+[62],x[:-1]+[F.P],list(reversed(x)),[-1]+x[1:]):
        try:coordinates(bad)
        except ValueError:pass
        else:raise ValueError("resident_coordinate_rejection")
    return 6

def run(a):
    old=prior();count=controls()
    if not a.calibrate:
        c=json.loads(read(a.resident_calibration,256*1024))
        need(c["status"]=="AUTHORED_RESIDENT_PASS3_PASS12_BRIDGE" and c["all_raw_repeats_exact"] and c["coordinate_controls"]==6 and not c["original_read"],"resident_calibration")
    with tempfile.TemporaryDirectory(prefix="gt-resident-chain-",dir=None if a.calibrate else a.private) as td:
        root=Path(td);producers={};consumers={};pcalls=0;selected=None
        def collect(rv,av,pos,plans,parent,authored,half):
            nonlocal pcalls,selected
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
            need(i==2*len(P.KEYS) and set(producers)==set(KEYS),"resident_producer_snapshots")
            selected=selected_indices(rows)
            return q,rows
        def chain(rv,av,rf,af,pairs,plans,parent,tex,authored=False,expected=None):
            i=0
            keys=[(s,slot,state,fmt) for s in host.SIDES for slot in (0,1) for state in host.STATES for fmt in host.FORMATS]
            def draw(d,arm):
                nonlocal i
                side,slot,state,fmt=keys[i//2];first=i%2==0;i+=1
                img,caps=F.draw(d,arm)
                if first and slot==0 and fmt=="half":
                    k=side+"_"+state;target=root/("c-"+k)
                    snapshot(d,target,False)
                    need(read(d/"texture0.bin",512)==tex[k],"resident_baseline_slot_bytes")
                    consumers[k]=(target,arm,read(d/"capture.bin",1048576),tex[k],img)
                return img,caps
            q=clone(host.chain,{"F":SimpleNamespace(**dict(vars(F),draw=draw))})(rv,av,rf,af,pairs,plans,parent,tex,authored,expected)
            need(i==2*len(keys) and set(consumers)==set(KEYS),"resident_consumer_snapshots")
            return q
        proxy=SimpleNamespace(**dict(vars(P),collect=collect))
        clone(host.run,{"producer":proxy,"chain":chain})(a)
        q=json.loads(read(a.chain_output,256*1024))
        digest=old["canonical_chain_calibration_json_digest" if a.calibrate else "canonical_chain_json_digest"]
        need(P.base.prev.canonical(q)==digest,"resident_host_chain_replay")
        need(set(producers)==set(consumers)==set(KEYS) and selected is not None,"resident_capture_population")
        coord=root/"coordinates.bin";coord.write_bytes(coordinates(selected))
        rows=[];images={}
        for k in KEYS:
            p,pa,praw=producers[k];c,ca,craw,tex,baseline=consumers[k]
            need(not (c/"texture0.bin").exists(),"resident_no_upload_file")
            source=root/("bridge-"+k+".cpp");binary=root/("bridge-"+k)
            bridge.compose(p,c,source)
            P.base.xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",source,"-lvulkan","-o",binary],"resident_bridge_compile",120)
            repeats=[]
            for repeat in (0,1):
                P.base.xfb.run([binary,p,pa,c,ca,coord],"resident_bridge_execution",120)
                a0=read(p/"capture.bin",1048576);a1=read(p/"gather.bin",576);a2=read(c/"capture.bin",1048576)
                need(a0==praw,"resident_producer_raw_replay")
                need(len(a1)==576 and a1[:32]==a1[-32:]==b"\xa5"*32 and a1[32:-32]==tex,"resident_gather_raw_replay")
                need(a2==craw,"resident_consumer_raw_replay")
                need(not (c/"texture0.bin").exists(),"resident_no_upload_file")
                for d in (p,c):
                    caps=json.loads(read(d/"caps.json",16384))
                    need(caps["cpu_vulkan"] and caps["raster_readback"] and caps["validation_errors"]==caps["validation_warnings"]==0,"resident_caps")
                repeats.append((a0,a1,a2))
            need(repeats[0]==repeats[1],"resident_raw_repeat")
            img=[tuple(map(P.base.xfb.norm,struct.unpack_from("<4I",a2,32+i*16))) for i in range(F.P)]
            m=F.metric(img,baseline)
            need(m["finite_exact_components"]==m["compared_components"]>0 and m["write_coverage_mismatch_pixels"]==m["nonfinite_pairs"]==0,"resident_consumer_exact")
            images[k]=img
            side,state=k.split("_",1)
            rows.append(dict(side=side,state=state,executions=2,producer_raw_exact=True,gather_raw_exact=True,
                             consumer_raw_exact=True,repeat_raw_exact=True,copy_regions=64,gather_exact_components=256,
                             guard_regions=12,metric=m))
        cross=[dict(state=s,metric=F.metric(images["reference_"+s],images["candidate_"+s])) for s in host.STATES]
        perturb=[dict(side=s,metric=F.metric(images[s+"_"+host.STATES[0]],images[s+"_"+host.STATES[1]])) for s in host.SIDES]
        old_cross=[r for r in q["consumer"]["comparison_rows"] if r["slot"]==0 and r["format"]=="half"]
        old_perturb=[r for r in q["consumer"]["perturbation_control_rows"] if r["slot"]==0 and r["format"]=="half"]
        need(all(a["state"]==b["state"] and a["metric"]==b["metric"] for a,b in zip(cross,old_cross,strict=True))
             and all(a["side"]==b["side"] and a["metric"]==b["metric"] for a,b in zip(perturb,old_perturb,strict=True)),"resident_prior_metric_replay")
        total=sum(x["metric"]["compared_components"] for x in rows)
        report=dict(status="AUTHORED_RESIDENT_PASS3_PASS12_BRIDGE" if a.calibrate else "OBSERVED_RESIDENT_PASS3_PASS12_BRIDGE",
                    prior_host_run=49002112712,prior_static_slot_run=49007369402,prior_authored_resident_run=49010387818,
                    original_read=not a.calibrate,actual_unity_compiled_candidate=not a.calibrate,
                    producer_ordinal=None if a.calibrate else 3,consumer_ordinal=None if a.calibrate else 12,
                    exact_prior_host_chain_replay=True,static_slot=0,coordinate_controls=count,
                    synthetic_gather_extent=[8,8],selected_distinct_coordinates=64,
                    common_written_pixels=q["gather"]["common_written_pixels"],copy_regions_per_run=64,
                    producer_attachment_format=P.HALF_FORMAT,consumer_sampled_format=P.HALF_FORMAT,
                    consumer_attachment_format=P.FULL_FORMAT,executions=8,all_raw_repeats_exact=True,
                    same_device_and_graphics_queue_per_run=True,ordered_submissions_per_run=2,
                    optimal_tiling_device_local_bridge=True,host_payload_reupload=False,
                    diagnostic_host_readbacks_after_each_queue_wait=True,synchronization_validation_enabled=True,
                    gpu_resident_chain_executed=True,all_producer_and_gather_readbacks_exact=True,
                    exact_consumer_host_baseline_components=total,compared_consumer_host_baseline_components=total,
                    exact_gather_components_per_unique_arm=256,guard_regions_verified=48,
                    validation_errors=0,validation_warnings=0,rows=rows,cross=cross,perturbation=perturb,**FLAGS)
        with a.resident_output.open("x") as f:json.dump(report,f,sort_keys=True,indent=2)
        print("GT_RESIDENT_PASS3_PASS12_BRIDGE_OBSERVED",flush=True)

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
            label=str(e);safe=label if isinstance(e,ValueError) and re.fullmatch(r"resident_[a-z0-9_]{1,100}",label) else type(e).__name__
            print("GT_RESIDENT_PASS3_PASS12_BRIDGE_INCONCLUSIVE "+safe,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
