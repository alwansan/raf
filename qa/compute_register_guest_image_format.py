"""Authored concrete RGBA16F/RGBA32F storage-image format witness.
First write pass alone is roundtripped through HLSL50.
Never dispatch a mismatched or unknown-format image module.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode

FORMATS={"32":1,"16":2}

def inspect(data,stage):
    h,ins=decode(data)
    def op(i):return i[0]&65535
    def collect(code,n):
        d={}
        for i in ins:
            if op(i)==code:
                require(len(i)>n and 0<i[n]<h[3] and i[n] not in d,"unique bounded ID")
                d[i[n]]=i
        return d
    entries=[i for i in ins if op(i)==15]
    require(len(entries)==1 and len(entries[0])>=4 and entries[0][1]==5,"one compute entry")
    modes=[i for i in ins if op(i)==16 and len(i)>=3 and i[2]==17]
    require(len(modes)==1 and modes[0][1:]==[entries[0][2],17,2,2,1],"local size")
    require(sum(op(i)==54 for i in ins)==1 and not any(op(i)==57 for i in ins),"single function")
    floats=collect(22,1);images=collect(25,1);ptrs=collect(32,1);variables=collect(59,2);loads=collect(61,2)
    require(len(images)==1,"one concrete image type")
    type_id,im=next(iter(images.items()))
    require(len(im)==9 and im[2] in floats and floats[im[2]][2:]==[32],"float32 sampled scalar")
    require(im[3:8]==[1,0,0,0,2],"non-depth non-array non-MS storage image2D")
    require(im[8] in (1,2),"unsupported or unknown image format")
    dec={}
    for i in ins:
        if op(i)==71 and len(i)>=3 and i[2] in (33,34):
            key=(i[1],i[2]);require(len(i)==4 and key not in dec,"unique descriptor decoration")
            dec[key]=i[3]
    slots={}
    for ident,v in variables.items():
        if v[3]!=0:continue
        require(v[1] in ptrs and ptrs[v[1]][2:]==[0,type_id],"direct image pointer")
        require(dec.get((ident,34))==0 and (ident,33) in dec,"set0 image binding")
        slots[ident]=dec[(ident,33)]
    expected=[0] if stage=="first" else [0,1]
    require(sorted(slots.values())==expected and len(dec)==2*len(expected),"exact descriptor slots")
    def slot(ident):
        require(ident in loads and len(loads[ident])>=4,"direct image load")
        load=loads[ident]
        require(load[1]==type_id and load[3] in slots,"image load pointer/type")
        return slots[load[3]]
    reads=[];writes=[]
    for i in ins:
        if op(i)==98:
            require(len(i)>=5,"image read");reads.append(slot(i[3]))
        elif op(i)==99:
            require(len(i)>=4,"image write");writes.append(slot(i[1]))
        elif 86<=op(i)<=97:raise ValueError("unsupported sampling opcode")
    require(reads==([] if stage=="first" else [0]) and writes==([0] if stage=="first" else [1]),"exact image read/write graph")
    return {"format":im[8],"image_type_id":type_id,"shape":"2d_float32_scalar_storage","slots":expected,"reads":reads,"writes":writes,"local_size":[2,2,1]}

def admit(data,stage,width):
    row=inspect(data,stage)
    require(row["format"]==FORMATS[width],"shader format differs from host VkFormat")
    return row

def derive(root):
    result={}
    for width in ("32","16"):
        direct=(root/f"first{width}-direct.spv").read_bytes()
        second=(root/f"second{width}-direct.spv").read_bytes()
        raw=(root/f"first{width}-raw.spv").read_bytes()
        a=admit(direct,"first",width);admit(second,"second",width)
        b=inspect(raw,"first")
        require({k:v for k,v in a.items() if k not in ("format","image_type_id")}=={k:v for k,v in b.items() if k not in ("format","image_type_id")},"shape/access graph parity")
        h,ins=decode(raw)
        changed=[]
        for i in ins:
            if (i[0]&65535)==25 and i[1]==b["image_type_id"]:
                require(i[8]==b["format"],"format anchor")
                changed.append(i[:8]+[FORMATS[width]])
            else:changed.append(i)
        require(sum(x!=y for x,y in zip(ins,changed))==int(b["format"]!=FORMATS[width]),"format-only correction")
        restored=encode(h,changed)
        h2,i2=decode(restored)
        inverse=[i[:8]+[b["format"]] if (i[0]&65535)==25 and i[1]==b["image_type_id"] else i for i in i2]
        require(h2==h and encode(h2,inverse)==raw,"exact inverse")
        admit(restored,"first",width)
        drift=b["format"]!=FORMATS[width]
        if drift:
            try:admit(raw,"first",width)
            except ValueError as e:require(str(e)=="shader format differs from host VkFormat","raw reject reason")
            else:raise ValueError("mismatched raw admitted")
        (root/f"first{width}-restored.spv").write_bytes(restored)
        result[width]={"direct":a,"raw":b,"restored":admit(restored,"first",width),"format_operand_changes":int(drift),"mismatched_raw_rejected":drift}
        print("FMT_DERIVE "+json.dumps({"width":width,**result[width]},sort_keys=True))
    rejected=[]
    for stage in ("first","second"):
        for width in ("32","16"):
            opposite="16" if width=="32" else "32"
            data=(root/f"{stage}{width}-direct.spv").read_bytes()
            try:admit(data,stage,opposite)
            except ValueError as e:
                require(str(e)=="shader format differs from host VkFormat","calibrated rejection")
                rejected.append(stage+width)
                print("FMT_REJECT "+json.dumps({"module":stage+width,"wrong_host":opposite,"reason":str(e),"dispatch":False},sort_keys=True))
            else:raise ValueError("mismatch admitted")
    require(len(rejected)==4,"four format mismatches rejected")
    (root/"image-format-receipt.json").write_text(json.dumps({"variants":result,"negative_controls":rejected,"raw_mismatches_dispatched":0,"admission":False},indent=2)+"\n")
    print("FMT_STRUCTURE_PASS widths=2 negative_controls=4 raw_mismatches_dispatched=0 format_changes="+str(sum(x["format_operand_changes"] for x in result.values())))

def expected(stage):
    def authored(x,y):return (x+4*y,2*x-y,3*y+x,1+x-y)
    out=[]
    for y in range(4):
        for x in range(4):
            if stage==0:v=authored(x,y)
            else:
                a=authored((y+1)&3,3-x)
                v=(a[2]+1,a[0]-a[1],a[3]*2,a[1]-2)
                if stage==2 and (x,y)==(2,1):v=(-99,)*4
            out.extend(v)
    return out

def check(path,backend):
    t=path.read_text()
    require(len(re.findall(r"^COMPUTE_DEVICE name=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+ queue=\d+$",t,re.M))==1,"backend")
    rows=re.findall(r"^FMT_ROW format=(rgba(?:32|16)f) stage=(\d+) bytes=([0-9a-f]+)$",t,re.M)
    require(len(rows)==6,"both concrete formats and three stages required")
    for n,(fmt,stage,bits) in enumerate(rows):
        width="32" if n<3 else "16"
        require(fmt=="rgba"+width+"f" and int(stage)==n%3,"row identity")
        values=expected(n%3)
        raw=bytes.fromhex(bits);code="f" if width=="32" else "e"
        require(len(raw)==64*(4 if width=="32" else 2),"row size")
        actual=struct.unpack("<"+code*64,raw)
        require(actual==tuple(values),"raw numeric oracle")
        for idx,v in enumerate(values):
            nbytes=4 if width=="32" else 2
            got=raw[idx*nbytes:(idx+1)*nbytes]
            want=struct.pack("<"+code,v)
            require(got==want or (v==0 and got==struct.pack("<"+code,-0.0)),"raw IEEE bits")
    for width in ("32","16"):
        require(t.count(f"COMPUTE_FORMAT_PASS format=rgba{width}f first_pixels=16 second_pixels=16 control_pixels=16 sentinel=1")==1,"format PASS")
    require(t.count("COMPUTE_PROBE_COMPLETE mandatory_rgba32f=true optional_rgba16f_reported=true")==1,"complete")
    return rows

def runtime(root,backend):
    a=check(root/"fmt-direct-runtime.txt",backend)
    b=check(root/"fmt-restored-runtime.txt",backend)
    require(a==b,"exact direct/restored image bytes")
    print("FMT_RUNTIME_PASS variants=2 formats=2 dispatches=12 raw_rows=12 scalar_values=768 direct_restored_equal=384 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
