"""Bind actual authored Vulkan RG32F readback to a deterministic RGBA8 diagnostic texture."""
import hashlib
import json
import math
import pathlib
import re
import sys

out=pathlib.Path(sys.argv[1])
ref=json.loads((out/"fft-reference.json").read_text())
log=(out/"compute-runtime.txt").read_text()
assert ref["width"]==ref["height"]==4 and ref["game_data_used"] is False
assert "COMPUTE_FORMAT_PASS format=rg32f first_pixels=16 second_pixels=16 control_pixels=16 sentinel=1" in log
assert "COMPUTE_PROBE_COMPLETE mandatory_rg32f=true optional_rg16f_reported=true" in log
assert "COMPUTE_DEVICE name=" in log
def actual(kind,key):
    lines=re.findall(r"^FFT_VISUAL kind="+kind+r" ([^\r\n]+)",log,re.M)
    assert len(lines)==1,(kind,len(lines))
    raw=[float(v) for v in lines[0].split()]
    expected=[v for pair in ref["grids"][key] for v in pair]
    assert len(raw)==len(expected)==32 and all(math.isfinite(x) for x in raw)
    assert raw==expected,(kind,"actual readback mismatch")
    return [raw[i:i+2] for i in range(0,32,2)]
normal=actual("normal","second")
sentinel=actual("sentinel","sentinel")
assert [i for i,(a,b) in enumerate(zip(normal,sentinel)) if a!=b]==[6]
def encode(grid):
    result=bytearray()
    for pair in grid:
        if pair==[-99.0,-99.0]:
            result.extend((0,0,0,255))
        else:
            rg=[int(x*2+128) for x in pair]
            assert all(x*2+128==v and 1<=v<=255 for x,v in zip(pair,rg))
            result.extend((*rg,0,255))
    return bytes(result)
n,s=encode(normal),encode(sentinel)
assert len(n)==len(s)==64
assert [i for i in range(16) if n[4*i:4*i+4]!=s[4*i:4*i+4]]==[6]
def rec(raw,grid):
    return {"actual_rg32f":grid,"rgba8_hex":raw.hex(),"rgba8_sha256":hashlib.sha256(raw).hexdigest()}
data={"scope":"AUTHORED_VULKAN_CPU_READBACK_GLES_UPLOAD_NOT_GPU_INTEROP",
      "normal":rec(n,normal),"sentinel":rec(s,sentinel),"changed_texels":[6],
      "encoding":"normal RG=2*value+128, B=0 A=255; sentinel(-99,-99) -> RG=0"}
(out/"bridge.json").write_text(json.dumps(data,indent=2)+"\n")
print(n.hex(),s.hex())
