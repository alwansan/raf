#!/usr/bin/env python3
"""Rank18Rank20 explicit GPU mip loads after exact source readability restoration.
Sampled coordinates only: no filtering, game or Android proof.
"""
import argparse,contextlib,json,shutil
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_native_readability as native
from tools.gt_top_engine_mip_import import audit as oracle

BASE=native.source.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20NativeGpu.cs")
COMPUTE=Path("tools/gt_top_engine_mip_import/MipRead.compute")
PROOF=BASE/"p05-rank18-rank20-native-readability-actual-49285128324.json"
need=native.need
sha=native.sha
dump=native.dump
CALIBRATION=[(10,False),(10,True),(12,False),(12,True)]
SOURCE_SAMPLES=2260
CAL_SAMPLES=340

def previous():
    native.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49285128324 and r["head"]=="0998e81f75a57880b9df047cf8022fd2efe0577e" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_readability_receipt")
    need(q["status"]=="OBSERVED_P05_RANK18_RANK20_NATIVE_READABILITY" and q["textures"]==4 and q["mips"]==46 and q["bytes"]==11534416 and q["source_sampler_fields_exact"]==24 and q["source_color_spaces_exact"]==4 and q["source_nonreadable_count"]==4 and q["source_readable_count"]==0 and q["original_readability_policy_restored"] and q["all_native_serialized_bytes_and_editor_reload_exact"] and all(x["original_readability_exact"] and not x["final_readable"] and x["native_serialized_payload_exact"] for x in q["rows"]) and not q["source_mip_gpu_sampling_verified"],"prior_readability_scope")
    g=json.loads((BASE/"p05-rank19-native-gpu-actual-49283766888.json").read_text());v=g["observed"]
    need(g["run"]==49283766888 and g["head"]=="7cc9b84bc8f619a22a66386541526a4b4a844e20" and g["conclusion"]=="success" and g["actual_observed"] and g["independent_aggregate_pass"] and g["strict_gpu_gate_pass"] and g["cleanup_pass"] and g["artifact_api_and_upload_log_digest_agree"] and v["source_mip_gpu_sampling_verified"] and v["exact_before_after_levels"]==127 and v["total_source_sample_observations"]==12494 and not any(v["oracle_before_bad_channels"]+v["oracle_after_bad_channels"]),"prior_rank19_gpu")
    return r

def point_spec(levels):
    return [{k:l[k] for k in ("level","width","height","points")} for l in levels]

def inputs(root,run_id,write_cal=False):
    p=root/"GTPrivate";cfg=json.loads((p/"input.json").read_text())
    need(cfg["runId"]==run_id and [x["ordinal"] for x in cfg["items"]]==list(range(4)) and all(x["sourceReadable"] is False for x in cfg["items"]),"original_population")
    src=[];refs=[]
    for c in cfg["items"]:
        raw=(p/("t%d.raw"%c["ordinal"])).read_bytes()
        need(len(raw)==c["rawBytes"] and sha(raw)==c["rawSha"],"input_raw")
        levels=oracle.reference(raw,c["width"],c["height"],c["mips"],c["format"])
        src.append(dict(ordinal=c["ordinal"],levels=point_spec(levels)));refs.append(levels)
    cal=[];calrefs=[]
    for i,(fmt,srgb) in enumerate(CALIBRATION):
        raw,q=oracle.calibration(fmt,srgb);path=p/("cal%d.raw"%i)
        if write_cal:
            with path.open("xb") as f:f.write(raw)
        else:need(path.read_bytes()==raw,"calibration_raw")
        cal.append(dict(ordinal=i,width=q["width"],height=q["height"],format=fmt,mips=q["mips"],srgb=srgb,rawSha=sha(raw),levels=point_spec(q["levels"])))
        calrefs.append(q["levels"])
    need(sum(len(l["points"]) for x in refs for l in x)==SOURCE_SAMPLES and sum(len(l["points"]) for x in calrefs for l in x)==CAL_SAMPLES and sum(map(len,refs))==46,"sample_population")
    return dict(runId=run_id,items=src,calibration=cal),refs,calrefs,cfg

def stage(a):
    r=previous()
    with patch.object(native,"EDITOR",EDITOR):q=native.stage(a)
    need(q==r["source_stage"],"exact_readability_stage_replay")
    root=a.project;p=root/"GTPrivate";dst=root/"Assets/MipRead.compute"
    need(not dst.exists(),"compute_path");shutil.copyfile(COMPUTE,dst)
    gpu,_,_,_=inputs(root,a.run_id,True);dump(p/"gpu-input.json",gpu)
    files=[dst,p/"gpu-input.json",*[p/("cal%d.raw"%i) for i in range(4)]]
    dump(p/"gpu-input-state.json",{str(x.relative_to(root)):sha(x.read_bytes()) for x in files})
    return dict(status="STAGED_P05_RANK18_RANK20_NATIVE_GPU",prior_run=49285128324,exact_readability_source_replay=True,textures=4,mips=46,bytes=11534416,source_samples_per_snapshot=SOURCE_SAMPLES,source_snapshots=2,calibration_cases=4,calibration_samples=CAL_SAMPLES,source_payloads_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

def compare(expected,seen,srgb):
    need(type(seen) is list and len(seen)==len(expected),"gpu_level_population")
    count=0;bad=[0]*4
    for e,x in zip(expected,seen,strict=True):
        need(all(e[k]==x[k] for k in ("level","width","height")),"gpu_level_identity")
        b=oracle.raw_match(x["values"],e["expected"],srgb)
        count+=len(e["points"]);bad=[a+c for a,c in zip(bad,b,strict=True)]
    return count,bad

def verify(a):
    r=previous()
    with patch.object(native,"EDITOR",EDITOR):q=native.verify(a)
    need(q==r["observed"],"exact_readability_result_replay")
    root=a.project;p=root/"GTPrivate"
    state=json.loads((p/"gpu-input-state.json").read_text())
    expected={"Assets/MipRead.compute","GTPrivate/gpu-input.json",*("GTPrivate/cal%d.raw"%i for i in range(4))}
    need(set(state)==expected and all(sha((root/k).read_bytes())==v for k,v in state.items()) and (root/"Assets/MipRead.compute").read_bytes()==COMPUTE.read_bytes(),"gpu_input_drift")
    gpu,refs,calrefs,cfg=inputs(root,a.run_id)
    need(gpu==json.loads((p/"gpu-input.json").read_text()),"gpu_input_replay")
    v=json.loads((p/"result.json").read_text())
    need(all(v[k] is True for k in ("privateGuard","softwareVulkan","linear","computeSupported")) and v["runId"]==a.run_id,"gpu_environment")
    marker=a.guard/"editor-output-private";driver=a.guard/"unity-driver.tsv"
    need(marker.is_file() and marker.read_text().strip()==a.run_id and driver.is_file() and len(driver.read_text().splitlines())==3,"gpu_guard")
    cals=v["calibration"];need([x["ordinal"] for x in cals]==list(range(4)),"calibration_population")
    crows=[]
    for c,e,x in zip(gpu["calibration"],calrefs,cals,strict=True):
        n,b=compare(e,x["levels"],c["srgb"])
        crows.append(dict(ordinal=c["ordinal"],format=c["format"],srgb=c["srgb"],mips=len(e),samples=n,bad_channels=b))
    calibration_ok=all(not any(x["bad_channels"]) for x in crows)
    rows=[]
    for c,e,x in zip(cfg["items"],refs,v["rows"],strict=True):
        need(x["gpuBeforeDiskUnchanged"] is True and x["gpuAfterDiskUnchanged"] is True and x["finalReadable"] is False,"gpu_asset_drift")
        n,b=compare(e,x["gpuBefore"],c["srgb"]);n2,b2=compare(e,x["gpuAfter"],c["srgb"]);need(n==n2,"sample_population")
        same=sum(oracle.exact_samples(y["values"],z["values"]) for y,z in zip(x["gpuBefore"],x["gpuAfter"],strict=True))
        rows.append(dict(ordinal=c["ordinal"],mips=len(e),samples_per_snapshot=n,oracle_before_bad_channels=b,oracle_after_bad_channels=b2,exact_before_after_levels=same,nonreadable_after_reload=True,asset_and_meta_unchanged_during_gpu_reads=True))
    need(sum(x["samples_per_snapshot"] for x in rows)==SOURCE_SAMPLES and sum(x["mips"] for x in rows)==46 and sum(x["samples"] for x in crows)==CAL_SAMPLES,"sample_population")
    equal=sum(x["exact_before_after_levels"] for x in rows)
    bad0=[sum(x["oracle_before_bad_channels"][i] for x in rows) for i in range(4)]
    bad1=[sum(x["oracle_after_bad_channels"][i] for x in rows) for i in range(4)]
    accepted=calibration_ok and not any(bad0+bad1) and equal==46
    return dict(status="OBSERVED_P05_RANK18_RANK20_NATIVE_GPU",prior_run=49285128324,unity_version=q["unity_version"],textures=4,mips=46,bytes=11534416,source_sampler_fields_exact=24,source_color_spaces_exact=4,source_nonreadable_count=4,source_readability_and_raw_replay_exact=True,software_vulkan_editor=True,linear_color_space=True,private_guard_verified=True,calibration=crows,calibration_samples=CAL_SAMPLES,calibration_pass=calibration_ok,rows=rows,source_samples_per_snapshot=SOURCE_SAMPLES,total_source_sample_observations=2*SOURCE_SAMPLES,oracle_tolerance_lsb=3,oracle_before_bad_channels=bad0,oracle_after_bad_channels=bad1,exact_before_after_levels=equal,source_mip_gpu_sampling_verified=accepted,explicit_integer_load_only=True,all_texels_verified=False,texture_filtering_verified=False,original_usage_runtime_semantics_verified=False,original_export_guid_verified=False,original_material_binding_verified=False,original_pixels_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();native.selftest()
    for fmt,srgb in CALIBRATION:
        _,q=oracle.calibration(fmt,srgb)
        need(len(q["levels"])==4 and sum(len(l["points"]) for l in q["levels"])==85,"calibration_fixture")
        for l in q["levels"]:
            exp=l["expected"]
            vals=[(x/255/12.92 if x/255<=.04045 else ((x/255+.055)/1.055)**2.4) if srgb and i%4!=3 else x/255 for i,x in enumerate(exp)]
            need(not any(oracle.raw_match(vals,exp,srgb)),"oracle_positive")
            wrong=list(vals);wrong[0]=1.0 if exp[0]<128 else 0.0
            need(any(oracle.raw_match(wrong,exp,srgb)) and not oracle.exact_samples(vals,wrong),"oracle_negative")
    need(sum(sum(len(oracle.coords(max(1,n>>i),max(1,n>>i))) for i in range(n.bit_length()))*k for n,k in ((512,1),(2048,3)))==SOURCE_SAMPLES,"source_population_fixture")
    print("GT_P05_RANK18_RANK20_NATIVE_GPU_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_NATIVE_GPU_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        allowed={"prior_rank19_gpu","prior_readability_receipt","prior_readability_scope","original_population","input_raw","calibration_raw","sample_population","exact_readability_stage_replay","compute_path","gpu_level_population","gpu_level_identity","exact_readability_result_replay","gpu_input_drift","gpu_input_replay","gpu_environment","gpu_guard","calibration_population","gpu_asset_drift","paths","nonfinite_or_out_of_range_read","readback_population"}
        print("GT_P05_RANK18_RANK20_NATIVE_GPU_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
