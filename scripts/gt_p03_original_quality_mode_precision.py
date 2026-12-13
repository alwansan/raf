#!/usr/bin/env python3
"""Private original-array A/B/C/D/A2 diagnostic. Only aggregate counts leave CI."""
import argparse
import json
import math
import struct
from collections import Counter
from fractions import Fraction
from pathlib import Path
from scripts import gt_p03_original_array_sampler as prior
from scripts import gt_p03_private_unity_array_probe as native
from scripts import gt_particle108_source_pixel_parity as pixels

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
ARMS=("base","disable","enable","force","restored")
NEED=prior.need

def admission():
    prior.admission()
    p=prior.read(ROOT/"p03-original-sampler-factorial-actual-49056709723.json")
    q=prior.read(ROOT.parent/"20261209-original-global-quality-aniso-actual-48204153247.json")
    o=p["observed"]
    NEED(p["run"]==49056709723 and p["artifact_digest_locally_verified"] and p["artifact_crc_verified"] and native.canonical(o)==p["canonical_observed_json_digest"],"quality_factorial")
    NEED(o["counts"]["base"]["within_one_code"]==2142 and o["counts"]["aniso_off"]["within_one_code"]==4558 and o["paired_changes"]["aniso_off"]["regressed_one_code"]==0 and o["restored_readbacks_exact"]==9,"quality_factorial")
    NEED(q["run"]==48204153247 and q["observed"]["level_mode_counts"]==[2,1,2] and q["observed"]["serialized_current_mode"]==2 and not q["observed"]["runtime_quality_selection_verified"],"quality_source")
    return o

# Exact dyadic weights and binary32 rounding cells. Compatibility, not implementation proof.
def rounding_cell(x):
    NEED(math.isfinite(x) and 0<=x<=1,"quality_cell")
    n=struct.unpack("<I",struct.pack("<f",x))[0]
    NEED(struct.unpack("<f",struct.pack("<I",n))[0]==x,"quality_float32")
    # Canonicalize negative zero as a numeric endpoint.
    if x==0:n=0
    f=Fraction.from_float(x)
    lo=Fraction.from_float(struct.unpack("<f",struct.pack("<I",max(0,n-1)))[0])
    hi=Fraction.from_float(struct.unpack("<f",struct.pack("<I",n+1))[0])
    return max(Fraction(0),(lo+f)/2),min(Fraction(1),(hi+f)/2)
def exact_interval(got,taps,weights):
    NEED(len(taps)==len(weights)==4 and sum(weights)==1,"quality_weights")
    gc=rounding_cell(got);tc=[rounding_cell(x) for x in taps]
    low=sum(w*p[0] for w,p in zip(weights,tc));high=sum(w*p[1] for w,p in zip(weights,tc))
    distance=max(Fraction(0),gc[0]-high,low-gc[1])
    exact=abs(Fraction.from_float(got)-sum(w*Fraction.from_float(x) for w,x in zip(weights,taps)))
    return exact,distance
def precision_counter():
    return Counter(outside_one_code_samples=0,interval_compatible_samples=0,interval_incompatible_samples=0,outside_components=0,compatible_components=0,incompatible_components=0,max_exact_excess_nanounits=0)
def precision(raw,h,u,v):
    rows=prior.unpack(raw,h);out=precision_counter();limit=Fraction(1,255)
    for r,row in rows.items():
        m=r%11
        for k in range(8):
            uv,lod=prior.case(m,k);selected=int(lod-m>=.5);level=min(10,m+selected)
            _,w,_=prior.coords(uv,level,u,v)
            weights=[Fraction.from_float(x) for x in w]
            got=row[k*9];taps=row[k*9+1:k*9+9];vals=taps[4*selected:4*selected+4]
            outside=0;compatible=0
            for c in range(4):
                ex,dist=exact_interval(got[c],[x[c] for x in vals],weights)
                if ex<=limit:continue
                outside+=1;compatible+=dist<=limit
                out["max_exact_excess_nanounits"]=max(out["max_exact_excess_nanounits"],math.ceil((ex-limit)*10**9))
            out["outside_components"]+=outside;out["compatible_components"]+=compatible
            out["incompatible_components"]+=outside-compatible
            if outside:
                out["outside_one_code_samples"]+=1
                out["interval_compatible_samples"]+=outside==compatible
                out["interval_incompatible_samples"]+=outside!=compatible
    return out
def merge_precision(a,b):
    for k,v in b.items():a[k]=max(a[k],v) if k=="max_exact_excess_nanounits" else a[k]+v

def pair_counter():
    return Counter(changed_sample_bits=0,improved_strict=0,regressed_strict=0,improved_one_code=0,regressed_one_code=0,all_taps_exact=0,samples=0)
def compare(base,other,mode,u,v,h):
    a,b=prior.unpack(base,h),prior.unpack(other,h)
    counts=prior.counter();pairs=pair_counter()
    for r in range(h):
        m=r%11
        for k in range(8):
            start=k*9;ga=a[r][start];gb=b[r][start]
            ta=a[r][start+1:start+9];tb=b[r][start+1:start+9]
            pack=lambda vs: b"".join(struct.pack("<4f",*x) for x in vs)
            NEED(pack(ta)==pack(tb),"factorial_tap_changed")
            NEED(all(math.isfinite(x) and 0<=x<=1 for vec in (ga,gb,*tb) for x in vec),"factorial_domain")
            uv,lod=prior.case(m,k);opts=prior.hypotheses(tb,uv,lod,m,u,v)
            ea,eb=prior.err(ga,opts[mode]),prior.err(gb,opts[mode])
            prior.record(counts,gb,opts,mode,m,k,uv,lod)
            pairs["changed_sample_bits"]+=pack([ga])!=pack([gb])
            pairs["improved_strict"]+=ea>prior.EPS and eb<=prior.EPS
            pairs["regressed_strict"]+=ea<=prior.EPS and eb>prior.EPS
            pairs["improved_one_code"]+=ea>prior.CODE and eb<=prior.CODE
            pairs["regressed_one_code"]+=ea<=prior.CODE and eb>prior.CODE
            pairs["all_taps_exact"]+=8;pairs["samples"]+=1
    return counts,pairs

def verify(a):
    old=admission()
    p=a.probe/"ProbeResults";q=prior.read(p/"gt-p03-array-sampler-report.json")
    NEED(q["status"]=="OBSERVED_P03_UNITY_ORIGINAL_QUALITY_MODE_PRECISION" and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["graphicsBackend"]=="Vulkan","factorial_editor")
    NEED(all(q[k] is True for k in ("v2GuardPassed","postRestoreV2GuardPassed","linear","softwareVulkan","shaderSupported","assetSnapshotsExact","qualityUnchanged")),"factorial_gate")
    NEED(all(q[k] is False for k in ("playerBuilt","gameRender","physicalDevice")),"factorial_scope")
    NEED((q["arrays"],q["layers"],q["subresources"],q["sourceBytes"],q["draws"],q["readbacks"],q["samplerIdentityChecks"],q["settingsChecks"],q["restoredArrays"],q["bytesPerPixel"],q["privateReadbackBytes"])==(9,52,572,72702656,90,90,90,45,9,16,6680960),"factorial_population")
    pairs=sorted(native.exact_pairs(a),key=lambda p:p[0]["guid"])
    contract=prior.read(a.probe/"private-array-probe-contract.json")
    NEED(contract["schema"]=="GT_PRIVATE_UNITY_ARRAY_PROBE_V2" and len(contract["arrays"])==len(pairs)==9,"factorial_contract")
    totals={k:prior.counter() for k in ARMS};changes={k:pair_counter() for k in ARMS};prec={k:precision_counter() for k in ARMS}
    source=Counter();mx=[0]*4;files={"gt-p03-array-sampler-report.json"}
    hist=Counter();restore_exact=0;bias_count=0;aniso_count=0
    strata={k:{a:prior.counter() for a in ARMS} for k in ("bias_zero","bias_nonzero","aniso_one_or_less","aniso_above_one")}
    for i,(c,row,raw) in enumerate(pairs):
        ex=contract["arrays"][i];s=row["sampler"]
        NEED(ex["guid"]==c["guid"] and ex["native_file_id"]==18700000 and ex["asset_path"]==f"Assets/Arrays/array-{i:02d}.asset" and ex["graphics_format"]==row["source_format_enum"] and ex["source_sampler"]==s and ex["subresources"]==native.subresources(raw,c),"factorial_source_contract")
        NEED(s["m_FilterMode"]==1,"factorial_filter")
        h=row["depth"]*11;n=h*prior.WIDTH*16;data={}
        for arm in ARMS:
            names=[f"array-{i:02d}.{arm}.{suffix}" for suffix in ("a","a2")];files.update(names)
            first,repeat=[pixels.bounded_snapshot(p/name,n) for name in names]
            NEED(len(first)==n and first==repeat,"factorial_repeat");data[arm]=first
        NEED(data["base"]==data["restored"],"factorial_restore");restore_exact+=1
        mode,ref,_,src,errors=prior.inspect(row,raw,data["base"],data["base"])
        source.update(src);mx=[max(x,y) for x,y in zip(mx,errors)]
        bias=s["m_MipBias"]!=0;aniso=s["m_Aniso"]>1;bias_count+=bias;aniso_count+=aniso
        hist[f"bias_nonzero={int(bias)},aniso_above_one={int(aniso)}"]+=1
        for arm in ARMS:
            count,delta=compare(data["base"],data[arm],mode,s["m_WrapU"],s["m_WrapV"],h)
            if arm in ("base","restored"):NEED(count==ref and delta["changed_sample_bits"]==0,"factorial_baseline")
            prior.merge(totals[arm],count);changes[arm].update(delta)
            merge_precision(prec[arm],precision(data[arm],h,s["m_WrapU"],s["m_WrapV"]))
            prior.merge(strata["bias_nonzero" if bias else "bias_zero"][arm],count)
            prior.merge(strata["aniso_above_one" if aniso else "aniso_one_or_less"][arm],count)
    NEED({x.name for x in p.iterdir()}==files,"factorial_files")
    NEED(bias_count==q["originalNonzeroBiasArrays"] and aniso_count==q["originalAnisoAboveOneArrays"] and restore_exact==9,"factorial_settings")
    NEED(all(x["samples"]==4576 for x in totals.values()) and all(x["samples"]==4576 and x["all_taps_exact"]==36608 for x in changes.values()),"factorial_counts")
    NEED(totals["base"]==totals["restored"],"factorial_reset")
    for arm in ARMS:
        NEED(totals[arm]["within_strict"]-totals["base"]["within_strict"]==changes[arm]["improved_strict"]-changes[arm]["regressed_strict"],"factorial_partition")
        NEED(totals[arm]["within_one_code"]-totals["base"]["within_one_code"]==changes[arm]["improved_one_code"]-changes[arm]["regressed_one_code"],"factorial_partition")
    replay=dict(counts_exact=dict(totals["base"])==old["counts"]["base"],disable_counts_exact=dict(totals["disable"])==old["counts"]["aniso_off"],source_taps_exact=dict(source)==old["source_load_taps"],source_error_exact=mx==old["max_source_rgba8_error"])
    NEED(all(prec[k]["outside_one_code_samples"]==prec[k]["interval_compatible_samples"]+prec[k]["interval_incompatible_samples"] and prec[k]["outside_components"]==prec[k]["compatible_components"]+prec[k]["incompatible_components"] for k in ARMS),"quality_interval_partition")
    report=dict(status="OBSERVED_P03_ORIGINAL_QUALITY_MODE_PRECISION",editor=q,precision={k:dict(v) for k,v in prec.items()},precision_scope="Exact rational interpolation of observed binary32 Load values; half-ULP cells classify compatibility, not implementation or a new tolerance.",counts={k:dict(v) for k,v in totals.items()},paired_changes={k:dict(v) for k,v in changes.items()},strata={k:{a:dict(v) for a,v in arms.items()} for k,arms in strata.items()},settings_population=dict(hist),prior_baseline_aggregate_replay=replay,
        source_load_taps=dict(source),max_source_rgba8_error=mx,all_repeats_bit_exact=True,restored_readbacks_exact=restore_exact,all_cross_arm_taps_bit_exact=True,
        strict_float_tolerance=prior.EPS,one_code_denominator=255,source_bounds_unchanged=True,authored_material_only=True,temporary_private_import_settings_only=True,
        original_shader_execution_verified=False,game=False,device=False,production=False,XAPK=False,original_payloads_published=False,original_identifiers_published=False)
    with a.out.open("x") as f:json.dump(report,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ORIGINAL_QUALITY_PRECISION_SAFE "+json.dumps(report,sort_keys=True))
def selftest():
    admission()
    def fixture(perturb=False,tap_mutation=False):
        rows=[]
        for m in range(11):
            row=[(0,m,m,-1.)]
            for k in range(8):
                v=(.125,.25,.5,.75)
                got=(.875,.25,.5,.75) if perturb and k==0 else v
                taps=[v]*8
                if tap_mutation and m==0 and k==0:taps[0]=(.5,.25,.5,.75)
                row+=[got,*taps]
            rows.append(b"".join(struct.pack("<4f",*x) for x in row))
        return b"".join(rows)
    a=fixture();b=fixture(True)
    c,d=compare(a,a,1,1,1,11)
    NEED(c["within_strict"]==88 and d["changed_sample_bits"]==0 and d["all_taps_exact"]==704,"factorial_control_equal")
    c,d=compare(a,b,1,1,1,11)
    NEED(c["within_strict"]==77 and d["regressed_one_code"]==11 and d["regressed_strict"]==11,"factorial_control_regress")
    c,d=compare(b,a,1,1,1,11)
    NEED(c["within_strict"]==88 and d["improved_one_code"]==11 and d["improved_strict"]==11,"factorial_control_improve")
    for bad in (fixture(tap_mutation=True),a[:-1]):
        try:compare(a,bad,1,1,1,11)
        except ValueError:pass
        else:raise AssertionError("bad witness")
    x=struct.unpack("<f",struct.pack("<f",1/255))[0]
    w=[Fraction(1),Fraction(0),Fraction(0),Fraction(0)]
    ex,dist=exact_interval(x,[0.]*4,w)
    NEED(ex>Fraction(1,255) and dist<=Fraction(1,255),"quality_rounding_boundary")
    ex,dist=exact_interval(.75,[.5]*4,w)
    NEED(ex==Fraction(1,4) and dist>Fraction(1,255),"quality_large_difference")
    NEED(rounding_cell(0.)[0]==0 and rounding_cell(1.)[1]==1,"quality_endpoint")
    t=precision(a,11,1,1);NEED(t["outside_one_code_samples"]==0,"quality_constant")
    t=precision(b,11,1,1);NEED(t["interval_incompatible_samples"]==11 and t["outside_components"]==11,"quality_partition")
    print("GT_P03_ORIGINAL_QUALITY_PRECISION_CONTROLS_PASS=10")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("work","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:verify(a)
    except Exception as e:
        # Never print original identifiers, paths, pixels or exception values.
        print("GT_P03_ORIGINAL_QUALITY_PRECISION_FAILURE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
