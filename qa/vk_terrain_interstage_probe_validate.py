#!/usr/bin/env python3
"""Independent exact-rational oracle for authored interstage raster rows."""
import re
import sys
from fractions import Fraction
from pathlib import Path
NAMES=("normal","uniform_w","swapped_w","scaled_w","rotate_first","reverse_winding","rotate_second","constant_payload","restored")
W=((4,8,16),(4,4,4),(16,8,4),(8,16,32),(4,8,16),(4,8,16),(4,8,16),(4,8,16),(4,8,16))
ORDERS=((0,1,2),(0,1,2),(0,1,2),(0,1,2),(1,2,0),(0,2,1),(2,0,1),(0,1,2),(0,1,2))
CLEAR=(9,13,17,21)
def reference(mode,i):
    x,y=Fraction(2*(i%8)+1,2),Fraction(2*(i//8)+1,2)
    b=(1-x/8-y/7,x/8,y/7)
    if b[0]<=0:return CLEAR
    h=(97,)*3 if mode==7 else (31,97,173)
    a=(35,)*3 if mode==7 else (11,35,60)
    p=tuple(b[k]/W[mode][k] for k in range(3))
    def blend(vals,weights):
        return int(42*sum(v*w for v,w in zip(vals,weights))/sum(weights)+Fraction(1,2))
    return (blend(h,p),blend(h,b),blend(a,p),h[ORDERS[mode][0]])
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTI_BACKEND device=")]
    assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
    exact("VTI_CAP color=RGBA32_UINT vertex=R16G16_UINT_R16_UINTx3 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTI_ROW "):
            m=re.fullmatch(r"VTI_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups()
            key=(name,int(i))
            assert key not in rows,key
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==576
    baseline=[reference(0,i) for i in range(64)]
    expected=((0,0,0,0,0),(28,0,28,0,28),(28,0,28,0,28),(0,0,0,0,0),(0,0,0,28,28),(0,0,0,0,0),(0,0,0,28,28),(28,28,28,28,28),(0,0,0,0,0))
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)],name
        visible=sum(v!=CLEAR for v in vals)
        delta=tuple(sum(v[k]!=b[k] for v,b in zip(vals,baseline)) for k in range(4))+(sum(v!=b for v,b in zip(vals,baseline)),)
        assert visible==28 and delta==expected[mode],(name,delta)
        s,a,u,f,d=delta
        exact(f"VTI_CASE name={name} pixels=64 visible=28 smooth_delta={s} affine_delta={a} aux_delta={u} flat_delta={f} delta={d} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode==1:
            assert all(v[0]==v[1] for v in vals if v!=CLEAR)
        if mode in (3,5,8):
            assert vals==baseline
    assert sum(s.startswith("VTI_CASE ") for s in lines)==9
    exact("VTI_PASS cases=9 vertices_per_case=3 draws=9 pixels=576 exact_words=2304 visible_per_case=28 restored=64 output_guard_bytes=288")
if __name__=="__main__":
    validate(Path(sys.argv[1]).read_text().splitlines())
    print("VTI_ORACLE_PASS rows=576 words=2304")
