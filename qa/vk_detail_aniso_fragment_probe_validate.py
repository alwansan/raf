#!/usr/bin/env python3
"""Independent raster row and derivative oracle; anisotropic results measured only."""
import json
import re
import sys
from pathlib import Path
PHASES=[("off_implicit",0,0),("off_explicit",0,1),("off_swapped",0,2),("off_sign",0,3),("aniso4_implicit",2,0),("aniso4_explicit",2,1),("aniso4_swapped",2,2),("aniso4_sign",2,3),("aniso4_repeat_implicit",2,0),("aniso4_repeat_explicit",2,1),("aniso2_implicit",1,0),("restored",0,0)]
def oracle(i):
    x,y=i%8,i//8
    j=x//4+2*(y//4)
    sx,sy=((1,1),(4,1),(1,4),(2,2))[j]
    mip=(0,2,2,1)[j]
    rgba=bytes((128 if mip else 255*((x%4+1)%2),128 if mip else 255*((y%4+1)%2),32+40*mip,255))
    return [int.from_bytes(rgba,"little"),sx+256*sy,0,0x80000000+j*0x1000000+(19,7,9,11)[j]*256]
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VAFR_BACKEND device=")
    assert re.search("llvmpipe|lavapipe",backend,re.I) and not re.search("SwiftShader",backend,re.I)
    assert float(prefix("VAFR_FEATURE samplerAnisotropy=1 max="))>=4
    exact("VAFR_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    exact("VAFR_TEX format=RGBA8_UNORM layers=1 mips=5 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):exact(f"VAFR_{tag} texture_bytes=1364 mip_bytes=1024,256,64,16,4 guard_bytes=32 bad=0")
    exact("VAFR_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    for k,cap in enumerate((1,2,4)):exact(f"VAFR_SAMPLER id={k} enabled={int(k!=0)} max={cap}")
    rows={}
    for j,(name,sid,mode) in enumerate(PHASES):
        exact(f"VAFR_BIND mode={name} sampler={sid} shader_mode={mode}")
        delta=0
        for i in range(64):
            raw=prefix(f"VAFR_ROW mode={name} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{32}",raw)
            got=[int(raw[k:k+8],16) for k in range(0,32,8)]
            want=oracle(i)
            assert got[1:]==want[1:] and got[0]>>24==255 and 32<=((got[0]>>16)&255)<=192
            if sid==0:assert got==want
            if j in (8,9,11):assert got==rows[PHASES[{8:4,9:5,11:0}[j]][0],i]
            rows[name,i]=got
            delta+=int(got!=rows["off_implicit",i])
        exact(f"VAFR_CASE name={name} pixels=64 delta={delta} bad=0 grad_bad=0 guard_bad=0 input_bad=0 repeat_bad=0")
    relations={}
    for a,b in (("off_implicit","off_explicit"),("off_explicit","off_swapped"),("off_explicit","off_sign"),("aniso4_implicit","aniso4_explicit"),("aniso4_explicit","aniso4_swapped"),("aniso4_explicit","aniso4_sign"),("aniso2_implicit","aniso4_implicit")):
        counts=[[0]*5 for _ in range(4)]
        for i in range(64):
            q=i%8//4+2*(i//8//4)
            x=rows[a,i][0].to_bytes(4,"little")
            y=rows[b,i][0].to_bytes(4,"little")
            counts[q][0]+=int(x!=y)
            for k in range(4):counts[q][k+1]+=int(x[k]!=y[k])
        relations[a+"/"+b]=counts
    for tag,n in (("BACKEND",1),("FEATURE",1),("CAP",1),("TEX",1),("RAW",1),("RAW_FINAL",1),("INPUT",1),("SAMPLER",3),("BIND",12),("ROW",768),("CASE",12),("PASS",1)):
        assert sum(x.startswith("VAFR_"+tag+" ") for x in lines)==n,tag
    exact("VAFR_PASS cases=12 draws=12 submitted_instances=48 submitted_triangles=96 pixels=768 measured_words=3072 off_exact=320 repeat_exact=192 restored=64 raw_bytes=2728 raw_guard_bytes=64")
    return {"relations_by_quadrant":relations,"algorithm":"implementation_dependent"}
if __name__=="__main__":
    print("VAFR_VALIDATED "+json.dumps(validate(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
