#!/usr/bin/env python3
"""Validate a diagnostic measurement; never admit the strict BC3 raster."""
from pathlib import Path
import math
import re
import struct
import sys

MANIFEST=bytes.fromhex("00ff8836d63e128d00f8ff07e44ee44e00ff63ed23d1c8fae0071ff83993399300ff3e128dac7f441f00e0ff4ee44ee400ff1a5b1f8836d61f00e0ff4ee44ee400fff5816863ed23ff07ffff9339933900ff8836d63e128d1ff80000e44ee44e00ffac7f441a5b1f1ff80000e44ee44e00ff47a4b1f58168e0ff00f83993399300ff1a5b1f8836d6ffffe0074ee44ee4")
INSTANCES=[
    ((200,44,80,255),(40,220,150,255),(1,2,19,128)),
    ((24,180,64,128),(180,92,32,128),(3,0,7,64)),
    ((40,160,208,192),(224,48,64,192),(1,1,9,96)),
    ((96,200,24,255),(216,80,40,255),(3,2,11,128)),
]
CLEAR=(9,13,17,21)
COORDS=[(m,l,x,y) for m in range(3) for l in range(3)
        for y in range(4>>m) for x in range(4>>m)]
assert len(COORDS)==len(set(COORDS))==63

def ideal(m,l,x,y,srgb):
    b=MANIFEST[16*(3*m+l):16*(3*m+l+1)]
    i=4*y+x
    ai=(int.from_bytes(b[2:8],"little")>>(3*i))&7
    ci=(int.from_bytes(b[12:16],"little")>>(2*i))&3
    a=(0,255,51,102,153,204,0,255)[ai]
    c0=int.from_bytes(b[8:10],"little")
    c1=int.from_bytes(b[10:12],"little")
    out=[]
    for mask in (0xf800,0x07e0,0x001f):
        u=255 if c0&mask else 0
        v=255 if c1&mask else 0
        q=(u,v,(2*u+v)//3,(u+2*v)//3)[ci]
        if srgb:
            s=q/255
            q=math.floor(255*(s/12.92 if s<=0.04045 else ((s+0.055)/1.055)**2.4)+0.5)
        out.append(q)
    return tuple(out+[a])

def compose(i,sample):
    x,y=i%8,i//8
    j=x//4+2*(y//4)
    h,d,(f,l,tag,cut)=INSTANCES[j]
    m=j%3
    p=sample(m,l,(x%4)>>m,(y%4)>>m)
    t=[(h[k]*(4-f)+d[k]*f+2)//4 for k in range(4)]
    eff=(p[3]*t[3]+127)//255
    if eff<cut:
        return CLEAR
    return tuple((p[k]*t[k]+127)//255 for k in range(3))+(0x80000000|(j<<24)|(m<<20)|(l<<16)|(tag<<8)|eff,)

def csv(s,base=10):
    v=tuple(int(x,base) for x in s.split(","))
    assert len(v)==4
    return v

def stats(rows):
    delta=[tuple(v-w for v,w in zip(a,b)) for a,b in rows]
    return (sum(any(x[:3]) for x in delta),sum(x[3]!=0 for x in delta),
            sum(any(x) for x in delta),max(abs(v) for x in delta for v in x[:3]),
            max(abs(x[3]) for x in delta))

def main(path):
    lines=Path(path).read_text().splitlines()
    def exact(s):
        assert lines.count(s)==1,s
    back=[s for s in lines if s.startswith("VDS_BACKEND device=")]
    assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
    exact("VDS_FEATURE textureCompressionBC=1")
    exact("VDS_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    for fmt in ("BC3_SRGB","BC3_UNORM"):
        exact(f"VDS_TEX format={fmt} layers=3 mips=3 query=0 admitted=1")
        exact(f"VDS_RAW format={fmt} texture_bytes=144 mip_bytes=48,48,48 guard_bytes=32 bad=0")
    exact("VDS_MANIFEST blocks=9 bytes=144 bad=0")
    exact("VDS_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    samples={}
    bits={}
    pat=re.compile(r"VDS_SAMPLE mode=(\d+) i=(\d+) mip=(\d+) layer=(\d+) x=(\d+) y=(\d+) bits=([0-9a-f,]+) rounded=([0-9,]+) ideal=([0-9,]+)")
    for line in (x for x in lines if x.startswith("VDS_SAMPLE ")):
        match=pat.fullmatch(line)
        assert match,line
        mode,i,m,l,x,y=map(int,match.groups()[:6])
        assert 0<=mode<3 and 0<=i<63 and (m,l,x,y)==COORDS[i]
        key=(mode,m,l,x,y)
        assert key not in samples
        raw=csv(match[7],16)
        fl=tuple(struct.unpack("<f",struct.pack("<I",b))[0] for b in raw)
        assert all(math.isfinite(v) and 0<=v<=1 for v in fl)
        rounded=tuple(math.floor(v*255+0.5) for v in fl)
        assert rounded==csv(match[8]) and ideal(m,l,x,y,mode!=1)==csv(match[9])
        samples[key]=rounded
        bits[key]=raw
    assert len(samples)==189
    for mode in range(3):
        rows=[(samples[(mode,*q)],ideal(*q,mode!=1)) for q in COORDS]
        r,a,t,mr,ma=stats(rows)
        exact(f"VDS_REPORT mode={mode} samples=63 rgb_bad={r} alpha_bad={a} texel_bad={t} max_rgb={mr} max_alpha={ma} repeat_bad=0 sentinel_bad=0 guard_bad=0 input_bad=0")
    assert all(bits[(0,*q)]==bits[(2,*q)] for q in COORDS)
    assert sum(x.startswith("VDS_REPORT ") for x in lines)==3
    paired_alpha_bad=sum(samples[(0,*q)][3]!=samples[(1,*q)][3] for q in COORDS)
    pixels={}
    for line in (x for x in lines if x.startswith("VDS_PIXEL ")):
        match=re.fullmatch(r"VDS_PIXEL i=(\d+) got=([0-9,]+) ideal=([0-9,]+)",line)
        assert match,line
        i=int(match[1])
        assert 0<=i<64 and i not in pixels
        want=compose(i,lambda *q:ideal(*q,True))
        assert want==csv(match[3])
        pixels[i]=csv(match[2])
    assert len(pixels)==64
    wrong=rgb=tag=coverage=pred_bad=0
    for i,p in pixels.items():
        want=compose(i,lambda *q:ideal(*q,True))
        pred=compose(i,lambda *q:samples[(0,*q)])
        pv,wv=bool(p[3]&0x80000000),bool(want[3]&0x80000000)
        wrong+=p!=want
        coverage+=pv!=wv
        if pv and wv:
            rgb+=p[:3]!=want[:3]
            tag+=p[3]!=want[3]
        pred_bad+=p!=pred
    exact(f"VDS_BASELINE strict_bad={wrong} rgb_bad={rgb} tag_bad={tag} coverage_bad={coverage} guard_bad=0 input_bad=0")
    exact("VDS_MEASURED draws=4 raw_samples=189 baseline_pixels=64 raw_words=756 sentinel_pixels=3 strict_acceptance=false")
    print(f"VDS_DIAGNOSTIC_COMPLETE raw_samples=189 baseline_pixels=64 strict_bad={wrong} predicted_from_samples_bad={pred_bad} srgb_unorm_alpha_pair_bad={paired_alpha_bad} repeat_bits_bad=0 strict_acceptance=false")
    print("VDS_JOB_MEASURED host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")

if __name__=="__main__":
    main(sys.argv[1])
