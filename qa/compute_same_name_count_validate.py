#!/usr/bin/env python3
"""Check actual invocation atomics alongside exact prior arithmetic output."""
import re
import sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_shape_validate import TRIALS,expected

def reflect(path,size):
    text=Path(path).read_text()
    entries=re.findall(r'OpEntryPoint GLCompute (%\S+) "([^"]+)"',text)
    require(len(entries)==1 and entries[0][1]=="Kernel","entry")
    ident=entries[0][0]
    require(re.findall(r"OpExecutionMode "+re.escape(ident)+r" LocalSize (\d+) (\d+) (\d+)",text)==[(str(size),"1","1")],"local size")
    names={name:ident for ident,name in re.findall(r'OpName (%\S+) "([^"]+)"',text)}
    for name,binding in (("Source",0),("OutputA",1),("OutputB",3)):
        x=re.escape(names[name])
        require(re.findall(r"OpDecorate "+x+r" DescriptorSet (\d+)",text)==["0"],"set")
        require(re.findall(r"OpDecorate "+x+r" Binding (\d+)",text)==[str(binding)],"binding")
    constants={ident:int(n) for ident,n in re.findall(r"(%\S+) = OpConstant %\S+ (\d+)",text)}
    body=re.search(r"(?m)^\s*"+re.escape(ident)+r"\s*=\s*OpFunction\b[^\n]*\n(.*?)OpFunctionEnd",text,re.S)
    require(body is not None and len(re.findall(r" = OpFunction\b",text))==1,"function")
    b=body[1]
    chains=re.findall(r"(%\S+) = OpAccessChain %\S+ (%\S+) (%\S+) (%\S+)",b)
    require([x[1] for x in chains]==[names["OutputB"],names["OutputB"],names["Source"],names["OutputA"]],"access route")
    require([constants.get(x[3]) for x in chains[:2]]==[0,1] and all(constants.get(x[2])==0 for x in chains[:2]),"counter offsets")
    atoms=list(re.finditer(r"OpAtomicIAdd %\S+ (%\S+) (%\S+) (%\S+) (%\S+)",b))
    require(len(atoms)==2,"two atomic adds")
    for atom,chain in zip(atoms,chains[:2]):
        require(atom[1]==chain[0] and [constants.get(atom[i]) for i in (2,3,4)]==[1,0,1],"device scope relaxed increment")
    require(atoms[0].start()<b.index("OpBranchConditional")<atoms[1].start()<b.index("OpStore"),"total before bound and active after bound")
    print(f"MSD_REFLECT_PASS local={size} total_atomic=1 active_atomic=1 binding=3")

def verify(mode,text):
    back=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(back)==1 and ("SwiftShader" if mode=="swiftshader" else "llvmpipe") in back[0][0],"backend")
    require(text.count("MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1")==1,"pipeline census")
    shapes=re.findall(r"^MSC_SHAPE case=(\d+) module=(\d+) actual_local=(\d+) assumed_local=(\d+) groups=(\d+) declared_invocations=(\d+) swapped=(\d+)$",text,re.M)
    counts=re.findall(r"^MSD_OBSERVED case=(\d+) total=(\d+) active=(\d+) rejected=(\d+) counter_target=(\d+)$",text,re.M)
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(shapes)==len(counts)==len(summaries)==6 and len(rows)==18,"census")
    measured=[];data_only=[];totals=[]
    for c,(k,assumed,swap) in enumerate(TRIALS):
        local,groups,active,ref=expected(k,assumed,swap)
        total=groups*local
        require(shapes[c]==tuple(map(str,(c,k,local,assumed,groups,total,swap))),"host geometry")
        require(summaries[c]==tuple(map(str,(c,"KernelB" if k else "KernelA",groups,swap,swap,swap,active+2,5 if swap else 3))),"summary")
        counter_index=1+(1^swap)
        old=ref[counter_index][:2]
        ref[counter_index][:2]=[total,active]
        words=[]
        for j,label in enumerate(("input","physical0","physical1")):
            idx,name,bits=rows[3*c+j]
            raw=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((idx,name)==(str(c),label) and raw==ref[j],"raw row")
            words.extend(raw)
        start=20*counter_index
        t,a=words[start:start+2]
        require(counts[c]==tuple(map(str,(c,t,a,t-a,1^swap))),"actual counter receipt")
        totals.append((t,a,t-a))
        measured.append(words[:])
        words[start:start+2]=old
        data_only.append(words)
    require(totals==[(16,13,3),(8,8,0),(16,13,3),(16,13,3),(32,13,19),(16,13,3)],"observed invocation census")
    require(measured[0]==measured[2] and measured[3]==measured[5],"restored counters and data")
    require(data_only[3]==data_only[4]==data_only[5],"excess work output unchanged")
    require(sum(a!=b for a,b in zip(measured[3],measured[4]))==1,"excess work detected by total counter alone")
    require([i for i,(a,b) in enumerate(zip(data_only[0],data_only[1])) if a!=b]==list(range(28,33)),"five missing outputs")
    require(text.count("MSD_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=73 counter_words_changed=12 changed=85 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("MSD_PASS cases=6 raw_words=360 observed_total=104 observed_active=73 observed_rejected=31 underdispatch_missing=5 overdispatch_extra=16 overdispatch_data_delta=0 restored_words=120 admission=false")

if __name__=="__main__":
    if sys.argv[1]=="reflect":
        require(len(sys.argv)==4,"reflect args")
        reflect(sys.argv[2],4);reflect(sys.argv[3],8)
    else:
        require(len(sys.argv)==3 and sys.argv[1] in ("swiftshader","lavapipe"),"usage")
        verify(sys.argv[1],Path(sys.argv[2]).read_text())
