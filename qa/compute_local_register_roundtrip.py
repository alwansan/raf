"""Narrow register-namespace roundtrip for the two previously accepted modules.
Require an independently specified reversible HLSL register-only change and
exact binary equality after restoring global bindings. Raw colliding modules
are never submitted to Vulkan. Not a general original-game register resolver.
"""
import collections,json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_dual import reflect
from compute_buffer_abi_gate import admit

GLOBAL_LOCAL={2:("b",0),7:("t",0),8:("t",1),9:("t",2),11:("u",0),13:("s",0),14:("s",1)}
PATTERN=r"(\bregister\s*\(\s*)([btus])(\d+)(\s*(?:,\s*space0\s*)?\))"
GLOBAL={(cls,slot):(cls,local) for slot,(cls,local) in GLOBAL_LOCAL.items()}
LOCAL={v:k for k,v in GLOBAL.items()}

def rewrite(text,mapping):
    seen=[]
    def change(m):
        key=(m[2],int(m[3]))
        require(key in mapping,"unexpected register declaration "+str(key))
        seen.append(key)
        cls,n=mapping[key]
        return m[1]+cls+str(n)+m[4]
    out=re.sub(PATTERN,change,text)
    require(collections.Counter(seen)==collections.Counter(mapping.keys()),"exact seven register declarations")
    return out

def sources(root):
    require(len(LOCAL)==7,"class-aware local identity")
    for v in ("a","b"):
        source=(root/f"rt-{v}.hlsl").read_text()
        local=rewrite(source,GLOBAL)
        require(local!=source and rewrite(local,LOCAL)==source,"register-only source inverse")
        (root/f"local-{v}.hlsl").write_text(local)
        print("REG_LOCAL_SOURCE "+json.dumps({"variant":v,"register_changes":7,"inverse_exact":True},sort_keys=True))

def binding_rows(data):
    h,ins=decode(data)
    rows={}
    for i in ins:
        if (i[0]&65535)==71 and len(i)>=3 and i[2]==33:
            require(len(i)==4 and i[1] not in rows,"unique binding decoration")
            rows[i[1]]=i[3]
    require(len(rows)==7,"seven bindings")
    return h,ins,rows

def normalize(data,baseline,slots):
    h,ins,raw=binding_rows(data)
    bh,bins,glob=binding_rows(baseline)
    require(glob==slots and len(set(glob.values()))==7,"independent baseline typed IDs")
    require(raw=={i:GLOBAL_LOCAL[b][1] for i,b in slots.items()},"class-local register witness")
    counts=sorted(collections.Counter(raw.values()).values())
    require(counts==[1,2,4],"expected binding collisions")
    require(h==bh and len(ins)==len(bins),"header/instruction census")
    out=[]
    for i in ins:
        if (i[0]&65535)==71 and len(i)==4 and i[2]==33:
            out.append(i[:3]+[slots[i[1]]])
        else:out.append(i)
    result=encode(h,out)
    require(result==baseline,"non-binding binary drift or wrong mapping")
    require(sum(a!=b for a,b in zip(ins,out))==7,"seven binding operand changes")
    return result,raw

def derive(root):
    results={}
    for v in ("a","b"):
        base=(root/f"rt-{v}.spv").read_bytes()
        require(admit(base),"baseline ABI")
        slots={int(k[1:]):b for k,b in reflect((root/f"rt-{v}.spvasm").read_text()).items()}
        raw=(root/f"local-{v}-raw.spv").read_bytes()
        restored,raw_slots=normalize(raw,base,slots)
        (root/f"local-{v}-normalized.spv").write_bytes(restored)
        # Baseline, raw and restored tested independently. Raw is not runnable
        # under the accepted layout, even if generic spirv-val accepts it.
        try:admit(raw)
        except ValueError as e:raw_reason=str(e)
        else:raise ValueError("raw colliding module admitted")
        h,ins,_=binding_rows(raw)
        bad_slots=slots.copy()
        a=next(i for i,b in slots.items() if b==8)
        b=next(i for i,b in slots.items() if b==9)
        bad_slots[a],bad_slots[b]=bad_slots[b],bad_slots[a]
        try:normalize(raw,base,bad_slots)
        except ValueError:pass
        else:raise ValueError("wrong typed slot mapping accepted")
        bad=[]
        for i in ins:
            if (i[0]&65535)==71 and len(i)==4 and i[2]==33 and i[1]==a:
                bad.append(i[:3]+[31])
            else:bad.append(i)
        try:normalize(encode(h,bad),base,slots)
        except ValueError:pass
        else:raise ValueError("wrong local register accepted")
        row={"variant":v,"raw_slots":raw_slots,"global_slots":slots,"collision_group_sizes":[1,2,4],"exact_baseline_bytes":True,"raw_rejected":raw_reason,"negative_controls":3}
        results[v]=row
        print("REG_LOCAL_NORMALIZED "+json.dumps(row,sort_keys=True))
    (root/"local-register-receipt.json").write_text(json.dumps({"variants":results,"guest":False,"admission":False},indent=2)+"\n")
    print("REG_LOCAL_PASS variants=2 register_changes=14 binding_operand_changes=14 exact_baseline_binaries=2 negative_controls=6 dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="sources":sources(root)
    elif sys.argv[1]=="derive":derive(root)
    else:raise ValueError("mode")
