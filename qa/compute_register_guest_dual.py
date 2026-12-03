"""Two actual HLSL source variants; verify typed slots and sampled-image pairs.
The authored sampler naming convention is not a claim about Unity internals."""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_namespace_validate import parse_declarations
from compute_same_name_metadata import decode,name

RENAMES={"InputSampler":"samplerInputTexture","OtherSampler":"samplerOtherTexture"}
SLOTS={2:"CBV",7:"SRV_buffer",8:"texture1",9:"texture2",11:"UAV",13:"sampler1",14:"sampler2"}

def sources(root):
    a=Path("qa/compute_register_guest_dual.hlsl").read_text()
    counts={k:0 for k in RENAMES}
    def rename(m):
        k=m.group();counts[k]+=1;return RENAMES[k]
    b=re.sub(r"\b(?:InputSampler|OtherSampler)\b",rename,a)
    require(counts=={"InputSampler":2,"OtherSampler":2},"sampler token census")
    inverse={v:k for k,v in RENAMES.items()}
    require(re.sub(r"\b(?:samplerInputTexture|samplerOtherTexture)\b",lambda m:inverse[m.group()],b)==a,"source inverse")
    (root/"dual-a.hlsl").write_text(a)
    (root/"dual-b.hlsl").write_text(b)
    print("NS2_SOURCE_PASS changed_tokens=4 inverse_exact=true")

def reflect(text):
    d=parse_declarations(text)
    entries=re.findall(r'OpEntryPoint GLCompute (%\d+) "Kernel"',text)
    require(len(entries)==1 and text.count("OpEntryPoint ")==1,"entry")
    require(re.findall(r"OpExecutionMode "+re.escape(entries[0])+r" LocalSize (\d+) (\d+) (\d+)",text)==[("4","1","1")],"local size")
    bindings=re.findall(r"(?m)^[ \t]*OpDecorate (%\d+) Binding (\d+)[ \t]*$",text)
    sets=re.findall(r"(?m)^[ \t]*OpDecorate (%\d+) DescriptorSet (\d+)[ \t]*$",text)
    require(len(bindings)==len(sets)==7 and len({i for i,_ in bindings})==7 and {int(b) for _,b in bindings}==set(SLOTS),"seven distinct slots")
    require(sorted(sets)==sorted((i,"0") for i,_ in bindings),"set zero")
    byid={i:int(b) for i,b in bindings}
    for i,b in byid.items():
        op,args=d[i];require(op=="OpVariable","descriptor variable")
        ptr,storage=args[:2];op,args=d[ptr]
        require(op=="OpTypePointer" and args[0]==storage,"pointer storage")
        target=args[1];op,args=d[target]
        if b in (8,9):require(storage=="UniformConstant" and op=="OpTypeImage" and args[1]=="2D" and args[5]=="1","sampled image")
        elif b in (13,14):require(storage=="UniformConstant" and op=="OpTypeSampler","separate sampler")
        else:
            require(op=="OpTypeStruct" and storage==("Uniform" if b==2 else "StorageBuffer"),"buffer storage")
            require(re.search(r"(?m)^[ \t]*OpDecorate "+re.escape(target)+r" Block[ \t]*$",text) is not None,"block")
            ro=re.search(r"(?m)^[ \t]*OpMemberDecorate "+re.escape(target)+r" \d+ NonWritable[ \t]*$",text) is not None
            require(ro==(b==7),"buffer write class")
    pairs=[]
    for _,(op,args) in d.items():
        if op!="OpSampledImage":continue
        loads=[]
        for ident in args[1:3]:
            opcode,operands=d[ident];require(opcode=="OpLoad" and len(operands)>=2,"descriptor load")
            loads.append(byid[operands[1]])
        pairs.append(tuple(loads))
    require(sorted(pairs)==[(8,13),(9,14)] and text.count("OpImageSampleExplicitLod ")==2,"actual sampled-image pair graph")
    return byid

def structure(root):
    ra=reflect((root/"dual-a.spvasm").read_text())
    rb=reflect((root/"dual-b.spvasm").read_text())
    require(ra==rb,"descriptor IDs")
    ids={int(i[1:]):b for i,b in ra.items() if b in (13,14)}
    results=[]
    for variant in ("a","b"):
        h,ins=decode((root/f"dual-{variant}.spv").read_bytes())
        names={i[1]:name(i) for i in ins if i[0]&65535==5 and i[1] in ids}
        want={13:"InputSampler",14:"OtherSampler"}
        if variant=="b":want={k:RENAMES[v] for k,v in want.items()}
        require({ids[i]:v for i,v in names.items()}==want,"sampler names")
        results.append((h,[i for i in ins if not(i[0]&65535==5 and i[1] in ids)]))
    require(results[0]==results[1],"non-sampler-name compiled words")
    require((root/"dual-a.spv").read_bytes()!=(root/"dual-b.spv").read_bytes(),"distinct binaries")
    print("NS2_STRUCTURE_PASS descriptors=7 sample_pairs=2 source_variants=2 non_sampler_name_words_equal=true")

ROUTES=("correct","cbv","correct","srv","correct","texture1","correct","uav","correct","sampler1","correct","texture2","correct","sampler2","correct")
def verify(path,backend):
    t=path.read_text()
    require(len(re.findall(r"^NS2_BACKEND device=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+$",t,re.M))==1,"actual backend")
    cases=re.findall(r"^NS2_CASE id=(\d+) route=(\w+) delta=(\d+) writes=(\d+)$",t,re.M)
    rows=re.findall(r"^NS2_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",t,re.M)
    require(len(cases)==15 and len(rows)==90,"case census")
    actual=[];baseline=None
    for i,route in enumerate(ROUTES):
        inp0=[7+3*j for j in range(20)];inp1=[207+3*j for j in range(20)]
        out0=[0xdead0000+j for j in range(20)];out1=[0xdead0100+j for j in range(20)]
        target=out1 if route=="uav" else out0
        source=inp1 if route=="srv" else inp0
        # Independent weighted bilinear/nearest oracle, exactly at (0.25,0.25).
        red=(16,80,144,208);green=tuple(v+16 for v in red)
        def sample(tex,linear):return (9*tex[0]+3*tex[1]+3*tex[2]+tex[3])//16 if linear else tex[0]
        s1=sample(green if route=="texture1" else red,route!="sampler1")
        s2=sample(red if route=="texture2" else green,route=="sampler2")
        target[:13]=[x+(110 if route=="cbv" else 10)+s1+3*s2 for x in source[:13]]
        want=[[13,10,0xa0000000,0xb0000000],[13,110,0xa0000001,0xb0000001],inp0,inp1,out0,out1]
        vals=[]
        for j,(label,expected) in enumerate(zip(("ubo0","ubo1","in0","in1","out0","out1"),want)):
            case,observed,bits=rows[6*i+j]
            require((case,observed)==(str(i),label) and len(bits)==8*len(expected),"row identity")
            v=[int(bits[k:k+8],16) for k in range(0,len(bits),8)]
            require(v==expected,"raw words "+str(i)+" "+label)
            vals.extend(v)
        if i==0:baseline=vals
        delta=sum(a!=b for a,b in zip(vals,baseline))
        require(delta==({"correct":0,"uav":26}.get(route,13)),"wrong route distinction")
        require(cases[i]==(str(i),route,str(delta),str(7+i)),"case summary")
        actual.extend(vals)
    require(t.count("NS2_PASS cases=15 dispatches=15 writes=21 wrong_delta=104 words=1320 restored_output_words=280")==1,"completion")
    return actual

def runtime(root,backend):
    a,b=[verify(root/f"nsg-{v}-runtime.txt",backend) for v in ("a","b")]
    require(a==b and len(a)==1320,"A/B numerical parity")
    print("NS2_VALIDATE_PASS variants=2 dispatches=30 words=2640 parity=1320 wrong_delta=208 restored_output_words=560 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"arguments")
    root=Path(sys.argv[2])
    if sys.argv[1]=="sources":sources(root)
    elif sys.argv[1]=="structure":structure(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
