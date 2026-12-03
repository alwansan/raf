"""Independent SPIR-V route and observed integer word verification."""
import re
import sys
from pathlib import Path

def require(cond, message):
    if not cond:
        raise ValueError(message)

def reflect(path):
    text=Path(path).read_text()
    entries=dict((name, ident) for ident,name in re.findall(r'OpEntryPoint GLCompute (%\S+) "(Kernel[AB])"',text))
    require(set(entries)=={"KernelA","KernelB"} and len(re.findall(r"OpEntryPoint ",text))==2,"entry census")
    for name,size in (("KernelA",4),("KernelB",8)):
        require(re.findall(r"OpExecutionMode "+re.escape(entries[name])+r" LocalSize (\d+) (\d+) (\d+)",text)==[(str(size),"1","1")],"local size "+name)
    names={name:ident for ident,name in re.findall(r'OpName (%\S+) "([^"]+)"',text)}
    for name,binding in (("Source",0),("OutputA",1),("OutputB",3)):
        ident=re.escape(names[name])
        require(re.findall(r"OpDecorate "+ident+r" DescriptorSet (\d+)",text)==["0"],"set "+name)
        require(re.findall(r"OpDecorate "+ident+r" Binding (\d+)",text)==[str(binding)],"binding "+name)
    require(len(re.findall(r"OpDecorate %\S+ Binding \d+",text))==3,"descriptor census")
    for name,target in (("KernelA","OutputA"),("KernelB","OutputB")):
        body=re.search(r"(?m)^\s*"+re.escape(entries[name])+r"\s*=\s*OpFunction\b[^\n]*\n(.*?)OpFunctionEnd",text,re.S)
        require(body is not None,"function "+name)
        routes=re.findall(r"OpAccessChain %\S+ (%\S+) ",body.group(1))
        require(routes==[names["Source"],names[target]],"access route "+name)
    print("MEC_REFLECTION_PASS entries=2 bindings=3 distinct_routes=2 local_sizes=4,8")

TRIALS=(("KernelA",3,0,0),("KernelB",2,0,0),("KernelA",4,0,1),("KernelB",1,0,1),("KernelA",4,1,2),("KernelB",2,1,2),("KernelA",4,0,3),("KernelB",2,0,3))

def verify(mode,path):
    text=Path(path).read_text()
    marker=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(marker)==1 and ("SwiftShader Device" if mode=="swiftshader" else "llvmpipe") in marker[0][0],"actual backend")
    require(text.count("MEC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3")==1,"pipeline marker")
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(summaries)==8 and len(rows)==24,"row census")
    physical=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
    prior_swap=None
    writes=changed_total=wrong_size_cases=0
    for c,(kernel,groups,swapped,epoch) in enumerate(TRIALS):
        k=int(kernel=="KernelB")
        if prior_swap!=swapped:
            writes+=3 if c==0 else 2
            prior_swap=swapped
        source=[7+3*i+41*epoch if i<13 else 0xccc00000+i for i in range(20)]
        count=min(13,groups*(8 if k else 4))
        target=k^swapped
        before=[p.copy() for p in physical]
        def predicted(which,route,amount):
            result=[p.copy() for p in before]
            for i in range(amount):
                result[route][i]=(5*source[i]+200+2*i) if which else (3*source[i]+100+i)
            return result
        physical=predicted(k,target,count)
        require(predicted(1-k,target,count)!=physical,"wrong kernel negative")
        require(predicted(k,1-target,count)!=physical,"wrong binding negative")
        wrong_count=min(13,groups*(4 if k else 8))
        wrong_size_cases+=predicted(k,target,wrong_count)!=physical
        changed=sum(x!=y for a,b in zip(before,physical) for x,y in zip(a,b))
        require(changed==count,"stale or insufficient writes")
        changed_total+=changed
        require(summaries[c]==tuple(map(str,(c,kernel,groups,swapped,epoch,target,changed,writes))),"case summary")
        for j,(label,expected) in enumerate(zip(("input","physical0","physical1"),(source,*physical))):
            idx,name,bits=rows[c*3+j]
            require((int(idx),name)==(c,label),"row order")
            actual=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require(actual==expected,"raw words "+str(c)+" "+label)
    require((writes,changed_total,wrong_size_cases)==(7,98,5),"aggregate controls")
    require(text.count("MEC_PASS cases=8 dispatches=8 descriptor_writes=7 changed=98 measured_words=480 output_guard_words=112 input_unchanged=1")==1,"guest completion")
    print("MEC_VALIDATE_PASS cases=8 rows=24 words=480 wrong_entry=8 wrong_binding=8 wrong_local_size=5 guard_words=112 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3,"usage: reflect SPIRV_DIS or backend RUNTIME")
    if sys.argv[1]=="reflect":
        reflect(sys.argv[2])
    else:
        require(sys.argv[1] in ("swiftshader","lavapipe"),"backend argument")
        verify(sys.argv[1],sys.argv[2])
