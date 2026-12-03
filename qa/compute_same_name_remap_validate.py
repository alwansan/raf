#!/usr/bin/env python3
"""Verify actual correct/wrong/restored mapping with all descriptors legally populated."""
import re
import json
import sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_axis_validate import verify,TRIALS

NEW="MSG_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=7,2,11 shared_output_binding=2"
OLD="MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1"

def check(mode,root,reference):
    prior=json.loads(reference.read_text())
    require(prior["run"]==47161460923 and prior["conclusion"]=="success","historical identity")
    old=prior["audit"]["raw_rows"]
    require(len(old)==18,"historical raw census")
    records=[]
    for variant,wrong in (("correct",0),("wrong",1),("restored",0)):
        text=(root/f"msg-{variant}-runtime.txt").read_text()
        require(text.count(NEW)==1 and OLD not in text,"numeric layout")
        host=f"MSG_HOST_MAP source=7 output={11 if wrong else 2} counter={2 if wrong else 11} wrong={wrong}"
        require(text.count(host)==1,"actual host route")
        backend=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
        require(len(backend)==1 and ("SwiftShader" if mode=="swiftshader" else "llvmpipe") in backend[0][0],"backend")
        rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
        summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
        observations=re.findall(r"^MSE_OBSERVED case=(\d+) total=(\d+) active=(\d+) xmask=([0-9a-f]{8}) ymask=([0-9a-f]{8}) counter_target=(\d+)$",text,re.M)
        require(len(rows)==18 and len(summaries)==len(observations)==6,"runtime census")
        require(text.count("MSE_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 data_changed=68 counter_words_changed=24 changed=92 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"guest completion")
        result=[]
        for c,(k,gx,gy,swap) in enumerate(TRIALS):
            width=gx*(8 if k else 4);active=min(13,width);target=swap^wrong
            src=[7+3*i+41*swap if i<13 else 0xccc00000+i for i in range(20)]
            out=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
            for i in range(active):out[target][i]=5*src[i]+200+2*i if k else 3*src[i]+100+i
            out[1^target][:4]=[width*gy,active,(1<<width)-1,(1<<gy)-1]
            require(summaries[c]==tuple(map(str,(c,"KernelB" if k else "KernelA",gx,swap,swap,target,active+4,5 if swap else 3))),"summary")
            require(observations[c]==(str(c),str(width*gy),str(active),f"{(1<<width)-1:08x}",f"{(1<<gy)-1:08x}",str(1^target)),"counter route")
            data=[]
            for j,(label,expected) in enumerate(zip(("input","physical0","physical1"),[src,*out])):
                idx,name,bits=rows[3*c+j]
                words=[int(bits[i:i+8],16) for i in range(0,160,8)]
                require((idx,name)==(str(c),label) and words==expected,"raw oracle")
                data.extend(words)
            result.append(data)
        if not wrong:
            verify(mode,text.replace(NEW,OLD))
            require([x for x in text.splitlines() if x.startswith("MEC_ROW ")]==old,"historical exact parity")
        records.append(result)
        print(f"MSG_VARIANT_PASS variant={variant} raw_words=360 wrong={wrong}")
    require(records[0]==records[2],"restoration")
    delta=[sum(x!=y for x,y in zip(a,b)) for a,b in zip(records[0],records[1])]
    require(delta==[26,16,26,26,16,26],"wrong route separation")
    print("MSG_PASS variants=3 dispatches=18 raw_words=1080 historical_parity=720 actual_wrong_cases=6 wrong_delta_words=136 restored_words=360 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==4,"arguments")
    check(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
