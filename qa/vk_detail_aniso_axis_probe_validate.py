#!/usr/bin/env python3
"""Exact isotropic oracle and measured anisotropy diagnostic, synthetic only."""
import json
import re
import sys
from pathlib import Path
PHASES=[("off",0),("aniso2",1),("aniso4",2),("aniso2_repeat",1),("aniso4_repeat",2),("restored",0)]
def texel(level,x,y):
    return bytes((128 if level else 255*(x%2),128 if level else 255*(y%2),32+40*level,255))
def payload():
    return b"".join(texel(l,x,y) for l in range(5) for y in range(16>>l) for x in range(16>>l))
def baseline(mode,i):
    return texel(0 if mode==0 else 1 if mode==3 else 2,4+i%8,4+i//8)
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VAX_BACKEND device=")
    assert re.search(r"llvmpipe|lavapipe",backend,re.I) and not re.search("SwiftShader",backend,re.I)
    assert float(prefix("VAX_FEATURE samplerAnisotropy=1 max="))>=4
    exact("VAX_CAP format=RGBA8_UNORM levels=5 query=0 admitted=1")
    raw=payload()
    assert len(raw)==1364
    for phase in ("initial","final"):
        assert bytes.fromhex(prefix(f"VAX_RAW phase={phase} bytes=1364 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload="))==raw
    for sid,cap in enumerate((1,2,4)):
        exact(f"VAX_SAMPLER id={sid} enabled={int(sid!=0)} max={cap} linear=1 mip_nearest=1")
    measured={}
    stats={}
    mip_histograms={}
    for p,(phase,sid) in enumerate(PHASES):
        exact(f"VAX_BIND phase={phase} sampler={sid} writes={p+1}")
        for mode in range(8):
            delta=rd=gd=0
            hist=[0]*6
            for i in range(64):
                raw=prefix(f"VAX_ROW phase={phase} mode={mode} i={i} rgba=")
                assert re.fullmatch(r"[0-9a-f]{8}",raw)
                q=bytes.fromhex(raw)
                assert q[3]==255 and 32<=q[2]<=192
                hist[(q[2]-32)//40 if (q[2]-32)%40==0 else 5]+=1
                if sid==0:assert q==baseline(mode,i),(phase,mode,i)
                if p>=3:
                    earlier=PHASES[{3:1,4:2,5:0}[p]][0]
                    assert q==measured[earlier,mode,i],(phase,mode,i)
                measured[phase,mode,i]=q
                base=measured["off",mode,i]
                delta+=int(q!=base)
                rd+=int(q[0]!=base[0])
                gd+=int(q[1]!=base[1])
            exact(f"VAX_CASE phase={phase} mode={mode} pixels=64 delta={delta} r_delta={rd} g_delta={gd} bad=0 constant_bad=0 guard_bad=0 repeated_bad=0")
            stats[f"{phase}/{mode}"]=[delta,rd,gd]
            exact(f"VAX_MIP phase={phase} mode={mode} codes={','.join(map(str,hist[:5]))} other={hist[5]}")
            mip_histograms[f"{phase}/{mode}"]=hist
    # Directional comparisons are observations, not implementation-independent
    # acceptance thresholds. Compare all RGBA bytes as well as mip markers.
    relations={}
    for phase in ("off","aniso2","aniso4"):
        for name,a,b,transpose in (("xy_transpose",1,2,True),("swapped_xy_transpose",4,5,True),("horizontal_slot",1,4,False),("vertical_slot",2,5,False),("horizontal_sign",1,6,False),("vertical_sign",2,7,False)):
            differences=[0]*5
            for i in range(64):
                x=measured[phase,a,i]
                y=measured[phase,b,(i%8)*8+i//8 if transpose else i]
                if transpose:y=bytes((y[1],y[0],y[2],y[3]))
                differences[0]+=int(x!=y)
                for k in range(4):differences[k+1]+=int(x[k]!=y[k])
            relations[f"{phase}/{name}"]=differences
            if phase=="off":assert not any(differences)
    limit_delta=[sum(measured["aniso2",m,i]!=measured["aniso4",m,i] for i in range(64)) for m in range(8)]
    for tag,n in (("BACKEND",1),("FEATURE",1),("CAP",1),("RAW",2),("SAMPLER",3),("BIND",6),("ROW",3072),("CASE",48),("MIP",48),("PASS",1)):
        assert sum(x.startswith("VAX_"+tag+" ") for x in lines)==n,tag
    exact("VAX_PASS cases=48 pixels=3072 words=12288 off_exact=1024 repeat_exact=1536 restored=512 raw_bytes=2728 raw_guard_bytes=64 output_guard_words=192 sampler_writes=6")
    return {"stats":stats,"relations":relations,"mip_histograms":mip_histograms,"limit_delta":limit_delta,"observed_effect":any(stats[f"{p}/{m}"][0]>0 for p in ("aniso2","aniso4") for m in range(8)),"algorithm":"implementation_dependent"}
if __name__=="__main__":
    print("VAX_VALIDATED "+json.dumps(validate(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
