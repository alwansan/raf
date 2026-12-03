"""Calibrated valid CBV offset drift on accepted authored roundtrip SPIR-V.
Both layouts fit the same 32-byte descriptor and use identical host bytes.
Only two member-offset operands change. No original ABI is inferred.
"""
import copy,json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_buffer_abi_gate import admit,inspect,EXPECTED,PAIRS
from pair_graph_gate import admit as pair_admit
from compute_register_guest_dual import ROUTES

def derive(root):
    base=(root/"rt-b.spv").read_bytes()
    require(admit(base)==EXPECTED,"accepted baseline layout")
    _,loc=inspect(base);cb=loc["2"]["struct"]
    h,ins=decode(base)
    changes={1:(4,16),2:(8,24)}
    seen=set();out=[]
    for i in ins:
        j=i[:]
        if (j[0]&65535)==72 and len(j)==5 and j[1]==cb and j[3]==35 and j[2] in changes:
            m=j[2];old,new=changes[m]
            require(m not in seen and j[4]==old,"original offset")
            seen.add(m);j[4]=new
        out.append(j)
    require(seen==set(changes),"two offset operands")
    shifted=encode(h,out)
    h2,i2=decode(shifted)
    reverse=[]
    for i in i2:
        j=i[:]
        if (j[0]&65535)==72 and len(j)==5 and j[1]==cb and j[3]==35 and j[2] in changes:
            old,new=changes[j[2]]
            require(j[4]==new,"inverse offset");j[4]=old
        reverse.append(j)
    require(h2==h and encode(h2,reverse)==base and sum(a!=b for a,b in zip(ins,out))==2,"exact inverse")
    layout,_=inspect(shifted)
    expected=copy.deepcopy(EXPECTED)
    expected["2"]["members"][1]["offset"]=16
    expected["2"]["members"][2]["offset"]=24
    require(layout==expected and pair_admit(shifted,PAIRS)==PAIRS,"shifted ABI only")
    try:admit(shifted)
    except ValueError as e:require(str(e)=="buffer ABI mismatch","expected gate rejection")
    else:raise ValueError("shifted ABI admitted against baseline")
    for name,data in (("correct",base),("shifted",shifted),("restored",encode(h2,reverse))):
        (root/f"cb-{name}.spv").write_bytes(data)
    print("CBG_DERIVE_PASS offset_operands=2 correct=0,4,8 shifted=0,16,24 inverse_exact=true baseline_gate_rejected_shifted=true")

def verify(path,backend,shifted):
    t=path.read_text()
    require(len(re.findall(r"^CBG_BACKEND device=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+$",t,re.M))==1,"backend")
    rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^CBG_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",t,re.M)]
    cases=re.findall(r"^CBG_CASE id=(\d+) route=(\w+) delta=(\d+) writes=(\d+)$",t,re.M)
    require(len(rows)==90 and len(cases)==15,"case census")
    all_values=[];baseline=None
    for i,route in enumerate(ROUTES):
        src=[[13,10,0xa0000000,0xb0000000,210,0xc0000000,0xd0000000,0xe0000000],[13,110,0xa0000001,0xb0000001,310,0xc0000001,0xd0000001,0xe0000001],[7+3*j for j in range(20)],[207+3*j for j in range(20)],[0xdead0000+j for j in range(20)],[0xdead0100+j for j in range(20)]]
        red=(16,80,144,208);green=tuple(v+16 for v in red)
        def sample(x,linear):return (9*x[0]+3*x[1]+3*x[2]+x[3])//16 if linear else x[0]
        a=sample(green if route=="texture1" else red,route!="sampler1")
        b=sample(red if route=="texture2" else green,route=="sampler2")
        bias=src[int(route=="cbv")][4 if shifted else 1]
        src[5 if route=="uav" else 4][:13]=[v+bias+a+3*b for v in src[3 if route=="srv" else 2][:13]]
        vals=[]
        for j,(label,expected) in enumerate(zip(("ubo0","ubo1","in0","in1","out0","out1"),src)):
            case,lab,bits=rows[6*i+j]
            require((case,lab)==(i,label) and len(bits)==8*len(expected),"row shape")
            actual=[int(bits[k:k+8],16) for k in range(0,len(bits),8)]
            require(actual==expected,"raw word oracle "+str(i)+" "+label)
            vals.extend(actual)
        if i==0:baseline=vals
        delta=sum(a!=b for a,b in zip(vals,baseline))
        require(delta==({"correct":0,"uav":26}.get(route,13)) and cases[i]==(str(i),route,str(delta),str(7+i)),"route summary")
        all_values.extend(vals)
    require(len(all_values)==1440 and t.count("CBG_PASS cases=15 dispatches=15 writes=21 wrong_delta=104 words=1440 restored_output_words=280")==1,"completion")
    return rows,all_values

def runtime(root,backend):
    reference=json.loads(Path("qa/evidence/compute_register_guest_dual_47183975143.json").read_text())["actual_a_rows"]
    a,va=verify(root/"nsg-correct-runtime.txt",backend,False)
    b,vb=verify(root/"nsg-shifted-runtime.txt",backend,True)
    c,vc=verify(root/"nsg-restored-runtime.txt",backend,False)
    require(a==c and va==vc,"correct restored raw parity")
    require(len(reference)==90,"historical rows")
    for i,(case,label,bits) in enumerate(a):
        rc,rl,rb=reference[i]
        require((case,label)==(rc,rl),"historical identity")
        require(bits[:32]==rb if label.startswith("ubo") else bits==rb,"historical bytes")
    diff=0
    for i in range(15):
        x,y=va[96*i:96*(i+1)],vb[96*i:96*(i+1)]
        require(x[:56]==y[:56],"host CBV and input bytes identical")
        require(sum(p!=q for p,q in zip(x,y))==13,"offset-only case delta")
        require(all(q-p==200 for p,q in zip(x,y) if p!=q),"offset-only bias delta")
        diff+=sum(p!=q for p,q in zip(x,y))
    require(diff==195,"offset delta census")
    print("CBG_VALIDATE_PASS dispatches=45 words=4320 correct_restored=1440 historical_words_per_correct_variant=1320 shifted_delta=195 same_host_input=true admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
