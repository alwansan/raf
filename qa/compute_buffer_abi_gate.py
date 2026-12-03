"""Authored dual-pair buffer ABI witness, independent of debug names.
Narrow contract: unsigned 32-bit scalars/vectors, one scalar CBV,
one read-only and one writable scalar runtime-array buffer. No arbitrary ABI
or access-chain semantics claim. Run spirv-val on real modules first.
"""
import json,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from pair_graph_gate import admit as pair_admit

EXPECTED={
    "2":{"storage":"Uniform","block":True,"members":[{"offset":0,"type":"u32"},{"offset":4,"type":"u32"},{"offset":8,"type":"u32x2"}],"readonly":False},
    "7":{"storage":"StorageBuffer","block":True,"members":[{"offset":0,"type":"runtime_u32","stride":4}],"readonly":True},
    "11":{"storage":"StorageBuffer","block":True,"members":[{"offset":0,"type":"runtime_u32","stride":4}],"readonly":False},
}
PAIRS=[[0,8,0,13],[0,9,0,14]]

def inspect(data):
    h,ins=decode(data)
    def op(i):return i[0]&65535
    def collect(codes,index):
        out={}
        for i in ins:
            if op(i) not in codes:continue
            require(len(i)>index and 0<i[index]<h[3] and i[index] not in out,"unique bounded ID")
            out[i[index]]=i
        return out
    types=collect({21,23,29,30,32},1)
    vars=collect({59},2)
    dec={};member={}
    for i in ins:
        if op(i)==71 and len(i)>=3 and i[2] in (2,3,6,24,33,34):
            key=(i[1],i[2]);require(key not in dec,"unique decoration")
            dec[key]=i[3:]
        if op(i)==72 and len(i)>=4 and i[3] in (24,35):
            key=(i[1],i[2],i[3]);require(key not in member,"unique member decoration")
            member[key]=i[4:]
    def get(seq,k,desc):
        require(k in seq,desc)
        return seq[k]
    def one(seq,k,desc):
        value=get(seq,k,desc)
        require(len(value)==1,desc)
        return value[0]
    def shape(t):
        i=get(types,t,"known scalar/vector type")
        if op(i)==21:
            require(i[2:]==[32,0],"unsigned 32-bit")
            return "u32"
        if op(i)==23:
            require(len(i)==4 and shape(i[2])=="u32" and 2<=i[3]<=4,"unsigned vector")
            return "u32x"+str(i[3])
        raise ValueError("unsupported member type")
    result={};locations={}
    for ident,v in vars.items():
        require(len(v)>=4,"variable")
        if v[3] not in (2,12):continue
        slot=one(dec,(ident,33),"buffer binding")
        require(one(dec,(ident,34),"buffer set")==0 and str(slot) not in result,"unique set0 buffer")
        p=get(types,v[1],"buffer pointer")
        require(op(p)==32 and len(p)==4 and p[2]==v[3],"pointer storage")
        st=get(types,p[3],"buffer struct")
        require(op(st)==30 and len(st)>=3 and dec.get((st[1],2))==[] and (st[1],3) not in dec,"Block struct")
        members=[]
        for n,t in enumerate(st[2:]):
            member_type=get(types,t,"known member")
            offset=one(member,(st[1],n,35),"member offset")
            row={"offset":offset}
            if op(member_type)==29:
                require(len(member_type)==3 and shape(member_type[2])=="u32","runtime unsigned scalar")
                row.update(type="runtime_u32",stride=one(dec,(t,6),"array stride"))
            else:row["type"]=shape(t)
            members.append(row)
        # Only the authored single-member readonly storage block is supported.
        ro=any((i,24) in dec for i in (ident,st[1])) or any((st[1],n,24) in member for n in range(len(members)))
        result[str(slot)]={"storage":"Uniform" if v[3]==2 else "StorageBuffer","block":True,"members":members,"readonly":ro}
        locations[str(slot)]={"struct":st[1],"members":st[2:],"var":ident}
    return result,locations

def admit(data):
    layout,_=inspect(data)
    require(layout==EXPECTED,"buffer ABI mismatch")
    require(pair_admit(data,PAIRS)==PAIRS,"independent sampled-image pair graph")
    return layout

def controls(root):
    accepted={}
    for stem in ("dual-a","dual-b","rt-a","rt-b"):
        layout=admit((root/(stem+".spv")).read_bytes())
        accepted[stem]=layout
        print("ABI_ACCEPT "+json.dumps({"module":stem,"layout":layout},sort_keys=True))
    base=(root/"rt-b.spv").read_bytes()
    _,loc=inspect(base)
    h,ins=decode(base)
    def replace(pred,change):
        out=[];n=0
        for i in ins:
            if pred(i):
                j=change(i[:]);n+=1
                if j is not None:out.append(j)
            else:out.append(i)
        require(n==1,"mutation anchor")
        return encode(h,out)
    cb=loc["2"]["struct"];array=loc["7"]["members"][0]
    bad=[
        ("cbv_offset",replace(lambda i:(i[0]&65535)==72 and i[1:4]==[cb,1,35],lambda i:i[:4]+[12])),
        ("array_stride",replace(lambda i:(i[0]&65535)==71 and i[1:3]==[array,6],lambda i:i[:3]+[8])),
        ("missing_offset",replace(lambda i:(i[0]&65535)==72 and i[1:4]==[cb,2,35],lambda i:None)),
        ("buffer_binding",replace(lambda i:(i[0]&65535)==71 and i[1:3]==[loc["11"]["var"],33],lambda i:i[:3]+[12])),
        ("buffer_set",replace(lambda i:(i[0]&65535)==71 and i[1:3]==[loc["7"]["var"],34],lambda i:i[:3]+[1])),
        ("truncated",base[:-1]),
    ]
    rejected={}
    for label,data in bad:
        try:admit(data)
        except ValueError as e:
            rejected[label]=str(e)
            print("ABI_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("admitted invalid ABI "+label)
    require(len(rejected)==6,"control count")
    (root/"abi-receipt.json").write_text(json.dumps({"accepted":accepted,"rejected":rejected,"guest":False,"admission":False},indent=2)+"\n")
    print("ABI_PASS variants=4 buffer_layouts=12 members=20 rejected=6 dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==2,"evidence directory")
    controls(Path(sys.argv[1]))
