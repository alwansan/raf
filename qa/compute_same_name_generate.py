#!/usr/bin/env python3
"""Split an accepted two-entry authored module, preserving each function body."""
import re
import sys
from pathlib import Path
p=Path(sys.argv[1])
asm=Path("qa/compute_entry_probe.spvasm").read_text()
for own,other in (("a","b"),("b","a")):
    data,n=re.subn(r"^Op(?:EntryPoint GLCompute|ExecutionMode|Name) %k"+other+r" .*\n","",asm,flags=re.M)
    if n!=3:raise ValueError("entry split")
    data,n=re.subn(r"^%k"+other+r" = OpFunction[^\n]*\n[\s\S]*?^OpFunctionEnd\n","",data,flags=re.M)
    if n!=1:raise ValueError("function split")
    old='"Kernel'+own.upper()+'"'
    if data.count(old)!=2:raise ValueError("name anchor")
    data=data.replace(old,'"Kernel"')
    if len(re.findall(r"^OpEntryPoint ",data,re.M))!=1 or len(re.findall(r" = OpFunction ",data))!=1:raise ValueError("module census")
    body=r"^%k"+own+r" = OpFunction[^\n]*\n[\s\S]*?^OpFunctionEnd\n"
    if re.search(body,data,re.M)[0]!=re.search(body,asm,re.M)[0]:raise ValueError("function body changed")
    (p/f"module_{own}.spvasm").write_text(data)
original=Path("qa/compute_entry_probe.c").read_text()
edits=[
  [
    "    VkShaderModule mod;VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(entry_spv),.pCode=entry_spv};\n    VK(vkCreateShaderModule(d,&mi,NULL,&mod));",
    "    VkShaderModule mod[2];\n    const uint32_t *codes[2]={entry_a_spv,entry_b_spv};\n    const size_t sizes[2]={sizeof(entry_a_spv),sizeof(entry_b_spv)};\n    for(unsigned k=0;k<2;k++){\n        VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizes[k],.pCode=codes[k]};\n        VK(vkCreateShaderModule(d,&mi,NULL,&mod[k]));\n    }\n    REQUIRE(mod[0]!=mod[1]);"
  ],
  [
    ".module=mod,.pName=entry[k]",
    ".module=mod[k],.pName=\"Kernel\""
  ],
  [
    "MEC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3",
    "MSN_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3"
  ],
  [
    "    vkDestroyShaderModule(d,mod,NULL);vkDestroyDescriptorPool(d,pool,NULL);",
    "    for(unsigned k=0;k<2;k++)vkDestroyShaderModule(d,mod[k],NULL);\n    vkDestroyDescriptorPool(d,pool,NULL);"
  ]
]
value=original
for old,new in edits:
    if value.count(old)!=1:raise ValueError("C anchor")
    value=value.replace(old,new)
back=value
for old,new in reversed(edits):
    if back.count(new)!=1:raise ValueError("reverse anchor")
    back=back.replace(new,old)
if back!=original:raise ValueError("C non-reversible")
(p/"compute_same_name.c").write_text(value)
print("MSN_DERIVATION_PASS modules=2 identical_entry_name=Kernel function_bodies_unchanged=2 native_edits=4 reversible=true")
