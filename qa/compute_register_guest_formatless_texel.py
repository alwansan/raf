"""Actual compiler-produced formatless storage texel buffer witness.
Two known float4 writes, no read, indirect image operations or original data.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
WANTED={0:1,1:2}

def graph(data, expected_depth=0, expected_write_mask=None):
    require(expected_write_mask is None or (type(expected_write_mask) is int and expected_write_mask==0),"explicit write mask policy")
    require(expected_depth in (0,2),"explicit depth policy")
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
        require(im[3:8]==[5,expected_depth,0,0,2] and im[8] in (0,1,2),"scalar storage texel buffer")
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
            require((len(i)==4 if expected_write_mask is None else len(i)==5 and i[4]==0),"plain image write")
            found=[slot for slot,row in slots.items() if row["load"]==i[1]]
            require(len(found)==1,"direct written image")
            written+=found
        elif 86<=op(i)<=98:raise ValueError("unsupported sample/read")
    require(written==[0,1],"ordered write census")
    # Reject image-pointer aliases, extra image type users and indirect
    # image-valued operations in this deliberately limited fixture.
    require(not any(op(i) in (27,28,29,65,66,67,70,83,124,169,245) and len(i)>1 and i[1] in set(images)|{r["ptr"] for r in slots.values()} for i in ins),"unsupported image indirection")
    return h,ins,slots

def admit(data,wanted,expected_depth=0,expected_write_mask=None):
    _,_,slots=graph(data,expected_depth=expected_depth,expected_write_mask=expected_write_mask)
    require({k:r["format"] for k,r in slots.items()}==wanted,"format contract mismatch")
    return slots


def caps(data):
    h,ins=decode(data)
    c=[i[1] for i in ins if (i[0]&65535)==17]
    require(len(c)==len(set(c)),"unique capabilities")
    return h,ins,c

def structure(root):
    a=(root/"tex-direct.spv").read_bytes()
    b=(root/"tex-raw.spv").read_bytes()
    c=(root/"tex-flag.spv").read_bytes()
    direct=admit(a,WANTED)
    raw=admit(b,{0:1,1:1})
    candidate=admit(c,{0:0,1:0})
    require(raw[0]["image"]==raw[1]["image"] and candidate[0]["image"]==candidate[1]["image"],"shared typed buffer")
    bh,bi,bc=caps(b);ch,ci,cc=caps(c)
    require(55 not in cc and 56 not in bc and set(cc)==set(bc)|{56},"write-only capability difference")
    tid=candidate[0]["image"]
    require(raw[0]["image"]==tid and raw=={k:{**v,"format":1} for k,v in candidate.items()},"same variable/load/type graph")
    out=[];changed=0;removed=0
    for i in ci:
        op=i[0]&65535
        if op==17 and i[1]==56:
            removed+=1;continue
        if op==25 and i[1]==tid:
            require(i[8]==0,"flag format")
            out.append(i[:8]+[1]);changed+=1
        else:out.append(i)
    require(ch==bh and removed==changed==1 and encode(ch,out)==b,"exact non-format/non-capability binary parity")
    rejected=[]
    for label,data,wanted in (("raw_concrete_mismatch",b,WANTED),("wrong_formatless_host_contract",c,WANTED),("truncated",c[:-1],{0:0,1:0})):
        try:admit(data,wanted)
        except ValueError as e:
            rejected.append(label);print("TEX_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("unexpected acceptance "+label)
    # Calibrate missing capability negative; generic validation must reject.
    (root/"tex-no-cap.spv").write_bytes(encode(ch,[i for i in ci if not ((i[0]&65535)==17 and i[1]==56)]))
    row={"direct":direct,"raw":raw,"flag":candidate,"raw_capabilities":bc,"flag_capabilities":cc,"exact_inverse":True,"negative_controls":rejected,"admission":False}
    (root/"tex-structure.json").write_text(json.dumps(row,indent=2)+"\n")
    print("TEX_STRUCTURE_PASS descriptors=2 dim_buffer=2 compiler_flag=true write_capability=1 read_capability=0 inverse_exact=true rejected=3")

def check(path,backend,flag):
    t=path.read_text()
    name="llvmpipe" if backend=="lavapipe" else "SwiftShader Device"
    require(len(re.findall(r"^TEX_DEVICE name=.*"+name+r".* api=\d+\.\d+\.\d+ queue=\d+$",t,re.M))==1,"actual backend")
    formats=re.findall(r"^TEX_FORMAT slot=(\d+) storage=([01]) write_without_format=([01])$",t,re.M)
    require(len(formats)==2 and [x[:2] for x in formats]==[("0","1"),("1","1")],"actual storage texel support")
    if flag:require(all(x[2]=="1" for x in formats),"per-format write support")
    require(t.count(f"TEX_ENABLE read_without_format=0 write_without_format={int(flag)} required_write={int(flag)}")==1,"feature enablement")
    rows=[[int(i),fmt,bits] for i,fmt,bits in re.findall(r"^TEX_ROW slot=(\d+) format=(\w+) bytes=([0-9a-f]+)$",t,re.M)]
    require(len(rows)==2,"raw row census")
    for i,(slot,fmt,bits) in enumerate(rows):
        require(slot==i and fmt==("rgba32f","rgba16f")[i],"row identity")
        values=[]
        for y in range(4):
            for x in range(4):
                values.extend((x+4*y,2*x-y,3*y+x,1+x-y) if i==0 else (2*x+4*y,x-y,2*y+x,1+2*x-y))
        code="f" if i==0 else "e";n=4 if i==0 else 2
        raw=bytes.fromhex(bits)
        require(len(raw)==64*n and struct.unpack("<"+code*64,raw)==tuple(values),"numeric oracle")
        for j,val in enumerate(values):
            got=raw[j*n:(j+1)*n]
            require(got==struct.pack("<"+code,val) or (val==0 and got==struct.pack("<"+code,-0.0)),"IEEE bits")
    require(t.count("TEX_PASS dispatches=1 texels=32 scalar_values=128 guard_bytes=256")==1,"completion")
    return rows,formats

def runtime(root,backend):
    a,fa=check(root/"tex-direct-runtime.txt",backend,False)
    b,fb=check(root/"tex-flag-runtime.txt",backend,True)
    ref=json.loads(Path("qa/evidence/compute_register_guest_formatless_write_47205830191.json").read_text())["actual_direct_rows"]
    require(a==b==ref and fa==fb,"exact historical image and current texel bytes")
    deny=(root/"tex-denied.txt").read_text()
    require(deny.count("TEX_POLICY_REJECT reason=deliberate_feature_denial dispatches=0 device_created=0")==1 and "TEX_ENABLE" not in deny and "TEX_ROW" not in deny,"pre-device denial")
    (root/"tex-runtime-receipt.json").write_text(json.dumps({"backend":backend,"rows":a,"format_features":fa,"dispatches":2,"scalar_values":256,"guard_bytes":512,"denied_dispatches":0,"admission":False},indent=2)+"\n")
    print("TEX_VALIDATE_PASS dispatches=2 scalar_values=256 historical_equal=256 guard_bytes=512 denied_dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    if sys.argv[1]=="structure":structure(Path(sys.argv[2]))
    elif sys.argv[1]=="runtime":runtime(Path(sys.argv[2]),sys.argv[3])
    else:raise ValueError("mode")
