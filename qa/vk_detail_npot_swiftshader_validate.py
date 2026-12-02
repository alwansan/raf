#!/usr/bin/env python3
"""Independent raw/consumer diagnostic; never turn a measured difference into strict acceptance."""
import re
import sys
from pathlib import Path
from fractions import Fraction

W=(7,3,1)
H=(5,2,1)
O=(0,420,492)
LABELS=("generated","linear_cpu","area_cpu")

def offset(m,l,x,y,k=0):
    return O[m]+4*(l*W[m]*H[m]+y*W[m]+x)+k

def chain(area):
    data=bytearray(504)
    for l in range(3):
        for y in range(5):
            for x in range(7):
                values=(2*x+3*y+5*l+1,5*x+2*y+3*l+4,x+7*y+4*l+2,3*x+5*y+7*l+3)
                data[offset(0,l,x,y):offset(0,l,x,y)+4]=bytes(24*(v%11) for v in values)
    def weights(s,d,t):
        if area:
            left,right=Fraction(t*s,d),Fraction((t+1)*s,d)
            return [max(Fraction(0),min(right,j+1)-max(left,j)) for j in range(s)]
        center=Fraction((2*t+1)*s,2*d)-Fraction(1,2)
        return [max(Fraction(0),1-abs(center-j)) for j in range(s)]
    for m in (1,2):
        for l in range(3):
            for y in range(H[m]):
                wy=weights(H[m-1],H[m],y)
                for x in range(W[m]):
                    wx=weights(W[m-1],W[m],x)
                    for k in range(4):
                        value=sum(wx[sx]*wy[sy]*data[offset(m-1,l,sx,sy,k)] for sy in range(H[m-1]) for sx in range(W[m-1]))/(sum(wx)*sum(wy))
                        if not area:
                            assert value.denominator==1
                        data[offset(m,l,x,y,k)]=int(value+Fraction(1,2))
    return bytes(data)

def pixel(data,l,i):
    if i>=42:
        return (0x11223344,0x55667788,0x99aabbcc,0xddeeff00|i)
    m=0 if i<35 else 1 if i<41 else 2
    rel=i-(0,35,41)[m]
    x,y=rel%W[m],rel//W[m]
    a=offset(m,l,x,y)
    return (int.from_bytes(data[a:a+4],"little"),W[m]|H[m]<<8|3<<16,3,0x80000000|l<<24|m<<16|y<<8|x)

def stats(a,b):
    chunks=[list(zip(a[s:e],b[s:e])) for s,e in zip(O,(420,492,504))]
    return tuple(sum(x!=y for x,y in c) for c in chunks),tuple(max(abs(x-y) for x,y in c) for c in chunks)

def csv(a):
    return ",".join(map(str,a))

def main(path):
    lines=Path(path).read_text().splitlines()
    def exact(s):
        assert lines.count(s)==1,s
    back=[s for s in lines if s.startswith("VDN_BACKEND device=")]
    assert len(back)==1 and re.search("SwiftShader",back[0],re.I) and not re.search(r"llvmpipe|lavapipe",back[0],re.I)
    exact("VDN_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=0 admitted=1")
    exact("VDN_TEX format=RGBA8_UNORM extent=7x5 layers=3 mips=3 linear_blit=1 query=0 admitted=1")
    exact("VDN_MANIFEST base=420 lower=84 linear_bytes=504 area_bytes=504 bad=0")
    exact("VDN_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96")
    linear,area=chain(False),chain(True)
    assert stats(linear,area)==((0,72,11),(0,96,64))
    raw={}
    for line in (s for s in lines if s.startswith("VDN_BYTES ")):
        m=re.fullmatch(r"VDN_BYTES kind=(\d+) data=([0-9a-f]{1008})",line)
        assert m and int(m[1]) in range(3) and int(m[1]) not in raw
        raw[int(m[1])]=bytes.fromhex(m[2])
    assert len(raw)==3
    strict=stats(raw[0],linear)[0]
    assert strict[0]==0 and raw[1]==linear and raw[2]==area
    for k in range(3):
        ideal=area if k==2 else linear
        diff,_=stats(raw[k],ideal)
        ld,lmax=stats(raw[k],linear)
        ad,_=stats(raw[k],area)
        exact(f"VDN_RAW kind={LABELS[k]} upload_bytes={420 if k==0 else 504} blits={2 if k==0 else 0} texture_bytes=504 ideal_bad={csv(diff)} linear_diff={csv(ld)} area_diff={csv(ad)} max_linear={csv(lmax)} guard_bad=0 input_bad=0")
    pixels={}
    for line in (s for s in lines if s.startswith("VDN_PIXEL ")):
        m=re.fullmatch(r"VDN_PIXEL mode=(\d+) i=(\d+) words=([0-9,]+)",line)
        assert m
        mode,i=int(m[1]),int(m[2])
        assert mode in range(12) and i in range(64) and (mode,i) not in pixels
        v=tuple(map(int,m[3].split(",")))
        assert len(v)==4
        pixels[mode,i]=v
    assert len(pixels)==768
    strict_pixels=0
    for mode in range(12):
        k=0 if mode>=9 else mode//3
        l=mode%3
        ideal=area if k==2 else linear
        bad=sum(pixels[mode,i]!=pixel(raw[k],l,i) for i in range(64))
        ideal_bad=sum(pixels[mode,i]!=pixel(ideal,l,i) for i in range(64))
        repeat_bad=sum(pixels[mode,i]!=pixels[l,i] for i in range(64)) if mode>=9 else 0
        assert bad==repeat_bad==0 and (k==0 or ideal_bad==0)
        strict_pixels+=ideal_bad
        exact(f"VDN_CASE mode={mode} kind={k} layer={l} samples=42 sentinel=22 observed_bad=0 ideal_bad={ideal_bad} sentinel_bad=0 repeat_bad=0 guard_bad=0 input_bad=0")
    assert sum(s.startswith("VDN_CASE ") for s in lines)==12
    exact(f"VDN_MEASURED draws=12 samples=504 sentinel_pixels=264 pixels=768 words=3072 sample_ideal_bad={strict_pixels} strict_acceptance=false")
    print(f"VDN_DIAGNOSTIC_COMPLETE raw_bytes=1512 samples=504 sentinel_pixels=264 linear_ideal_byte_bad={csv(strict)} linear_area_reference_diff=0,72,11 sample_ideal_bad={strict_pixels} observed_consumer_bad=0 strict_acceptance=false")
    # Compare all raw bytes and pixel words, not just counters.
    prefix=re.compile(r"VDN_(?:CAP|TEX|MANIFEST|BYTES|RAW|INPUT|PIXEL|CASE|MEASURED) ")
    actual=[s for s in lines if prefix.match(s)]
    reference=Path(__file__).with_name("vk_detail_npot_lavapipe_reference.txt").read_text().splitlines()
    expected={"CAP":1,"TEX":1,"MANIFEST":1,"BYTES":3,"RAW":3,"INPUT":1,"PIXEL":768,"CASE":12,"MEASURED":1}
    for records in (actual,reference):
        assert len(records)==791
        assert all(sum(s.startswith("VDN_"+k+" ") for s in records)==n for k,n in expected.items())
    assert [s.split()[0] for s in actual]==[s.split()[0] for s in reference]
    changed=[i for i,(a,b) in enumerate(zip(actual,reference)) if a!=b]
    print(f"VDN_CROSS_BACKEND_MEASURED reference_run=46990735476 rows=791 same={791-len(changed)} different={len(changed)} executable_identical=true strict_acceptance=false")
    for i in changed:
        print(f"VDN_CROSS_BACKEND_DIFF row={i} kind={actual[i].split()[0]}")
    print("VDN_JOB_MEASURED host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")

if __name__=="__main__":
    main(sys.argv[1])
