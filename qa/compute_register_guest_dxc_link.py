"""Strict authored linked DXC entry/descriptor route calibration.
No inference about original Unity selectors or kernel indices.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require,verify
from compute_same_name_metadata import decode

def name(words):
    raw=struct.pack("<"+"I"*len(words),*words)
    require(b"\0" in raw,"entry name terminator")
    return raw.split(b"\0",1)[0].decode("utf-8")

def routes(data,expected):
    h,ins=decode(data)
    op=lambda i:i[0]&65535
    entries=[(name(i[3:]),i[2]) for i in ins if op(i)==15 and i[1]==5]
    require(len(entries)==len(expected) and len({n for n,_ in entries})==len(entries),"unique compute entry names")
    require(sum(op(i)==15 for i in ins)==len(entries) and {n for n,_ in entries}==set(expected),"entry census")
    decorations={}
    for i in ins:
        if op(i)==71 and i[2] in (33,34):
            require(len(i)==4 and (i[1],i[2]) not in decorations,"unique descriptor decorations")
            decorations[i[1],i[2]]=i[3]
    desc={v:(decorations[v,34],b) for (v,d),b in decorations.items() if d==33}
    require(len(decorations)==2*len(desc) and all(s==0 and b in (0,1,3) for s,b in desc.values()),"descriptor set/slot census")
    variables={i[2]:i for i in ins if op(i)==59}
    pointers={i[1]:i for i in ins if op(i)==32}
    structs={i[1]:i for i in ins if op(i)==30}
    arrays={i[1]:i for i in ins if op(i)==29}
    uints={i[1] for i in ins if op(i)==21 and i[2:]==[32,0]}
    for v in desc:
        var=variables[v];ptr=pointers[var[1]]
        require(var[3]==ptr[2]==2 and len(ptr)==4,"Uniform storage buffer pointer")
        st=structs[ptr[3]]
        require(len(st)==3 and st[2] in arrays,"one runtime array member")
        arr=arrays[st[2]]
        require(len(arr)==3 and arr[2] in uints,"uint32 element")
        require(sum(op(i)==71 and i[1:]==[st[1],3] for i in ins)==1,"BufferBlock")
        require(sum(op(i)==71 and i[1:]==[arr[1],6,4] for i in ins)==1,"stride4")
        require(sum(op(i)==72 and i[1:]==[st[1],0,35,0] for i in ins)==1,"offset0")
    result={};used=set()
    for n,e in entries:
        size,out=expected[n]
        modes=[i[3:] for i in ins if op(i)==16 and i[1]==e and i[2]==17]
        require(modes==[[size,1,1]],"entry local size")
        starts=[k for k,i in enumerate(ins) if op(i)==54 and i[2]==e]
        require(len(starts)==1,"entry function")
        start=starts[0]
        stop=next(k for k in range(start+1,len(ins)) if op(ins[k])==56)
        body=ins[start:stop]
        require(not any(op(i)==57 for i in body),"no helper calls in authored optimized entry")
        accesses={i[2]:i[3] for i in body if op(i) in (65,66) and i[3] in desc}
        require(len(accesses)==2,"two direct storage accesses")
        reads=[accesses[i[3]] for i in body if op(i)==61 and i[3] in accesses]
        writes=[accesses[i[1]] for i in body if op(i)==62 and i[1] in accesses]
        require(len(reads)==len(writes)==1 and desc[reads[0]]==(0,0) and desc[writes[0]]==(0,out),"exact entry read/write graph")
        require(set(accesses.values())==set(reads+writes),"no extra access")
        used.update(reads+writes)
        result[n]={"local_size":[size,1,1],"read_binding":0,"write_binding":out,"read_var":reads[0],"write_var":writes[0]}
    require(used==set(desc),"all descriptor variables used in expected entries")
    require(sum(op(i)==54 for i in ins)==len(entries),"no extra functions")
    return result

def structure(root):
    a={"KernelA":(4,1)};b={"KernelB":(8,3)}
    for stem,expected in (("a",a),("b",b),("duplicate-b",{"KernelA":(8,3)}),("linked",{**a,**b})):
        actual=routes((root/f"{stem}.spv").read_bytes(),expected)
        print("DXCLINK_GRAPH "+json.dumps({"module":stem,"routes":actual},sort_keys=True))
    # The conflicting source module is separately valid; no duplicate-name
    # linked output is ever submitted to a device, even if tools accept it.
    rc=int((root/"duplicate-link-exit.txt").read_text())
    if rc==0:
        data=(root/"duplicate-linked.spv").read_bytes()
        _,ins=decode(data)
        names=[name(i[3:]) for i in ins if (i[0]&65535)==15]
        require(names==["KernelA","KernelA"],"actual duplicate linked entry names")
        try:routes(data,{**a,**b})
        except ValueError as e:require(str(e)=="unique compute entry names","specific duplicate rejection")
        else:raise ValueError("duplicate entry admitted")
        print("DXCLINK_DUPLICATE_REJECT stage=host_unique_name dispatch=false")
    else:
        require(rc==1,"expected linker rejection exit1")
        require("entry" in (root/"duplicate-link.txt").read_text().lower(),"linker entry diagnostic")
        print("DXCLINK_DUPLICATE_REJECT stage=linker dispatch=false")
    print("DXCLINK_STRUCTURE_PASS linked_entries=2 duplicate_dispatches=0")
def runtime(root,backend):
    p=root/"mec-runtime.txt"
    verify(backend,p)
    historical=json.loads(Path("qa/evidence/compute_entry_47115043921.json").read_text())["backends"][backend]["rows"]
    actual=[{"case":int(c),"buffer":label,"bits":bits} for c,label,bits in re.findall(r"^MEC_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",p.read_text(),re.M)]
    require(len(actual)==24 and actual==historical,"historical exact linked execution words")
    print("DXCLINK_RUNTIME_PASS dispatches=8 words=480 historical_equal=480 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="structure":structure(root)
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
