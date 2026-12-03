#!/usr/bin/env python3
"""Prove equal total invocation counts can hide a wrong dispatch axis."""
import re
import sys
from pathlib import Path
from compute_entry_validate import require

TRIALS=((0,4,1,0),(0,2,2,0),(0,4,1,0),(1,2,1,1),(1,1,2,1),(1,2,1,1))

def reflect(path,local):
    text=Path(path).read_text()
    entries=re.findall(r'OpEntryPoint GLCompute (%\S+) "Kernel"',text)
    require(len(entries)==1 and text.count("OpEntryPoint ")==1,"entry")
    ident=entries[0]
    require(re.findall(r"OpExecutionMode "+re.escape(ident)+r" LocalSize (\d+) (\d+) (\d+)",text)==[(str(local),"1","1")],"local")
    names={name:x for x,name in re.findall(r'OpName (%\S+) "([^"]+)"',text)}
    for name,binding in (("Source",0),("OutputA",1),("OutputB",3)):
        require(re.findall(r"OpDecorate "+re.escape(names[name])+r" Binding (\d+)",text)==[str(binding)],"binding")
    constants={x:int(n) for x,n in re.findall(r"(%\S+) = OpConstant %\S+ (\d+)",text)}
    body=re.search(r"(?m)^\s*"+re.escape(ident)+r"\s*=\s*OpFunction\b[^\n]*\n(.*?)OpFunctionEnd",text,re.S)
    require(body is not None,"body")
    b=body[1]
    chains=re.findall(r"(%\S+) = OpAccessChain %\S+ (%\S+) (%\S+) (%\S+)",b)
    require([x[1] for x in chains]==[names["OutputB"]]*4+[names["Source"],names["OutputA"]],"access routes")
    require([constants.get(x[3]) for x in chains[:4]]==[0,2,3,1],"counter offsets")
    atoms=list(re.finditer(r"OpAtomic(IAdd|Or) %\S+ (%\S+) (%\S+) (%\S+) (%\S+)",b))
    require(len(atoms)==4 and [a[1] for a in atoms]==["IAdd","Or","Or","IAdd"],"atomic census")
    for a,c in zip(atoms,chains[:4]):
        require(a[2]==c[0] and constants.get(a[3])==1 and constants.get(a[4])==0,"atomic identity")
    require(constants.get(atoms[0][5])==constants.get(atoms[3][5])==1,"increment")
    require(b.count("OpShiftLeftLogical ")==2 and b.count("OpLogicalAnd ")==1 and b.count("OpIEqual ")==1,"axis mask and bound")
    require(atoms[2].start()<b.index("OpBranchConditional")<atoms[3].start()<b.index("OpStore"),"bounds order")
    print(f"MSE_REFLECT_PASS local={local} atomic_add=2 atomic_or=2 guarded_y_zero=true")

def verify(mode,text):
    back=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(back)==1 and ("SwiftShader" if mode=="swiftshader" else "llvmpipe") in back[0][0],"backend")
    require(text.count("MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1")==1,"pipeline")
    shapes=re.findall(r"^MSE_SHAPE case=(\d+) module=(\d+) local=(\d+) gx=(\d+) gy=(\d+) declared=(\d+) swapped=(\d+)$",text,re.M)
    counts=re.findall(r"^MSE_OBSERVED case=(\d+) total=(\d+) active=(\d+) xmask=([0-9a-f]{8}) ymask=([0-9a-f]{8}) counter_target=(\d+)$",text,re.M)
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(shapes)==len(counts)==len(summaries)==6 and len(rows)==18,"census")
    observed=[]
    for c,(k,gx,gy,swap) in enumerate(TRIALS):
        local=8 if k else 4
        width=local*gx
        active=min(13,width)
        total=width*gy
        src=[7+3*i+41*swap if i<13 else 0xccc00000+i for i in range(20)]
        out=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
        for i in range(active):out[swap][i]=5*src[i]+200+2*i if k else 3*src[i]+100+i
        out[1^swap][:4]=[total,active,(1<<width)-1,(1<<gy)-1]
        require(shapes[c]==tuple(map(str,(c,k,local,gx,gy,total,swap))),"shape")
        require(summaries[c]==tuple(map(str,(c,"KernelB" if k else "KernelA",gx,swap,swap,swap,active+4,5 if swap else 3))),"summary")
        words=[]
        for j,(label,expected) in enumerate(zip(("input","physical0","physical1"),[src,*out])):
            idx,name,bits=rows[3*c+j]
            actual=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((idx,name)==(str(c),label) and actual==expected,"raw")
            words.extend(actual)
        p=20*(1+(1^swap))
        t,a,x,y=words[p:p+4]
        require(counts[c]==(str(c),str(t),str(a),f"{x:08x}",f"{y:08x}",str(1^swap)),"observed")
        observed.append(words)
    for i,swap in ((0,0),(3,1)):
        require(observed[i]==observed[i+2],"restoration")
        p=20*(1+(1^swap));q=20*(1+swap)
        require(observed[i][p]==observed[i+1][p]==16,"same total")
        delta=[j for j,(x,y) in enumerate(zip(observed[i],observed[i+1])) if x!=y]
        require(delta==sorted(list(range(q+8,q+13))+[p+1,p+2,p+3]),"exact axis and missing data delta")
    require(text.count("MSE_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=68 counter_words_changed=24 changed=92 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("MSE_PASS cases=6 raw_words=360 observed_total=96 observed_active=68 observed_rejected=28 equal_total_wrong_axis=2 missing_outputs=10 axis_mask_deltas=4 restored_words=120 admission=false")

if __name__=="__main__":
    if sys.argv[1]=="reflect":
        require(len(sys.argv)==4,"reflect args")
        reflect(sys.argv[2],4);reflect(sys.argv[3],8)
    else:
        require(len(sys.argv)==3 and sys.argv[1] in ("swiftshader","lavapipe"),"usage")
        verify(sys.argv[1],Path(sys.argv[2]).read_text())
