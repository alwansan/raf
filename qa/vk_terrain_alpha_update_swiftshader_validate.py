#!/usr/bin/env python3
"""Verify every measured word of the authored terrain alpha mip update/rollback probe."""
import json
import re
import sys
from pathlib import Path

VIEWS=[[0,3],[1,2],[2,1],[0,1],[1,1],[0,2]]
LOD2=tuple(2*b+min(1,2*(n-1)) for b,n in VIEWS)
PHASES=[["normal",0,0,0],["first_excluded_before",3,0,0],["second_excluded_before",0,3,0],["first_changed",0,0,1],["first_excluded_after",3,0,1],["first_tail_after",2,0,1],["both_changed",0,0,3],["second_changed",0,0,2],["second_excluded_after",0,3,2],["second_tail_after",0,2,2],["second_only1",0,4,2],["restored",0,0,0]]
UPDATES={3:(0,1),6:(1,1),7:(0,0),11:(1,0)}
SCALES=(1,2,3,1,2,1,3,2)
OX=(0,1,2,3,1,3,0,2)
OY=(1,3,0,2,2,0,3,1)
def weight(mip,x,y,l):
    if mip==0 and x==0 and y==0:return 0
    return 128*int(((x+1)*(l+3)+(y+2)*(mip+1)+x*y+3*mip+(l//4)*5)%11<5)
def spatial(mip,x,y,l,state):
    side=4>>mip
    bx,fx=divmod((2*x+1)*side-8,16)
    by,fy=divmod((2*y+1)*side-8,16)
    def clamp(i):return min(side-1,max(0,i))
    n=sum((fx if dx else 16-fx)*(fy if dy else 16-fy)*weight(mip,clamp(bx+dx),clamp(by+dy),l) for dx in range(2) for dy in range(2))
    assert n%256==0
    v=n//256
    return 128-v if mip==1 and state&(1<<(l//4)) else v
def filtered(sid,x,y,l,state):
    m,f=divmod(LOD2[sid],2)
    a=spatial(m,x,y,l,state)
    b=spatial(m+1,x,y,l,state) if f else a
    assert (a+b)%2==0
    return (a+b)//2
def oracle(first,second,state,i):
    x,y=i%8,i//8
    colors=[]
    weights=[]
    for l in range(8):
        sx,sy=(x*SCALES[l]+OX[l])%4,(y*SCALES[l]+OY[l])%4
        colors.extend((13+25*l+7*sx+3*sy,19+19*l+5*sx+9*sy,31+13*l+11*sx+7*sy,255))
        weights.append(filtered(first if l<4 else second,x,y,l,state))
    a,b=sum(weights[:4]),sum(weights[4:])
    total=a+b
    material=[(sum(weights[l]*colors[4*l+k] for l in range(8))+total//2)//total if total else colors[k] for k in range(3)]
    return colors+weights+[a,b,total,int(a!=0)+int(b!=0)]+material+[255]
def snapshot(state):
    raw=bytearray([0xa5]*744)
    for l in range(8):
        for y in range(4):
            for x in range(4):
                k=16+64*l+4*(4*y+x)
                raw[k:k+4]=bytes((13+25*l+7*x+3*y,19+19*l+5*x+9*y,31+13*l+11*x+7*y,255))
    for m,offsets in enumerate(((544,608,624),(644,708,724))):
        for mip,offset in enumerate(offsets):
            side=4>>mip
            for y in range(side):
                for x in range(side):
                    for k in range(4):
                        v=weight(mip,x,y,m*4+k)
                        raw[offset+4*(y*side+x)+k]=128-v if mip==1 and state&(1<<m) else v
    return raw
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VAU_BACKEND device=")
    assert re.search("SwiftShader",backend,re.I) and not re.search("llvmpipe|lavapipe",backend,re.I)
    exact("VAU_CAP format=RGBA8_UINT layers=8 mips=1 linear=0 query=0 admitted=1")
    exact("VAU_CAP format=RGBA8_UNORM layers=1 mips=3 linear=1 query=0 admitted=1")
    for tag in ("RAW","RAW_FINAL"):
        exact(f"VAU_{tag} layer_bytes=512 alpha_first_bytes=84 alpha_second_bytes=84 guard_bytes=64 bad=0")
    exact("VAU_SAMPLER alpha=1 min2=0 max2=4 linear=1 mip_linear=1")
    for m in range(2):
        for j,(base,count) in enumerate(VIEWS):
            exact(f"VAU_VIEW map={m} id={j} base={base} levels={count}")
    baseline={}
    summary={}
    all_rows={}
    previous=0
    for index,(mode,first,second,state) in enumerate(PHASES):
        if index in UPDATES:
            m,changed=UPDATES[index]
            assert state^previous==1<<m and bool(state&(1<<m))==bool(changed)
            exact(f"VAU_UPDATE phase={mode} map={m} mip=1 changed={changed} state={state} bytes=16 patch_guard=32 raw_bytes=680 raw_guard=64 bad=0")
            raw=prefix(f"VAU_SNAPSHOT phase={mode} hex=")
            assert raw==snapshot(state).hex()
            assert sum(a!=b for a,b in zip(snapshot(previous),snapshot(state)))==16
        else:assert state==previous
        previous=state
        exact(f"VAU_BIND mode={mode} first={first} second={second} state={state}")
        stats=[0]*7
        for i in range(64):
            raw=prefix(f"VAU_ROW mode={mode} i={i} words=")
            assert re.fullmatch(r"[0-9a-f]{384}",raw)
            got=[int(raw[j:j+8],16) for j in range(0,len(raw),8)]
            want=oracle(first,second,state,i)
            assert got==want,(mode,i)
            if mode=="normal":baseline[i]=got
            base=baseline[i]
            if mode=="restored":assert got==base
            all_rows[mode,i]=got
            for j,(s,e) in enumerate(((0,32),(32,40),(40,44),(44,48),(0,48),(32,36),(36,40))):
                stats[j]+=int(got[s:e]!=base[s:e])
        r,w,s,m,t,a,b=stats
        exact(f"VAU_CASE name={mode} pixels=64 sample_delta={r} weight_delta={w} sum_delta={s} material_delta={m} delta={t} first_delta={a} second_delta={b} bad=0 guard_bad=0 restored_bad=0")
        summary[mode]=stats
    assert summary["first_changed"][5]>0 and summary["first_changed"][6]==0
    assert summary["second_changed"][6]>0 and summary["second_changed"][5]==0
    assert summary["both_changed"][5]>0 and summary["both_changed"][6]>0
    for a,b in (("first_excluded_after","first_excluded_before"),("second_excluded_after","second_excluded_before"),("restored","normal")):
        assert all(all_rows[a,i]==all_rows[b,i] for i in range(64))
    assert previous==0 and not any(summary["restored"])
    for tag,count in (("BACKEND",1),("CAP",2),("RAW",1),("RAW_FINAL",1),("SAMPLER",1),("VIEW",12),("UPDATE",4),("SNAPSHOT",4),("BIND",12),("ROW",768),("CASE",12),("PASS",1)):
        assert sum(x.startswith("VAU_"+tag+" ") for x in lines)==count,tag
    exact("VAU_PASS cases=12 positions=768 exact_words=36864 updates=4 restored=64 raw_bytes=4080 raw_guard_bytes=384 patch_guard_bytes=128 samplers=2 alpha_views=12")
    return summary
def compare(lines,ref,prior):
    assert ref["schema"]==1 and ref["run"]==47035786450 and ref["job"]==144011496140
    assert ref["hashes"]["vau"]=="c58d62432a7a2f35fc08fd79863e8ebd250f644815a8b9f2d519fc8303e3140b"
    assert prior["schema"]==1 and prior["run"]==47034446960 and prior["job"]==144007032168
    assert set(ref["rows"])=={p[0] for p in PHASES}
    assert set(ref["snapshots"])=={PHASES[i][0] for i in UPDATES}
    stats=validate(lines)
    observed={}
    snapshots={}
    for line in lines:
        m=re.fullmatch(r"VAU_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{384})",line)
        if m:
            p,i,raw=m.groups()
            key=(p,int(i))
            assert key not in observed
            observed[key]=raw
        s=re.fullmatch(r"VAU_SNAPSHOT phase=(\w+) hex=([0-9a-f]{1488})",line)
        if s:
            p,raw=s.groups()
            assert p not in snapshots
            snapshots[p]=raw
    count=0
    for phase,first,second,state in PHASES:
        raw=ref["rows"][phase]
        assert len(raw)==64*384 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            old=raw[i*384:(i+1)*384]
            assert old=="".join(f"{w:08x}" for w in oracle(first,second,state,i))
            assert observed[phase,i]==old
            count+=1
    assert snapshots==ref["snapshots"]
    previous=snapshot(0)
    snapshot_bytes=0
    for index,(m,changed) in UPDATES.items():
        phase,_,_,state=PHASES[index]
        actual=bytes.fromhex(snapshots[phase])
        assert actual==snapshot(state)
        off=708 if m else 608
        assert [i for i,(a,b) in enumerate(zip(previous,actual)) if a!=b]==list(range(off,off+16))
        previous=actual
        snapshot_bytes+=len(actual)
    assert previous==snapshot(0)
    route_matches=0
    for a,b in (("normal","normal"),("first_excluded_before","first_only0"),("second_excluded_before","second_only0"),("first_excluded_after","first_only0"),("first_tail_after","first_base2"),("second_excluded_after","second_only0"),("second_tail_after","second_base2"),("restored","restored")):
        assert "".join(observed[a,i] for i in range(64))==prior["rows"][b]
        route_matches+=64
    assert count==768 and stats==ref["stats"] and route_matches==ref["prior_route_matches"]==512
    assert snapshot_bytes==ref["snapshot_bytes"]==2976
    return {"status":"EXACT","positions":count,"exact_words":count*48,"prior_view_route_matches":route_matches,"snapshot_bytes":snapshot_bytes,"update_deltas":[16]*4,"stats":stats}
if __name__=="__main__":
    print("VAU_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text()),json.loads(Path(sys.argv[3]).read_text())),sort_keys=True))

