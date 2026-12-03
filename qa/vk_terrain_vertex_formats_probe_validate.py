#!/usr/bin/env python3
"""Independent packed-byte oracle for authored vertex input formats."""
import re,sys
from pathlib import Path
NAMES=("normal","rotate_first","rotate_second","decoy_normal","decoy_first","decoy_second","alias_normal","restored")
U=[[0,1,127,255],[255,254,128,0],[17,73,149,201],[255,127,1,0],[3,13,71,151],[251,129,63,7]]
S=[[-128,-127,0,127],[-1,1,-64,64],[126,-126,32,-32],[127,0,-127,-128],[15,-15,100,-100],[-128,-127,127,1]]
FIRST=(0,1,2,0,1,2,0,0)
OFFSETS=(16,16,16,48,48,48,72,16)
CLEAR=(9,13,17,21)
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    k=FIRST[mode]+(3 if OFFSETS[mode]==48 else 0)
    def pack(values):return int.from_bytes(bytes(values),"little")
    return (pack(U[k]),pack([max(-127,v)+128 for v in S[k]]),pack(U[k]),pack([v+128 for v in S[k]]))
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTF_BACKEND device=")]
    assert len(backend)==1 and re.search("llvmpipe|lavapipe",backend[0],re.I) and not re.search("SwiftShader",backend[0],re.I)
    exact("VTF_CAP color=RGBA32_UINT vertex_formats=5 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTF_ROW "):
            m=re.fullmatch(r"VTF_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups()
            key=(name,int(i))
            assert key not in rows,key
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==512
    baseline=[reference(0,i) for i in range(64)]
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)],name
        visible=[v for v in vals if v!=CLEAR]
        delta=sum(v!=b for v,b in zip(vals,baseline))
        assert len(visible)==28 and delta==(28 if 1<=mode<=5 else 0)
        assert all(v[0]==v[2] for v in visible)
        clamps=sum(a!=b for v in visible for a,b in zip(v[1].to_bytes(4,"little"),v[3].to_bytes(4,"little")))
        k=FIRST[mode]+(3 if OFFSETS[mode]==48 else 0)
        assert clamps==28*S[k].count(-128)
        exact(f"VTF_CASE name={name} offset={OFFSETS[mode]} first={FIRST[mode]} pixels=64 visible=28 delta={delta} unorm_bad=0 snorm_clamps={clamps} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=6:assert vals==baseline
    assert sum(s.startswith("VTF_CASE ") for s in lines)==8
    exact("VTF_PASS cases=8 draws=8 pixels=512 exact_words=2048 visible_per_case=28 restored=64 output_guard_bytes=256 vertex_bytes=96 bindings=2 formats=5")
if __name__=="__main__":
    validate(Path(sys.argv[1]).read_text().splitlines())
    print("VTF_ORACLE_PASS rows=512 words=2048")
