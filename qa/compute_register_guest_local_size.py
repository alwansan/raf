"""Authored local-size ABA: distinguish shader metadata from host coverage.
Not a Unity GetKernelThreadGroupSizes or original RAFT reproduction.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode
from compute_register_guest_cb_dynamic import layout,verify

PAT=r"(\[\s*numthreads\s*\(\s*)([0-9]+)(\s*,\s*1\s*,\s*1\s*\)\s*\])"
def rename(s,n):
    ms=list(re.finditer(PAT,s))
    require(len(ms)==1,"single authored numthreads")
    m=ms[0]
    return s[:m.start(2)]+str(n)+s[m.end(2):]
def sources(root):
    src=(root/"dyn-roundtrip.hlsl").read_text()
    require(rename(src,4)==src,"baseline local size 4")
    variant=rename(src,2)
    require(variant!=src and rename(variant,4)==src,"exact source inverse")
    (root/"dyn-small.hlsl").write_text(variant)
    (root/"dyn-restored.hlsl").write_text(rename(variant,4))
    print("LOCAL_SOURCE_PASS exact_inverse=true")
def local(data):
    h,ins=decode(data)
    modes=[i for i in ins if (i[0]&65535)==16 and i[2]==17]
    entries=[i for i in ins if (i[0]&65535)==15]
    require(len(entries)==1 and entries[0][1]==5,"single compute entry")
    require(len(modes)==1 and len(modes[0])==6 and modes[0][1]==entries[0][2],"unique literal LocalSize")
    require(not any((i[0]&65535)==331 for i in ins),"no ExecutionModeId")
    return modes[0][3:],h,[i for i in ins if i is not modes[0]]
def cover(x,groups,active=13):
    require(x>0 and groups>0 and groups*x>=active,"host dispatch undercoverage")
    require(groups==(active+x-1)//x,"exact ceil division")
def structure(root):
    modules={n:(root/f"dyn-{n}.spv").read_bytes() for n in ("roundtrip","small","restored")}
    base=modules["roundtrip"]
    size,bh,bi=local(base)
    require(size==[4,1,1],"baseline local size")
    for n,x in (("roundtrip",4),("small",2),("restored",4)):
        data=modules[n]
        xyz,h,ins=local(data)
        require(xyz==[x,1,1] and h==bh and ins==bi,"only literal LocalSize drift")
        require(layout(data)==layout(base),"dynamic ABI and sampled pairs")
        reflection=json.loads((root/f"dyn-{n}-reflect.json").read_text())
        entries=reflection["entryPoints"]
        require(len(entries)==1 and entries[0]["name"]=="Kernel" and entries[0]["mode"]=="comp","reflected entry identity")
        require(entries[0]["workgroup_size"]==xyz,"reflection vs SPIR-V local size")
        groups=(13+x-1)//x
        cover(x,groups)
        print("LOCAL_STRUCTURE "+json.dumps({"variant":n,"local":xyz,"groups":groups,"active":13,"invocations":x*groups},sort_keys=True))
    require(modules["restored"]==base,"binary inverse")
    for x,g in ((2,4),(4,3),(2,8)):
        try:cover(x,g)
        except ValueError:print(f"LOCAL_HOST_REJECT x={x} groups={g} dispatch=false")
        else:raise ValueError("wrong dispatch accepted")
    print("LOCAL_STRUCTURE_PASS exact_inverse=true negative_controls=3")
def runtime(root,backend):
    hist=json.loads(Path("qa/evidence/compute_register_guest_cb_dynamic_47196675375.json").read_text())["actual_direct_rows"]
    for variant,x,g in (("roundtrip",4,4),("small",2,7),("restored",4,4)):
        p=root/f"nsg-{variant}-runtime.txt"
        t=p.read_text()
        require(t.count(f"LOCAL_HOST_PLAN local={x} groups={g} active=13")==1,"host plan")
        require(t.count(f"LOCAL_DISPATCH groups={g}")==15,"actual dispatch census")
        verify(p,backend)
        rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^DYN_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",t,re.M)]
        require(rows==hist,"historical raw bytes")
    print("LOCAL_RUNTIME_PASS dispatches=45 words=5400 historical_equal=5400 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="sources":sources(root)
    elif mode=="structure":structure(root)
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
