#!/usr/bin/env python3
"""Verify every measured word of the authored independent terrain alpha view probe."""
import json
import re
import sys
from pathlib import Path

VIEWS=[[0,3],[1,2],[2,1],[0,1],[1,1],[0,2]]
LOD2=tuple(2*b+min(1,2*(n-1)) for b,n in VIEWS)
PHASES=[["normal",0,0],["first_base1",1,0],["second_base1",0,1],["first_base2",2,0],["second_base2",0,2],["first_only0",3,0],["second_only0",0,3],["first_only1",4,0],["second_only1",0,4],["mixed",1,3],["prefix_both",5,5],["restored",0,0]]
SCALES=(1,2,3,1,2,1,3,2)
OX=(0,1,2,3,1,3,0,2)
OY=(1,3,0,2,2,0,3,1)
def weight(mip,x,y,l):
    if mip==0 and x==0 and y==0:return 0
    return 128*int(((x+1)*(l+3)+(y+2)*(mip+1)+x*y+3*mip+(l//4)*5)%11<5)
def spatial(mip,x,y,l):
    side=4>>mip
    bx,fx=divmod((2*x+1)*side-8,16)
    by,fy=divmod((2*y+1)*side-8,16)
    def clamp(i):return min(side-1,max(0,i))
    n=sum((fx if dx else 16-fx)*(fy if dy else 16-fy)*weight(mip,clamp(bx+dx),clamp(by+dy),l) for dx in range(2) for dy in range(2))
    assert n%256==0
    return n//256
def filtered(sid,x,y,l):
    m,f=divmod(LOD2[sid],2)
    a=spatial(m,x,y,l)
    b=spatial(m+1,x,y,l) if f else a
    assert (a+b)%2==0
    return (a+b)//2
def oracle(first,second,i):
    x,y=i%8,i//8
    colors=[]
    weights=[]
    for l in range(8):
        sx,sy=(x*SCALES[l]+OX[l])%4,(y*SCALES[l]+OY[l])%4
        colors.extend((13+25*l+7*sx+3*sy,19+19*l+5*sx+9*sy,31+13*l+11*sx+7*sy,255))
        weights.append(filtered(first if l<4 else second,x,y,l))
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
    backend=prefix("VAV_BACKEND device=")
    assert re.search("SwiftShader",backend,re.I) and not re.search("llvmpipe|lavapipe",backend,re.I)
    exact("VAV_CAP format=RGBA8_UINT layers=8 mips=1 linear=0 query=0 admitted=1")
    exact("VAV_CAP format=RGBA8_UNORM layers=1 mips=3 linear=1 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):
        exact(f"VAV_{tag} layer_bytes=512 alpha_first_bytes=84 alpha_second_bytes=84 guard_bytes=64 bad=0")
    exact("VAV_SAMPLER alpha=1 min2=0 max2=4 linear=1 mip_linear=1")
    for m in range(2):
        for j,(base,count) in enumerate(VIEWS):
            exact(f"VAV_VIEW map={m} id={j} base={base} levels={count}")
    baseline={}
    summary={}
    for mode,first,second in PHASES:
        exact(f"VAV_BIND mode={mode} first={first} second={second}")
        stats=[0]*7
        for i in range(64):
            raw=prefix(f"VAV_ROW mode={mode} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{384}",raw)
            got=[int(raw[j:j+8],16) for j in range(0,len(raw),8)]
            want=oracle(first,second,i)
            assert got==want,(mode,i)
            if mode=="normal":baseline[i]=got
            base=baseline[i]
            if mode in ("prefix_both","restored"):assert got==base
            for j,(s,e) in enumerate(((0,32),(32,40),(40,44),(44,48),(0,48),(32,36),(36,40))):
                stats[j]+=int(got[s:e]!=base[s:e])
        r,w,s,m,t,a,b=stats
        exact(f"VAV_CASE name={mode} pixels=64 sample_delta={r} weight_delta={w} sum_delta={s} material_delta={m} delta={t} first_delta={a} second_delta={b} bad=0 guard_bad=0 restored_bad=0")
        summary[mode]=stats
    assert all(summary[m][5]>0 and summary[m][6]==0 for m in ("first_base1","first_base2","first_only0","first_only1"))
    assert all(summary[m][5]==0 and summary[m][6]>0 for m in ("second_base1","second_base2","second_only0","second_only1"))
    assert not any(summary["restored"]) and not any(summary["prefix_both"])
    for tag,count in (("BACKEND",1),("CAP",2),("RAW",1),("RAW_FINAL",1),("SAMPLER",1),("VIEW",12),("BIND",12),("ROW",768),("CASE",12),("PASS",1)):
        assert sum(x.startswith("VAV_"+tag+" ") for x in lines)==count,tag
    exact("VAV_PASS cases=12 positions=768 exact_words=36864 prefix_invariant=64 restored=64 raw_bytes=1360 raw_guard_bytes=128 samplers=2 alpha_views=12")
    return summary
def compare(lines,ref,prior):
    assert ref["schema"]==1 and ref["run"]==47033242197 and ref["job"]==144002994839
    assert ref["hashes"]["vav"]=="4af05e4b62308e5331ac1aad80894a3a24f2f8b951540353d0a010bd0cb857ef"
    assert prior["schema"]==1 and prior["run"]==47031895773 and prior["job"]==143998531510
    assert set(ref["rows"])=={p[0] for p in PHASES}
    stats=validate(lines)
    observed={}
    for line in lines:
        m=re.fullmatch(r"VAV_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{384})",line)
        if m:
            p,i,raw=m.groups()
            key=(p,int(i))
            assert key not in observed
            observed[key]=raw
    count=0
    for phase,first,second in PHASES:
        raw=ref["rows"][phase]
        assert len(raw)==64*384 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            old=raw[i*384:(i+1)*384]
            assert old=="".join(f"{w:08x}" for w in oracle(first,second,i))
            assert observed[phase,i]==old
            count+=1
    route_matches=0
    for a,b in (("normal","both_half"),("first_base1","swapped"),("second_base1","mixed"),("prefix_both","both_half"),("restored","both_half")):
        assert "".join(observed[a,i] for i in range(64))==prior["rows"][b]
        route_matches+=64
    assert count==768 and stats==ref["stats"] and route_matches==ref["prior_route_matches"]==320
    return {"status":"EXACT","positions":count,"exact_words":count*48,"prior_sampler_route_matches":route_matches,"stats":stats}
if __name__=="__main__":
    print("VAV_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text()),json.loads(Path(sys.argv[3]).read_text())),sort_keys=True))

