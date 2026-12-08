"""Extend generated layer only for authored Vulkan slot metadata calibration."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("slot_native_anchor")
    s=s.replace(a,b,1)
once("void meta_template_create(size_t alias,",inc+"\nvoid meta_template_create(size_t alias,")
once("meta_hit(meta_type(e.descriptorType));","meta_hit(meta_type(e.descriptorType));slot_entry(e.descriptorType);")
once("census_next(h,p,l,first,n,s,nd,d);","census_next(h,p,l,first,n,s,nd,d);slot_bind(first,n,s,nd);")
once("if(!meta_active)return;auto s=meta_report_locked();","if(!meta_active)return;slot_finish_locked();auto s=meta_report_locked();")
# A declaration is needed before the earlier core bind wrapper.
once("PFN_vkVoidFunction device_intercept(const char*);","void slot_bind(uint32_t,uint32_t,const VkDescriptorSet*,uint32_t);\nPFN_vkVoidFunction device_intercept(const char*);")
Path(sys.argv[3]).write_text("#include <algorithm>\n"+s)
