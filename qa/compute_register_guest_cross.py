"""Change the actual sampled-image association, not debug names or bindings.
Only two OpLoad pointer operands may change; preserve all other words."""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_namespace_validate import parse_declarations
from compute_register_guest_dual import reflect,verify,ROUTES

def derive(root,tmp):
    text=(root/"dual-b.spvasm").read_text()
    binding=reflect(text)
    sampler={b:int(i[1:]) for i,b in binding.items() if b in (13,14)}
    require(set(sampler)=={13,14},"sampler IDs")
    ids={sampler[13]:sampler[14],sampler[14]:sampler[13]}
    data=(root/"dual-b.spv").read_bytes()
    header,ins=decode(data)
    changed=[];seen=[]
    for i in ins:
        j=i[:]
        if (j[0]&65535)==61 and len(j)>=4 and j[3] in ids:
            seen.append(j[3]);j[3]=ids[j[3]]
        changed.append(j)
    require(sorted(seen)==sorted(ids),"one actual load per sampler")
    out=encode(header,changed)
    h2,i2=decode(out)
    inverse=[i[:3]+[ids[i[3]]]+i[4:] if (i[0]&65535)==61 and len(i)>=4 and i[3] in ids else i for i in i2]
    require(h2==header and inverse==ins and sum(a!=b for a,b in zip(ins,i2))==2,"exact load inverse")
    (root/"pair-correct.spv").write_bytes(data)
    (root/"pair-crossed.spv").write_bytes(out)
    (root/"pair-restored.spv").write_bytes(data)
    source=Path("qa/compute_register_guest_dual.c").read_text()
    replacements={
        "7+3*i+10+160:sentinel":"7+3*i+10+256:sentinel",
        "(wrong==3?80:wrong==5?16:64)+3*(wrong==6?16:wrong==7?80:32)":"(wrong==3?32:wrong==7?64:16)+3*(wrong==6?64:wrong==5?32:80)"
    }
    cross=source
    for a,b in replacements.items():
        require(cross.count(a)==1,"oracle source anchor")
        cross=cross.replace(a,b)
    inv=cross
    for a,b in replacements.items():
        require(inv.count(b)==1,"oracle inverse anchor")
        inv=inv.replace(b,a)
    require(inv==source,"C oracle-only inverse")
    (tmp/"pair-crossed.c").write_text(cross)
    (tmp/"pair-correct.c").write_text(source)
    (tmp/"pair-restored.c").write_text(source)
    print("NSX_DERIVE_PASS changed_load_operands=2 inverse_exact=true names_unchanged=true")

def structure(root):
    base=(root/"dual-b.spvasm").read_text()
    binding=reflect(base)
    observed=(root/"pair-crossed.spvasm").read_text()
    # Compare the entire disassembly apart from the SPIR-V generator comment
    # and the two selected sampler pointer operands; IDs remain fixed.
    ids={i for i,b in binding.items() if b in (13,14)}
    require(len(ids)==2,"sampler IDs")
    a,b=sorted(ids)
    def swap(m):
        return m.group(1)+(b if m.group(2)==a else a)+m.group(3)
    pattern=r"(?m)^([ \t]*%\d+ = OpLoad %\d+ )("+re.escape(a)+"|"+re.escape(b)+r")([ \t]*)$"
    expected,n=re.subn(pattern,swap,base)
    require(n==2 and expected==observed,"disassembly only sampler loads")
    d=parse_declarations(observed);pairs=[]
    for _,(op,args) in d.items():
        if op=="OpSampledImage":
            slots=[]
            for ident in args[1:3]:
                opcode,operands=d[ident];require(opcode=="OpLoad","load")
                slots.append(binding[operands[1]])
            pairs.append(tuple(slots))
    require(sorted(pairs)==[(8,14),(9,13)],"crossed sample graph")
    require((root/"pair-correct.spv").read_bytes()==(root/"pair-restored.spv").read_bytes(),"restored bytes")
    print("NSX_STRUCTURE_PASS correct=8:13,9:14 crossed=8:14,9:13 restored_binary_equal=true")

def read_rows(path):
    return [[int(c),label,bits] for c,label,bits in re.findall(r"^NS2_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",path.read_text(),re.M)]

def crossed(path,backend,reference):
    t=path.read_text()
    require(len(re.findall(r"^NS2_BACKEND device=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+$",t,re.M))==1,"backend")
    rows=read_rows(path);require(len(rows)==90,"rows")
    cases=re.findall(r"^NS2_CASE id=(\d+) route=(\w+) delta=(\d+) writes=(\d+)$",t,re.M)
    require(len(cases)==15,"cases")
    baseline=None;total_diff=0;masked=0
    for i,route in enumerate(ROUTES):
        src=[[13,10,0xa0000000,0xb0000000],[13,110,0xa0000001,0xb0000001],[7+3*j for j in range(20)],[207+3*j for j in range(20)],[0xdead0000+j for j in range(20)],[0xdead0100+j for j in range(20)]]
        # Sampler slots are crossed; single-sampler substitutions can mask the crossing.
        red=(16,80,144,208);green=tuple(v+16 for v in red)
        def sample(x,linear):return (9*x[0]+3*x[1]+3*x[2]+x[3])//16 if linear else x[0]
        a=sample(green if route=="texture1" else red,route=="sampler2")
        b=sample(red if route=="texture2" else green,route!="sampler1")
        src[5 if route=="uav" else 4][:13]=[v+(110 if route=="cbv" else 10)+a+3*b for v in src[3 if route=="srv" else 2][:13]]
        words=[];ref=[]
        for k,(label,values) in enumerate(zip(("ubo0","ubo1","in0","in1","out0","out1"),src)):
            case,lab,bits=rows[i*6+k]
            require((case,lab)==(i,label) and len(bits)==8*len(values),"row shape")
            actual=[int(bits[j:j+8],16) for j in range(0,len(bits),8)]
            require(actual==values,"crossed oracle")
            words.extend(actual)
            ref.extend(int(reference[i*6+k][2][j:j+8],16) for j in range(0,len(bits),8))
        if i==0:baseline=words
        delta=sum(a!=b for a,b in zip(words,baseline))
        require(delta==({"correct":0,"uav":26}.get(route,13)) and cases[i]==(str(i),route,str(delta),str(7+i)),"route summary")
        diff=sum(a!=b for a,b in zip(words,ref))
        require(diff==(0 if route in ("sampler1","sampler2") else 13),"historical cross difference")
        total_diff+=diff;masked+=diff==0
    require(total_diff==169 and masked==2 and t.count("NS2_PASS cases=15 dispatches=15 writes=21 wrong_delta=104 words=1320 restored_output_words=280")==1,"cross census")
    print("NSX_CROSS_PASS historical_different_words=169 masked_cases=2")

def runtime(root,backend):
    reference=json.loads(Path("qa/evidence/compute_register_guest_dual_47183975143.json").read_text())["actual_a_rows"]
    for v in ("correct","restored"):
        path=root/f"nsg-{v}-runtime.txt"
        require(len(verify(path,backend))==1320 and read_rows(path)==reference,"historical parity "+v)
    crossed(root/"nsg-crossed-runtime.txt",backend,reference)
    print("NSX_PASS dispatches=45 words=3960 historical_equal_correct_restored=2640 crossed_different=169 masked_cases=2 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"arguments")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root,Path(sys.argv[3]))
    elif sys.argv[1]=="structure":structure(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
