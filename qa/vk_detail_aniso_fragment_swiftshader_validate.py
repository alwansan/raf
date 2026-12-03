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
    assert re.search("SwiftShader",backend,re.I) and not re.search("llvmpipe|lavapipe",backend,re.I)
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
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47025590568 and ref["job"]==143977567661
    assert ref["hashes"]["vafr"]=="f72d753ac82be0e98d0354a18702b0be0acfaf48e480c4bbffd0c201be56a7db"
    assert set(ref["rows"])=={p[0] for p in PHASES}
    result=validate(lines)
    actual={}
    for line in lines:
        m=re.fullmatch(r"VAFR_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
        if m:
            p,i,raw=m.groups()
            key=(p,int(i))
            assert key not in actual
            actual[key]=[int(raw[k:k+8],16) for k in range(0,32,8)]
    deltas={}
    total=[0]*5
    maximum=[0]*4
    for phase,sid,_ in PHASES:
        raw=ref["rows"][phase]
        assert re.fullmatch(r"[0-9a-f]{2048}",raw)
        count=[[0]*5 for _ in range(4)]
        maxima=[[0]*4 for _ in range(4)]
        for i in range(64):
            baseline=[int(raw[32*i+k:32*i+k+8],16) for k in range(0,32,8)]
            got=actual[phase,i]
            assert baseline[1:]==oracle(i)[1:]==got[1:]
            assert baseline[0]>>24==255 and 32<=((baseline[0]>>16)&255)<=192
            if sid==0:assert baseline==oracle(i)==got
            a,b=got[0].to_bytes(4,"little"),baseline[0].to_bytes(4,"little")
            q=(i%8)//4+2*((i//8)//4)
            count[q][0]+=int(a!=b)
            for k in range(4):
                count[q][k+1]+=int(a[k]!=b[k])
                maxima[q][k]=max(maxima[q][k],abs(a[k]-b[k]))
        for q in range(4):
            for k in range(5):total[k]+=count[q][k]
            for k in range(4):maximum[k]=max(maximum[k],maxima[q][k])
        deltas[phase]={"pixel_channel_deltas_by_quadrant":count,"max_code_error_by_quadrant":maxima}
    return {"status":"MEASURED","compared":768,"total_pixel_channel_deltas":total,"max_code_error":maximum,"backend_deltas":deltas,"swiftshader":result,"lavapipe_relations":ref["relations"]}
if __name__=="__main__":
    print("VAFR_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))

