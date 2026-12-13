#!/usr/bin/env python3
"""Private original BC3 alpha endpoint/index join to independent authored calibration."""
import argparse
import hashlib
import io
import json
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path
from scripts import gt_p03_android_array_sampling as base
from scripts import gt_p03_bc3_alpha_differential as diff
from scripts import gt_compare_original_bc3_to_flipbook_pixels as bc
from scripts import gt_particle108_source_pixel_parity as pixels

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
CAL_OLD=ROOT/"p03-bc3-alpha-exhaustive-calibration-actual-49046124090.json"
CAL=ROOT/"p03-bc3-alpha-exhaustive-calibration-receipt-correction-20261213.json"
PRIOR=ROOT/"p03-android-vulkan-bc3-alpha-differential-actual-49045241212.json"
N=524288
KEYS=("samples","srgb_table_bit_exact","unorm_table_bit_exact","both_table_bit_exact",
      "table_formats_bit_exact","baseline_quantization_reproduced","table_quantized_pillow_outside_bound",
      "actual_quantized_pillow_outside_bound","endpoint","interpolation_seven","interpolation_five","fixed")
need=base.need
def sha(b):
    return "sha256:"+hashlib.sha256(b).hexdigest()
def blank():
    return Counter({k:0 for k in KEYS})
def bounded(p,n):
    b=pixels.bounded_snapshot(p,n)
    need(len(b)==n,"join_extent")
    return b
def tuple_at(raw,w,x,y):
    need(w>0 and 0<=x<w and 0<=y<w and len(raw)==((w+3)//4)**2*16,"join_block_extent")
    p=((y//4)*((w+3)//4)+(x//4))*16
    a0,a1=raw[p],raw[p+1]
    k=3*(4*(y%4)+(x%4))
    # Independent bit extraction across byte boundaries, not the prior integer shift.
    code=sum(((raw[p+2+(k+j)//8]>>((k+j)%8))&1)<<j for j in range(3))
    return a0,a1,code
def index(t):
    a0,a1,k=t
    need(0<=a0<=255 and 0<=a1<=255 and 0<=k<=7,"join_index")
    return (a1*256+a0)*8+k
def lookup(table,t):
    need(len(table)==N*4,"join_table_extent")
    return struct.unpack_from("<I",table,index(t)*4)[0]
def receipt_admission():
    r=base.read(CAL);old=base.read(CAL_OLD);c=r["receipt_correction"]
    need(c["failed_join_run"]==49046994400 and c["failed_job"]==150866692739 and c["original_receipt_retained"],"join_correction_identity")
    need(c["supersedes_path"]==str(CAL_OLD) and c["supersedes_blob"]=="9e67f49c81ccfa50320cee1cfabcd231837d81ea","join_correction_identity")
    need(c["corrected_fields"]==["observed.max_abs_alpha_code_error.100.fixed","observed.max_abs_alpha_code_error.101.fixed"] and c["numerical_values_changed"] is False and c["original_artifact_digest_changed"] is False,"join_correction_fields")
    need(base.canonical(old["observed"])==c["old_observed_canonical_digest"]=="sha256:b3765baedc855aa09ed73b2a349c04e40c538faea14223524e0d3cdd1bd562db","join_old_canonical")
    for fmt in ("100","101"):
        a=old["observed"]["max_abs_alpha_code_error"][fmt]["fixed"]
        b=r["observed"]["max_abs_alpha_code_error"][fmt]["fixed"]
        need(type(a) is int and a==0 and type(b) is float and b==0.0,"join_correction_type")
        old["observed"]["max_abs_alpha_code_error"][fmt]["fixed"]=0.0
    need(base.canonical(old)==base.canonical({k:v for k,v in r.items() if k!="receipt_correction"}),"join_correction_drift")
    need(base.canonical(r["observed"])==r["canonical_observed_json_digest"]==c["corrected_observed_canonical_digest"]=="sha256:d8637fde3c6e54868bef2a6eb6a1243fbfc0667c7faa6589591a958fa3e237df","join_corrected_canonical")
    prior=base.read(PRIOR)
    need(prior["run"]==49045241212 and prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"] and base.canonical(prior["observed"])==prior["canonical_observed_json_digest"],"join_prior_receipt")
    return r

def archive(path):
    r=receipt_admission()
    need(r["run"]==49046124090 and r["artifact"]==16647113547 and r["artifact_digest_locally_verified"]
         and r["artifact_crc_verified"] and r["authored_tables_locally_verified"] and r["independent_aggregate_pass"]
         and r["private_cleanup_pass"],"join_cal_receipt")
    b=bounded(path,r["artifact_bytes"])
    need(sha(b)==r["artifact_digest"],"join_zip_digest")
    names=("calibration-safe.json","authored-alpha-floatbits-100.bin","authored-alpha-floatbits-101.bin")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(set(z.namelist())==set(names) and len(z.namelist())==3,"join_zip_members")
        need(0<z.getinfo(names[0]).file_size<=65536 and all(z.getinfo(k).file_size==N*4 for k in names[1:]),"join_zip_extent")
        need(z.testzip() is None,"join_zip_crc")
        q=json.loads(z.read(names[0]))
        need(base.canonical(q)==r["canonical_observed_json_digest"]==base.canonical(r["observed"]),"join_cal_canonical")
        need(q["source_free"] and q["unique_cases_per_format"]==N and q["endpoint_pairs"]==65536 and
             q["raw_roundtrip_exact"] and q["repeat_bits_exact"] and q["backend"]=="lavapipe" and
             sum(q["format_equal_alpha_float_bits"].values())==N,"join_cal_population")
        tables={f:z.read(names[i+1]) for i,f in enumerate((100,101))}
        need(all(sha(tables[f])==q["table_digests"][names[i+1]] for i,f in enumerate((100,101))) and tables[100]==tables[101],"join_table_digest")
    return tables
def accumulate(c,tables,t,mode,pillow,actual,s,u):
    a,b=lookup(tables[100],t),lookup(tables[101],t)
    sq,uq=diff.shader_quantized(a),diff.shader_quantized(b)
    c["samples"]+=1;c[mode]+=1
    c["srgb_table_bit_exact"]+=int(a==s)
    c["unorm_table_bit_exact"]+=int(b==u)
    c["both_table_bit_exact"]+=int(a==s and b==u)
    c["table_formats_bit_exact"]+=int(a==b)
    c["baseline_quantization_reproduced"]+=int(actual in sq and actual in uq)
    c["table_quantized_pillow_outside_bound"]+=int(all(abs(v-pillow)>1 for v in sq) and all(abs(v-pillow)>1 for v in uq))
    c["actual_quantized_pillow_outside_bound"]+=int(abs(actual-pillow)>1)
def join(row,raw,baseline,srgb,unorm,tables):
    c,res=blank(),blank()
    p=0
    for layer in range(row["depth"]):
        for m in range(row["source_mipmap_count"]):
            w=max(1,row["width"]>>m)
            off,n=bc.mip_range(row["width"],row["height"],row["depth"],row["source_mipmap_count"],layer,m,"slice_major")
            payload=raw[off:off+n]; image=bc.dds_bc3(payload,w,w)
            for x,y in base.coords(w):
                need(p+4<=len(baseline) and p+4<=len(srgb) and p+4<=len(unorm),"join_words")
                t=tuple_at(payload,w,x,y)
                _,mode=diff.alpha_ideal(payload,w,w,x,y)
                derived="endpoint" if t[2]<2 else ("interpolation_seven" if t[0]>t[1] else ("interpolation_five" if t[2]<6 else "fixed"))
                need(mode==derived,"join_mode")
                actual=baseline[p+3];pillow=image.getpixel((x,y))[3]
                need(0<=actual<=255,"join_code")
                accumulate(c,tables,t,mode,pillow,actual,srgb[p+3],unorm[p+3])
                if abs(actual-pillow)>1:
                    accumulate(res,tables,t,mode,pillow,actual,srgb[p+3],unorm[p+3])
                p+=4
            g=tuple(0xabcd0000+i for i in range(p,p+4))
            need(baseline[p:p+4]==srgb[p:p+4]==unorm[p:p+4]==g,"join_guard")
            p+=4
    need(p==len(baseline)==len(srgb)==len(unorm),"join_words")
    return c,res
def verify(a):
    tables=archive(a.calibration)
    prior=base.read(PRIOR);actual=base.read(a.differential)
    need(prior["run"]==49045241212 and prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"] and prior["private_cleanup_pass"] and
         base.canonical(actual)==prior["canonical_observed_json_digest"]==base.canonical(prior["observed"]),"join_prior_replay")
    total,res=blank(),blank()
    arrays=layers=subresources=source_bytes=0
    for i,row,raw in base.rows(a.stage):
        if row["source_format_enum"]!=100:
            continue
        p=a.private/f"array-{i:02d}"
        depth=row["depth"];n=depth*row["source_mipmap_count"]
        samples=depth*sum(len(base.coords(max(1,row["width"]>>m))) for m in range(row["source_mipmap_count"]))
        words=(samples+n)*4
        baseline_raw=bounded(p.with_suffix(".raw"),len(raw)+n*16)
        orig=diff.word_stream(bounded(p.with_suffix(".first"),words*4),words)
        s=diff.checked_arm(p.with_suffix(".float100"),baseline_raw,words,depth,len(raw),samples,n)
        u=diff.checked_arm(p.with_suffix(".float101"),baseline_raw,words,depth,len(raw),samples,n)
        c,r=join(row,raw,orig,s,u,tables)
        need(c["samples"]==samples,"join_array_population")
        total.update(c);res.update(r)
        arrays+=1;layers+=depth;subresources+=n;source_bytes+=len(raw)
    need((arrays,layers,subresources,source_bytes)==(5,27,297,37749456) and total["samples"]==4023 and res["samples"]==2,"join_population")
    for c,prior_c in ((total,actual["all_samples"]),(res,actual["prior_alpha_residuals"])):
        need(all(0<=c[k]<=c["samples"] for k in KEYS) and
             c["actual_quantized_pillow_outside_bound"]==prior_c["baseline_outside_alpha_bound"] and
             all(c[m]==prior_c["alpha_"+m] for m in ("endpoint","interpolation_seven","interpolation_five","fixed")),"join_partition")
    need(all(res[k]<=total[k] for k in KEYS),"join_subset")
    q=dict(status="OBSERVED_P03_ORIGINAL_ALPHA_AUTHORED_TABLE_JOIN",prior_run=49045241212,calibration_run=49046124090,calibration_artifact=16647113547,
        calibration_archive_verified=True,calibration_tables_verified=True,prior_differential_canonical_exact=True,
        arrays=arrays,layers=layers,subresources=subresources,source_bytes=source_bytes,all_samples=dict(total),prior_alpha_residuals=dict(res),
        all_sample_float_bits_reproduced=total["both_table_bit_exact"]==total["samples"],
        both_prior_residuals_reproduced=res["both_table_bit_exact"]==res["samples"] and res["baseline_quantization_reproduced"]==res["samples"] and res["table_quantized_pillow_outside_bound"]==res["samples"],
        original_threshold_unchanged=True,decoder_source_implementation_authenticated=False,original_sampler_filtering_verified=False,
        original_material_binding_runtime_verified=False,physical_android_gpu_verified=False,original_payloads_published=False,
        original_identifiers_published=False,device=False,game=False,production=False,XAPK=False)
    with a.out.open("x") as f:
        json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ALPHA_TABLE_JOIN "+json.dumps(q,sort_keys=True))
def selftest():
    pattern=sum((i%8)<<(3*i) for i in range(16)).to_bytes(6,"little")
    blocks=[bytes((a0,a1))+pattern+bytes(8) for a0,a1 in ((0,255),(255,0),(17,91),(77,77))]
    raw=b"".join(blocks)
    for y in range(7):
        for x in range(7):
            block=blocks[(y//4)*2+x//4]
            need(tuple_at(raw,7,x,y)==(block[0],block[1],(4*(y%4)+x%4)%8),"join_control_coordinates")
    need(index((0,0,0))==0 and index((255,255,7))==N-1 and index((7,3,2))==(3*256+7)*8+2,"join_control_index")
    table=bytearray(N*4);t=(7,3,2);word=0x3f800000
    struct.pack_into("<I",table,index(t)*4,word)
    need(lookup(table,t)==word and lookup(table,(7,3,1))==0,"join_control_lookup")
    c=blank();accumulate(c,{100:table,101:table},t,"interpolation_seven",253,255,word,word)
    need(c["both_table_bit_exact"]==1 and c["baseline_quantization_reproduced"]==1 and c["table_quantized_pillow_outside_bound"]==1,"join_control_residual")
    c=blank();accumulate(c,{100:table,101:table},t,"interpolation_seven",253,255,word,0)
    need(c["both_table_bit_exact"]==0 and c["unorm_table_bit_exact"]==0,"join_control_mismatch")
    for fn in (lambda:lookup(table[:-1],t),lambda:tuple_at(raw[:-1],7,0,0),lambda:index((0,0,8))):
        try: fn()
        except ValueError: pass
        else: raise AssertionError("join invalid extent/index")
    need(base.canonical({"fixed":0})!=base.canonical({"fixed":0.0}) and base.canonical({"fixed":0.0})==base.canonical({"fixed":0.00}),"join_control_numeric_type")
    receipt_admission()
    print("GT_P03_ALPHA_TABLE_JOIN_CONTROLS_PASS=10")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--preflight",action="store_true")
    for k in ("stage","private","calibration","differential","out"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest: selftest();return
    try:
        if a.preflight:
            need(a.calibration is not None and a.calibration.is_absolute(),"join_path")
            archive(a.calibration)
            print("GT_P03_ALPHA_TABLE_JOIN_ARCHIVE_PREFLIGHT_PASS")
            return
        need(all(x is not None and x.is_absolute() for x in (a.stage,a.private,a.calibration,a.differential,a.out)),"join_path")
        verify(a)
    except Exception as e:
        s=str(e);print("GT_P03_ALPHA_TABLE_JOIN_FAILURE "+(s if re.fullmatch("join_[a-z_]+",s) else type(e).__name__),file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":
    main()
