"""Extend exact stage-prefix layer with independent sampler metadata; preserve all prior metrics."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1: raise ValueError("sampler_prefix_anchor: "+a)
    s=s.replace(a,b,1)
once("#include <vector>","#include <vector>\n#include <cmath>")
once("void meta_template_create(size_t alias,",inc+"\nvoid meta_template_create(size_t alias,")
# The existing meta mutex serializes layout, template, pool and set generations.
# Declarations are necessary before earlier wrappers and metadata implementations.
once("void meta_dsl(const VkDescriptorSetLayoutCreateInfo* i,VkDescriptorSetLayout h)", """void sam_dsl_locked(const VkDescriptorSetLayoutCreateInfo*,VkDescriptorSetLayout);
void sam_dsl_drop_locked(VkDescriptorSetLayout);
void sam_pool_locked(VkDescriptorPool);
void sam_pool_clear_locked(VkDescriptorPool,bool);
void sam_alloc_locked(const VkDescriptorSetAllocateInfo*,const VkDescriptorSet*);
void sam_free_locked(VkDescriptorPool,uint32_t,const VkDescriptorSet*);
void meta_dsl(const VkDescriptorSetLayoutCreateInfo* i,VkDescriptorSetLayout h)""")
once("meta_insert(meta_layouts,h,x);","meta_insert(meta_layouts,h,x);sam_dsl_locked(i,h);")
once("meta_layouts.erase(h);","meta_layouts.erase(h);sam_dsl_drop_locked(h);")
once("meta_insert(meta_pools,h,true);","meta_insert(meta_pools,h,true);sam_pool_locked(h);")
once("if(destroy)meta_pools.erase(h);","if(destroy)meta_pools.erase(h);sam_pool_clear_locked(h,destroy);")
once("MetaSet{i->descriptorPool,l,++meta_set_generation});}","MetaSet{i->descriptorPool,l,++meta_set_generation});}sam_alloc_locked(i,out);")
once("meta_sets.erase(i);}}});}","meta_sets.erase(i);}}sam_free_locked(p,n,sets);});}")
once("meta_insert(meta_templates,h,std::move(x));","meta_insert(meta_templates,h,std::move(x));sam_template_create_locked(i,h);")
once("meta_hit(M_UPDATE);meta_hit(alias==2?M_CORE_UPDATE:M_KHR_UPDATE);","meta_hit(M_UPDATE);meta_hit(alias==2?M_CORE_UPDATE:M_KHR_UPDATE);sam_template_update_locked(s,h);")
once("meta_hit(M_DESTROY);meta_hit(alias==4?M_CORE_DESTROY:M_KHR_DESTROY);","meta_hit(M_DESTROY);meta_hit(alias==4?M_CORE_DESTROY:M_KHR_DESTROY);sam_template_drop_locked(h);")
once("void slot_bind(uint32_t,uint32_t,const VkDescriptorSet*,uint32_t) noexcept;","void sam_write(uint32_t,const VkWriteDescriptorSet*,uint32_t,const VkCopyDescriptorSet*) noexcept;\nvoid sam_bind(uint32_t,uint32_t,const VkDescriptorSet*) noexcept;\nvoid slot_bind(uint32_t,uint32_t,const VkDescriptorSet*,uint32_t) noexcept;")
once("census_next(h,n,w,k,c);","census_next(h,n,w,k,c);sam_write(n,w,k,c);")
once("slot_bind(first,n,s,nd);stage_bind(h,p,l,first,n,s,nd);","slot_bind(first,n,s,nd);stage_bind(h,p,l,first,n,s,nd);sam_bind(first,n,s);")
once("fn(c,b,l,set,count,w);tpl_exit(6,false);","fn(c,b,l,set,count,w);tpl_exit(6,false);sam_push();")
once("fn(c,t,l,set,p);tpl_exit(7,false);","fn(c,t,l,set,p);tpl_exit(7,false);sam_push();")
once('"vkCmdDrawIndirect","vkCmdDrawIndexedIndirect","vkDestroyCommandPool"};','"vkCmdDrawIndirect","vkCmdDrawIndexedIndirect","vkDestroyCommandPool","vkCreateSampler","vkDestroySampler"};')
once('HOOK("vkDestroyCommandPool",stage_destroy_command_pool);','HOOK("vkDestroyCommandPool",stage_destroy_command_pool);\n    HOOK("vkCreateSampler",sam_create_api);\n    HOOK("vkDestroySampler",sam_destroy_api);')
once("if(!meta_active)return;stage_finish_locked();slot_finish_locked();","if(!meta_active)return;sam_finish_locked();stage_finish_locked();slot_finish_locked();")
once("bool stage_capture_locked();","bool stage_capture_locked();\nbool sam_capture_locked();")
once("!meta_active||meta_bad||!slot_capture_locked()||!stage_capture_locked()||","!meta_active||meta_bad||!slot_capture_locked()||!stage_capture_locked()||!sam_capture_locked()||")
Path(sys.argv[3]).write_text(s)
