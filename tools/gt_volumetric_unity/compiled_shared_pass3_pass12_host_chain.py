"""Host-mediated Pass3 -> Pass12 diagnostic. Not a GPU-resident chain.

Replays the exact half attachment report and the independent Pass12
baseline. Gather 64 finite written producer pixels at common coordinates,
preserve raw binary16 lanes and re-upload them into one synthetic 8x8
consumer slot. Test both slot hypotheses, not the original slot mapping.
The gather is deliberately not a claim about original spatial layout.
All private payloads remain in temporary directories or memory.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_shared_pass23_half_output as producer
from tools.gt_volumetric_unity import compiled_linked_raster_ab as consumer
from tools.gt_volumetric_unity import compiled_linked_half_input as half
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

F=producer.F
PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-shared-pass23-half-output-actual-48999110890.json")
SIDES=("reference","candidate")
STATES=("fp32_zero","stress_fp32")
FORMATS=("half","promoted_fp32")
FLAGS=dict(original_slot_mapping_verified=False,original_spatial_layout_verified=False,
           gpu_resident_chain_executed=False,runtime_pass_order_verified=False,
           runtime_texture_binding_verified=False,runtime_format_verified=False,
           original_resource_contents_verified=False,original_pass_chain_executed=False,
           private_names_or_payload_exported=False,general_numeric_equivalence_verified=False,
           production=False,game=False,device=False,XAPK=False)

def admission():
    r=json.loads(read(PRIOR,256*1024))
    need(r["run"]==48999110890 and r["conclusion"]=="success"
         and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"]
         and r["private_cleanup_pass"],"chain_prior_receipt")
    q=r["observed"]
    need(q["exact_total"]==q["compared_total"]==178752 and q["exact_linked_ordinals"]==2
         and q["ordinals"]==[2,3] and q["output_attachment_format"]==producer.HALF_FORMAT
         and q["repeat_raw_bit_exact"] and not q["original_pass_chain_executed"],"chain_prior_scope")
    producer.admission()
    p=json.loads(read(producer.PRODUCER,256*1024))["observed"]
    need(p["destination_order_counts"][p["destination_order_columns"].index("normal_cfg_dominates")]==1
         and p["filter_counts"][p["filter_columns"].index("Bilinear")]==1
         and not p["runtime_pass_order_verified"],"chain_static_contract")
    return r

def gather(rows):
    keys=[s+"_"+k for s in SIDES for k in STATES]
    all_images=[rows[k][0] for k in keys]
    indices=[i for i,p in enumerate(all_images[0]) if F.written(p)]
    need(len(indices)>=64 and all([i for i,p in enumerate(a) if F.written(p)]==indices for a in all_images),"chain_common_coverage")
    selected=[indices[j*len(indices)//64] for j in range(64)]
    need(len(set(selected))==64,"chain_gather_unique")
    tex={}
    for k in keys:
        img,raw=rows[k]
        need(len(raw)==64+F.P*8 and raw[:32]==raw[-32:]==b"\xa5"*32,"chain_source_guard")
        chunks=[]
        for i in selected:
            b=raw[32+i*8:32+(i+1)*8]
            h=struct.unpack("<4H",b)
            need(h!=(producer.CLEAR,)*4 and F.written(img[i]) and tuple(map(producer.promote,h))==img[i],"chain_source_pixel")
            chunks.append(b)
        tex[k]=b"".join(chunks)
        need(len(tex[k])==512 and len(set(chunks))>16 and all(math.isfinite(x) for x in struct.unpack("<256e",tex[k])),"chain_source_nonvacuous")
    def difference(a,b):
        return sum(x!=y for x,y in zip(struct.unpack("<256H",a),struct.unpack("<256H",b),strict=True))
    cross={k:difference(tex["reference_"+k],tex["candidate_"+k]) for k in STATES}
    perturb={s:difference(tex[s+"_"+STATES[0]],tex[s+"_"+STATES[1]]) for s in SIDES}
    need(all(x>0 for x in perturb.values()),"chain_source_perturbation")
    return tex,dict(common_written_pixels=len(indices),selected_distinct_coordinates=64,
                    source_texels_per_image=64,source_components_per_image=256,
                    source_half_payload_bytes=512,producer_reference_candidate_different_components=cross,
                    producer_perturbation_different_components=perturb,
                    sentinel_excluded=True,all_source_values_finite=True,
                    gather_policy="evenly_indexed_common_written_pixels_row_major",
                    producer_native_spatial_layout_preserved=False)

def compose(source,out):
    half.compose(source,out)
    s=out.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1,"chain_consumer_runner_anchor")
        s=s.replace(a,b)
    rep('const uint32_t halfMask=maskBytes[0];need(halfMask<=3,"half_mask");',
        'const uint32_t halfMask=maskBytes[0];need(halfMask<=3,"half_mask");const auto chainSlotBytes=read(root+"/chain-slot.bin",1);const uint32_t chainSlot=chainSlotBytes[0];need(chainSlot<2,"chain_slot");')
    rep('si.magFilter=si.minFilter=t?VK_FILTER_LINEAR:VK_FILTER_NEAREST;',
        'si.magFilter=si.minFilter=(t==chainSlot||t==1)?VK_FILTER_LINEAR:VK_FILTER_NEAREST;')
    out.write_text(s)

def bind(d,slot,fmt,payload):
    need(slot in (0,1) and fmt in FORMATS and len(payload)==512,"chain_bind")
    v=struct.unpack("<256e",payload)
    need(all(math.isfinite(x) for x in v),"chain_bind_finite")
    encoded=payload if fmt=="half" else struct.pack("<256f",*v)
    need(struct.unpack("<256e" if fmt=="half" else "<256f",encoded)==v,"chain_bind_promote")
    (d/"chain-slot.bin").write_bytes(bytes([slot]))
    (d/"texture-mask.bin").write_bytes(bytes([1<<slot if fmt=="half" else 0]))
    for t in (0,1):
        b=encoded if t==slot else half.texture_bytes(t,False,False,False)
        (d/f"texture{t}.bin").write_bytes(b)
    return encoded

def chain(rv,av,rf,af,pairs,plans,parent,tex,authored=False,expected=None):
    setup=clone(consumer.setup,{"compose":compose})
    images={};coverage={};repeats={};errors=warnings=0
    with tempfile.TemporaryDirectory(prefix="gt-pass3-pass12-chain-",dir=parent) as td:
        d=Path(td)
        moved,mpairs=consumer.moved_reference(rv,rf,pairs,d,expected)
        rp,cp,tp=consumer.vertex.mapped_positions(moved,av,mpairs)
        ap=consumer.vertex.positions(cp,tp,"transpose_transpose" if authored else "copy_copy")
        for side,v,mp,fp,sign in (("reference",moved,rp,plans[0],"positive"),
                                 ("candidate",av,ap,plans[1],"negative")):
            path=d/side
            setup(v,mp,fp,path)
            F.bind_fill(path,fp[0]["ubo"][3],fp[2],"zero")
            (path/"uniform.bin").replace(path/"uniform2.bin")
            for slot in (0,1):
                for state in STATES:
                    for fmt in FORMATS:
                        k=(side,slot,state,fmt)
                        data=bind(path,slot,fmt,tex[side+"_"+state])
                        a,c=F.draw(path,sign+"_normal")
                        raw=read(path/"capture.bin",1048576)
                        b,e=F.draw(path,sign+"_normal")
                        need(raw==read(path/"capture.bin",1048576) and a==b and c==e,"chain_repeat")
                        need(read(path/f"texture{slot}.bin",1024)==data,"chain_input_identity")
                        repeats[k]=True;images[k]=a
                        errors+=c["validation_errors"]+e["validation_errors"]
                        warnings+=c["validation_warnings"]+e["validation_warnings"]
                        cov=F.coverage(a);coverage[k]=cov
                        tiles={(i//F.W//16)*8+(i%F.W//16) for i,row in enumerate(a) if F.written(row)}
                        need(cov["written_pixels"]==cov["finite_pixels"]>0 and cov["distinct_finite_pixels"]>16 and len(tiles)==56,"chain_consumer_coverage")
            need(read(path/"vertex.spv",1048576)==v["raw"] and read(path/"capture.spv",16*1024**2)==fp[0]["raw"],"chain_consumer_unchanged")
    need(len(repeats)==16 and errors==warnings==0,"chain_validation")
    cross=[];storage=[];perturb=[]
    for slot in (0,1):
        for state in STATES:
            for fmt in FORMATS:
                m=F.metric(images["reference",slot,state,fmt],images["candidate",slot,state,fmt])
                cross.append(dict(slot=slot,state=state,format=fmt,metric=m))
        for side in SIDES:
            for state in STATES:
                m=F.metric(images[side,slot,state,"half"],images[side,slot,state,"promoted_fp32"])
                storage.append(dict(side=side,slot=slot,state=state,metric=m))
            for fmt in FORMATS:
                m=F.metric(images[side,slot,STATES[0],fmt],images[side,slot,STATES[1],fmt])
                perturb.append(dict(side=side,slot=slot,format=fmt,metric=m))
    all_metrics=[r["metric"] for r in cross+storage+perturb]
    need(all(m["compared_components"]>0 and m["nonfinite_pairs"]==m["write_coverage_mismatch_pixels"]==0 for m in all_metrics),"chain_metric_population")
    need(all(r["metric"]["max_finite_abs_difference"]>0 for r in perturb),"chain_consumer_perturbation")
    if authored:
        need(all(r["metric"]["finite_abs_1e5_components"]==r["metric"]["compared_components"] for r in cross+storage),"chain_authored_parity")
    return dict(consumer_cases=56,consumer_output_format=producer.FULL_FORMAT,
                consumer_injected_formats=[producer.HALF_FORMAT,producer.FULL_FORMAT],
                source_slot_hypotheses=[0,1],producer_input_states=list(STATES),
                comparison_rows=cross,storage_control_rows=storage,perturbation_control_rows=perturb,
                exact_cross_components=sum(r["metric"]["finite_exact_components"] for r in cross),
                compared_cross_components=sum(r["metric"]["compared_components"] for r in cross),
                exact_storage_components=sum(r["metric"]["finite_exact_components"] for r in storage),
                compared_storage_components=sum(r["metric"]["compared_components"] for r in storage),
                repeated_arms=len(repeats),all_raw_repeats_exact=True,all_consumer_tiles_written=True,
                validation_errors=errors,validation_warnings=warnings,
                injected_sampler_bilinear=True,other_texture_synthetic=True,
                consumer_reference_relocation_replayed=True,consumer_fragment_and_candidate_unchanged=True,
                host_mediated_reupload_executed=True,**FLAGS)

def stage_fragment_abi(source,target):
    # linked.actual reads this report relative to its output directory.
    abi=read(source,256*1024)
    need(json.loads(abi)==consumer.fill.prior(),"chain_consumer_fragment_abi")
    with target.open("xb") as fp:fp.write(abi)
    need(read(target,256*1024)==abi,"chain_consumer_fragment_abi_copy")


def run(a):
    old=admission()
    captured=[];calls=0
    def paired(rv,av,pos,plans,parent,authored=False):
        nonlocal calls
        calls+=1
        def collect(*args,**kwargs):
            q,rows=producer.collect(*args,**kwargs)
            if args[-1] and (authored or calls==2):
                captured.append(gather(rows))
            return q,rows
        return clone(producer.paired,{"collect":collect})(rv,av,pos,plans,parent,authored)
    clone(producer.run,{"paired":paired})(a)
    need(len(captured)==1 and calls==(1 if a.calibrate else 2),"chain_producer_count")
    pr=json.loads(read(a.half_output,256*1024))
    expected=old["canonical_half_calibration_json_digest" if a.calibrate else "canonical_half_output_json_digest"]
    need(producer.base.prev.canonical(pr)==expected,"chain_exact_producer_replay")
    tex,g=captured[0]
    print("GT_PASS3_PASS12_PRODUCER_REPLAY_EXACT",flush=True)
    if not a.calibrate:
        cal=json.loads(read(a.chain_calibration,256*1024))
        need(cal["status"]=="AUTHORED_PASS3_PASS12_HOST_CHAIN" and cal["exact_producer_baseline_replay"]
             and cal["exact_consumer_baseline_replay"] and not cal["original_read"],"chain_calibration")
    results=[]
    def execute(rv,av,rf,af,pairs,plans,parent,authored=False,expected=None):
        q=consumer.execute(rv,av,rf,af,pairs,plans,parent,authored,expected)
        results.append(chain(rv,av,rf,af,pairs,plans,parent,tex,authored,expected))
        return q
    with tempfile.TemporaryDirectory(prefix="gt-chain-replay-",dir=None if a.calibrate else a.private) as td:
        out=Path(td)/"consumer-baseline.json"
        if a.calibrate:
            # Source-free replay of the exact prior safe ABI receipt checks
            # byte-mode staging and rejects mismatched reports before private input.
            synthetic=out.parent/"fixture-fragment-abi.json"
            synthetic.write_text(json.dumps(consumer.fill.prior(),sort_keys=True)+"\n")
            staged=out.parent/"fragment-execution-abi.json"
            stage_fragment_abi(synthetic,staged)
            synthetic.write_text("{}\n")
            try:stage_fragment_abi(synthetic,out.parent/"rejected-abi.json")
            except ValueError as e:need(str(e)=="chain_consumer_fragment_abi","chain_staging_rejection_label")
            else:raise ValueError("chain_staging_negative_missing")
            need(not (out.parent/"rejected-abi.json").exists(),"chain_staging_negative_written")
            print("GT_PASS3_PASS12_ABI_STAGING_CONTROLS_PASS",flush=True)
            clone(consumer.calibrate,{"execute":execute})(out)
            baseline=a.consumer_calibration
        else:
            stage_fragment_abi(a.baseline.parent/"fragment-execution-abi.json",out.parent/"fragment-execution-abi.json")
            print("GT_PASS3_PASS12_CONSUMER_FRAGMENT_ABI_STAGED",flush=True)
            ns=SimpleNamespace(private=a.private,decoder=a.decoder,output=out,run=a.run,
                               linked_calibration=a.consumer_linked_calibration,raster_calibration=a.consumer_calibration)
            clone(consumer.actual,{"execute":execute})(ns)
            baseline=a.baseline
        need(json.loads(read(out,256*1024))==json.loads(read(baseline,256*1024)),"chain_exact_consumer_baseline")
    need(len(results)==1,"chain_consumer_count")
    report=dict(status="AUTHORED_PASS3_PASS12_HOST_CHAIN" if a.calibrate else "OBSERVED_PASS3_PASS12_HOST_CHAIN",
                prior_producer_run=48999110890,prior_consumer_run=48974551101,
                managed_producer_run=48989869405,managed_allocation_run=48987915189,
                producer_ordinal=None if a.calibrate else 3,consumer_ordinal=None if a.calibrate else 12,
                original_read=not a.calibrate,exact_producer_baseline_replay=True,
                exact_consumer_baseline_replay=True,actual_unity_android_vulkan_candidate=not a.calibrate,
                gather=g,consumer=results[0],**FLAGS)
    with a.chain_output.open("x") as f:json.dump(report,f,sort_keys=True,indent=2)
    print("GT_PASS3_PASS12_HOST_CHAIN_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("packet","private","bundle","decoder","baseline","output","fragment-output","fragment-calibration",
              "offset-calibration","offset-output","vertex-calibration","vertex-output","linked23-calibration",
              "linked23-output","half-calibration","half-output","consumer-calibration",
              "consumer-linked-calibration","chain-calibration","chain-output"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run")
    try:
        run(p.parse_args())
    except Exception as e:
        label=str(e)
        safe=label if isinstance(e,ValueError) and re.fullmatch(r"(?:chain|halfout|linkdraw|linked)_[a-z0-9_]{1,100}",label) else type(e).__name__
        print("GT_PASS3_PASS12_HOST_CHAIN_INCONCLUSIVE "+safe,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
