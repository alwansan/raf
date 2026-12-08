"""Authored-only patch of the pinned base layer. No original capture."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1: raise ValueError("sampler native anchor: "+a)
    s=s.replace(a,b,1)
# includes must be outside the anonymous namespace.
headers,body=inc.split("struct SamBinding",1)
once("#include <unistd.h>","#include <unistd.h>\n"+headers)
once("PFN_vkVoidFunction device_intercept(const char*);","PFN_vkVoidFunction device_intercept(const char*);\nstruct SamBinding"+body)
hooks={"vkCreateSampler":"sam_create","vkDestroySampler":"sam_destroy","vkCreateDescriptorSetLayout":"sam_dsl","vkDestroyDescriptorSetLayout":"sam_dsl_drop","vkCreateDescriptorPool":"sam_pool","vkDestroyDescriptorPool":"sam_pool_drop","vkResetDescriptorPool":"sam_pool_reset","vkAllocateDescriptorSets":"sam_alloc","vkFreeDescriptorSets":"sam_free","vkUpdateDescriptorSets":"sam_write","vkCreateDescriptorUpdateTemplate":"sam_template","vkUpdateDescriptorSetWithTemplate":"sam_update_template","vkDestroyDescriptorUpdateTemplate":"sam_drop_template","vkCmdBindDescriptorSets":"sam_bind"}
once('"vkCmdBindPipeline","vkCmdDraw","vkCmdDrawIndexed"};', '"vkCmdBindPipeline","vkCmdDraw","vkCmdDrawIndexed",'+",".join('"'+n+'"' for n in hooks)+'};')
once('    HOOK("vkCmdDrawIndexed",draw_indexed);','    HOOK("vkCmdDrawIndexed",draw_indexed);\n'+"\n".join('    HOOK("'+n+'",'+f+');' for n,f in hooks.items()))
once("std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;","std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;sam_start();")
once("    if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader","    sam_finish();if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader")
Path(sys.argv[3]).write_text(s)
