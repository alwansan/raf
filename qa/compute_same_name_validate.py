#!/usr/bin/env python3
"""Verify two independent modules expose the same entry string but distinct routes."""
import json
import re
import sys
import tempfile
from pathlib import Path
from compute_entry_validate import require,verify

def reflect_text(text,size,target):
    entries=re.findall(r'OpEntryPoint GLCompute (%\S+) "([^"]+)"',text)
    require(len(entries)==1 and entries[0][1]=="Kernel" and len(re.findall(r"OpEntryPoint ",text))==1,"single identical entry")
    ident=entries[0][0]
    require(re.findall(r"OpExecutionMode "+re.escape(ident)+r" LocalSize (\d+) (\d+) (\d+)",text)==[(str(size),"1","1")],"local size")
    names={name:ident for ident,name in re.findall(r'OpName (%\S+) "([^"]+)"',text)}
    for name,binding in (("Source",0),("OutputA",1),("OutputB",3)):
        require(name in names,"descriptor name")
        v=re.escape(names[name])
        require(re.findall(r"OpDecorate "+v+r" DescriptorSet (\d+)",text)==["0"],"set")
        require(re.findall(r"OpDecorate "+v+r" Binding (\d+)",text)==[str(binding)],"binding")
    require(len(re.findall(r"OpDecorate %\S+ Binding \d+",text))==3,"binding census")
    body=re.search(r"(?m)^\s*"+re.escape(ident)+r"\s*=\s*OpFunction\b[^\n]*\n(.*?)OpFunctionEnd",text,re.S)
    require(body is not None and len(re.findall(r" = OpFunction\b",text))==1,"function count")
    require(re.findall(r"OpAccessChain %\S+ (%\S+) ",body[1])==[names["Source"],names[target]],"module access route")

def reflect(a,b):
    x,y=Path(a).read_text(),Path(b).read_text()
    require(x!=y,"distinct modules")
    reflect_text(x,4,"OutputA")
    reflect_text(y,8,"OutputB")
    controls=[(x.replace('"Kernel"','"Wrong"'),4,"OutputA"),(x,8,"OutputA"),(x,4,"OutputB"),(y,4,"OutputA")]
    for t,s,n in controls:
        try:reflect_text(t,s,n)
        except ValueError:continue
        raise ValueError("negative reflection accepted")
    print("MSN_REFLECTION_PASS modules=2 entries=Kernel,Kernel local_sizes=4,8 distinct_routes=2 negative_controls=4")

def runtime(mode,path,reference):
    text=Path(path).read_text()
    marker="MSN_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3"
    old="MEC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3"
    require(text.count(marker)==1 and old not in text,"actual same-name pipeline census")
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    prior=json.loads(Path(reference).read_text())
    require(prior["run"]==47115043921 and prior["conclusion"]=="success","historical reference")
    expected=[(str(r["case"]),r["buffer"],r["bits"]) for r in prior["backends"][mode]["rows"]]
    require(len(rows)==24 and rows==expected,"prior exact raw-word parity")
    # Adapt only the topology marker in a temporary copy; the earlier numeric oracle is unchanged.
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)/"numeric.txt";temp.write_text(text.replace(marker,old))
        verify(mode,temp)
    print("MSN_PASS modules=2 identical_entry_name=Kernel cases=8 raw_words=480 historical_raw_parity=480 wrong_module=8 wrong_binding=8 wrong_local_size=5 admission=false")
if __name__=="__main__":
    if sys.argv[1]=="reflect":reflect(*sys.argv[2:])
    else:runtime(*sys.argv[1:])
