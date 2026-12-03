#!/usr/bin/env python3
"""Exact dyadic/integer controls; measure fractional implicit mip behavior separately."""
import json
import math
import re
import sys
from pathlib import Path
PHASES=[("nearest_implicit",0,0),("nearest_grad",0,1),("linear_implicit",1,0),("linear_grad",1,1),("linear_analytic",1,2),("linear_half",1,3),("nearest_integer",0,4),("linear_max1",2,0),("linear_min1",3,0),("linear_repeat",1,0),("nearest_repeat",0,0),("restored",0,0)]
BOUNDS=((0,4),(0,4),(0,1),(1,4))
def palette(lod):
    return (16+48*lod,224-40*lod,32+32*lod,64+40*lod)
def qindex(i):return i%8//4+2*(i//8//4)
def exact_lod(phase,q):
    if phase==5:return q/2
    if phase==6:return (0,1,1,2)[q]
    if phase==8 and q<=2:return 1
    if phase==7 and q>=2:return 1
    if q in (0,2):return q//2
    return None
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VDT_BACKEND device=")
    assert re.search("SwiftShader",backend,re.I) and not re.search("llvmpipe|lavapipe",backend,re.I)
    exact("VDT_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    exact("VDT_TEX format=RGBA8_UNORM layers=1 mips=5 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):exact(f"VDT_{tag} texture_bytes=1364 mip_bytes=1024,256,64,16,4 guard_bytes=32 bad=0")
    exact("VDT_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    for sid,(lo,hi) in enumerate(BOUNDS):exact(f"VDT_SAMPLER id={sid} linear_mip={int(sid!=0)} min={lo} max={hi}")
    rows={}
    exact_total=0
    observations={}
    for j,(name,sid,mode) in enumerate(PHASES):
        exact(f"VDT_BIND mode={name} sampler={sid} shader_mode={mode}")
        delta=checked=0
        stats=[{"codes":set(),"ideal_max_error":[0]*4} for _ in range(4)]
        lo,hi=BOUNDS[sid]
        for i in range(64):
            raw=prefix(f"VDT_ROW mode={name} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{32}",raw)
            got=[int(raw[k:k+8],16) for k in range(0,32,8)]
            q=qindex(i);scale=(2,3,4,6)[q]
            assert got[1:]==[scale*257,0,0x80000000+q*0x1000000+(19,7,9,11)[q]*256]
            color=tuple(got[0].to_bytes(4,"little"))
            assert all(min(a,b)<=v<=max(a,b) for v,a,b in zip(color,palette(lo),palette(hi)))
            l=exact_lod(j,q)
            if l is not None:
                checked+=1
                assert color==tuple(map(int,palette(l)))
            if sid==0:assert color in [palette(m) for m in range(5)]
            if j>=9:assert got==rows[PHASES[2 if j==9 else 0][0],i]
            rows[name,i]=got
            delta+=int(got!=rows["nearest_implicit",i])
            expected=q/2 if mode==3 else (0,1,1,2)[q] if mode==4 else math.log2(scale/2)
            expected=max(lo,min(hi,expected))
            if sid==0:expected=math.floor(expected+0.5)
            stats[q]["codes"].add(bytes(color).hex())
            for k,v in enumerate(palette(expected)):stats[q]["ideal_max_error"][k]=max(stats[q]["ideal_max_error"][k],abs(color[k]-v))
        exact_total+=checked
        exact(f"VDT_CASE name={name} pixels=64 exact={checked} delta={delta} bad=0 grad_bad=0 guard_bad=0 input_bad=0 repeat_bad=0")
        observations[name]=[{"codes":sorted(s["codes"]),"ideal_max_error":s["ideal_max_error"]} for s in stats]
    assert exact_total==480
    comparisons={}
    for a,b in (("nearest_implicit","nearest_grad"),("nearest_implicit","linear_implicit"),("linear_implicit","linear_grad"),("linear_implicit","linear_analytic"),("linear_implicit","linear_half"),("linear_implicit","linear_max1"),("linear_implicit","linear_min1")):
        counts=[[0]*5 for _ in range(4)]
        for i in range(64):
            q=qindex(i)
            x=rows[a,i][0].to_bytes(4,"little");y=rows[b,i][0].to_bytes(4,"little")
            counts[q][0]+=int(x!=y)
            for k in range(4):counts[q][k+1]+=int(x[k]!=y[k])
        comparisons[a+"/"+b]=counts
    for tag,n in (("BACKEND",1),("CAP",1),("TEX",1),("RAW",1),("RAW_FINAL",1),("INPUT",1),("SAMPLER",4),("BIND",12),("ROW",768),("CASE",12),("PASS",1)):
        assert sum(x.startswith("VDT_"+tag+" ") for x in lines)==n,tag
    exact("VDT_PASS cases=12 draws=12 submitted_instances=48 submitted_triangles=96 pixels=768 measured_words=3072 exact_controls=480 repeat_exact=192 restored=64 raw_bytes=2728 raw_guard_bytes=64")
    return {"comparisons_by_quadrant":comparisons,"fractional_observations":observations,"ideal_errors_are_measurements":True}
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47028229760 and ref["job"]==143986366407
    assert ref["hashes"]["vdt"]=="a490833e6af9c9edcee5f29177334b67704fd4193b63247096ec6a857512792b"
    assert set(ref["rows"])=={p[0] for p in PHASES}
    result=validate(lines)
    actual={}
    for line in lines:
        m=re.fullmatch(r"VDT_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
        if m:
            p,i,raw=m.groups()
            key=(p,int(i))
            assert key not in actual
            actual[key]=[int(raw[k:k+8],16) for k in range(0,32,8)]
    deltas={}
    total=[0]*5
    maximum=[0]*4
    exact_count=0
    for j,(phase,sid,_) in enumerate(PHASES):
        raw=ref["rows"][phase]
        assert re.fullmatch(r"[0-9a-f]{2048}",raw)
        count=[[0]*5 for _ in range(4)]
        maxima=[[0]*4 for _ in range(4)]
        lo,hi=BOUNDS[sid]
        for i in range(64):
            baseline=[int(raw[32*i+k:32*i+k+8],16) for k in range(0,32,8)]
            got=actual[phase,i]
            q=qindex(i);scale=(2,3,4,6)[q]
            assert baseline[1:]==got[1:]==[scale*257,0,0x80000000+q*0x1000000+(19,7,9,11)[q]*256]
            a,b=got[0].to_bytes(4,"little"),baseline[0].to_bytes(4,"little")
            assert all(min(x,y)<=v<=max(x,y) for v,x,y in zip(b,palette(lo),palette(hi)))
            l=exact_lod(j,q)
            if l is not None:
                exact_count+=1
                assert a==b==bytes(map(int,palette(l)))
            if sid==0:assert tuple(b) in [palette(m) for m in range(5)]
            count[q][0]+=int(a!=b)
            for k in range(4):
                count[q][k+1]+=int(a[k]!=b[k])
                maxima[q][k]=max(maxima[q][k],abs(a[k]-b[k]))
        for q in range(4):
            for k in range(5):total[k]+=count[q][k]
            for k in range(4):maximum[k]=max(maximum[k],maxima[q][k])
        deltas[phase]={"pixel_channel_deltas_by_quadrant":count,"max_code_error_by_quadrant":maxima}
    assert exact_count==480
    return {"status":"MEASURED","compared":768,"exact_control_pixels":exact_count,"total_pixel_channel_deltas":total,"max_code_error":maximum,"backend_deltas":deltas,"swiftshader":result,"lavapipe_relations":ref["relations"],"lavapipe_observed":ref["observed"]}
if __name__=="__main__":
    print("VDT_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))

