#!/usr/bin/env python3
"""Full-row, independent nearest-mip sampler bias oracle. Synthetic only."""
import math
import json
import re
import sys
from pathlib import Path
SAMPLERS=[(0,0,2),(8,0,2),(-8,0,2),(3,0,2),(0,1,2),(0,0,1),(8,0,1)]
PHASES=[("normal",0,0),("sampler_plus1",1,0),("shader_plus1",0,8),("sampler_minus1",2,0),("shader_minus1",0,-8),("cancel",1,-8),("fractional_sum",3,3),("min_lod1",4,0),("max_lod1",5,0),("biased_max_lod1",6,0),("restored",0,0)]
def oracle(sid,bias,i):
    x,y=i%8,i//8
    j=x//4+2*(y//4)
    sx,sy=((1,1),(2,1),(1,4),(8,2))[j]
    l,tag=((2,19),(0,7),(1,9),(2,11))[j]
    b,lo,hi=SAMPLERS[sid]
    lod=math.log2(max(sx,sy))+(b+bias)/8
    mip=math.floor(max(lo,min(hi,lod))+0.5)
    size=4>>mip
    def coord(q,scale):
        uv=(q+0.5)*scale/4+1/16
        return math.floor((uv-math.floor(uv))*size)
    a,z=coord(x%4,sx),coord(y%4,sy)
    rgba=(31+64*mip+5*l,17+11*a+23*z+7*l,23+29*a+13*z+19*mip,31+17*a+11*z+29*l+19*mip)
    return [int.from_bytes(bytes(rgba),"little"),sx+256*sy,0,0x80000000+j*0x1000000+l*0x10000+tag*256+mip]
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[v for v in lines if v.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VDB_BACKEND device=")
    assert re.search(r"llvmpipe|lavapipe",backend,re.I) and not re.search(r"SwiftShader",backend,re.I)
    exact("VDB_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    exact("VDB_TEX format=RGBA8_UNORM layers=3 mips=3 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):exact(f"VDB_{tag} texture_bytes=252 mip_bytes=192,48,12 guard_bytes=32 bad=0")
    exact("VDB_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    for i,(b,l,h) in enumerate(SAMPLERS):exact(f"VDB_SAMPLER id={i} bias8={b} min={l} max={h}")
    measured={}
    summary={}
    for name,sid,bias in PHASES:
        exact(f"VDB_BIND mode={name} sampler={sid} shader_bias8={bias}")
        stats=[0]*6
        for i in range(64):
            raw=prefix(f"VDB_ROW mode={name} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{32}",raw)
            got=[int(raw[k:k+8],16) for k in range(0,32,8)]
            assert got==oracle(sid,bias,i),(name,i)
            measured[name,i]=got
            base=measured["normal",i]
            stats[0]+=int(got!=base)
            stats[1]+=int(got[0]!=base[0])
            stats[2]+=int(got[3]!=base[3])
            stats[3+(got[3]&255)]+=1
        d,r,t,m0,m1,m2=stats
        exact(f"VDB_CASE name={name} pixels=64 delta={d} raw_delta={r} tag_delta={t} mip0={m0} mip1={m1} mip2={m2} bad=0 grad_bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        summary[name]=stats
    for a,b in (("sampler_plus1","shader_plus1"),("sampler_minus1","shader_minus1"),("normal","cancel"),("sampler_plus1","fractional_sum"),("normal","restored")):
        assert all(measured[a,i]==measured[b,i] for i in range(64)),(a,b)
    for tag,count in (("BACKEND",1),("CAP",1),("TEX",1),("RAW",1),("RAW_FINAL",1),("INPUT",1),("SAMPLER",7),("BIND",11),("ROW",704),("CASE",11),("PAIRS",1),("PASS",1)):
        assert sum(x.startswith("VDB_"+tag+" ") for x in lines)==count,tag
    exact("VDB_PAIRS exact_pixels=320 restored=64")
    exact("VDB_PASS cases=11 draws=11 submitted_instances=44 submitted_triangles=88 pixels=704 exact_words=2816 exact_pair_pixels=320 restored=64 raw_bytes=504 raw_guard_bytes=64")
    return summary
if __name__=="__main__":
    print("VDB_VALIDATED "+json.dumps(validate(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
