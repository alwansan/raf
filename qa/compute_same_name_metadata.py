#!/usr/bin/env python3
"""Change only resource OpName records, retaining all executable SPIR-V words."""
import struct
import sys
from pathlib import Path
from compute_entry_validate import require

NAMES=("Source","OutputA","OutputB")
RENAME=dict(zip(NAMES,("OutputA","OutputB","Source")))

def decode(data):
    require(len(data)>=20 and len(data)%4==0,"SPIR-V length")
    w=list(struct.unpack("<"+"I"*(len(data)//4),data))
    require(w[0]==0x07230203,"SPIR-V magic")
    out=[];i=5
    while i<len(w):
        n=w[i]>>16
        require(n>0 and i+n<=len(w),"instruction length")
        out.append(w[i:i+n]);i+=n
    return w[:5],out

def name(ins):
    if ins[0]&65535!=5:return None
    raw=struct.pack("<"+"I"*(len(ins)-2),*ins[2:])
    p=raw.index(b"\0")
    require(not any(raw[p:]),"name padding")
    return raw[:p].decode("utf-8")

def encode(header,ins):
    w=header+[x for i in ins for x in i]
    return struct.pack("<"+"I"*len(w),*w)

def rewrite(data,variant):
    header,ins=decode(data)
    resources=[(i[1],name(i)) for i in ins if name(i) in NAMES]
    require(len(resources)==3 and set(n for _,n in resources)==set(NAMES) and len(set(i for i,_ in resources))==3,"resource name identity")
    byid=dict(resources)
    result=[]
    for i in ins:
        n=name(i)
        if n not in NAMES:
            result.append(i);continue
        if variant=="stripped":continue
        if variant=="renamed":
            raw=RENAME[n].encode()+b"\0"
            raw+=b"\0"*((-len(raw))%4)
            words=list(struct.unpack("<"+"I"*(len(raw)//4),raw))
            result.append([((2+len(words))<<16)|5,i[1],*words])
        else:raise ValueError("variant")
    out=encode(header,result)
    h2,i2=decode(out)
    def canonical(seq):
        return [x for x in seq if not (x[0]&65535==5 and x[1] in byid)]
    require(header==h2 and canonical(ins)==canonical(i2),"non-resource-name words changed")
    expected={} if variant=="stripped" else {i:RENAME[n] for i,n in resources}
    require({x[1]:name(x) for x in i2 if x[0]&65535==5 and x[1] in byid}==expected,"actual resource names")
    # Binding decorations are still attached to the exact same IDs.
    for i,n in resources:
        binding={"Source":0,"OutputA":1,"OutputB":3}[n]
        require(sum(x[0]&65535==71 and x[1:]==[i,33,binding] for x in i2)==1,"numeric binding")
        require(sum(x[0]&65535==71 and x[1:]==[i,34,0] for x in i2)==1,"numeric descriptor set")
    require(out!=data,"variant bytes must differ")
    return out

def main(p):
    for module in ("a","b"):
        original=(p/f"module_{module}_axis.spv").read_bytes()
        for variant in ("stripped","renamed"):
            out=rewrite(original,variant)
            (p/f"module_{module}_{variant}.spv").write_bytes(out)
            print(f"MSF_METADATA_PASS module={module} variant={variant} resource_names={0 if variant=='stripped' else 3} non_resource_name_words_identical=true entry_unchanged=true")
if __name__=="__main__":
    main(Path(sys.argv[1]))
