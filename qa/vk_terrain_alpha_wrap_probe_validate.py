#!/usr/bin/env python3
"""Verify every measured word of the authored per-axis terrain alpha probe."""
import json
import re
import sys
from pathlib import Path

SAMPLERS=[(0,0,0),(1,0,0),(0,1,0),(2,0,0),(0,2,0),(1,2,0),(2,1,0),(0,0,1),(0,0,2),(1,1,0)]
PHASES=[("normal",0,0),("first_u_repeat",1,0),("first_v_repeat",2,0),("second_u_mirror",0,3),("second_v_mirror",0,4),("mixed_axes",5,6),("swapped_axes",6,5),("w_only",7,8),("repeat_both",9,9),("restored",0,0)]
SCALES=(1,2,3,1,2,1,3,2)
OX=(0,1,2,3,1,3,0,2)
OY=(1,3,0,2,2,0,3,1)
def address(i,m):
    if m==0:return min(3,max(0,i))
    if m==1:return i%4
    return min(i%8,7-i%8)
def weight(x,y,l):
    m,k=divmod(l,4)
    if (x,y) in ((0,0),(3,3)) or (m==0 and (x,y)==(0,3)) or (m==1 and (x,y)==(3,0)):return 0
    return 16*(1+(43*x+29*y+37*k+61*m+7*x*y+17*m*k)%15)
def oracle(first,second,i):
    x,y=i%8,i//8
    colors=[]
    weights=[]
    for l in range(8):
        sx,sy=(x*SCALES[l]+OX[l])%4,(y*SCALES[l]+OY[l])%4
        colors.extend((13+25*l+7*sx+3*sy,19+19*l+5*sx+9*sy,31+13*l+11*sx+7*sy,255))
        u,v,_=SAMPLERS[first if l<4 else second]
        bx,by=x-3,y-3
        n=sum((1 if dx==0 else 3)*(1 if dy==0 else 3)*weight(address(bx+dx,u),address(by+dy,v),l) for dx in range(2) for dy in range(2))
        assert n%16==0
        weights.append(n//16)
    a,b=sum(weights[:4]),sum(weights[4:])
    total=a+b
    material=[(sum(weights[l]*colors[4*l+k] for l in range(8))+total//2)//total if total else colors[k] for k in range(3)]
    return colors+weights+[a,b,total,int(a!=0)+int(b!=0)]+material+[255]
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VAW_BACKEND device=")
    assert re.search(r"llvmpipe|lavapipe",backend,re.I) and not re.search("SwiftShader",backend,re.I)
    exact("VAW_CAP format=RGBA8_UINT layers=8 linear=0 query=0 admitted=1")
    exact("VAW_CAP format=RGBA8_UNORM layers=1 linear=1 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):
        exact(f"VAW_{tag} layer_bytes=512 alpha_first_bytes=64 alpha_second_bytes=64 guard_bytes=64 bad=0")
    for j,(u,v,w) in enumerate(SAMPLERS):
        exact(f"VAW_SAMPLER id={j} u={u} v={v} w={w} linear=1")
    baseline={}
    summary={}
    for mode,first,second in PHASES:
        exact(f"VAW_BIND mode={mode} first={first} second={second}")
        stats=[0]*7
        for i in range(64):
            raw=prefix(f"VAW_ROW mode={mode} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{384}",raw)
            got=[int(raw[j:j+8],16) for j in range(0,len(raw),8)]
            want=oracle(first,second,i)
            assert got==want,(mode,i)
            if mode=="normal":baseline[i]=got
            base=baseline[i]
            if mode in ("w_only","restored"):assert got==base
            for j,(s,e) in enumerate(((0,32),(32,40),(40,44),(44,48),(0,48),(32,36),(36,40))):
                stats[j]+=int(got[s:e]!=base[s:e])
        r,w,s,m,t,a,b=stats
        exact(f"VAW_CASE name={mode} pixels=64 sample_delta={r} weight_delta={w} sum_delta={s} material_delta={m} delta={t} first_delta={a} second_delta={b} bad=0 guard_bad=0 restored_bad=0")
        summary[mode]=stats
    assert all(summary[m][5]>0 and summary[m][6]==0 for m in ("first_u_repeat","first_v_repeat"))
    assert all(summary[m][5]==0 and summary[m][6]>0 for m in ("second_u_mirror","second_v_mirror"))
    assert not any(summary["w_only"]) and not any(summary["restored"])
    for tag,count in (("BACKEND",1),("CAP",2),("RAW",1),("RAW_FINAL",1),("SAMPLER",10),("BIND",10),("ROW",640),("CASE",10),("PASS",1)):
        assert sum(x.startswith("VAW_"+tag+" ") for x in lines)==count,tag
    exact("VAW_PASS cases=10 positions=640 exact_words=30720 w_invariant=64 restored=64 raw_bytes=1280 raw_guard_bytes=128 samplers=11")
    return summary
if __name__=="__main__":
    print("VAW_VALIDATED "+json.dumps(validate(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
