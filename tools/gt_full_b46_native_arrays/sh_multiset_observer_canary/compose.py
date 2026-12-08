"""Exact authored-only layer composition; no shader capture or memory interception."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("multiset_observer_anchor")
    s=s.replace(a,b)
once("#include <vector>","#include <vector>\n#include <sstream>\n#include <type_traits>")
once("const char* root=std::getenv(\"GT_SH_CAPTURE_DIR\");","const char* root=nullptr; // Disable shader capture completely in authored observer.")
once("PFN_vkVoidFunction device_intercept(const char*);","PFN_vkVoidFunction device_intercept(const char*);\n"+inc)
once("\"vkCmdBindPipeline\",\"vkCmdDraw\",\"vkCmdDrawIndexed\"};","\"vkCmdBindPipeline\",\"vkCmdDraw\",\"vkCmdDrawIndexed\",\"vkCreateDescriptorSetLayout\",\"vkDestroyDescriptorSetLayout\",\"vkCreatePipelineLayout\",\"vkDestroyPipelineLayout\",\"vkCreateDescriptorPool\",\"vkDestroyDescriptorPool\",\"vkAllocateDescriptorSets\",\"vkUpdateDescriptorSets\",\"vkCmdBindDescriptorSets\",\"vkCreateCommandPool\",\"vkDestroyCommandPool\",\"vkResetCommandPool\",\"vkAllocateCommandBuffers\",\"vkEndCommandBuffer\",\"vkCmdExecuteCommands\",\"vkQueueSubmit\",\"vkQueueWaitIdle\",\"vkResetDescriptorPool\",\"vkFreeDescriptorSets\",\"vkResetCommandBuffer\"};")
once("    HOOK(\"vkCmdDrawIndexed\",draw_indexed);","    HOOK(\"vkCmdDrawIndexed\",draw_indexed);\n    HOOK(\"vkCreateDescriptorSetLayout\",ms_dsl);\n    HOOK(\"vkDestroyDescriptorSetLayout\",ms_dsl_drop);\n    HOOK(\"vkCreatePipelineLayout\",ms_pl);\n    HOOK(\"vkDestroyPipelineLayout\",ms_pl_drop);\n    HOOK(\"vkCreateDescriptorPool\",ms_pool);\n    HOOK(\"vkDestroyDescriptorPool\",ms_pool_drop);\n    HOOK(\"vkAllocateDescriptorSets\",ms_alloc);\n    HOOK(\"vkUpdateDescriptorSets\",ms_update);\n    HOOK(\"vkCmdBindDescriptorSets\",ms_bind);\n    HOOK(\"vkCreateCommandPool\",ms_cp);\n    HOOK(\"vkDestroyCommandPool\",ms_cp_drop);\n    HOOK(\"vkResetCommandPool\",ms_cp_reset);\n    HOOK(\"vkAllocateCommandBuffers\",ms_cmd_alloc);\n    HOOK(\"vkEndCommandBuffer\",ms_end);\n    HOOK(\"vkCmdExecuteCommands\",ms_execute);\n    HOOK(\"vkQueueSubmit\",ms_submit);\n    HOOK(\"vkQueueWaitIdle\",ms_wait);\n    HOOK(\"vkResetDescriptorPool\",ms_dp_reset);\n    HOOK(\"vkFreeDescriptorSets\",ms_ds_free);\n    HOOK(\"vkResetCommandBuffer\",ms_cmd_reset);")
once("std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;","std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;obs_start();")
once("    if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader","    obs_finish();if(next)next(h,a);\n}\nVKAPI_ATTR VkResult VKAPI_CALL create_shader")
once("    if(result!=VK_SUCCESS)return result;\n    std::lock_guard<std::mutex> lock(mu);","    if(result!=VK_SUCCESS)return result;\n    for(uint32_t j=0;j<n;j++)trace(\"PIPE\",hid(out[j]),hid(c[j].layout));\n    std::lock_guard<std::mutex> lock(mu);")
once("    downstream<PFN_vkDestroyPipeline>(d,\"vkDestroyPipeline\")(h,p,a);","    downstream<PFN_vkDestroyPipeline>(d,\"vkDestroyPipeline\")(h,p,a);trace(\"PIPE_DROP\",hid(p));")
once("    return downstream<PFN_vkBeginCommandBuffer>(d,\"vkBeginCommandBuffer\")(c,i);","    auto r=downstream<PFN_vkBeginCommandBuffer>(d,\"vkBeginCommandBuffer\")(c,i);if(r==VK_SUCCESS)trace(\"CMD_BEGIN\",hid(c));return r;")
once("    downstream<PFN_vkFreeCommandBuffers>(d,\"vkFreeCommandBuffers\")(h,pool,n,c);","    downstream<PFN_vkFreeCommandBuffers>(d,\"vkFreeCommandBuffers\")(h,pool,n,c);for(uint32_t j=0;j<n;j++)trace(\"CMD_DROP\",hid(pool),hid(c[j]));")
once("    downstream<PFN_vkCmdBindPipeline>(d,\"vkCmdBindPipeline\")(c,point,p);","    downstream<PFN_vkCmdBindPipeline>(d,\"vkCmdBindPipeline\")(c,point,p);trace(\"PIPE_BIND\",hid(c),uint32_t(point),hid(p));")
once("    downstream<PFN_vkCmdDraw>(d,\"vkCmdDraw\")(c,n,inst,first,base);","    downstream<PFN_vkCmdDraw>(d,\"vkCmdDraw\")(c,n,inst,first,base);trace(\"DRAW\",hid(c),n,inst,first,base);")
once("    downstream<PFN_vkCmdDrawIndexed>(d,\"vkCmdDrawIndexed\")(c,n,inst,first,offset,base);","    downstream<PFN_vkCmdDrawIndexed>(d,\"vkCmdDrawIndexed\")(c,n,inst,first,offset,base);trace(\"BAD\",17);")
Path(sys.argv[3]).write_text(s)
