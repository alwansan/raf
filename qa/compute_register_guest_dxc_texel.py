"""Actual pinned standalone DXC, explicit/unknown storage texel format route.
A compiler comparison, not the Unity directive's actual backend identity.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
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
    def data(n):return (root/f"tex-{n}.spv").read_bytes()
    result={}
    for n in ("direct","fallback","flag"):
        b=data(n)
        wanted={0:0,1:0} if n=="flag" else WANTED
        slots=admit(b,wanted)
        _,_,c=caps(b)
        require(55 not in c and (56 in c)==(n=="flag"),"write-only capability contract")
        result[n]={"formats":{k:v["format"] for k,v in slots.items()},"capabilities":c}
    # Default DXC output is observed separately, never dispatched regardless
    # of whether the inferred formats happen to be compatible.
    _,_,slots=graph(data("default"))
    _,_,c=caps(data("default"))
    result["default"]={"formats":{k:v["format"] for k,v in slots.items()},"capabilities":c,"dispatched":False}
    for n,wanted in (("flag",WANTED),("fallback",{0:1,1:1})):
        try:admit(data(n),wanted)
        except ValueError as e:require(str(e)=="format contract mismatch","specific wrong format rejection")
        else:raise ValueError("wrong host format admitted")
    (root/"dxc-structure.json").write_text(json.dumps(result,indent=2)+"\n")
    print("DXCTEX_STRUCTURE "+json.dumps(result,sort_keys=True))
    print("DXCTEX_STRUCTURE_PASS explicit_formats=2 unknown_formats=2 negative_controls=2 default_dispatches=0")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="sources":sources(root)
    elif mode=="structure":structure(root)
    elif mode=="runtime":actual_runtime(root,sys.argv[3])
    else:raise ValueError("mode")
