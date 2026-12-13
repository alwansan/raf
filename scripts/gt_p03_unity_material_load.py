#!/usr/bin/env python3
"""Independent CPU source oracle for original imported arrays via authored Unity Material."""
import argparse
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path
from scripts import gt_p03_private_unity_array_probe as native
from scripts import gt_p03_android_array_sampling as vk
from scripts import gt_compare_original_bc3_to_flipbook_pixels as bc
from scripts import gt_particle108_source_pixel_parity as pixels

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
JOIN=ROOT/"p03-bc3-alpha-original-table-join-actual-49047874354.json"
V2=ROOT/"p03-native-array-contract-v2-actual-49039601969.json"
SENTINEL=(.125,.25,.5,.75)
PAD=(-2.,)*4
COUNTS=("samples","nonzero","exact_rgba","within_prior_bound","rgb_outside_bound","alpha_outside_bound","distinct_from_sentinel","markers","padding")
def need(v,k):
    if not v:raise ValueError(k)
def read(p,n=1024**2):
    return json.loads(pixels.bounded_snapshot(p,n))
def admission():
    for path,run in ((JOIN,49047874354),(V2,49039601969)):
        r=read(path)
        need(r["run"]==run and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and native.canonical(r["observed"])==r["canonical_observed_json_digest"],"material_prior")
        if path==JOIN:
            need(r["observed"]["all_sample_float_bits_reproduced"] and r["observed"]["both_prior_residuals_reproduced"] and r["observed"]["original_threshold_unchanged"],"material_join")
        else:
            need(r["observed"]["editor"]["arrays"]==9 and r["observed"]["source_linear_preserved"],"material_guard")
def blank():return Counter({k:0 for k in COUNTS})
def unpack(raw,h):
    need(len(raw)==17*h*16,"material_readback_extent")
    rows={}
    order=[]
    for row in range(h):
        p=row*17*16
        r=tuple(struct.unpack_from("<4f",raw,p))
        need(all(math.isfinite(v) for v in r) and r[3]==-1 and r[2]==int(r[2]) and 0<=r[2]<h,"material_marker")
        idx=int(r[2])
        need(r[:2]==(idx//11,idx%11) and idx not in rows,"material_marker")
        order.append(idx)
        rows[idx]=[tuple(struct.unpack_from("<4f",raw,p+16*x)) for x in range(1,17)]
    need(order in (list(range(h)),list(reversed(range(h)))),"material_row_order")
    return rows
def inspect(row,raw,a,b,a2):
    h=row["depth"]*row["source_mipmap_count"]
    need(a==a2,"material_repeat")
    aa,bb=unpack(a,h),unpack(b,h)
    counts=blank();maxerr=[0]*4
    for l in range(row["depth"]):
        for m in range(row["source_mipmap_count"]):
            idx=l*11+m;w=max(1,1024>>m);coords=vk.coords(w)
            off,n=bc.mip_range(1024,1024,row["depth"],11,l,m,"slice_major")
            image=bc.dds_bc3(raw[off:off+n],w,w)
            counts["markers"]+=1
            for i,(x,y) in enumerate(coords):
                got=aa[idx][i];sentinel=bb[idx][i]
                need(sentinel==SENTINEL and all(math.isfinite(v) and 0<=v<=1 for v in got),"material_sample_domain")
                want=vk.reference(image.getpixel((x,y)),row["source_format_enum"])
                got8=tuple(int(math.floor(v*255+.5)) for v in got)
                err=[abs(u-v) for u,v in zip(got8,want)]
                maxerr=[max(u,v) for u,v in zip(maxerr,err)]
                counts["samples"]+=1;counts["nonzero"]+=int(any(got));counts["exact_rgba"]+=int(not any(err))
                counts["within_prior_bound"]+=int(max(err[:3])<=2 and err[3]<=1)
                counts["rgb_outside_bound"]+=int(max(err[:3])>2)
                counts["alpha_outside_bound"]+=int(err[3]>1)
                counts["distinct_from_sentinel"]+=int(got!=SENTINEL)
            for i in range(len(coords),16):
                need(aa[idx][i]==bb[idx][i]==PAD,"material_padding")
                counts["padding"]+=1
    need(counts["samples"]>0 and counts["distinct_from_sentinel"]>0,"material_intervention")
    return counts,maxerr
def verify(a):
    admission()
    q=read(a.probe/"ProbeResults/gt-p03-material-load-report.json")
    need(q["status"]=="OBSERVED_P03_UNITY_ORIGINAL_ARRAY_MATERIAL_LOAD" and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["graphicsBackend"]=="Vulkan","material_editor")
    need(all(q[k] is True for k in ("v2GuardPassed","linear","softwareVulkan","shaderSupported","assetSnapshotsExact","qualityUnchanged")),"material_editor_gate")
    need(all(q[k] is False for k in ("playerBuilt","gameRender","physicalDevice")),"material_scope")
    need((q["arrays"],q["layers"],q["subresources"],q["sourceBytes"],q["draws"],q["readbacks"],q["samplerIdentityChecks"],q["bytesPerPixel"],q["privateReadbackBytes"])==(9,52,572,72702656,27,27,27,16,466752),"material_population")
    # Stage order was explicitly sorted by GUID. Join source rows to that
    # same immutable private probe contract, not just matching dimensions.
    pairs=sorted(native.exact_pairs(a),key=lambda p:p[0]["guid"])
    contract=read(a.probe/"private-array-probe-contract.json")
    need(contract["schema"]=="GT_PRIVATE_UNITY_ARRAY_PROBE_V2" and len(contract["arrays"])==len(pairs)==9,"material_contract")
    total=blank();fmts={100:blank(),101:blank()};mx=[0]*4
    expected_files={"gt-p03-material-load-report.json"}
    for i,(c,row,raw) in enumerate(pairs):
        expected=contract["arrays"][i]
        need(expected["guid"]==c["guid"] and expected["native_file_id"]==18700000 and expected["graphics_format"]==row["source_format_enum"] and expected["asset_path"]==f"Assets/Arrays/array-{i:02d}.asset","material_contract_row")
        need(expected["subresources"]==native.subresources(raw,c),"material_source_digest")
        n=row["depth"]*11*17*16
        names=[f"array-{i:02d}.{suffix}" for suffix in ("a","b","a2")]
        expected_files.update(names)
        data=[pixels.bounded_snapshot(a.probe/"ProbeResults"/name,n) for name in names]
        counts,err=inspect(row,raw,*data)
        total.update(counts);fmts[row["source_format_enum"]].update(counts);mx=[max(x,y) for x,y in zip(mx,err)]
    need({p.name for p in (a.probe/"ProbeResults").iterdir()}==expected_files,"material_file_population")
    need(total["samples"]==7748 and total["markers"]==572 and total["padding"]==572*16-7748 and fmts[100]["samples"]==4023 and fmts[101]["samples"]==3725,"material_sample_population")
    out=dict(status="OBSERVED_P03_UNITY_ORIGINAL_ARRAY_AUTHORED_MATERIAL_LOAD",editor=q,counts=dict(total),
        format_counts={str(k):dict(v) for k,v in fmts.items()},max_absolute_rgba8_error=mx,
        repeated_a_bit_exact=True,all_b_sentinel_samples_exact=True,all_arrays_distinguished_from_sentinel=True,
        original_source_contract_verified=True,original_threshold_unchanged=True,
        all_samples_exact=total["exact_rgba"]==7748,all_samples_within_prior_bound=total["within_prior_bound"]==7748,
        authored_material_only=True,linux_editor_software_vulkan=True,original_material_runtime_binding=False,
        original_sampler_filtering_verified=False,android_runtime=False,physical_android_gpu_verified=False,
        original_payloads_published=False,original_identifiers_published=False,device=False,game=False,production=False,XAPK=False)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_UNITY_MATERIAL_LOAD_SAFE "+json.dumps(out,sort_keys=True))
def selftest():
    def grid(h,reverse=False):
        ids=list(range(h));ids=ids[::-1] if reverse else ids
        return b"".join(struct.pack("<4f",i//11,i%11,i,-1)+struct.pack("<4f",*SENTINEL)*16 for i in ids)
    a=grid(11);b=grid(11,True)
    need(unpack(a,11)==unpack(b,11),"material_control_orientation")
    for bad in (a[:-1],a[:16]+a[16:272]+a[:272]+a[544:]):
        try:unpack(bad,11)
        except ValueError:pass
        else:raise AssertionError("bad marker/extent accepted")
    need(len(vk.coords(1))==1 and len(vk.coords(2))==4 and len(vk.coords(1024))==16,"material_control_grid")
    need(vk.reference((128,128,128,128),100)==(55,55,55,128),"material_control_srgb")
    # Validate actual archive admission before any source acquisition.
    admission()
    print("GT_P03_MATERIAL_LOAD_CONTROLS_PASS=6")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("work","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.work,a.probe,a.out)),"material_path")
        verify(a)
    except Exception as e:
        s=str(e);print("GT_P03_MATERIAL_LOAD_FAILURE "+(s if re.fullmatch("material_[a-z_]+",s) else type(e).__name__),file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":main()
