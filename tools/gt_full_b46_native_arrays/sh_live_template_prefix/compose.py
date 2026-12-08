"""Extend exact core lifecycle composition with eight count-only optional entry points."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("template_prefix_anchor")
    s=s.replace(a,b,1)
once("void census_diag_snapshot(){","void tpl_capture9();\nvoid census_diag_snapshot(){")
once("if(s.size()<=16384)exclusive_write(\"/github/workspace/gt-mip-import-private/api-life-capture9.tsv\",s.data(),s.size());","if(s.size()<=16384&&exclusive_write(\"/github/workspace/gt-mip-import-private/api-life-capture9.tsv\",s.data(),s.size()))tpl_capture9();")
once("PFN_vkVoidFunction device_intercept(const char*);","PFN_vkVoidFunction device_intercept(const char*);\n"+inc)
once("std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;census_start();","for(size_t j=0;j<tpl_n;j++)if(tpl_allowed(c,j)){\n            const char* n=tpl_names[j];auto p=dg(*out,n);\n            if(p&&p!=device_intercept(n))d->next.emplace(n,p);\n        }\n        std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;census_start();")
once("census_finish();if(next)next(h,a);","census_finish();tpl_finish();if(next)next(h,a);")
once("    HOOK(\"vkCmdDrawIndexed\",draw_indexed);","    HOOK(\"vkCmdDrawIndexed\",draw_indexed);\n    HOOK(\"vkCreateDescriptorUpdateTemplate\",tpl_create);\n    HOOK(\"vkCreateDescriptorUpdateTemplateKHR\",tpl_create_khr);\n    HOOK(\"vkUpdateDescriptorSetWithTemplate\",tpl_update);\n    HOOK(\"vkUpdateDescriptorSetWithTemplateKHR\",tpl_update_khr);\n    HOOK(\"vkDestroyDescriptorUpdateTemplate\",tpl_destroy);\n    HOOK(\"vkDestroyDescriptorUpdateTemplateKHR\",tpl_destroy_khr);\n    HOOK(\"vkCmdPushDescriptorSetKHR\",tpl_push);\n    HOOK(\"vkCmdPushDescriptorSetWithTemplateKHR\",tpl_push_template);")
once("if(auto p=device_intercept(n))return d&&d->next.count(n)?p:nullptr;","if(auto p=device_intercept(n)){auto result=d&&d->next.count(n)?p:nullptr;tpl_query(n,result!=nullptr);return result;}")
Path(sys.argv[3]).write_text(s)
