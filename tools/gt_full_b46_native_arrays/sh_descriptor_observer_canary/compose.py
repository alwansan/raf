"""Generate a private authored-only Vulkan descriptor event observer from the pinned layer.
No memory mapping/content interception; no original capture path allowed.
"""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("observer_patch_anchor")
    s=s.replace(a,b)
once("#include <vector>","#include <vector>\n#include <sstream>\n#include <type_traits>")
once("PFN_vkVoidFunction device_intercept(const char*);",
     "PFN_vkVoidFunction device_intercept(const char*);\n"+Path(sys.argv[2]).read_text())
hooks={
"vkAllocateMemory":"obs_alloc","vkFreeMemory":"obs_free","vkCreateBuffer":"obs_buffer",
"vkDestroyBuffer":"obs_destroy_buffer","vkBindBufferMemory":"obs_bind_memory",
"vkCreateDescriptorSetLayout":"obs_dsl","vkDestroyDescriptorSetLayout":"obs_destroy_dsl",
"vkCreatePipelineLayout":"obs_pl","vkDestroyPipelineLayout":"obs_destroy_pl",
"vkCreateDescriptorPool":"obs_pool","vkDestroyDescriptorPool":"obs_destroy_pool",
"vkAllocateDescriptorSets":"obs_sets","vkUpdateDescriptorSets":"obs_update",
"vkCmdBindDescriptorSets":"obs_bind_sets","vkEndCommandBuffer":"obs_end_cmd",
"vkQueueSubmit":"obs_submit","vkResetDescriptorPool":"obs_reset_pool",
"vkFreeDescriptorSets":"obs_free_sets","vkResetCommandBuffer":"obs_reset_cmd",
"vkResetCommandPool":"obs_reset_cmd_pool","vkCmdExecuteCommands":"obs_execute",
}
once('"vkCmdBindPipeline","vkCmdDraw","vkCmdDrawIndexed"};',
     '"vkCmdBindPipeline","vkCmdDraw","vkCmdDrawIndexed",'+",".join('"'+k+'"' for k in hooks)+'};')
once('    HOOK("vkCmdDrawIndexed",draw_indexed);',
     '    HOOK("vkCmdDrawIndexed",draw_indexed);\n'+"\n".join('    HOOK("'+k+'",'+v+');' for k,v in hooks.items()))
once('std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;',
     'std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;obs_start();')
once('    if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader',
     '    obs_finish();if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader')
once('    if(result!=VK_SUCCESS)return result;\n    std::lock_guard<std::mutex> lock(mu);',
     '    if(result!=VK_SUCCESS)return result;\n    for(uint32_t j=0;j<n;j++)trace("PIPE",hid(out[j]),hid(c[j].layout));\n    std::lock_guard<std::mutex> lock(mu);')
once('    downstream<PFN_vkDestroyPipeline>(d,"vkDestroyPipeline")(h,p,a);',
     '    downstream<PFN_vkDestroyPipeline>(d,"vkDestroyPipeline")(h,p,a);trace("PIPE_DROP",hid(p));')
once('    return downstream<PFN_vkBeginCommandBuffer>(d,"vkBeginCommandBuffer")(c,i);',
     '    auto r=downstream<PFN_vkBeginCommandBuffer>(d,"vkBeginCommandBuffer")(c,i);if(r==VK_SUCCESS)trace("CMD_BEGIN",hid(c));return r;')
once('    downstream<PFN_vkFreeCommandBuffers>(d,"vkFreeCommandBuffers")(h,pool,n,c);',
     '    downstream<PFN_vkFreeCommandBuffers>(d,"vkFreeCommandBuffers")(h,pool,n,c);for(uint32_t j=0;j<n;j++)trace("CMD_DROP",hid(c[j]));')
once('    downstream<PFN_vkCmdBindPipeline>(d,"vkCmdBindPipeline")(c,point,p);',
     '    downstream<PFN_vkCmdBindPipeline>(d,"vkCmdBindPipeline")(c,point,p);trace("PIPE_BIND",hid(c),uint32_t(point),hid(p));')
once('    downstream<PFN_vkCmdDraw>(d,"vkCmdDraw")(c,n,inst,first,base);',
     '    downstream<PFN_vkCmdDraw>(d,"vkCmdDraw")(c,n,inst,first,base);trace("DRAW",hid(c),n,inst,first,base);')
once('    downstream<PFN_vkCmdDrawIndexed>(d,"vkCmdDrawIndexed")(c,n,inst,first,offset,base);',
     '    downstream<PFN_vkCmdDrawIndexed>(d,"vkCmdDrawIndexed")(c,n,inst,first,offset,base);trace("UNSUPPORTED",1);')
Path(sys.argv[3]).write_text(s)
