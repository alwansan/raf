#!/usr/bin/env python3
"""Original array SampleLevel versus independently addressed GPU Load tap oracle."""
import argparse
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
from scripts import gt_p03_unity_material_load as load

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
PRIOR=ROOT/"p03-unity-original-array-material-load-actual-49048914238.json"
SLOTS=ROOT/"p03-unity-original-material-slot-import-actual-49050704587.json"
WIDTH=73
CASES=8
MODES=("point","bilinear","trilinear")
EPS=1e-5
CODE=1/255
def need(ok,code):
    if not ok:raise ValueError(code)
def read(p,n=1024**2):return json.loads(pixels.bounded_snapshot(p,n))
def admission():
    load.admission()
    for path,run in ((PRIOR,49048914238),(SLOTS,49050704587)):
        r=read(path);q=r["observed"]
        need(r["run"]==run and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and native.canonical(q)==r["canonical_observed_json_digest"],"sampler_prior")
        if path==PRIOR:
            need(q["repeated_a_bit_exact"] and q["all_b_sentinel_samples_exact"] and q["editor"]["subresources"]==572 and q["counts"]["samples"]==7748,"sampler_prior")
        else:
            need(q["all_serialized_slots_exact"] and q["all_shader_api_slots_exact"] and q["editor"]["apiExact"]==28,"sampler_prior")
def case(m,k):
    w=1024>>m
    coords=((.5/w,.5/w),(1.25/w,1.75/w),(-.25/w,.75/w),
            (1+.25/w,1-.25/w),(.75/w,-.25/w),(1-.25/w,1+.25/w),
            (.375,.625),(.625,.375))
    return coords[k],min(10.,m+(.25 if k==6 else .75 if k==7 else 0.))
def address(i,w,mode):
    need(0<=mode<=3 and w>0,"sampler_address")
    if mode==0:return i%w
    if mode==1:return max(0,min(w-1,i))
    if mode==2:
        t=i%(2*w)
        return t if t<w else 2*w-1-t
    return max(0,min(w-1,abs(i+.5).__floor__()))
def coords(uv,level,u,v):
    w=1024>>level
    a,b=(x*w-.5 for x in uv);ix,iy=math.floor(a),math.floor(b)
    f,g=a-ix,b-iy
    pos=[(address(ix+x,w,u),address(iy+y,w,v)) for y in (0,1) for x in (0,1)]
    weights=((1-f)*(1-g),f*(1-g),(1-f)*g,f*g)
    nearest=int(f>=.5)+2*int(g>=.5)
    return pos,weights,nearest
def mix(values,weights):
    return tuple(sum(v[c]*w for v,w in zip(values,weights)) for c in range(4))
def hypotheses(taps,uv,lod,m,u,v):
    levels=(m,min(m+1,10))
    records=[coords(uv,i,u,v) for i in levels]
    t=lod-m
    n=int(t>=.5)
    near=taps[n*4+records[n][2]]
    linear=[mix(taps[j*4:j*4+4],r[1]) for j,r in enumerate(records)]
    return (near,linear[n],mix(linear,(1-t,t)))
def err(a,b):return max(abs(x-y) for x,y in zip(a,b))
def unpack(raw,h):
    need(len(raw)==WIDTH*h*16,"sampler_extent")
    data={};order=[]
    for y in range(h):
        p=y*WIDTH*16
        marker=struct.unpack_from("<4f",raw,p)
        need(all(math.isfinite(x) for x in marker) and marker[3]==-1. and marker[2]==int(marker[2]) and 0<=marker[2]<h,"sampler_marker")
        r=int(marker[2])
        need(marker[:2]==(r//11,r%11) and r not in data,"sampler_marker")
        order.append(r)
        data[r]=[struct.unpack_from("<4f",raw,p+x*16) for x in range(1,WIDTH)]
    need(order in (list(range(h)),list(reversed(range(h)))),"sampler_order")
    return data
def counter():
    return Counter(samples=0,within_strict=0,within_one_code=0,exact=0,
        other_hypothesis_distinguished=0,distinct_intended_vs_alternative=0,
        fractional_lod_samples=0,wrap_crossing_samples=0,point_tie_samples=0,
        max_error_nanounits=0)
def record(c,got,options,mode,m,k,uv,lod):
    e=err(got,options[mode])
    c["samples"]+=1
    c["exact"]+=int(e==0)
    c["within_strict"]+=int(e<=EPS)
    c["within_one_code"]+=int(e<=CODE)
    c["max_error_nanounits"]=max(c["max_error_nanounits"],math.ceil(e*10**9))
    distinct=[j for j in range(3) if j!=mode and err(options[j],options[mode])>CODE]
    c["distinct_intended_vs_alternative"]+=int(bool(distinct))
    c["other_hypothesis_distinguished"]+=int(bool(distinct) and e<=CODE and all(err(got,options[j])>CODE for j in distinct))
    c["fractional_lod_samples"]+=int(lod!=m)
    c["wrap_crossing_samples"]+=int(k in (2,3,4,5))
    selected=min(10,int(math.floor(lod+.5)))
    c["point_tie_samples"]+=int(mode==0 and any(x*(1024>>selected)==math.floor(x*(1024>>selected)) for x in uv))
def merge(a,b):
    for k,v in b.items():a[k]=max(a[k],v) if k=="max_error_nanounits" else a[k]+v
def inspect(row,raw,a,b):
    h=row["depth"]*11
    need(a==b,"sampler_repeat")
    data=unpack(a,h);s=row["sampler"]
    mode,u,v=(s[k] for k in ("m_FilterMode","m_WrapU","m_WrapV"))
    need(type(mode) is int and mode in range(3) and type(u) is int and u in range(4) and type(v) is int and v in range(4),"sampler_mode")
    counts=counter();bycase=[counter() for _ in range(CASES)]
    src=Counter(taps=0,unique_taps=0,exact_rgba=0,within_prior_bound=0,rgb_outside_bound=0,alpha_outside_bound=0)
    maxerr=[0]*4
    for l in range(row["depth"]):
        images=[]
        for m in range(11):
            w=1024>>m
            off,n=bc.mip_range(1024,1024,row["depth"],11,l,m,"slice_major")
            images.append(bc.dds_bc3(raw[off:off+n],w,w))
        seen={}
        for m in range(11):
            values=data[l*11+m]
            for k in range(CASES):
                got=values[k*9];taps=values[k*9+1:k*9+9]
                need(all(math.isfinite(x) and 0<=x<=1 for vec in [got,*taps] for x in vec),"sampler_domain")
                uv,lod=case(m,k)
                for j,level in enumerate((m,min(m+1,10))):
                    pos,_,_=coords(uv,level,u,v)
                    for t,(x,y) in enumerate(pos):
                        value=taps[j*4+t]
                        key=(level,x,y);bits=struct.pack("<4f",*value)
                        src["taps"]+=1
                        if key in seen:
                            need(seen[key]==bits,"sampler_tap_identity")
                            continue
                        seen[key]=bits;src["unique_taps"]+=1
                        want=vk.reference(images[level].getpixel((x,y)),row["source_format_enum"])
                        got8=tuple(int(math.floor(f*255+.5)) for f in value)
                        e=[abs(x-y) for x,y in zip(got8,want)]
                        maxerr=[max(x,y) for x,y in zip(maxerr,e)]
                        src["exact_rgba"]+=int(not any(e))
                        src["within_prior_bound"]+=int(max(e[:3])<=2 and e[3]<=1)
                        src["rgb_outside_bound"]+=int(max(e[:3])>2)
                        src["alpha_outside_bound"]+=int(e[3]>1)
                options=hypotheses(taps,uv,lod,m,u,v)
                record(counts,got,options,mode,m,k,uv,lod)
                record(bycase[k],got,options,mode,m,k,uv,lod)
    return mode,counts,bycase,src,maxerr
def verify(a):
    admission()
    q=read(a.probe/"ProbeResults/gt-p03-array-sampler-report.json")
    need(q["status"]=="OBSERVED_P03_UNITY_ORIGINAL_ARRAY_SAMPLER" and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["graphicsBackend"]=="Vulkan","sampler_editor")
    need(all(q[k] is True for k in ("v2GuardPassed","linear","softwareVulkan","shaderSupported","assetSnapshotsExact","qualityUnchanged")),"sampler_editor_gate")
    need(all(q[k] is False for k in ("playerBuilt","gameRender","physicalDevice")),"sampler_scope")
    need((q["arrays"],q["layers"],q["subresources"],q["sourceBytes"],q["draws"],q["readbacks"],q["samplerIdentityChecks"],q["bytesPerPixel"],q["privateReadbackBytes"])==(9,52,572,72702656,18,18,18,16,1336192),"sampler_population")
    pairs=sorted(native.exact_pairs(a),key=lambda p:p[0]["guid"])
    contract=read(a.probe/"private-array-probe-contract.json")
    need(contract["schema"]=="GT_PRIVATE_UNITY_ARRAY_PROBE_V2" and len(contract["arrays"])==len(pairs)==9,"sampler_contract")
    total=counter();byfilter={x:counter() for x in MODES};bycase=[counter() for _ in range(CASES)]
    src=Counter();mx=[0]*4;filter_arrays=Counter();files={"gt-p03-array-sampler-report.json"}
    for i,(c,row,raw) in enumerate(pairs):
        ex=contract["arrays"][i]
        need(ex["guid"]==c["guid"] and ex["native_file_id"]==18700000 and ex["asset_path"]==f"Assets/Arrays/array-{i:02d}.asset" and ex["graphics_format"]==row["source_format_enum"] and ex["source_sampler"]==row["sampler"] and ex["subresources"]==native.subresources(raw,c),"sampler_source_contract")
        names=[f"array-{i:02d}.{suffix}" for suffix in ("a","a2")];files.update(names)
        n=row["depth"]*11*WIDTH*16
        data=[pixels.bounded_snapshot(a.probe/"ProbeResults"/name,n) for name in names]
        mode,counts,case_counts,source,err8=inspect(row,raw,*data)
        merge(total,counts);merge(byfilter[MODES[mode]],counts)
        for j,x in enumerate(case_counts):merge(bycase[j],x)
        filter_arrays[MODES[mode]]+=1;src.update(source);mx=[max(x,y) for x,y in zip(mx,err8)]
    need({p.name for p in (a.probe/"ProbeResults").iterdir()}==files,"sampler_file_population")
    need(total["samples"]==4576 and total["wrap_crossing_samples"]==2288 and total["fractional_lod_samples"]==1040 and src["taps"]==36608 and sum(filter_arrays.values())==9 and sum(x["samples"] for x in byfilter.values())==4576 and all(x["samples"]==572 for x in bycase),"sampler_sample_population")
    out=dict(status="OBSERVED_P03_ORIGINAL_ARRAY_SAMPLELEVEL_DIAGNOSTIC",editor=q,counts=dict(total),
        filter_array_counts=dict(filter_arrays),filter_counts={k:dict(v) for k,v in byfilter.items()},
        case_counts=[dict(v) for v in bycase],source_load_taps=dict(src),max_source_rgba8_error=mx,
        repeat_bit_exact=True,all_source_contracts_verified=True,all_samples_within_one_code=total["within_one_code"]==4576,
        all_samples_within_strict=total["within_strict"]==4576,strict_float_tolerance=EPS,
        comparison_one_code_denominator=255,source_load_prior_bounds_unchanged=True,
        authored_material_only=True,explicit_sample_level=True,implicit_lod_bias_verified=False,
        anisotropic_filtering_verified=False,original_shader_sampler_execution_verified=False,
        original_payloads_published=False,original_identifiers_published=False,device=False,game=False,production=False,XAPK=False)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ARRAY_SAMPLER_SAFE "+json.dumps(out,sort_keys=True))
def selftest():
    admission()
    need([address(x,4,0) for x in (-5,-1,0,3,4,8)]==[3,3,0,3,0,0],"sampler_control_repeat")
    need([address(x,4,1) for x in (-5,-1,0,3,4,8)]==[0,0,0,3,3,3],"sampler_control_clamp")
    need([address(x,4,2) for x in (-5,-1,0,3,4,8)]==[3,0,0,3,3,0],"sampler_control_mirror")
    need([address(x,4,3) for x in (-5,-1,0,3,4,8)]==[3,0,0,3,3,3],"sampler_control_mirror_once")
    pos,w,n=coords((1.25/1024,1.75/1024),0,0,0)
    need(pos==[(0,1),(1,1),(0,2),(1,2)] and w==(.1875,.5625,.0625,.1875) and n==1,"sampler_control_weights")
    taps=[(x/8.,)*4 for x in range(8)]
    uv,lod=case(0,1);p,b,t=hypotheses(taps,uv,lod,0,0,0)
    need(p==(.125,)*4 and b==(.15625,)*4 and b==t,"sampler_control_spatial")
    uv,lod=case(0,6);p,b,t=hypotheses(taps,uv,lod,0,0,0)
    need(t!=p and t!=b,"sampler_control_mip")
    def grid(h,rev=False):
        order=list(range(h));order=order[::-1] if rev else order
        return b"".join(struct.pack("<4f",i//11,i%11,i,-1)+struct.pack("<4f",.125,.25,.5,.75)*(WIDTH-1) for i in order)
    x=grid(11);need(unpack(x,11)==unpack(grid(11,True),11),"sampler_control_orientation")
    try:unpack(x[:-1],11)
    except ValueError:pass
    else:raise AssertionError("bad extent")
    print("GT_P03_ARRAY_SAMPLER_CONTROLS_PASS=9")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("work","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.work,a.probe,a.out)),"sampler_paths")
        verify(a)
    except Exception as e:
        s=str(e);print("GT_P03_ARRAY_SAMPLER_FAILURE "+(s if re.fullmatch("sampler_[a-z_]+",s) else type(e).__name__),file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":main()
