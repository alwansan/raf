"""Independent verification of exact same-module chained compute output."""
import re
import sys
from pathlib import Path

def require(cond, msg):
    if not cond:
        raise ValueError(msg)

TRIALS=((0,4,2,0),(0,3,2,0),(0,4,2,1),(1,1,4,0),(0,4,2,0))
def verify(mode,path):
    text=Path(path).read_text()
    backend=re.findall(r"^MCC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(backend)==1 and ("SwiftShader Device" if mode=="swiftshader" else "llvmpipe") in backend[0][0],"backend")
    require(text.count("MCC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3")==1,"pipelines")
    summaries=re.findall(r"^MCC_CASE id=(\d+) reverse=(\d+) first_groups=(\d+) second_groups=(\d+) decoy=(\d+) middle=(\d+) destination=(\d+) first_words=(\d+) second_words=(\d+) changed=(\d+)$",text,re.M)
    rows=re.findall(r"^MCC_ROW case=(\d+) buffer=(\d+) bits=([0-9a-f]{160})$",text,re.M)
    require(len(summaries)==5 and len(rows)==20,"census")
    total=wrong=stale=0
    for c,(reverse,g1,g2,decoy) in enumerate(TRIALS):
        middle=1+reverse
        dest=2-reverse
        initial=[[7+3*i+41*c+97*b if i<13 else 0xaac00000+(b<<12)+i for i in range(20)] for b in range(4)]
        expected=[a.copy() for a in initial]
        first=min(13,g1*(8 if reverse else 4))
        second=min(13,g2*(4 if reverse else 8))
        def f(kernel,v,i):
            return (5*v+200+2*i) if kernel else (3*v+100+i)
        for i in range(first):
            expected[middle][i]=f(reverse,initial[0][i],i)
        for i in range(second):
            expected[dest][i]=f(1-reverse,expected[0 if decoy else middle][i],i)
        wrong+=sum(expected[dest][i]!=f(1-reverse,expected[middle if decoy else 0][i],i) for i in range(second))
        if not decoy:
            stale+=sum(expected[dest][i]!=f(1-reverse,initial[middle][i],i) for i in range(second))
        changed=sum(x!=y for a,b in zip(initial,expected) for x,y in zip(a,b))
        require(changed==first+second,"changed")
        total+=changed
        require(summaries[c]==tuple(map(str,(c,reverse,g1,g2,decoy,middle,dest,first,second,changed))),"summary")
        for b,a in enumerate(expected):
            idx,buf,bits=rows[4*c+b]
            require((int(idx),int(buf))==(c,b),"row order")
            require([int(bits[i:i+8],16) for i in range(0,160,8)]==a,"raw words")
    require((total,wrong,stale)==(124,65,46),"negative counts")
    require(text.count("MCC_PASS cases=5 dispatches=10 submissions=5 interstage_barriers=5 descriptor_writes=30 changed=124 measured_words=400 guard_words=140 input_decoy_unchanged=1")==1,"completion")
    print("MCC_VALIDATE_PASS cases=5 rows=20 words=400 wrong_source_words=65 stale_intermediate_words=46 guards=140 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3 and sys.argv[1] in ("swiftshader","lavapipe"),"usage")
    verify(sys.argv[1],sys.argv[2])
