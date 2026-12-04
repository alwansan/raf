"""Compare linked Vulkan entry and device-proc entry for the shader-free cache control.
Only use the API-reported size; never reload a diagnostic buffer.
"""
import hashlib,json,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_empty import parse

def generate(target):
    source=Path("qa/compute_register_guest_dxc_empty.c").read_bytes()
    original=source.decode()
    edits=[
        ("#include <vulkan/vulkan.h>","#define _GNU_SOURCE\n#include <vulkan/vulkan.h>\n#include <dlfcn.h>"),
        ("    VkPipelineCacheCreateInfo ci={","""    const char *route=getenv("DXCPROC_ROUTE");REQUIRE(route!=NULL);
    PFN_vkGetPipelineCacheData fn=NULL;
    if(strcmp(route,"linked")==0)fn=vkGetPipelineCacheData;
    else if(strcmp(route,"device")==0)fn=(PFN_vkGetPipelineCacheData)vkGetDeviceProcAddr(d,"vkGetPipelineCacheData");
    REQUIRE(fn!=NULL);
    Dl_info info={0};
    int known=dladdr((const void *)fn,&info);
    printf("DXCPROC_MODULE route=%s resolved=%d path=%s\\n",route,known!=0,known&&info.dli_fname?info.dli_fname:"unknown");
    VkPipelineCacheCreateInfo ci={"""),
        ("VK(vkGetPipelineCacheData(d,cache,&n,NULL))","VK(fn(d,cache,&n,NULL))"),
        ("VkResult rc=vkGetPipelineCacheData(d,cache,&actual,raw)","VkResult rc=fn(d,cache,&actual,raw)")
    ]
    val=original
    for a,b in edits:
        require(val.count(a)==1,"proc edit anchor")
        val=val.replace(a,b)
    inverse=val
    for a,b in reversed(edits):
        require(inverse.count(b)==1,"proc inverse anchor")
        inverse=inverse.replace(b,a)
    require(inverse.encode()==source,"exact source inverse")
    target.write_text(val)
    print("DXCPROC_DERIVATION_PASS edits=4 inverse_exact=true source_sha256="+hashlib.sha256(source).hexdigest())

def runtime(root,backend):
    import re
    cases=[("guest",root/"baseline/dxc-cache-policy.json")]
    if backend=="lavapipe":
        cases.append(("system-linux",root/"linux-reference/baseline/dxc-cache-policy.json"))
        mapped=json.loads((root/"mapped-reference/mapped-icd-comparison.json").read_text())
        if mapped["mapped_driver_execution_verified"]:
            cases.append(("mapped-linux",None))
    results={}
    for name,policy in cases:
        expected=json.loads(policy.read_text()) if policy else mapped["native_policy"]
        values={}
        for route in ("linked","device"):
            path=root/"proc-cache"/f"{name}-{route}.txt"
            text=path.read_text()
            module=re.findall(r"^DXCPROC_MODULE route=(\w+) resolved=([01]) path=(.+)$",text,re.M)
            require(len(module)==1 and module[0][0]==route,"proc route identity")
            observed=parse(path,expected)
            obj={"module_resolved":module[0][1]=="1","module_path":module[0][2],"observed":observed}
            if name=="mapped-linux":
                selected=json.loads((root/"mapped-reference/mapped-icd-discovery.json").read_text())["selected"]
                trace=(root/"proc-cache"/f"mapped-{route}-loader.txt").read_text(errors="replace")
                require(any(selected["path"] in line and "calling init:" in line for line in trace.splitlines()),"selected mapped ICD initialized")
                p=Path(obj["module_path"])
                obj["function_address_in_exact_mapped_icd"]=(obj["module_resolved"] and p.is_file() and p.resolve()==Path(selected["path"]).resolve() and hashlib.sha256(p.read_bytes()).hexdigest()==selected["sha256"])
            values[route]=obj
        results[name]={"routes":values,"observations_identical":values["linked"]["observed"]==values["device"]["observed"]}
    receipt={"backend":backend,"results":results,"shader_modules":0,"pipelines":0,"dispatches":0,"reloads":0,"game":False,"admission":False}
    (root/"proc-cache/receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("DXCPROC_RECEIPT "+json.dumps(receipt,sort_keys=True))
    print("DXCPROC_CONTROL_PASS routes_observed="+str(len(cases)*2)+" shader_modules=0 pipelines=0 dispatches=0 reloads=0")
if __name__=="__main__":
    if sys.argv[1]=="generate":generate(Path(sys.argv[2]))
    elif sys.argv[1]=="runtime":runtime(Path(sys.argv[2]),sys.argv[3])
    else:raise ValueError("mode")
