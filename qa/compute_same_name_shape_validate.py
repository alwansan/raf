#!/usr/bin/env python3
"""Separate incorrect host group geometry from incorrect program identity."""
import re
import sys
from pathlib import Path
from compute_entry_validate import require

TRIALS=((0,4,0),(0,8,0),(0,4,0),(1,8,1),(1,4,1),(1,8,1))
def expected(kernel,assumed,swap):
    local=8 if kernel else 4
    groups=(13+assumed-1)//assumed
    count=min(13,groups*local)
    source=[7+3*i+41*swap if i<13 else 0xccc00000+i for i in range(20)]
    output=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
    for i in range(count):output[swap][i]=5*source[i]+200+2*i if kernel else 3*source[i]+100+i
    return local,groups,count,[source,*output]

def validate(mode,text):
    backend=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(backend)==1 and ("SwiftShader" if mode=="swiftshader" else "llvmpipe") in backend[0][0],"backend")
    require(text.count("MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1")==1,"pipeline census")
    shapes=re.findall(r"^MSC_SHAPE case=(\d+) module=(\d+) actual_local=(\d+) assumed_local=(\d+) groups=(\d+) declared_invocations=(\d+) swapped=(\d+)$",text,re.M)
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(shapes)==len(summaries)==6 and len(rows)==18,"census")
    observed=[]
    for c,(k,assumed,swap) in enumerate(TRIALS):
        local,groups,count,ref=expected(k,assumed,swap)
        require(shapes[c]==tuple(map(str,(c,k,local,assumed,groups,groups*local,swap))),"host geometry")
        require(summaries[c]==tuple(map(str,(c,"KernelB" if k else "KernelA",groups,swap,swap,swap,count,5 if swap else 3))),"summary")
        actual=[]
        for j,label in enumerate(("input","physical0","physical1")):
            idx,name,bits=rows[3*c+j]
            words=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((idx,name)==(str(c),label) and words==ref[j],"raw row")
            actual.extend(words)
        observed.append(actual)
    require(observed[0]==observed[2] and observed[3]==observed[5],"restored geometry")
    require([i for i,(a,b) in enumerate(zip(observed[0],observed[1])) if a!=b]==list(range(28,33)),"five missing outputs only")
    require(observed[3]==observed[4]==observed[5],"guarded excess work numerically invisible")
    require(text.count("MSC_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=73 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("MSC_PASS cases=6 raw_words=360 underdispatch_missing=5 overdispatch_raw_delta=0 restored_words=120 guard_words=84 declared_invocations=16,8,16,16,32,16 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3 and sys.argv[1] in ("swiftshader","lavapipe"),"usage")
    validate(sys.argv[1],Path(sys.argv[2]).read_text())
