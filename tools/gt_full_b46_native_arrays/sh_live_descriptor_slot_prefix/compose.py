"""Extend the exact generated generation layer; never change previous 39 metric definitions."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("slot_aggregate_anchor")
    s=s.replace(a,b,1)
once("void meta_template_create(size_t alias,",inc+"\nvoid meta_template_create(size_t alias,")
once("meta_hit(meta_type(e.descriptorType));","meta_hit(meta_type(e.descriptorType));slot_entry(e.descriptorType,e.descriptorCount);")
once("census_next(h,p,l,first,n,s,nd,d);","census_next(h,p,l,first,n,s,nd,d);slot_bind(first,n,s,nd);")
once("if(!meta_active)return;auto s=meta_report_locked();","if(!meta_active)return;slot_finish_locked();auto s=meta_report_locked();")
once("PFN_vkVoidFunction device_intercept(const char*);","void slot_bind(uint32_t,uint32_t,const VkDescriptorSet*,uint32_t) noexcept;\nPFN_vkVoidFunction device_intercept(const char*);")
once("std::string meta_report_locked();\nextern bool meta_active,meta_bad;","std::string meta_report_locked();\nbool slot_capture_locked();\nextern bool meta_active,meta_bad;")
once("!meta_active||meta_bad||s.size()>8192||m.size()>8192||","!meta_active||meta_bad||!slot_capture_locked()||s.size()>8192||m.size()>8192||")
Path(sys.argv[3]).write_text(s)
