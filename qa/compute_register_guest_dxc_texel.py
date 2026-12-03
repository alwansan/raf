"""Actual pinned standalone DXC, explicit/unknown storage texel format route.
A compiler comparison, not the Unity directive's actual backend identity.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_formatless_texel import graph,admit,WANTED,caps
from compute_register_guest_texel_fallback import runtime as actual_runtime

def sources(root):
    s=Path("qa/compute_register_guest_dxc_texel.hlsl").read_text()
    for token in ('rgba32f','rgba16f'):
        require(s.count(f'[[vk::image_format("{token}")]]')==1,"exact source annotation")
    pattern=r'\[\[vk::image_format\("(rgba32f|rgba16f)"\)\]\]'
    raw,n=re.subn(pattern,'',s)
    unknown,k=re.subn(pattern,'[[vk::image_format("unknown")]]',s)
    require(n==k==2 and raw==re.sub(r'\[\[vk::image_format\("unknown"\)\]\]','',unknown),"only format attributes differ")
    inverse=unknown.replace('[[vk::image_format("unknown")]]','[[vk::image_format("rgba32f")]]',1)
    inverse=inverse.replace('[[vk::image_format("unknown")]]','[[vk::image_format("rgba16f")]]',1)
    require(inverse==s,"source exact inverse")
    (root/"tex-concrete.hlsl").write_text(s)
    (root/"tex-default.hlsl").write_text(raw)
    (root/"tex-unknown.hlsl").write_text(unknown)
    print("DXCTEX_SOURCE_PASS attributes=2 inverse_exact=true")
def structure(root):
    modules={n:(root/f"tex-{n}.spv").read_bytes() for n in ("direct","fallback","flag","default")}
    # Print actual compiler operands before any fixture-specific gate can fail.
    for n,b in modules.items():
        h,ins=decode(b)
        print("DXCTEX_RAW_TYPES "+json.dumps({"variant":n,"images":[i[1:] for i in ins if (i[0]&65535)==25],"capabilities":[i[1] for i in ins if (i[0]&65535)==17],"image_write_operands":[i[1:] for i in ins if (i[0]&65535)==99]},sort_keys=True),flush=True)
    result={}
    for n in ("direct","fallback","flag"):
        b=modules[n]
        depth=0 if n=="direct" else 2
        wanted={0:0,1:0} if n=="flag" else WANTED
        mask=None if n=="direct" else 0
        slots=admit(b,wanted,expected_depth=depth,expected_write_mask=mask)
        _,_,c=caps(b)
        require(set(c)==({"direct":{1,47},"fallback":{1,46,47},"flag":{1,46,47,56}}[n]),"pinned capability contract")
        result[n]={"formats":{k:v["format"] for k,v in slots.items()},"depth":depth,"capabilities":c}
    # Default DXC output is observed, never dispatched.
    _,_,slots=graph(modules["default"],expected_depth=2,expected_write_mask=0)
    require({k:v["format"] for k,v in slots.items()}=={0:1,1:1},"observed default format collapse")
    _,_,c=caps(modules["default"])
    require(set(c)=={1,46,47},"default capability contract")
    result["default"]={"formats":{k:v["format"] for k,v in slots.items()},"depth":2,"capabilities":c,"dispatched":False}
    def reject(label,b,wanted,depth,message,mask=0):
        try:admit(b,wanted,expected_depth=depth,expected_write_mask=mask)
        except ValueError as e:
            require(str(e)==message,"specific rejection: "+label+" "+str(e))
            print("DXCTEX_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("incorrectly admitted "+label)
    reject("wrong_formatless_contract",modules["flag"],WANTED,2,"format contract mismatch")
    reject("wrong_concrete_contract",modules["fallback"],{0:1,1:1},2,"format contract mismatch")
    reject("legacy_depth_policy",modules["fallback"],WANTED,0,"scalar storage texel buffer")
    reject("dxc_policy_on_glsl",modules["direct"],WANTED,2,"scalar storage texel buffer",mask=None)
    reject("default_wrong_concrete_contract",modules["default"],WANTED,2,"format contract mismatch")
    reject("legacy_write_policy",modules["fallback"],WANTED,2,"plain image write",mask=None)
    reject("dxc_write_policy_on_glsl",modules["direct"],WANTED,0,"plain image write")
    # Mutants are in memory only; no module rewrite is ever dispatched.
    h,ins=decode(modules["fallback"])
    for operand,value,label in ((4,1,"depth_comparison"),(7,1,"sampled_image")):
        changed=0;mut=[]
        for i in ins:
            j=i[:]
            if (i[0]&65535)==25:
                j[operand]=value;changed+=1
            mut.append(j)
        require(changed==2,"two concrete image type controls")
        reject(label,encode(h,mut),WANTED,2,"scalar storage texel buffer")
    # Negative modules are never validated or dispatched; they only test this gate.
    for label,tail in (("nonzero_image_mask",[1]),("extra_image_operand",[0,1])):
        mut=[];changed=0
        for i in ins:
            j=i[:]
            if (i[0]&65535)==99:
                require(len(i)==5 and i[4]==0,"pinned zero mask")
                j=i[:4]+tail
                j[0]=(len(j)<<16)|99
                changed+=1
            mut.append(j)
        require(changed==2,"two write mask controls")
        reject(label,encode(h,mut),WANTED,2,"plain image write")
    (root/"dxc-structure.json").write_text(json.dumps(result,indent=2)+"\n")
    print("DXCTEX_STRUCTURE "+json.dumps(result,sort_keys=True))
    print("DXCTEX_STRUCTURE_PASS explicit_formats=2 unknown_formats=2 negative_controls=11 default_dispatches=0 binary_rewrites=0")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="sources":sources(root)
    elif mode=="structure":structure(root)
    elif mode=="runtime":actual_runtime(root,sys.argv[3])
    else:raise ValueError("mode")
