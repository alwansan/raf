#!/usr/bin/env python3
"""Independent fully supplied dual live input diagnostic, not original admission."""
import json,re,sys
from pathlib import Path
from vk_terrain_hlsl_interface_probe_validate import contract,reflection,interface,reference,NAMES,ROUTES
VARIANTS=("folded","aa","ba","ab","bb","repeat_aa")
CHOICES=((0,0),(0,0),(1,0),(0,1),(1,1),(0,0))
DECOYS=((1000,2000,3000,4000),(5000,6000,7000,8000))
def layout(paths):
    assert len(paths)==5
    texts=[Path(p).read_text() for p in paths]
    vr,vm=contract(texts[0],0,False)
    fr,fm=contract(texts[1],1,False)
    pr,pm=reflection(texts[2],0),interface(texts[2],0)
    cr,cm=reflection(texts[3],0),interface(texts[3],0)
    lr,lm=contract(texts[4],1,True)
    sig=lambda records:[(n,b,o) for n,_,b,o in records]
    assert sig(vr)==sig(pr)==sig(cr) and sig(fr)==sig(lr)
    assert pm["Input"]=={0:(2,False),3:(4,False)}
    assert cm["Input"]=={0:(2,False),3:(4,False),5:(4,False)}
    assert cm["Output"]==pm["Output"] and set(cm["Output"])=={0,4}
    assert cm["Output"][0]==vm["Output"][0]
    assert lm["Input"]=={0:(4,True),4:(4,True)} and lm["Output"]==fm["Output"]
    assert all(cm["Output"][k][0]==v[0] for k,v in lm["Input"].items())
    print("VFC_LAYOUT_PASS vertex_inputs=0,3,5 producer_outputs=0,4 fragment_inputs=0,4 registers=4 offsets=4")
def covered(i):
    return 7*(2*(i%8)+1)+8*(2*(i//8)+1)<112
def packed(ws):
    return "".join(f"{w:08x}" for w in ws)
def delta(a,b):
    return tuple(x-y for x,y in zip(a,b))
def run(lines,base,attr,vary,prior):
    assert prior["schema"]==1 and prior["run"]==47073507453 and prior["job"]==144138653908 and prior["commit"]=="f5adfa5481ac1a1825173132bf9b2904f8d4b8ed"
    assert prior["hashes"]["vfc"]=="029ae76e8fe4d016820b638fa16c47b6b5115a9c86d4f3873d1a65ec0f8a3622"
    assert set(prior["rows"])==set(VARIANTS)
    for v in VARIANTS:assert set(prior["rows"][v])==set(NAMES)
    assert base["schema"]==attr["schema"]==vary["schema"]==1
    assert (base["run"],attr["run"],vary["run"])==(47064207734,47067181847,47070207122)
    assert (base["commit"],attr["commit"],vary["commit"])==("e481a835eb7ae660ecca0837d65520bcc4d3315e","00817417ee70d407abb2186552ae7102a5f95a93","3eae8fdddb517bc092f80490f26b241a36354c36")
    assert set(base["rows"])==set(NAMES)
    for ref in (attr,vary):
        for v in ("live_a","live_b"):
            assert set(ref["rows"][v])==set(NAMES)
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VFC_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VFC_CAP color=RGBA32_UINT vertex=R16G16_UINT decoy=RGBA32_UINT attributes=0,3,5 stride=36 cb_range=80 registers=4 query=0 admitted=1")
    rows={}
    for s in lines:
        if s.startswith("VFC_ROW "):
            m=re.fullmatch(r"VFC_ROW variant=(\w+) mode=(\w+) i=(\d+) words=([0-9a-f]{32})",s)
            assert m,s
            v,n,i,h=m.groups();key=(v,n,int(i))
            assert v in VARIANTS and n in NAMES and 0<=int(i)<64 and key not in rows
            rows[key]=tuple(int(h[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==3072
    changed=[0,0,0,0]
    for vi,v in enumerate(VARIANTS):
        a,b=CHOICES[vi]
        for mi,n in enumerate(NAMES):
            route=ROUTES[mi];d=[16 if 1 in route[:2] else 0,12 if 1 in route[2:] else 0]
            exact(f"VFC_CASE variant={v} name={n} routes={','.join(map(str,route))} pixels=64 visible=28 vertex_delta={d[0]} fragment_delta={d[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
            assert len(base["rows"][n])==2048
            for i in range(64):
                z=reference(mi,i);j=i*32
                assert base["rows"][n][j:j+32]==packed(z)
                want=tuple(w+(DECOYS[(a,b)[i%2]][k] if vi and covered(i) else 0) for k,w in enumerate(z))
                assert rows[v,n,i]==want,(v,n,i)
                old=prior["rows"][v][n]
                assert len(old)==2048 and old[j:j+32]==packed(want),(v,n,i,"backend parity")
                if vi:
                    ref,choice=(attr,a) if i%2==0 else (vary,b)
                    old=ref["rows"][("live_a","live_b")[choice]][n]
                    assert len(old)==2048 and old[j:j+32]==packed(want),(v,n,i,"prior single-stage")
        exact(f"VFC_VARIANT_PASS variant={v} cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    for n in NAMES:
        for i in range(64):
            aa,ba,ab,bb,repeat=(rows[v,n,i] for v in VARIANTS[1:])
            assert aa==repeat
            dv=(4000,)*4 if covered(i) and i%2==0 else (0,)*4
            df=(4000,)*4 if covered(i) and i%2==1 else (0,)*4
            for j,(got,want) in enumerate(((delta(ba,aa),dv),(delta(bb,ab),dv),(delta(ab,aa),df),(delta(bb,ba),df))):
                assert got==want,(n,i,j,"factorial leakage")
                changed[j]+=any(got)
            assert delta(bb,aa)==tuple(x+y for x,y in zip(dv,df))
    assert changed==[128,128,96,96]
    exact("VFC_PASS variants=6 draws=48 pixels=3072 exact_words=12288")
    print("VFC_FACTORIAL_PASS positions=512 vertex_ab_at_fa=128 vertex_ab_at_fb=128 fragment_ab_at_va=96 fragment_ab_at_vb=96 interaction=0 repeat_aa=512 prior_single_stage_positions=2560 words=12288")
    print("VFC_COMPARISON_PASS reference_run=47073507453 positions=3072 words=12288")
if __name__=="__main__":
    if sys.argv[1]=="layout":layout(sys.argv[2:])
    elif sys.argv[1]=="run":run(Path(sys.argv[2]).read_text().splitlines(),*(json.loads(Path(p).read_text()) for p in sys.argv[3:]))
    else:raise SystemExit("unknown mode")
