#!/usr/bin/env python3
"""Private original array source → Android Vulkan compressed transfer/texelFetch oracle.
Pillow CPU decoded bytes, explicit sRGB conversion; exact and diagnostic bound
reported separately. No full Unity bundle load, filtering, or phone claim.
"""
import argparse,hashlib,json,math,re,struct,sys
from collections import Counter
from pathlib import Path
from scripts import gt_recover_original_array_storage_v2 as src
from scripts import gt_compare_original_bc3_to_flipbook_pixels as bc
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_zip2_payloads as zip2
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-native-array-contract-v2-actual-49039601969.json")
def need(ok,reason):
    if not ok:raise ValueError(reason)
def read(p,limit=1024**2):
    return json.loads(pixels.bounded_snapshot(p,limit))
def canonical(x):return "sha256:"+hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def admission():
    r=read(PRIOR);q=r["observed"]
    need(r["run"]==49039601969 and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"]
         and r["private_cleanup_pass"] and canonical(q)==r["canonical_observed_json_digest"]
         and q["status"]=="OBSERVED_P03_NATIVE_ARRAY_CONTRACT_V2_EDITOR" and q["editor"]["arrays"]==9
         and q["editor"]["layers"]==52 and q["editor"]["subresources"]==572 and not q["device"],"vk_prior")
def rows(stage):
    doc=read(stage/"private-source-array-storage.json")
    need(doc["schema"]=="GT_PRIVATE_SOURCE_ARRAY_STORAGE_V2" and len(doc["arrays"])==9,"vk_manifest")
    rr=doc["arrays"]
    need(sum(r["depth"] for r in rr)==52 and sum(r["payload_bytes"] for r in rr)==72702656
         and Counter(r["source_format_enum"] for r in rr)=={100:5,101:4}
         and len({(r["source_owner"],r["source_path_id"]) for r in rr})==9,"vk_population")
    for i,r in enumerate(rr):
        need(r["relative_payload"]==f"array-{i:02d}.bc3" and r["width"]==r["height"]==1024 and r["source_mipmap_count"]==11
             and type(r["depth"]) is int and 0<r["depth"]<=52,"vk_row")
        yield i,r,src.read_stage(stage,r)
def coords(w):
    n=min(4,w)
    p=[0] if n==1 else [i*(w-1)//(n-1) for i in range(n)]
    return [(x,y) for y in p for x in p]
def linear_byte(n):
    s=n/255
    return int(math.floor((s/12.92 if s<=0.04045 else ((s+0.055)/1.055)**2.4)*255+0.5))
def reference(pixel,fmt):
    return tuple(linear_byte(v) for v in pixel[:3])+(pixel[3],) if fmt==100 else tuple(pixel)
def compare(row,raw,rawback,first,second):
    need(first==second,"vk_repeat_mismatch")
    need(len(first)%4==0,"vk_result_extent")
    words=struct.unpack("<"+"I"*(len(first)//4),first)
    counts=Counter();mx=[0,0,0,0];p=0;b=0;s=0
    for layer in range(row["depth"]):
        for m in range(row["source_mipmap_count"]):
            w=max(1,row["width"]>>m)
            off,n=bc.mip_range(row["width"],row["height"],row["depth"],row["source_mipmap_count"],layer,m,"slice_major")
            need(off==s and b+n+16<=len(rawback) and rawback[b:b+n]==raw[off:off+n] and rawback[b+n:b+n+16]==b"\xa5"*16,"vk_raw_roundtrip")
            image=bc.dds_bc3(raw[off:off+n],w,w)
            for xy in coords(w):
                got=words[p:p+4];need(len(got)==4 and all(0<=x<=255 for x in got),"vk_sample_extent")
                want=reference(image.getpixel(xy),row["source_format_enum"])
                err=[abs(x-y) for x,y in zip(got,want)]
                mx=[max(x,y) for x,y in zip(mx,err)]
                counts["samples"]+=1
                counts["exact_rgba"]+=int(not any(err))
                counts["within_diagnostic_bound"]+=int(max(err[:3])<=2 and err[3]<=1)
                counts["rgb_outside_bound"]+=int(max(err[:3])>2)
                counts["alpha_outside_bound"]+=int(err[3]>1)
                counts["nonzero_gpu_samples"]+=int(any(got))
                p+=4
            need(words[p:p+4]==tuple(0xabcd0000+i for i in range(p,p+4)),"vk_sample_guard")
            p+=4;b+=n+16;s+=n
            counts["subresources"]+=1;counts["raw_bytes"]+=n;counts["raw_guard_bytes"]+=16;counts["sample_guard_words_per_repeat"]+=4
    need(p==len(words) and b==len(rawback) and s==len(raw),"vk_result_extent")
    return dict(counts),mx
def prepare(a):
    admission();a.private.mkdir(mode=0o700)
    lines=[]
    for i,row,raw in rows(a.stage):
        path=a.private/row["relative_payload"]
        with path.open("xb") as f:f.write(raw)
        need(zip2.fingerprint(path)==(row["payload_bytes"],row["sha256"]),"vk_payload_copy")
        lines.append(f"{i:02d}\t{row['depth']}\t{row['source_format_enum']}\t{row['payload_bytes']}\t{row['sha256']}")
    (a.private/"queue.tsv").write_text("\n".join(lines)+"\n")
def verify(a):
    admission()
    total=Counter();byfmt={100:Counter(),101:Counter()};mx=[0]*4;mx_by={100:[0]*4,101:[0]*4}
    for i,row,raw in rows(a.stage):
        prefix=a.private/f"array-{i:02d}"
        need(zip2.fingerprint(prefix.with_suffix(".bc3"))==(len(raw),row["sha256"]),"vk_host_source_drift")
        log=pixels.bounded_snapshot(prefix.with_suffix(".log"),65536).decode()
        lines=log.splitlines();backend=[x for x in lines if x.startswith("BCA_BACKEND device=")]
        need(len(backend)==1 and re.search("llvmpipe|lavapipe",backend[0],re.I) is not None and "swiftshader" not in backend[0].lower(),"vk_backend")
        need(lines.count("GT_P03_VK_CAP feature=1 query=0 admitted=1")==1 and lines.count("GT_P03_VK_ARRAY_PASS")==1,"vk_execution")
        n=row["depth"]*11;expected_samples=row["depth"]*sum(len(coords(1024>>m)) for m in range(11))
        need(lines.count(f"GT_P03_VK_ARRAY_DONE layers={row['depth']} subresources={n} raw_bytes={len(raw)} samples={expected_samples} repeats=2 raw_guards={n}")==1,"vk_execution")
        rawback=pixels.bounded_snapshot(prefix.with_suffix(".raw"),len(raw)+n*16)
        bound=(expected_samples+n)*16
        first=pixels.bounded_snapshot(prefix.with_suffix(".first"),bound)
        second=pixels.bounded_snapshot(prefix.with_suffix(".second"),bound)
        c,e=compare(row,raw,rawback,first,second);fmt=row["source_format_enum"]
        need(c["samples"]==expected_samples and c["subresources"]==n,"vk_sample_population")
        total.update(c);byfmt[fmt].update(c);mx=[max(x,y) for x,y in zip(mx,e)];mx_by[fmt]=[max(x,y) for x,y in zip(mx_by[fmt],e)]
    need(total["subresources"]==572 and total["raw_bytes"]==72702656 and total["samples"]==52*sum(len(coords(1024>>m)) for m in range(11)),"vk_result_population")
    transport=read(a.private/"transport-safe.json")
    need(transport=={"api":35,"abi":"x86_64","requested_backend":"lavapipe","booted":True,"executable_hash_match":True,"source_guest_hash_matches":9,"guest_cleanup":True,"array_executions":9},"vk_transport")
    out=dict(status="OBSERVED_P03_ANDROID_VULKAN_SOURCE_ARRAY_SAMPLING",phase="complete",arrays=9,layers=52,
        counts=dict(total),format_counts={str(k):dict(v) for k,v in byfmt.items()},max_absolute_rgba8_error=mx,
        max_error_by_format={str(k):v for k,v in mx_by.items()},two_sample_passes_byte_exact=True,all_gpu_raw_bytes_exact=True,
        all_raw_and_sample_guards_exact=True,all_samples_within_diagnostic_bound=total["within_diagnostic_bound"]==total["samples"],
        diagnostic_rgb_bound=2,diagnostic_alpha_bound=1,all_samples_exact=total["exact_rgba"]==total["samples"],
        android_emulator_vulkan_executed=True,android_api=35,guest_abi="x86_64",backend="lavapipe",
        direct_source_upload_not_unity_bundle=True,sparse_texel_fetch_only=True,original_sampler_filtering_verified=False,
        original_material_binding_runtime_verified=False,physical_android_gpu_verified=False,device=False,game=False,production=False,XAPK=False,
        original_payloads_published=False,original_identifiers_published=False,synchronization_validation_enabled=False)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ANDROID_ARRAY_SAFE "+json.dumps(out,sort_keys=True))
def selftest():
    need(coords(1)==[(0,0)] and len(coords(2))==4 and coords(4)[-1]==(3,3) and len(set(coords(1024)))==16,"vk_control_grid")
    need(linear_byte(0)==0 and linear_byte(255)==255 and linear_byte(128)==55 and reference((128,128,128,128),100)==(55,55,55,128),"vk_control_color")
    # One authored DXT5 block: opaque red endpoints, all index zero.
    raw=bytes([255,0,0,0,0,0,0,0,0,248,0,0,0,0,0,0])
    row=dict(width=4,height=4,depth=1,source_mipmap_count=1,source_format_enum=101)
    words=[255,0,0,255]*16+[0xabcd0000+i for i in range(64,68)]
    f=struct.pack("<68I",*words);back=raw+b"\xa5"*16
    c,m=compare(row,raw,back,f,f);need(c["exact_rgba"]==16 and m==[0,0,0,0],"vk_control_exact")
    for b,a,z in ((back[:-1]+b"\x00",f,f),(back,f,f[:-1]+b"\x00"),(bytes(16)+back[16:],f,f)):
        try:compare(row,raw,b,a,z)
        except ValueError:pass
        else:raise AssertionError("invalid transport accepted")
    g=struct.pack("<68I",*(words[:64]+[0]*4))
    try:compare(row,raw,back,g,g)
    except ValueError:pass
    else:raise AssertionError("invalid output guard")
    altered=words.copy();altered[0]=252
    g=struct.pack("<68I",*altered);c,m=compare(row,raw,back,g,g)
    need(c["rgb_outside_bound"]==1 and c["exact_rgba"]==15 and m[0]==3,"vk_control_deviation")
    print("GT_P03_ANDROID_ARRAY_AUTHORED_CONTROLS_PASS=8")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--phase",choices=("prepare","verify"))
    for k in ("stage","private","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(a.stage.is_absolute() and a.private.is_absolute() and not a.private.is_relative_to(a.stage),"vk_private_path")
        (prepare if a.phase=="prepare" else verify)(a)
    except Exception as e:
        s=str(e);print("GT_P03_ANDROID_ARRAY_FAILURE "+(s if re.fullmatch("vk_[a-z_]+",s) else type(e).__name__),file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":main()
