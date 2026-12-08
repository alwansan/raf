"""Apply exact authored metadata hooks after pinned template invocation composition."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("template_metadata_anchor")
    s=s.replace(a,b,1)
once("#include <vector>","#include <vector>\n#include <sstream>\n#include <type_traits>")
once("\"vkCmdBindPipeline\",\"vkCmdDraw\",\"vkCmdDrawIndexed\"};","\"vkCmdBindPipeline\",\"vkCmdDraw\",\"vkCmdDrawIndexed\",\"vkCreateDescriptorSetLayout\",\"vkDestroyDescriptorSetLayout\",\"vkCreatePipelineLayout\",\"vkDestroyPipelineLayout\",\"vkCreateDescriptorPool\",\"vkDestroyDescriptorPool\",\"vkAllocateDescriptorSets\"};")
once("    HOOK(\"vkCmdDrawIndexed\",draw_indexed);","    HOOK(\"vkCmdDrawIndexed\",draw_indexed);\n    HOOK(\"vkCreateDescriptorSetLayout\",meta_dsl);\n    HOOK(\"vkDestroyDescriptorSetLayout\",meta_dsl_drop);\n    HOOK(\"vkCreatePipelineLayout\",meta_pl);\n    HOOK(\"vkDestroyPipelineLayout\",meta_pl_drop);\n    HOOK(\"vkCreateDescriptorPool\",meta_pool);\n    HOOK(\"vkDestroyDescriptorPool\",meta_pool_drop);\n    HOOK(\"vkAllocateDescriptorSets\",meta_alloc);")
once("        std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;","        std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;obs_start();")
once("    tpl_finish();if(next)next(h,a);","    obs_finish();tpl_finish();if(next)next(h,a);")
Path(sys.argv[2]).write_text(s)
