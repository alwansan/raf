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

NAMES=["bc3_normal","rgba8_normal","bc3_boundary","rgba8_boundary","bc3_boundary_repeat","rgba8_boundary_repeat"]
SAMPLE_FORMAT=(0,1,2,3,0,2)
CASE_SAMPLE=(0,2,0,2,0,2)
CASE_VARIANT=(0,0,9,9,9,9)
BOUNDARY=(153,102,192,204)

def compose(mode,i,sample):
    x,y=i%8,i//8
    j=x//4+2*(y//4)
    h,d,(f,l,tag,cut)=INSTANCES[j]
    if mode==4:
        l=(l+1)%3
    m=0 if mode==1 else 2 if mode==2 else (j%3+1)%3 if mode==3 else j%3
    p=sample(m,l,(x%4)>>m,(3-y%4 if mode==5 else y%4)>>m)
    t=[(h[k]*(4-f)+d[k]*f+2)//4 for k in range(4)]
    eff=p[3] if mode==6 else (p[3]*t[3]+127)//255
    if mode>=9:
        cut=BOUNDARY[j]
    if (eff<=cut if mode==10 else eff<cut):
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
    back=[s for s in lines if s.startswith("VDY_BACKEND device=")]
    assert len(back)==1 and re.search(r"llvmpipe|lavapipe",back[0],re.I) and not re.search("SwiftShader",back[0],re.I)
    exact("VDY_FEATURE textureCompressionBC=1")
    exact("VDY_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    for k,fmt in enumerate(("BC3_SRGB","BC3_UNORM","RGBA8_SRGB","RGBA8_UNORM")):
        exact(f"VDY_TEX format={fmt} layers=3 mips=3 query=0 admitted=1")
        n,levels,guards=(144,"48,48,48",140) if k<2 else (252,"192,48,12",32)
        exact(f"VDY_RAW format={fmt} texture_bytes={n} mip_bytes={levels} guard_bytes={guards} bad=0")
    decoded=bytes(v for q in COORDS for v in ideal(*q,False))
    assert len(decoded)==252
    exact(f"VDY_DECODED bytes=252 manifest={decoded.hex()} bad=0")
    exact("VDY_MANIFEST blocks=9 bytes=144 bad=0")
    exact("VDY_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    samples={}
    bits={}
    pat=re.compile(r"VDY_SAMPLE mode=(\d+) i=(\d+) mip=(\d+) layer=(\d+) x=(\d+) y=(\d+) bits=([0-9a-f,]+) rounded=([0-9,]+) ideal=([0-9,]+)")
    for line in (x for x in lines if x.startswith("VDY_SAMPLE ")):
        match=pat.fullmatch(line)
        assert match,line
        mode,i,m,l,x,y=map(int,match.groups()[:6])
        assert 0<=mode<6 and 0<=i<63 and (m,l,x,y)==COORDS[i]
        key=(mode,m,l,x,y)
        assert key not in samples
        raw=csv(match[7],16)
        fl=tuple(struct.unpack("<f",struct.pack("<I",b))[0] for b in raw)
        assert all(math.isfinite(v) and 0<=v<=1 for v in fl)
        rounded=tuple(math.floor(v*255+0.5) for v in fl)
        assert rounded==csv(match[8]) and ideal(m,l,x,y,SAMPLE_FORMAT[mode]%2==0)==csv(match[9])
        samples[key]=rounded
        bits[key]=raw
    assert len(samples)==378
    for mode in range(6):
        rows=[(samples[(mode,*q)],ideal(*q,SAMPLE_FORMAT[mode]%2==0)) for q in COORDS]
        r,a,t,mr,ma=stats(rows)
        exact(f"VDY_REPORT mode={mode} samples=63 rgb_bad={r} alpha_bad={a} texel_bad={t} max_rgb={mr} max_alpha={ma} repeat_bad=0 sentinel_bad=0 guard_bad=0 input_bad=0")
    assert all(bits[(0,*q)]==bits[(4,*q)] and bits[(2,*q)]==bits[(5,*q)] for q in COORDS)
    assert sum(x.startswith("VDY_REPORT ") for x in lines)==6
    for k,label in ((0,"srgb"),(1,"unorm")):
        r,a,t,mr,ma=stats([(samples[(k,*q)],samples[(k+2,*q)]) for q in COORDS])
        print(f"VDY_PAIR encoding={label} samples=63 rgb_bad={r} alpha_bad={a} texel_bad={t} max_rgb={mr} max_alpha={ma}")
    for k,label in ((0,"bc3"),(2,"rgba8")):
        a=sum(samples[(k,*q)][3]!=samples[(k+1,*q)][3] for q in COORDS)
        print(f"VDY_ALPHA_PAIR storage={label} samples=63 alpha_bad={a}")
    assert all(samples[(3,*q)]==ideal(*q,False) for q in COORDS)
    pixels={}
    for line in (x for x in lines if x.startswith("VDY_PIXEL ")):
        match=re.fullmatch(r"VDY_PIXEL case=(\d+) i=(\d+) got=([0-9,]+) ideal=([0-9,]+)",line)
        assert match,line
        mode,i=int(match[1]),int(match[2])
        assert 0<=mode<6 and 0<=i<64 and (mode,i) not in pixels
        want=compose(CASE_VARIANT[mode],i,lambda *q:ideal(*q,True))
        assert want==csv(match[4])
        pixels[(mode,i)]=csv(match[3])
    assert len(pixels)==384
    total_bad=total_pred=total_cov=total_lost=total_gained=0
    for mode,name in enumerate(NAMES):
        bad=rgb=tag=coverage=lost=gained=iv=gv=pred_bad=restored_bad=0
        for i in range(64):
            p=pixels[(mode,i)]
            want=compose(CASE_VARIANT[mode],i,lambda *q:ideal(*q,True))
            pred=compose(CASE_VARIANT[mode],i,lambda *q:samples[(CASE_SAMPLE[mode],*q)])
            pv,wv=bool(p[3]&0x80000000),bool(want[3]&0x80000000)
            bad+=p!=want
            coverage+=pv!=wv
            lost+=wv and not pv
            gained+=pv and not wv
            iv+=wv
            gv+=pv
            if pv and wv:
                rgb+=p[:3]!=want[:3]
                tag+=p[3]!=want[3]
            pred_bad+=p!=pred
            restored_bad+=mode>=4 and p!=pixels[(mode-2,i)]
        exact(f"VDY_CASE case={mode} pixels=64 ideal_visible={iv} actual_visible={gv} strict_bad={bad} rgb_bad={rgb} tag_bad={tag} coverage_bad={coverage} lost={lost} gained={gained} restored_bad={restored_bad} guard_bad=0 input_bad=0")
        print(f"VDY_COMPARE case={name} ideal_visible={iv} actual_visible={gv} strict_bad={bad} rgb_bad={rgb} tag_bad={tag} coverage_bad={coverage} lost={lost} gained={gained} predicted_from_samples_bad={pred_bad} restored_bad={restored_bad}")
        assert restored_bad==0
        total_bad+=bad
        total_pred+=pred_bad
        total_cov+=coverage
        total_lost+=lost
        total_gained+=gained
    assert sum(x.startswith("VDY_CASE ") for x in lines)==6
    for a,b,label in ((0,1,"normal"),(2,3,"boundary")):
        diff=coverage=rgb=tag=0
        for i in range(64):
            p,q=pixels[(a,i)],pixels[(b,i)]
            pv,qv=bool(p[3]&0x80000000),bool(q[3]&0x80000000)
            diff+=p!=q
            coverage+=pv!=qv
            if pv and qv:
                rgb+=p[:3]!=q[:3]
                tag+=p[3]!=q[3]
        print(f"VDY_RASTER_PAIR case={label} pixels=64 diff={diff} coverage_diff={coverage} rgb_diff={rgb} tag_diff={tag}")
    exact("VDY_MEASURED draws=12 raw_samples=378 composition_cases=6 composition_pixels=384 raw_words=1512 sentinel_pixels=6 strict_acceptance=false")
    print(f"VDY_DIAGNOSTIC_COMPLETE raw_samples=378 composition_pixels=384 strict_bad={total_bad} predicted_from_samples_bad={total_pred} coverage_bad={total_cov} lost={total_lost} gained={total_gained} repeat_bits_bad=0 strict_acceptance=false")
    assert total_pred==0
    print("VDY_JOB_MEASURED host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")

if __name__=="__main__":
    main(sys.argv[1])
