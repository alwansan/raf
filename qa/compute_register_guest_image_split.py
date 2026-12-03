"""Verify the pinned mixed image split on an independently matched host.
Only the valid direct/candidate modules are executed; never raw/naive.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_image_format_split import admit,WANTED

def check(path,backend):
    t=path.read_text()
    name="llvmpipe" if backend=="lavapipe" else "SwiftShader Device"
    require(len(re.findall(r"^MIX_DEVICE name=.*"+name+r".* api=\d+\.\d+\.\d+ queue=\d+$",t,re.M))==1,"actual backend")
    feat=re.findall(r"^MIX_FEATURES read_without_format=([01]) write_without_format=([01]) extended_formats=([01])$",t,re.M)
    require(len(feat)==1,"feature observation")
    require(re.findall(r"^MIX_FORMAT slot=(\d+) format=(\w+) storage=(\d+) image_query=(-?\d+)$",t,re.M)==[("0","rgba32f","1","0"),("1","rgba16f","1","0")],"concrete format support")
    rows=re.findall(r"^MIX_ROW slot=(\d+) format=(\w+) bytes=([0-9a-f]+)$",t,re.M)
    require(len(rows)==2,"raw row census")
    for i,(slot,fmt,bits) in enumerate(rows):
        require(slot==str(i) and fmt==("rgba32f","rgba16f")[i],"row identity")
        values=[]
        for y in range(4):
            for x in range(4):
                values.extend((x+4*y,2*x-y,3*y+x,1+x-y) if i==0 else (2*x+4*y,x-y,2*y+x,1+2*x-y))
        code="f" if i==0 else "e";width=4 if i==0 else 2
        raw=bytes.fromhex(bits)
        require(len(raw)==64*width and struct.unpack("<"+code*64,raw)==tuple(values),"independent numeric oracle")
        for n,want in enumerate(values):
            got=raw[n*width:(n+1)*width]
            require(got==struct.pack("<"+code,want) or (want==0 and got==struct.pack("<"+code,-0.0)),"IEEE bit oracle")
    require(t.count("MIX_PASS dispatches=1 images=2 pixels=32 scalar_values=128 guard_bytes=128")==1,"guest completion")
    return rows,feat[0]

def runtime(root,backend):
    for variant in ("direct","candidate"):
        admit((root/f"split-{variant}.spv").read_bytes(),WANTED)
    a,fa=check(root/"mix-direct-runtime.txt",backend)
    b,fb=check(root/"mix-candidate-runtime.txt",backend)
    require(a==b and fa==fb,"exact direct/candidate raw bytes")
    (root/"mixed-runtime-receipt.json").write_text(json.dumps({"backend":backend,"rows":a,"feature_bits":{"read_without_format":int(fa[0]),"write_without_format":int(fa[1]),"extended_formats":int(fa[2])},"dispatches":2,"scalar_values":256,"guard_bytes":256,"admission":False},indent=2)+"\n")
    print("MIX_VALIDATE_PASS dispatches=2 images=4 scalar_values=256 parity=128 guard_bytes=256 raw_mismatches_dispatched=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3 and sys.argv[2] in ("lavapipe","swiftshader"),"arguments")
    runtime(Path(sys.argv[1]),sys.argv[2])
