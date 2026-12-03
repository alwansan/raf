#!/usr/bin/env python3
"""Verify actual selected/wrong/restored dispatches, not merely counterfactual predictions."""
import re
import sys
from pathlib import Path
from compute_entry_validate import require

TRIALS=((0,0,0),(0,1,0),(0,0,0),(1,1,1),(1,0,1),(1,1,1))
def expected(intended,actual,swapped):
    src=[7+3*i+41*swapped if i<13 else 0xccc00000+i for i in range(20)]
    outputs=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
    target=actual^swapped
    for i in range(8 if actual else 4):
        outputs[target][i]=5*src[i]+200+2*i if actual else 3*src[i]+100+i
    return [src,*outputs]

def validate(mode,text):
    backend=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(backend)==1 and ("SwiftShader" if mode=="swiftshader" else "llvmpipe") in backend[0][0],"backend")
    require(text.count("MSN_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3")==1,"pipeline census")
    routes=re.findall(r"^MSA_ROUTE case=(\d+) intended=(\d+) actual=(\d+) wrong=(\d+) groups=(\d+) swapped=(\d+)$",text,re.M)
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(routes)==len(summaries)==6 and len(rows)==18,"census")
    observed=[]
    for c,(wanted,actual,swap) in enumerate(TRIALS):
        require(routes[c]==tuple(map(str,(c,wanted,actual,int(wanted!=actual),1,swap))),"actual route")
        require(summaries[c]==tuple(map(str,(c,"KernelB" if actual else "KernelA",1,swap,swap,actual^swap,8 if actual else 4,5 if swap else 3))),"summary")
        values=[]
        for j,(label,ref) in enumerate(zip(("input","physical0","physical1"),expected(wanted,actual,swap))):
            case,name,bits=rows[3*c+j]
            words=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((case,name)==(str(c),label) and words==ref,"raw row")
            values.extend(words)
        observed.append(values)
    for i in (0,3):
        require(observed[i]==observed[i+2],"actual ABA restoration")
        require(sum(a!=b for a,b in zip(observed[i],observed[i+1]))==12,"actual wrong-module discriminator")
    require(text.count("MSA_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=36 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("MSA_PASS cases=6 raw_words=360 actual_wrong_dispatches=2 actual_wrong_delta_words=24 restored_pairs=2 restored_words=120 guard_words=84 admission=false")
if __name__=="__main__":
    require(len(sys.argv)==3 and sys.argv[1] in ("swiftshader","lavapipe"),"usage")
    validate(sys.argv[1],Path(sys.argv[2]).read_text())
