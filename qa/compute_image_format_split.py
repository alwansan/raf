"""Narrow two-write image type split witness; CPU-only.
SPIRV-Cross HLSL50 loses concrete precision; glslang may merge two
different original formats. Restore the independently authored contract,
NOT a guessed runtime format. Only direct UniformConstant variables,
direct OpLoad, direct OpImageWrite, scalar 2D float storage images.
No array, alias, read, function argument or combined-image support.
Always run spirv-val independently. No guest execution here.
"""
import json,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode

WANTED={0:1,1:2}

def graph(data):
    h,ins=decode(data)
    def op(i):return i[0]&65535
    def collect(code,n):
        out={}
        for i in ins:
            if op(i)==code:
                require(len(i)>n and 0<i[n]<h[3] and i[n] not in out,"unique ID")
                out[i[n]]=i
        return out
    entry=[i for i in ins if op(i)==15]
    modes=[i for i in ins if op(i)==16 and len(i)>=3 and i[2]==17]
    require(len(entry)==1 and entry[0][1]==5 and len(modes)==1 and modes[0][1:]==[entry[0][2],17,2,2,1],"compute entry and local size")
    require(sum(op(i)==54 for i in ins)==1 and not any(op(i)==57 for i in ins),"single function")
    images=collect(25,1);floats=collect(22,1);ptrs=collect(32,1);variables=collect(59,2);loads=collect(61,2)
    require(1<=len(images)<=2,"one or two image types")
    for im in images.values():
        require(len(im)==9 and im[2] in floats and floats[im[2]][2:]==[32],"float32 image")
        require(im[3:8]==[1,0,0,0,2] and im[8] in (1,2),"concrete scalar 2D storage")
    dec={}
    for i in ins:
        if op(i)==71 and len(i)>=3 and i[2] in (33,34):
            key=(i[1],i[2]);require(len(i)==4 and key not in dec,"unique descriptor decoration")
            dec[key]=i[3]
    slots={}
    for v,i in variables.items():
        if i[3]!=0:continue
        require(len(i)==4 and i[1] in ptrs,"direct image variable")
        ptr=ptrs[i[1]]
        require(len(ptr)==4 and ptr[2]==0 and ptr[3] in images,"image pointer type")
        require(dec.get((v,34))==0 and dec.get((v,33)) in WANTED,"set0 binding")
        slot=dec[(v,33)]
        require(slot not in slots,"unique slot")
        slots[slot]={"var":v,"ptr":i[1],"image":ptr[3],"format":images[ptr[3]][8]}
    require(set(slots)==set(WANTED) and len(dec)==4,"descriptor census")
    require({r["image"] for r in slots.values()}==set(images),"no extra image types")
    for i in loads.values():
        if i[3] not in {r["var"] for r in slots.values()}:
            require(i[1] not in images,"unresolved image load")
            continue
        row=next(r for r in slots.values() if r["var"]==i[3])
        require(i[1]==row["image"] and "load" not in row,"direct single load")
        row["load"]=i[2]
    require(all("load" in r for r in slots.values()),"both image loads")
    written=[]
    for i in ins:
        if op(i)==99:
            require(len(i)==4,"plain image write")
            found=[slot for slot,row in slots.items() if row["load"]==i[1]]
            require(len(found)==1,"direct written image")
            written+=found
        elif 86<=op(i)<=98:raise ValueError("unsupported sample/read")
    require(written==[0,1],"ordered write census")
    # Reject image-pointer aliases, extra image type users and indirect
    # image-valued operations in this deliberately limited fixture.
    require(not any(op(i) in (27,28,29,65,66,67,70,83,124,169,245) and len(i)>1 and i[1] in set(images)|{r["ptr"] for r in slots.values()} for i in ins),"unsupported image indirection")
    return h,ins,slots

def admit(data,wanted):
    _,_,slots=graph(data)
    require({k:r["format"] for k,r in slots.items()}==wanted,"format contract mismatch")
    return slots

def split(raw):
    h,ins,slots=graph(raw)
    require(slots[0]["format"]==slots[1]["format"]==1,"expected real roundtrip format collapse")
    require(slots[0]["image"]==slots[1]["image"] and slots[0]["ptr"]==slots[1]["ptr"],"expected shared image and pointer type")
    oldtype=slots[0]["image"];oldptr=slots[0]["ptr"]
    v=slots[1]["var"];load=slots[1]["load"]
    newtype=h[3];newptr=h[3]+1
    nh=h[:];nh[3]+=2
    im=next(i for i in ins if (i[0]&65535)==25 and i[1]==oldtype)
    ptr=next(i for i in ins if (i[0]&65535)==32 and i[1]==oldptr)
    newim=im[:];newim[1]=newtype;newim[8]=2
    newpointer=ptr[:];newpointer[1]=newptr;newpointer[3]=newtype
    out=[];inserted=False;edits=0
    for i in ins:
        j=i[:];op=i[0]&65535
        if op==59 and i[2]==v:
            require(j[1]==oldptr and not inserted,"target variable anchor")
            out.extend((newim,newpointer));inserted=True;j[1]=newptr;edits+=1
        if op==61 and i[2]==load:
            require(j[1]==oldtype and j[3]==v,"target load anchor")
            j[1]=newtype;edits+=1
        out.append(j)
    require(inserted and edits==2,"exact split edits")
    candidate=encode(nh,out)
    restored=admit(candidate,WANTED)
    require(restored[0]==slots[0] and restored[1]=={**slots[1],"image":newtype,"ptr":newptr,"format":2},"only target descriptor type split")
    # Independently undo the two insertions and two operand changes.
    rh,ri=decode(candidate);rh[3]-=2;back=[];removed=0;reverted=0
    for i in ri:
        j=i[:];op=i[0]&65535
        if op in (25,32) and i[1] in (newtype,newptr):
            removed+=1;continue
        if op==59 and i[2]==v:
            require(i[1]==newptr,"inverse variable");j[1]=oldptr;reverted+=1
        if op==61 and i[2]==load:
            require(i[1]==newtype,"inverse load");j[1]=oldtype;reverted+=1
        back.append(j)
    require(removed==2 and reverted==2 and encode(rh,back)==raw,"exact binary inverse")
    return candidate,slots,restored

def main(root):
    direct=(root/"split-direct.spv").read_bytes();raw=(root/"split-raw.spv").read_bytes()
    ds=admit(direct,WANTED);require(ds[0]["image"]!=ds[1]["image"],"direct separate image types")
    candidate,rs,cs=split(raw)
    h,ins,_=graph(raw)
    oldtype=rs[0]["image"]
    # Global format edit to the shared type incorrectly changes BOTH images.
    naive=encode(h,[i[:8]+[2] if (i[0]&65535)==25 and i[1]==oldtype else i for i in ins])
    require({k:r["format"] for k,r in graph(naive)[2].items()}=={0:2,1:2},"naive conflict")
    rejected={}
    for label,data,wanted in (("raw_collapsed",raw,WANTED),("naive_global_format_edit",naive,WANTED),("swapped_contract",candidate,{0:2,1:1}),("truncated",candidate[:-1],WANTED)):
        try:admit(data,wanted)
        except ValueError as e:
            rejected[label]=str(e)
            print("SPLIT_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("unexpected admission "+label)
    (root/"split-candidate.spv").write_bytes(candidate)
    (root/"split-naive.spv").write_bytes(naive)
    row={"direct":ds,"raw":rs,"candidate":cs,"new_types":2,"changed_existing_operands":2,"inverse_exact":True,"rejected":rejected,"dispatches":0,"admission":False}
    (root/"split-receipt.json").write_text(json.dumps(row,indent=2)+"\n")
    print("SPLIT_RESULT "+json.dumps(row,sort_keys=True))
    print("SPLIT_PASS descriptors=2 new_types=2 changed_existing_operands=2 inverse_exact=true rejected=4 dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==2,"evidence directory")
    main(Path(sys.argv[1]))
