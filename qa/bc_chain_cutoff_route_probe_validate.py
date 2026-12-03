#!/usr/bin/env python3
"""Independent packed-block and exact raster mask verifier. Synthetic only."""
from pathlib import Path
import re
import math
import json
import sys

PHASES=[("u_identity",0,0,0),("u_view_swap",0,1,0),("u_shader_swap",0,0,1),("s_identity",1,0,0),("s_view_swap",1,1,0),("s_shader_swap",1,0,1),("s_double_swap",1,1,1),("u_restored",0,0,0)]
CUTS=[0,32,64,96,140,160,192,224,256,64,192]
BLOCK=bytes.fromhex("c040009024009024863179ce44444444")
BG=bytes([30,60,90,255])
MARK=bytes([17,231,91,255])
FORMATS=["BC3_UNORM","BC3_SRGB"]
def pixel(x,y):
    i=y*4+x
    alpha=(int.from_bytes(BLOCK[2:8],"little")>>(3*i))&7
    color=(int.from_bytes(BLOCK[12:16],"little")>>(2*i))&3
    assert alpha<2 and color<2
    w=int.from_bytes(BLOCK[8+2*color:10+2*color],"little")
    r,g,b=w>>11,(w>>5)&63,w&31
    return ((r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),BLOCK[alpha])
def lin(x):
    return x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
def alpha_code(fmt,mode,swapped,i):
    channel=0 if swapped else 3
    x,y=i%4,i//4
    codes=[pixel(min(3,x+dx),min(3,y+dy))[channel]/255 for dy in range(mode+1) for dx in range(mode+1)]
    return math.floor(255*sum(lin(a) if swapped and fmt else a for a in codes)/len(codes)+0.5)
def oracle(fmt,mode,swapped,test):
    cut=CUTS[test]
    return sum((int(a>cut if test>=9 else a>=cut)<<i) for i in range(16) for a in [alpha_code(fmt,mode,swapped,i)])
def validate(lines):
    def exact(s):
        assert lines.count(s)==1,s
    def prefix(s):
        a=[x for x in lines if x.startswith(s)]
        assert len(a)==1,s
        return a[0][len(s):]
    backend=prefix("BCT_BACKEND device=")
    assert re.search(r"llvmpipe|lavapipe",backend,re.I) and "SwiftShader" not in backend
    for f in FORMATS:
        for v in range(2):
            exact(f"BCT_CAP format={f} mutable={v} feature=1 query=0 admitted=1")
            exact(f"BCT_VIEW format={f} swap={v}")
    exact("BCT_RASTER_CAP format=rgba8 color_attachment=1")
    for p in ("initial","final"):
        exact(f"BCT_RAW image=shared phase={p} bytes=16 guard_bytes=32 bad=0 guard_bad=0 input_bad=0 payload={BLOCK.hex()}")
    bound=0
    writes=1
    masks={}
    for ph,fmt,view,shader in PHASES:
        idx=2*fmt+view
        changed=int(idx!=bound)
        writes+=changed
        bound=idx
        exact(f"BCT_BIND phase={ph} format={FORMATS[fmt]} view_swap={view} shader_swap={shader} changed={changed} total_writes={writes}")
        for mode in range(2):
            for test,cut in enumerate(CUTS):
                want=oracle(fmt,mode,view^shader,test)
                p=f"BCT_DRAW phase={ph} mode={mode} test={test} cutoff={cut} strict={int(test>=9)} mask={want:04x} expected={want:04x} bad=0 guard_bad=0 pixels="
                got=prefix(p)
                assert re.fullmatch(r"[0-9a-f]{128}",got)
                assert bytes.fromhex(got)==b"".join(MARK if want>>i&1 else BG for i in range(16))
                masks[(ph,mode,test)]=want
    assert writes==8 and len(masks)==176
    pairs=[("u_identity","s_identity"),("u_view_swap","u_shader_swap"),("s_view_swap","s_shader_swap"),("s_identity","s_double_swap"),("u_identity","u_restored")]
    for a,b in pairs:
        assert all(masks[a,m,t]==masks[b,m,t] for m in range(2) for t in range(11))
    deltas={}
    for a,b in [("u_identity","u_view_swap"),("s_identity","s_view_swap"),("u_view_swap","s_view_swap")]:
        deltas[a+"__"+b]=sum((masks[a,m,t]^masks[b,m,t]).bit_count() for m in range(2) for t in range(11))
    for k,n in [("CAP",4),("VIEW",4),("RAW",2),("RASTER_CAP",1),("BIND",8),("DRAW",176),("BACKEND",1),("PASS",1)]:
        assert sum(x.startswith("BCT_"+k+" ") for x in lines)==n,k
    exact("BCT_PASS images=1 views=4 draws=176 pixels=2816 exact_pair_pixels=1760 restored=352 raw_bytes=32 raw_guard_bytes=64 raster_guard_bytes=5632 image_writes=8 graphics=true")
    return {"draws":176,"pixels":2816,"exact_pair_pixels":1760,"restored":352,"deltas":deltas}
if __name__=="__main__":
    lines=Path(sys.argv[1]).read_text().splitlines()
    report=validate(lines)
    print("BCT_VALIDATED "+json.dumps(report,sort_keys=True))
