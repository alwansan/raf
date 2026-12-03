"""Authored dynamic CBV array extent/stride/access witness and guest oracle.
Scope: one known uint4[4] array, not arbitrary HLSL or original game ABI.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode
from compute_register_guest_dual import reflect,ROUTES
from pair_graph_gate import admit as pair_admit

PAIRS=[[0,8,0,13],[0,9,0,14]]

def rename(root):
    source=(root/"dyn-roundtrip-generated.hlsl").read_text()
    pat=r"(?m)(\bvoid[ \t]+)main([ \t]*\()"
    require(len(re.findall(pat,source))==1 and not re.search(r"\bvoid[ \t]+Kernel[ \t]*\(",source),"entry wrapper")
    result=re.sub(pat,r"\g<1>Kernel\g<2>",source)
    require(re.sub(r"(?m)(\bvoid[ \t]+)Kernel([ \t]*\()",r"\g<1>main\g<2>",result)==source,"entry inverse")
    (root/"dyn-roundtrip.hlsl").write_text(result)

def layout(data):
    h,ins=decode(data)
    def op(i):return i[0]&65535
    def by_id(codes,n):
        rows={}
        for i in ins:
            if op(i) in codes:
                require(len(i)>n and i[n] not in rows,"unique ID")
                rows[i[n]]=i
        return rows
    types=by_id({21,23,28,29,30,32},1)
    vars=by_id({59},2);const=by_id({43},2)
    dec={};member={}
    for i in ins:
        if op(i)==71 and len(i)>=3 and i[2] in (2,3,6,24,33,34):
            key=tuple(i[1:3]);require(key not in dec,"duplicate decoration");dec[key]=i[3:]
        if op(i)==72 and len(i)>=4 and i[3] in (24,35):
            key=tuple(i[1:4]);require(key not in member,"duplicate member decoration");member[key]=i[4:]
    def get(d,k):
        require(k in d,"required ID/deco "+str(k));return d[k]
    def shape(t):
        i=get(types,t)
        if op(i)==21:
            require(i[2:]==[32,0],"uint32");return "u32"
        if op(i)==23:
            require(len(i)==4 and shape(i[2])=="u32","uint vector")
            return "u32x"+str(i[3])
        raise ValueError("unexpected shape")
    def intconst(ident):
        i=get(const,ident)
        require(len(i)==4,"one-word constant")
        t=get(types,i[1]);require(op(t)==21 and t[2]==32,"32-bit index")
        return i[3]
    cb=[i for i in vars if dec.get((i,33))==[2] and dec.get((i,34))==[0]]
    require(len(cb)==1,"CBV slot")
    var=vars[cb[0]];require(var[3]==2,"Uniform storage")
    ptr=get(types,var[1]);require(op(ptr)==32 and len(ptr)==4 and ptr[2]==2,"Uniform pointer")
    st=get(types,ptr[3]);sid=st[1]
    require(op(st)==30 and len(st)==6 and dec.get((sid,2))==[],"four-member Block")
    require([get(member,(sid,j,35)) for j in range(4)]==[[0],[4],[8],[16]],"CBV offsets")
    require([shape(t) for t in st[2:5]]==["u32","u32","u32x2"],"header member types")
    arr=get(types,st[5])
    require(op(arr)==28 and len(arr)==4 and shape(arr[2])=="u32x4" and intconst(arr[3])==4,"uint4[4]")
    require(get(dec,(arr[1],6))==[16],"array stride")
    chains=[]
    for i in ins:
        if op(i) in (65,66) and len(i)>=5 and i[3]==cb[0]:
            path=i[4:]
            require(path[0] in const,"constant member")
            if intconst(path[0])==3:
                require(len(path) in (2,3) and path[1] not in const,"dynamic array index")
                if len(path)==3:require(intconst(path[2])==0,"x component")
                chains.append(i[2])
    require(len(chains)==1,"dynamic CBV access census")
    require(sum(op(i)==61 and len(i)>=4 and i[3] in chains for i in ins)==1,"live dynamic load")
    require(pair_admit(data,PAIRS)==PAIRS,"sampled pair graph")
    return {"member_offsets":[0,4,8,16],"array_length":4,"array_stride":16,"extent":80,"dynamic_loads":1,"pairs":PAIRS}

def structure(root):
    result={}
    for name in ("direct","roundtrip"):
        slots=reflect((root/f"dyn-{name}.spvasm").read_text())
        require(sorted(slots.values())==[2,7,8,9,11,13,14],"typed slots")
        result[name]=layout((root/f"dyn-{name}.spv").read_bytes())
        print("DYN_LAYOUT "+json.dumps({"variant":name,**result[name]},sort_keys=True))
    require(result["direct"]==result["roundtrip"],"layout parity")
    (root/"dynamic-layout.json").write_text(json.dumps(result,indent=2)+"\n")
    print("DYN_STRUCTURE_PASS variants=2 extent=80 stride=16 dynamic_loads=2")

def verify(path,backend):
    t=path.read_text()
    require(len(re.findall(r"^DYN_BACKEND device=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+$",t,re.M))==1,"backend")
    rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^DYN_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",t,re.M)]
    cases=re.findall(r"^DYN_CASE id=(\d+) route=(\w+) delta=(\d+) writes=(\d+)$",t,re.M)
    require(len(rows)==90 and len(cases)==15,"case census")
    all_values=[];baseline=None
    for i,route in enumerate(ROUTES):
        def ubo(k):
            return [13,10+100*k,0xa0000000+k,0xb0000000+k]+[x for j in range(4) for x in [31+17*j+200*k]+[0xc0000000+100*k+4*j+m for m in range(1,4)]]
        src=[ubo(0),ubo(1),[7+3*j for j in range(20)],[207+3*j for j in range(20)],[0xdead0000+j for j in range(20)],[0xdead0100+j for j in range(20)]]
        red=(16,80,144,208);green=tuple(v+16 for v in red)
        def sample(x,linear):return (9*x[0]+3*x[1]+3*x[2]+x[3])//16 if linear else x[0]
        a=sample(green if route=="texture1" else red,route!="sampler1")
        b=sample(red if route=="texture2" else green,route=="sampler2")
        cb=src[int(route=="cbv")]
        src[5 if route=="uav" else 4][:13]=[v+cb[1]+cb[4+4*(j%4)]+a+3*b for j,v in enumerate(src[3 if route=="srv" else 2][:13])]
        vals=[]
        for j,(label,expected) in enumerate(zip(("ubo0","ubo1","in0","in1","out0","out1"),src)):
            case,lab,bits=rows[6*i+j]
            require((case,lab)==(i,label) and len(bits)==160,"row shape")
            actual=[int(bits[k:k+8],16) for k in range(0,len(bits),8)]
            require(actual==expected,"raw oracle "+str(i)+" "+label);vals.extend(actual)
        if i==0:baseline=vals
        delta=sum(a!=b for a,b in zip(vals,baseline))
        require(delta==({"correct":0,"uav":26}.get(route,13)) and cases[i]==(str(i),route,str(delta),str(7+i)),"route summary")
        all_values.extend(vals)
    require(len(all_values)==1800 and t.count("DYN_PASS cases=15 dispatches=15 writes=21 wrong_delta=104 words=1800 restored_output_words=280")==1,"completion")
    return all_values

def runtime(root,backend):
    a=verify(root/"nsg-direct-runtime.txt",backend)
    b=verify(root/"nsg-roundtrip-runtime.txt",backend)
    require(a==b,"direct roundtrip raw parity")
    print("DYN_VALIDATE_PASS dispatches=30 words=3600 direct_roundtrip=1800 dynamic_indices=4 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="rename":rename(root)
    elif sys.argv[1]=="structure":structure(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
