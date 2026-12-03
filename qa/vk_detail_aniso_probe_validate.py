#!/usr/bin/env python3
"""Exact isotropic oracle and measured anisotropy diagnostic, synthetic only."""
import json
import re
import sys
from pathlib import Path
PHASES=[("off",0),("aniso2",1),("aniso4",2),("aniso2_repeat",1),("aniso4_repeat",2),("restored",0)]
def texel(level,x,y):
    return bytes((128 if level else 255*(x%2),128 if level else 255*(y%2),0,255))
def payload():
    return b"".join(texel(l,x,y) for l in range(5) for y in range(16>>l) for x in range(16>>l))
def baseline(mode,i):
    return texel(0 if mode==0 else 1,4+i%8,4+i//8)
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("VAN_BACKEND device=")
    assert re.search(r"llvmpipe|lavapipe",backend,re.I) and not re.search("SwiftShader",backend,re.I)
    assert float(prefix("VAN_FEATURE samplerAnisotropy=1 max="))>=4
    exact("VAN_CAP format=RGBA8_UNORM levels=5 query=0 admitted=1")
    raw=payload()
    assert len(raw)==1364
    for phase in ("initial","final"):
        assert bytes.fromhex(prefix(f"VAN_RAW phase={phase} bytes=1364 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload="))==raw
    for sid,cap in enumerate((1,2,4)):
        exact(f"VAN_SAMPLER id={sid} enabled={int(sid!=0)} max={cap} linear=1 mip_nearest=1")
    measured={}
    stats={}
    for p,(phase,sid) in enumerate(PHASES):
        exact(f"VAN_BIND phase={phase} sampler={sid} writes={p+1}")
        for mode in range(4):
            delta=rd=gd=0
            for i in range(64):
                raw=prefix(f"VAN_ROW phase={phase} mode={mode} i={i} rgba=")
                assert re.fullmatch(r"[0-9a-f]{8}",raw)
                q=bytes.fromhex(raw)
                assert q[2:]==b"\x00\xff"
                if sid==0:assert q==baseline(mode,i),(phase,mode,i)
                if p>=3:
                    earlier=PHASES[{3:1,4:2,5:0}[p]][0]
                    assert q==measured[earlier,mode,i],(phase,mode,i)
                measured[phase,mode,i]=q
                base=measured["off",mode,i]
                delta+=int(q!=base)
                rd+=int(q[0]!=base[0])
                gd+=int(q[1]!=base[1])
            exact(f"VAN_CASE phase={phase} mode={mode} pixels=64 delta={delta} r_delta={rd} g_delta={gd} bad=0 constant_bad=0 guard_bad=0 repeated_bad=0")
            stats[f"{phase}/{mode}"]=[delta,rd,gd]
    transposed={}
    for phase in ("off","aniso2","aniso4"):
        transposed[phase]=sum(measured[phase,1,i]!=bytes((v[1],v[0],v[2],v[3])) for i in range(64) for v in [measured[phase,2,(i%8)*8+i//8]])
    limit_delta=[sum(measured["aniso2",m,i]!=measured["aniso4",m,i] for i in range(64)) for m in range(4)]
    for tag,n in (("BACKEND",1),("FEATURE",1),("CAP",1),("RAW",2),("SAMPLER",3),("BIND",6),("ROW",1536),("CASE",24),("PASS",1)):
        assert sum(x.startswith("VAN_"+tag+" ") for x in lines)==n,tag
    exact("VAN_PASS cases=24 pixels=1536 words=6144 off_exact=512 repeat_exact=768 restored=256 raw_bytes=2728 raw_guard_bytes=64 output_guard_words=96 sampler_writes=6")
    return {"stats":stats,"transpose_mismatch":transposed,"limit_delta":limit_delta,"observed_effect":any(stats[f"{p}/{m}"][0]>0 for p in ("aniso2","aniso4") for m in range(4)),"algorithm":"implementation_dependent"}
if __name__=="__main__":
    print("VAN_VALIDATED "+json.dumps(validate(Path(sys.argv[1]).read_text().splitlines()),sort_keys=True))
