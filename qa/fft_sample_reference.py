"""Derive sampled FFT expectations from the already verified numerical JSON."""
import hashlib
import json
import math
import pathlib
import struct
import sys

source, spv32, spv16, destination = map(pathlib.Path,sys.argv[1:])
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="a3ee962c94d68f1ffae375f70b188786e2e5e5986df849e701d5d4eb777721f8"
data=json.loads(raw)
assert data["width"]==data["height"]==4 and data["sentinel_xy"]==[2,1]
normal,partial=(data["grids"][key] for key in ("second","sentinel"))
assert len(normal)==len(partial)==16
assert all(len(v)==2 and all(math.isfinite(c) for c in v) for v in normal+partial)
assert sum(a!=b for a,b in zip(normal,partial))==1 and partial[6]==[-99,-99]

def bilinear(grid,x,y):
    x1,y1=min(x+1,3),min(y+1,3)
    neighbors=(grid[y*4+x],grid[y*4+x1],grid[y1*4+x],grid[y1*4+x1])
    return [sum(v[c] for v in neighbors)/4 for c in range(2)]

def quantize(value,code):
    return struct.unpack("<"+code,struct.pack("<"+code,value))[0]

def expected(grid,code):
    return [[quantize(c,code) for c in bilinear(grid,x,y)]
            for y in range(4) for x in range(4)]

with destination.open("w") as f:
    f.write("#include <stdint.h>\n")
    for name,path in (("sample32",spv32),("sample16",spv16)):
        raw=path.read_bytes()
        assert len(raw)>=20 and len(raw)%4==0
        words=struct.unpack("<"+"I"*(len(raw)//4),raw)
        assert words[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={\n")
        for i in range(0,len(words),8):
            f.write(",".join(f"0x{x:08x}u" for x in words[i:i+8])+",\n")
        f.write("};\n")
    f.write("static const float sample_expected[2][2][16][2]={\n")
    for code in ("f","e"):
        full,control=(expected(grid,code) for grid in (normal,partial))
        changed=[i for i,(a,b) in enumerate(zip(full,control)) if a!=b]
        assert changed==[1,2,5,6]
        nearest=[normal[min(y+1,3)*4+min(x+1,3)] for y in range(4) for x in range(4)]
        rejected=sum(a!=b for a,b in zip(full,nearest))
        assert rejected>0
        print("FFT_SAMPLE_REFERENCE",code,"nearest_mismatches="+str(rejected),"sentinel_affected=4")
        f.write("{\n")
        for values in (full,control):
            f.write("{\n")
            for a,b in values:
                f.write("{"+format(a,".9f")+"f,"+format(b,".9f")+"f},\n")
            f.write("},\n")
        f.write("},\n")
    f.write("};\n")
