#!/usr/bin/env python3
"""P03 same-payload BC3 alpha differential. Private texel values never leave CI."""
import argparse
import json
import math
import re
import struct
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from scripts import gt_p03_android_array_sampling as base
from scripts import gt_compare_original_bc3_to_flipbook_pixels as bc
from scripts import gt_particle108_source_pixel_parity as pixels

PRIOR = Path("clients/GT/sessions/20261129-top-material-engine-context/p03-android-vulkan-source-array-sampling-actual-49044312730.json")
NEED = base.need
COUNTS = (
    "samples", "pillow_floor", "pillow_nearest", "pillow_within_one",
    "alpha_float_bits_equal", "alpha_quantized_equal",
    "baseline_alpha_from_srgb_float", "srgb_ideal_within_one",
    "unorm_ideal_within_one", "srgb_ideal_within_two",
    "unorm_ideal_within_two", "srgb_nearest_ideal",
    "unorm_nearest_ideal", "baseline_outside_alpha_bound",
    "alpha_endpoint", "alpha_interpolation_seven",
    "alpha_interpolation_five", "alpha_fixed",
)
def blank():
    return Counter({k: 0 for k in COUNTS})

def alpha_ideal(raw, width, height, x, y):
    bw = (width + 3) // 4
    NEED(width > 0 and height > 0 and 0 <= x < width and 0 <= y < height
         and len(raw) == bw * ((height + 3) // 4) * 16, "alpha_extent")
    off = ((y // 4) * bw + x // 4) * 16
    a0, a1 = raw[off:off+2]
    code = (int.from_bytes(raw[off+2:off+8], "little") >> (3 * ((y % 4) * 4 + x % 4))) & 7
    if code == 0:
        return Fraction(a0), "endpoint"
    if code == 1:
        return Fraction(a1), "endpoint"
    if a0 > a1:
        return Fraction((8-code)*a0 + (code-1)*a1, 7), "interpolation_seven"
    if code <= 5:
        return Fraction((6-code)*a0 + (code-1)*a1, 5), "interpolation_five"
    return Fraction(0 if code == 6 else 255), "fixed"

def nearest(v):
    low = math.floor(v)
    frac = v - low
    if frac == Fraction(1, 2):
        return (low, low+1)
    return (low + int(frac > Fraction(1, 2)),)

def fp(word):
    NEED(0 <= word <= 0x3f800000, "alpha_float_domain")
    return struct.unpack("<f", struct.pack("<I", word))[0]

def shader_quantized(word):
    # Match normalized float32 input, rounded float32 multiply and either
    # permitted nearest result at an exact half-way tie.
    value = struct.unpack("<f", struct.pack("<f", fp(word) * 255.0))[0]
    return nearest(Fraction.from_float(value))

def accumulate(c, ideal, mode, pillow, baseline, srgb, unorm):
    sv = Fraction.from_float(fp(srgb)) * 255
    uv = Fraction.from_float(fp(unorm)) * 255
    sq, uq = shader_quantized(srgb), shader_quantized(unorm)
    c["samples"] += 1
    c["pillow_floor"] += int(pillow == math.floor(ideal))
    c["pillow_nearest"] += int(pillow in nearest(ideal))
    c["pillow_within_one"] += int(abs(pillow-ideal) <= 1)
    c["alpha_float_bits_equal"] += int(srgb == unorm)
    c["alpha_quantized_equal"] += int(bool(set(sq) & set(uq)))
    c["baseline_alpha_from_srgb_float"] += int(baseline in sq)
    c["srgb_ideal_within_one"] += int(abs(sv-ideal) <= 1)
    c["unorm_ideal_within_one"] += int(abs(uv-ideal) <= 1)
    c["srgb_ideal_within_two"] += int(abs(sv-ideal) <= 2)
    c["unorm_ideal_within_two"] += int(abs(uv-ideal) <= 2)
    c["srgb_nearest_ideal"] += int(bool(set(sq) & set(nearest(ideal))))
    c["unorm_nearest_ideal"] += int(bool(set(uq) & set(nearest(ideal))))
    c["baseline_outside_alpha_bound"] += int(abs(baseline-pillow) > 1)
    c["alpha_"+mode] += 1

def word_stream(data, count):
    NEED(len(data) == count*4, "alpha_word_extent")
    return struct.unpack("<"+"I"*count, data)

def checked_arm(prefix, baseline_raw, words, depth, raw_bytes, samples, n):
    log = pixels.bounded_snapshot(prefix.with_suffix(prefix.suffix+".log"), 65536).decode()
    lines = log.splitlines()
    backend = [x for x in lines if x.startswith("BCA_BACKEND device=")]
    NEED(len(backend) == 1 and re.search("llvmpipe|lavapipe",backend[0],re.I)
         and "swiftshader" not in backend[0].lower(), "alpha_backend")
    NEED(lines.count("GT_P03_VK_CAP feature=1 query=0 admitted=1") == 1
         and lines.count("GT_P03_VK_ARRAY_PASS") == 1
         and lines.count(f"GT_P03_VK_ARRAY_DONE layers={depth} subresources={n} raw_bytes={raw_bytes} samples={samples} repeats=2 raw_guards={n}") == 1, "alpha_execution")
    rawback = pixels.bounded_snapshot(prefix.with_suffix(prefix.suffix+".raw"), len(baseline_raw))
    NEED(rawback == baseline_raw, "alpha_raw_roundtrip")
    first = pixels.bounded_snapshot(prefix.with_suffix(prefix.suffix+".first"), words*4)
    second = pixels.bounded_snapshot(prefix.with_suffix(prefix.suffix+".second"), words*4)
    NEED(first == second, "alpha_repeat")
    return word_stream(first, words)

def compare(row, raw, baseline, srgb, unorm):
    c, residual = blank(), blank()
    p = 0
    for layer in range(row["depth"]):
        for m in range(row["source_mipmap_count"]):
            w = max(1, row["width"] >> m)
            off, n = bc.mip_range(row["width"], row["height"], row["depth"], row["source_mipmap_count"], layer, m, "slice_major")
            payload = raw[off:off+n]
            image = bc.dds_bc3(payload,w,w)
            for x,y in base.coords(w):
                NEED(p+4 <= len(baseline) and p+4 <= len(srgb) and p+4 <= len(unorm), "alpha_word_extent")
                for word in srgb[p:p+4]+unorm[p:p+4]:
                    fp(word)
                ideal, mode = alpha_ideal(payload,w,w,x,y)
                pillow = image.getpixel((x,y))[3]
                b, s, u = baseline[p+3], srgb[p+3], unorm[p+3]
                NEED(0 <= b <= 255, "alpha_baseline_domain")
                accumulate(c, ideal, mode, pillow, b, s, u)
                if abs(b-pillow)>1:
                    accumulate(residual, ideal, mode, pillow, b, s, u)
                p += 4
            guard = tuple(0xabcd0000+i for i in range(p,p+4))
            NEED(baseline[p:p+4] == srgb[p:p+4] == unorm[p:p+4] == guard, "alpha_guard")
            p += 4
    NEED(p == len(baseline) == len(srgb) == len(unorm), "alpha_word_extent")
    return c,residual

def verify(a):
    base.admission()
    prior=base.read(PRIOR)
    NEED(prior["run"]==49044312730 and prior["artifact_digest_locally_verified"]
         and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"], "alpha_prior")
    q=base.read(a.baseline)
    source=base.read(a.storage)
    NEED(base.canonical(q)==prior["canonical_observed_json_digest"]==base.canonical(prior["observed"])
         and base.canonical(source)==prior["canonical_storage_json_digest"]==base.canonical(prior["source"]), "alpha_baseline_drift")
    NEED(q["counts"]["alpha_outside_bound"]==2 and q["format_counts"]["100"]["samples"]==4023
         and q["format_counts"]["100"]["alpha_outside_bound"]==2, "alpha_prior_population")
    NEED(base.read(a.private/"alpha-transport-safe.json")==dict(float_executable_hash_match=True,float_executions=10,post_float_source_hash_matches=10,guest_cleanup=True), "alpha_transport")
    total,residual=blank(),blank()
    arrays=layers=subresources=payload_bytes=0
    for i,row,raw in base.rows(a.stage):
        if row["source_format_enum"]!=100:
            continue
        prefix=a.private/f"array-{i:02d}"
        depth=row["depth"]
        n=depth*row["source_mipmap_count"]
        samples=depth*sum(len(base.coords(max(1,row["width"]>>m))) for m in range(row["source_mipmap_count"]))
        words=(samples+n)*4
        baseline_raw=pixels.bounded_snapshot(prefix.with_suffix(".raw"),len(raw)+n*16)
        original=word_stream(pixels.bounded_snapshot(prefix.with_suffix(".first"),words*4),words)
        s=checked_arm(prefix.with_suffix(".float100"),baseline_raw,words,depth,len(raw),samples,n)
        u=checked_arm(prefix.with_suffix(".float101"),baseline_raw,words,depth,len(raw),samples,n)
        c,r=compare(row,raw,original,s,u)
        NEED(c["samples"]==samples, "alpha_population")
        total.update(c);residual.update(r)
        arrays+=1;layers+=depth;subresources+=n;payload_bytes+=len(raw)
    NEED((arrays,layers,subresources,payload_bytes)==(5,27,297,37749456)
         and total["samples"]==4023 and total["baseline_outside_alpha_bound"]==residual["samples"]==2,
         "alpha_population")
    # Do not convert observations into a relaxed admission gate. Even oracle
    # disagreement is reportable; all counts must remain bounded.
    for c in (total,residual):
        NEED(all(0<=c[k]<=c["samples"] for k in COUNTS)
             and sum(c[k] for k in COUNTS if k in ("alpha_endpoint","alpha_interpolation_seven","alpha_interpolation_five","alpha_fixed"))==c["samples"], "alpha_partition")
    out=dict(status="OBSERVED_P03_BC3_ALPHA_SAME_PAYLOAD_FORMAT_DIFFERENTIAL",prior_run=49044312730,
        prior_baseline_canonical_exact=True,prior_source_canonical_exact=True,arrays=arrays,layers=layers,
        subresources=subresources,source_bytes=payload_bytes,format_arms=10,repeat_arms=20,
        raw_roundtrip_bytes_exact_each_arm=True,raw_and_float_guards_exact=True,float_repeat_bits_exact=True,
        samples_per_format=total["samples"],all_samples=dict(total),prior_alpha_residuals=dict(residual),
        diagnostic_threshold_unchanged=True,alpha_cause_confirmed=False,original_sampler_filtering_verified=False,
        original_material_binding_runtime_verified=False,unity_bundle_runtime=False,
        physical_android_gpu_verified=False,device=False,game=False,production=False,XAPK=False,
        original_payloads_published=False,original_identifiers_published=False)
    with a.out.open("x") as f:
        json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ALPHA_DIFFERENTIAL "+json.dumps(out,sort_keys=True))

def selftest():
    def block(a0,a1,codes):
        return bytes((a0,a1))+sum(c<<(3*i) for i,c in enumerate(codes)).to_bytes(6,"little")+bytes(8)
    codes=list(range(8))*2
    high=block(240,30,codes)
    low=block(30,240,codes)
    expect_high=[240,30,210,180,150,120,90,60]
    expect_low=[30,240,72,114,156,198,0,255]
    for i in range(16):
        NEED(alpha_ideal(high,4,4,i%4,i//4)[0]==expect_high[i%8],"alpha_control_high")
        NEED(alpha_ideal(low,4,4,i%4,i//4)[0]==expect_low[i%8],"alpha_control_low")
    # Non-integer interpolation, repeated endpoints and independently decoded
    # multi-block/partial extents verify addressing and source row orientation.
    odd=block(252,1,codes)
    NEED(alpha_ideal(odd,4,4,2,0)[0]==Fraction(1513,7),"alpha_control_fraction")
    equal=block(91,91,codes)
    NEED(alpha_ideal(equal,4,4,2,0)[0]==91 and alpha_ideal(equal,4,4,2,1)[0]==0,"alpha_control_equal")
    for raw,w,h in ((high+low+odd+equal,7,5),(odd,2,2),(low,1,1)):
        im=bc.dds_bc3(raw,w,h)
        for y in range(h):
            for x in range(w):
                NEED(abs(im.getpixel((x,y))[3]-alpha_ideal(raw,w,h,x,y)[0])<=1,"alpha_control_pillow")
    NEED(nearest(Fraction(3,2))==(1,2) and nearest(Fraction(7,5))==(1,) and nearest(Fraction(8,5))==(2,),"alpha_control_nearest")
    NEED(shader_quantized(0)==(0,) and shader_quantized(0x3f800000)==(255,),"alpha_control_quantization")
    try:
        fp(0x7fc00000)
    except ValueError:
        pass
    else:
        raise AssertionError("alpha invalid float")
    c=blank()
    accumulate(c,Fraction(255),"endpoint",255,253,0x3f800000,0x3f800000)
    NEED(c["baseline_outside_alpha_bound"]==1 and c["alpha_float_bits_equal"]==1 and c["baseline_alpha_from_srgb_float"]==0,"alpha_control_residual")
    print("GT_P03_ALPHA_CONTROLS_PASS=9")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("stage","private","baseline","storage","out"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest();return
    try:
        NEED(all(x is not None and x.is_absolute() for x in (a.stage,a.private,a.baseline,a.storage,a.out))
             and not a.private.is_relative_to(a.stage), "alpha_private_path")
        verify(a)
    except Exception as e:
        s=str(e)
        print("GT_P03_ALPHA_FAILURE "+(s if re.fullmatch("alpha_[a-z_]+",s) else type(e).__name__),file=sys.stderr)
        raise SystemExit(2)
if __name__=="__main__":
    main()
