#!/usr/bin/env python3
"""Source-free exhaustive BC3 alpha calibration, no game bytes or original IDs."""
import argparse
import array
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

WIDTH=1024
N=WIDTH*WIDTH
PAIRS=256*256
UNIQUE=PAIRS*8
RAW=N
WORDS=N*4+4
FLOAT_BYTES=WORDS*4
SOURCE=Path("tools/gt_p03_android_array/probe.c")
SOURCE_BLOB="f7f4c4fb0319a17deb19a81017fb91d71d7e0780"
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-android-vulkan-bc3-alpha-differential-actual-49045241212.json")
PATTERN=sum((i%8)<<(3*i) for i in range(16)).to_bytes(6,"little")
RED=bytes((0,248,224,7,0,0,0,0))
MODES=("endpoint","seven","five","fixed")
def need(ok,label):
    if not ok:
        raise ValueError(label)
def canonical(d):
    return "sha256:"+hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def digest(b):
    return "sha256:"+hashlib.sha256(b).hexdigest()
def exact_file(path, size):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size==size,"cal_file_extent")
    b=path.read_bytes()
    need(len(b)==size,"cal_file_extent")
    return b
def admission():
    r=json.loads(PRIOR.read_text())
    q=r["observed"]
    need(r["run"]==49045241212 and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and canonical(q)==r["canonical_observed_json_digest"],"cal_prior")
    need(q["all_samples"]["alpha_float_bits_equal"]==4023 and q["all_samples"]["baseline_alpha_from_srgb_float"]==4023 and q["prior_alpha_residuals"]["alpha_interpolation_seven"]==2 and not q["alpha_cause_confirmed"],"cal_prior")
def source_bytes():
    # Each block (bx,by) encodes every alpha index twice; color is opaque red.
    return b"".join(bytes((a0,a1))+PATTERN+RED for a1 in range(256) for a0 in range(256))
def ideal(a0,a1,i):
    need(0<=a0<=255 and 0<=a1<=255 and 0<=i<8,"cal_ideal_domain")
    if i<2:
        return (a0 if i==0 else a1),1,"endpoint"
    if a0>a1:
        return (8-i)*a0+(i-1)*a1,7,"seven"
    if i<6:
        return (6-i)*a0+(i-1)*a1,5,"five"
    return (0 if i==6 else 255),1,"fixed"
def location(a0,a1,i,repeat):
    x=4*a0+i%4
    y=4*a1+i//4+repeat*2
    return (y*WIDTH+x)*4
def f32(word):
    need(0<=word<=0x3f800000,"cal_float_domain")
    return struct.unpack("<f",struct.pack("<I",word))[0]
def uint_words(b):
    need(len(b)%4==0,"cal_word_extent")
    a=array.array("I")
    need(a.itemsize==4,"cal_word_extent")
    a.frombytes(b)
    if sys.byteorder!="little":
        a.byteswap()
    return a
def little_bytes(a):
    if sys.byteorder=="little":
        return a.tobytes()
    a=array.array("I",a);a.byteswap()
    return a.tobytes()
def fixed_guard(a):
    need(len(a)==WORDS and tuple(a[-4:])==tuple(0xabcd0000+i for i in range(WORDS-4,WORDS)),"cal_guard")
def read_arm(work,fmt,source):
    p=work/f"format-{fmt}"
    lines=p.with_suffix(".log").read_text().splitlines()
    bs=[x for x in lines if x.startswith("BCA_BACKEND device=")]
    need(len(bs)==1 and re.search("llvmpipe|lavapipe",bs[0],re.I) and "swiftshader" not in bs[0].lower(),"cal_backend")
    need(lines.count("GT_P03_VK_CAP feature=1 query=0 admitted=1")==1 and lines.count("GT_P03_VK_ARRAY_PASS")==1 and lines.count(f"GT_P03_VK_ARRAY_DONE layers=1 subresources=1 raw_bytes={RAW} samples={N} repeats=2 raw_guards=1")==1,"cal_execution")
    need(exact_file(p.with_suffix(".raw"),RAW+16)==source+b"\xa5"*16,"cal_raw_roundtrip")
    first=exact_file(p.with_suffix(".first"),FLOAT_BYTES)
    second=exact_file(p.with_suffix(".second"),FLOAT_BYTES)
    need(first==second,"cal_repeat")
    a=uint_words(first)
    fixed_guard(a)
    return a
def derive(build):
    b=SOURCE.read_bytes()
    h=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    need(h==SOURCE_BLOB,"cal_source_pin")
    s=b.decode()
    replacements=[
        ("enum { MIPS=11, EXTENT=1024, MAX_LAYERS=52 };","enum { MIPS=1, EXTENT=1024, MAX_LAYERS=1 };"),
        ("static uint32_t grid(uint32_t m){uint32_t w=dim(m);return w<4?w:4;}","static uint32_t grid(uint32_t m){return dim(m);}"),
        ("vkCmdDispatch(cb,1,1,1);","vkCmdDispatch(cb,(dim(m)+3)/4,(dim(m)+3)/4,1);"),
        (".maxLod=10.f}",".maxLod=0.f}"),
        ("    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);","    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);\n    REQUIRE(props.limits.maxComputeWorkGroupCount[0]>=256&&props.limits.maxComputeWorkGroupCount[1]>=256&&props.limits.maxStorageBufferRange>=16777232u);"),
    ]
    for old,new in replacements:
        need(s.count(old)==1,"cal_derive_anchor")
        s=s.replace(old,new)
    (build/"probe.c").write_text(s)
    spv=(build/"bc.spv").read_bytes()
    need(20<=len(spv)<=65536 and len(spv)%4==0,"cal_spv")
    w=struct.unpack("<"+"I"*(len(spv)//4),spv)
    need(w[0]==0x07230203,"cal_spv")
    (build/"bc_array_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t array_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
def mode_counter():
    return Counter({k:0 for k in ("cases","floor_code","nearest_code","ceil_code","within_one_ideal","within_two_ideal","outside_two_ideal","alpha_float_is_normalized_integer_code","positive_error","negative_error","zero_error")})
def compare(s,u):
    result={fmt:{mode:mode_counter() for mode in MODES} for fmt in (100,101)}
    max_abs={fmt:{mode:0.0 for mode in MODES} for fmt in (100,101)}
    same=Counter({mode:0 for mode in MODES})
    table={100:array.array("I"),101:array.array("I")}
    # Include exact float32 code normalization and a rounded reciprocal
    # multiplication hypothesis; neither is a pass gate for interpolation.
    integer_bits=[struct.unpack("<I",struct.pack("<f",v/255))[0] for v in range(256)]
    reciprocal=struct.unpack("<f",struct.pack("<f",1/255))[0]
    mul_bits=[struct.unpack("<I",struct.pack("<f",v*reciprocal))[0] for v in range(256)]
    for a1 in range(256):
        for a0 in range(256):
            for i in range(8):
                j,k=location(a0,a1,i,0),location(a0,a1,i,1)
                num,den,mode=ideal(a0,a1,i)
                floor=num//den
                ceil=(num+den-1)//den
                nearest=(2*num+den)//(2*den)
                vals=[]
                for fmt,words in ((100,s),(101,u)):
                    # Two distinct pixels per index; RGB endpoints act as
                    # independent image/address sentinels in both formats.
                    need(tuple(words[j:j+3])==tuple(words[k:k+3])==(0x3f800000,0,0),"cal_rgb_control")
                    v=words[j+3]
                    need(v==words[k+3],"cal_spatial_repeat")
                    f=f32(v)*255
                    q=int(math.floor(f+0.5))
                    err=f-num/den
                    c=result[fmt][mode];c["cases"]+=1
                    c["floor_code"]+=int(q==floor)
                    c["nearest_code"]+=int(q==nearest)
                    c["ceil_code"]+=int(q==ceil)
                    c["within_one_ideal"]+=int(abs(err)<=1+1e-5)
                    c["within_two_ideal"]+=int(abs(err)<=2+1e-5)
                    c["outside_two_ideal"]+=int(abs(err)>2+1e-5)
                    c["alpha_float_is_normalized_integer_code"]+=int(v in (integer_bits[q],mul_bits[q]))
                    c["positive_error"]+=int(err>1e-5)
                    c["negative_error"]+=int(err< -1e-5)
                    c["zero_error"]+=int(abs(err)<=1e-5)
                    max_abs[fmt][mode]=max(max_abs[fmt][mode],abs(err))
                    if mode in ("endpoint","fixed"):
                        need(abs(err)<0.001,"cal_endpoint_control")
                    table[fmt].append(v);vals.append(v)
                same[mode]+=int(vals[0]==vals[1])
    population={mode:result[100][mode]["cases"] for mode in MODES}
    need(population=={"endpoint":131072,"seven":195840,"five":131584,"fixed":65792} and sum(population.values())==UNIQUE,"cal_population")
    need(all(len(table[f])==UNIQUE for f in table),"cal_table_extent")
    return result,max_abs,same,table,population
def prepare(work):
    admission()
    work.mkdir(mode=0o700)
    b=source_bytes();need(len(b)==RAW,"cal_source_extent")
    (work/"authored.bc3").write_bytes(b)
def verify(work,out):
    admission()
    b=source_bytes()
    need(exact_file(work/"authored.bc3",RAW)==b,"cal_fixture_drift")
    transport=json.loads((work/"transport.json").read_text())
    need(transport==dict(api=35,abi="x86_64",requested_backend="lavapipe",executable_hash_match=True,source_guest_hash_matches=3,arms=2,guest_cleanup=True),"cal_transport")
    s,u=read_arm(work,100,b),read_arm(work,101,b)
    result,max_abs,same,table,population=compare(s,u)
    out.mkdir(mode=0o700)
    digests={}
    for fmt,a in table.items():
        name=f"authored-alpha-floatbits-{fmt}.bin"
        bb=little_bytes(a)
        need(len(bb)==UNIQUE*4,"cal_table_extent")
        (out/name).write_bytes(bb)
        digests[name]=digest(bb)
    q=dict(status="OBSERVED_P03_AUTHORED_EXHAUSTIVE_BC3_ALPHA_CALIBRATION",prior_run=49045241212,
        source_free=True,authored_source_digest=digest(b),fixture_bytes=RAW,endpoint_pairs=PAIRS,
        unique_cases_per_format=UNIQUE,pixels_per_format=N,format_arms=2,repeat_arms=4,
        raw_roundtrip_exact=True,raw_guard_bytes_per_arm=16,output_guard_words_per_repeat=4,
        raw_guards_exact=True,repeat_bits_exact=True,spatial_duplicate_alpha_exact=True,rgb_sentinel_exact=True,
        endpoint_fixed_controls_pass=True,case_population=population,format_equal_alpha_float_bits=dict(same),
        by_format={str(f):{k:dict(v) for k,v in m.items()} for f,m in result.items()},
        max_abs_alpha_code_error={str(k):v for k,v in max_abs.items()},table_digests=digests,
        table_layout="uint32 little-endian floatBitsToUint(alpha), index=(a1*256+a0)*8+code; authored only",
        android_api=35,guest_abi="x86_64",backend="lavapipe",original_residual_join_verified=False,
        original_threshold_unchanged=True,original_payloads_published=False,original_identifiers_published=False,
        physical_android_gpu_verified=False,device=False,game=False,production=False,XAPK=False)
    (out/"calibration-safe.json").write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_P03_ALPHA_CALIBRATION_SAFE "+json.dumps(q,sort_keys=True))
def selftest():
    b=source_bytes();need(len(b)==RAW and len(PATTERN)==6,"cal_control_extent")
    for a0,a1 in ((0,0),(255,255),(255,0),(0,255),(177,64)):
        block=b[(a1*256+a0)*16:(a1*256+a0+1)*16]
        need(block[:2]==bytes((a0,a1)) and block[8:]==RED,"cal_control_block")
        for i in range(16):
            need((int.from_bytes(block[2:8],"little")>>(3*i))&7==i%8,"cal_control_index")
    need(ideal(240,30,2)==(1470,7,"seven") and ideal(30,240,2)==(360,5,"five"),"cal_control_ideal")
    need(ideal(0,255,6)==(0,1,"fixed") and ideal(0,255,7)==(255,1,"fixed"),"cal_control_fixed")
    need(location(255,255,7,1)==(N-1)*4 and location(0,0,0,0)==0 and location(1,0,0,0)==16,"cal_control_address")
    need(f32(0)==0 and f32(0x3f800000)==1,"cal_control_float")
    try:
        f32(0x7fc00000)
    except ValueError:
        pass
    else:
        raise AssertionError("cal_control_bad_float")
    a=array.array("I",[0x01020304,0x3f800000]);need(uint_words(little_bytes(a))==a,"cal_control_endian")
    print("GT_P03_ALPHA_CAL_CONTROLS_PASS=8")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    p.add_argument("--phase",choices=("prepare","derive","verify"))
    for k in ("work","build","out"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest();return
    need(a.work is not None and a.work.is_absolute(),"cal_path")
    if a.phase=="prepare":
        prepare(a.work)
    elif a.phase=="derive":
        need(a.build is not None and a.build.is_absolute(),"cal_path")
        derive(a.build)
    elif a.phase=="verify":
        need(a.out is not None and a.out.is_absolute() and not a.out.is_relative_to(a.work),"cal_path")
        verify(a.work,a.out)
    else:
        raise ValueError("cal_phase")
if __name__=="__main__":
    main()
