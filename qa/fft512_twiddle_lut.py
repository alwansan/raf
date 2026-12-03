#!/usr/bin/env python3
"""Generate a diagnostic twiddle-only variant with binary32 reference constants."""
import math,struct,sys
from pathlib import Path
source=Path(sys.argv[1]).read_text()
def bits(x):return struct.unpack("<I",struct.pack("<f",x))[0]
def number(x):return struct.unpack("<f",struct.pack("<I",x))[0]
pairs=[]
for k in range(256):
    angle=2*math.pi*k/512
    re,im=math.cos(angle),math.sin(angle)
    if k==0:re,im=1.0,0.0
    if k==128:re,im=0.0,1.0
    a,b=bits(re),bits(im)
    assert abs(number(a)-re)<=3e-8 and abs(number(b)-im)<=3e-8
    assert abs(number(a)**2+number(b)**2-1)<1e-7
    pairs.append((a,b))
assert len(pairs)==256 and pairs[0]==(0x3f800000,0) and pairs[128]==(0,0x3f800000)
for span in (2,4,8,16,32,64,128,256,512):
    for j in range(span//2):
        k=j*(512//span)
        assert 0<=k<256
        a,b=pairs[k]
        theta=2*math.pi*j/span
        assert abs(number(a)-math.cos(theta))<=3e-8
        assert abs(number(b)-math.sin(theta))<=3e-8
table="const uvec2 twiddleBits[256]=uvec2[256](\n"+",\n".join(f"    uvec2(0x{a:08x}u,0x{b:08x}u)" for a,b in pairs)+"\n);"
anchor="shared vec2 values[512];"
old="""            float theta=(p.negative!=0u?-6.283185307179586:6.283185307179586)*float(j)/float(span);
            vec2 w=vec2(cos(theta),sin(theta)),u=values[lo],v=values[hi];"""
new="""            vec2 w=uintBitsToFloat(twiddleBits[j*(512u/span)]);
            if(p.negative!=0u)w.y=-w.y;
            vec2 u=values[lo],v=values[hi];"""
assert source.count(anchor)==source.count(old)==1
candidate=source.replace(anchor,anchor+"\n"+table).replace(old,new)
assert candidate.replace(anchor+"\n"+table,anchor).replace(new,old)==source
Path(sys.argv[2]).write_text(candidate)
print("FFTD_LUT_SOURCE_PASS entries=256 span_indices=511 source_changes=2")
