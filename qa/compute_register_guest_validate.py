"""Independent integer oracle for authored typed descriptor routes."""
import re,sys
from pathlib import Path
from compute_entry_validate import require

def verify(path,backend):
    text=path.read_text()
    require(len(re.findall(r"^NSG_BACKEND device=.*"+("llvmpipe" if backend=="lavapipe" else "SwiftShader Device")+r".* api=\d+\.\d+\.\d+$",text,re.M))==1,"actual backend")
    cases=re.findall(r"^NSG_CASE id=(\d+) route=(\w+) delta=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^NSG_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",text,re.M)
    require(len(cases)==11 and len(rows)==66,"census")
    labels=("correct","cbv","correct","srv","correct","texture","correct","uav","correct","sampler","correct")
    baseline=None
    allwords=[]
    for i,route in enumerate(labels):
        source0=list(range(7,67,3))
        source1=[v+200 for v in source0]
        params0=[13,10,0xa0000000,0xb0000000]
        params1=[13,110,0xa0000001,0xb0000001]
        o0=[0xdead0000+j for j in range(20)]
        o1=[0xdead0100+j for j in range(20)]
        target=o1 if route=="uav" else o0
        source=source1 if route=="srv" else source0
        bias=110 if route=="cbv" else 10
        sampled={"texture":32,"sampler":16}.get(route,64)
        target[:13]=[v+bias+sampled for v in source[:13]]
        want=[params0,params1,source0,source1,o0,o1]
        actual=[]
        for j,(name,values) in enumerate(zip(("ubo0","ubo1","in0","in1","out0","out1"),want)):
            case,label,bits=rows[i*6+j]
            require((case,label)==(str(i),name) and len(bits)==8*len(values),"row identity")
            words=[int(bits[k:k+8],16) for k in range(0,len(bits),8)]
            require(words==values,"raw words "+str(i)+" "+name)
            actual.extend(words)
        if i==0:baseline=actual
        delta=sum(a!=b for a,b in zip(actual,baseline))
        require(delta==({"correct":0,"uav":26}.get(route,13)),"actual delta")
        require(cases[i]==(str(i),route,str(delta),str(5+i)),"summary")
        allwords.extend(actual)
    require(text.count("NSG_PASS cases=11 dispatches=11 writes=15 wrong_delta=78 words=968 restored_output_words=200")==1,"completion")
    return allwords

if __name__=="__main__":
    require(len(sys.argv)==3 and sys.argv[1] in ("lavapipe","swiftshader"),"arguments")
    root=Path(sys.argv[2])
    a,b=[verify(root/f"nsg-{p}-runtime.txt",sys.argv[1]) for p in ("default","retained")]
    require(a==b and len(a)==968,"profile parity")
    print("NSG_VALIDATE_PASS profiles=2 dispatches=22 words=1936 profile_parity=968 wrong_delta=156 restored_output_words=400 admission=false")
