// Count-only observer extension: no descriptor data, handles, or memory exported.
struct TplCount { uint64_t query=0, available=0, call=0, returned=0, success=0, missing=0; };
constexpr size_t tpl_n=8;
const char* tpl_names[tpl_n]={"vkCreateDescriptorUpdateTemplate","vkCreateDescriptorUpdateTemplateKHR","vkUpdateDescriptorSetWithTemplate","vkUpdateDescriptorSetWithTemplateKHR","vkDestroyDescriptorUpdateTemplate","vkDestroyDescriptorUpdateTemplateKHR","vkCmdPushDescriptorSetKHR","vkCmdPushDescriptorSetWithTemplateKHR"};
TplCount tpl_counts[tpl_n]{};
std::mutex tpl_mu;
void tpl_query(const char* name,bool available){
    std::lock_guard<std::mutex> l(tpl_mu);
    for(size_t j=0;j<tpl_n;j++)if(std::strcmp(name,tpl_names[j])==0){++tpl_counts[j].query;if(available)++tpl_counts[j].available;return;}
}
void tpl_enter(size_t j,bool valid){std::lock_guard<std::mutex> l(tpl_mu);++tpl_counts[j].call;if(!valid)++tpl_counts[j].missing;}
void tpl_exit(size_t j,bool ok){std::lock_guard<std::mutex> l(tpl_mu);++tpl_counts[j].returned;if(ok)++tpl_counts[j].success;}
bool tpl_enabled(const VkDeviceCreateInfo* c,const char* ext){
    for(uint32_t j=0;j<c->enabledExtensionCount;j++)if(std::strcmp(c->ppEnabledExtensionNames[j],ext)==0)return true;
    return false;
}
bool tpl_allowed(const VkDeviceCreateInfo* c,size_t j){
    if(j==1||j==3||j==5)return tpl_enabled(c,VK_KHR_DESCRIPTOR_UPDATE_TEMPLATE_EXTENSION_NAME);
    if(j>=6)return tpl_enabled(c,VK_KHR_PUSH_DESCRIPTOR_EXTENSION_NAME);
    return true;
}
std::string tpl_report(){
    std::lock_guard<std::mutex> l(tpl_mu);
    std::string s="GT_SH_TEMPLATE_INVOCATION_V1\n";
    for(size_t j=0;j<tpl_n;j++){
        auto c=tpl_counts[j];
        s+=std::string(tpl_names[j])+" "+std::to_string(c.query)+" "+std::to_string(c.available)+" "+std::to_string(c.call)+" "+std::to_string(c.returned)+" "+std::to_string(c.success)+" "+std::to_string(c.missing)+"\n";
    }
    s+="END 1\n";return s;
}
void tpl_finish(){
    const char* raw=std::getenv("GT_SH_TEMPLATE_REPORT");if(!raw)return;
    std::string path(raw),suffix="/gt-sh-template-canary/trace.tsv";
    if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
    auto s=tpl_report();if(s.size()<=8192)exclusive_write(path,s.data(),s.size());
}
void tpl_capture9(){
    try{
        const char* raw=std::getenv("GT_SH_CAPTURE_DIR");
        if(!raw||std::strcmp(raw,"/github/workspace/gt-mip-import-private/vktrace")!=0)return;
        auto s=tpl_report();
        if(s.size()>8192||!exclusive_write("/github/workspace/gt-mip-import-private/api-life-template-capture9.tsv",s.data(),s.size()))census_fail();
    }catch(...){census_fail();}
}
#define TPL_GET(index,handle,api) auto state=dev(handle);auto fn=state?downstream<PFN_##api>(state,#api):nullptr;tpl_enter(index,fn!=nullptr)
#define TPL_CREATE(index,wrapper,api) VKAPI_ATTR VkResult VKAPI_CALL wrapper(VkDevice h,const VkDescriptorUpdateTemplateCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorUpdateTemplate* out){TPL_GET(index,h,api);if(!fn)return VK_ERROR_EXTENSION_NOT_PRESENT;auto r=fn(h,i,a,out);tpl_exit(index,r==VK_SUCCESS);return r;}
#define TPL_UPDATE(index,wrapper,api) VKAPI_ATTR void VKAPI_CALL wrapper(VkDevice h,VkDescriptorSet s,VkDescriptorUpdateTemplate t,const void* p){TPL_GET(index,h,api);if(!fn)return;fn(h,s,t,p);tpl_exit(index,false);}
#define TPL_DESTROY(index,wrapper,api) VKAPI_ATTR void VKAPI_CALL wrapper(VkDevice h,VkDescriptorUpdateTemplate t,const VkAllocationCallbacks* a){TPL_GET(index,h,api);if(!fn)return;fn(h,t,a);tpl_exit(index,false);}
TPL_CREATE(0,tpl_create,vkCreateDescriptorUpdateTemplate)
TPL_CREATE(1,tpl_create_khr,vkCreateDescriptorUpdateTemplateKHR)
TPL_UPDATE(2,tpl_update,vkUpdateDescriptorSetWithTemplate)
TPL_UPDATE(3,tpl_update_khr,vkUpdateDescriptorSetWithTemplateKHR)
TPL_DESTROY(4,tpl_destroy,vkDestroyDescriptorUpdateTemplate)
TPL_DESTROY(5,tpl_destroy_khr,vkDestroyDescriptorUpdateTemplateKHR)
VKAPI_ATTR void VKAPI_CALL tpl_push(VkCommandBuffer c,VkPipelineBindPoint b,VkPipelineLayout l,uint32_t set,uint32_t count,const VkWriteDescriptorSet* w){
    TPL_GET(6,c,vkCmdPushDescriptorSetKHR);if(!fn)return;fn(c,b,l,set,count,w);tpl_exit(6,false);
}
VKAPI_ATTR void VKAPI_CALL tpl_push_template(VkCommandBuffer c,VkDescriptorUpdateTemplate t,VkPipelineLayout l,uint32_t set,const void* p){
    TPL_GET(7,c,vkCmdPushDescriptorSetWithTemplateKHR);if(!fn)return;fn(c,t,l,set,p);tpl_exit(7,false);
}
#undef TPL_CREATE
#undef TPL_UPDATE
#undef TPL_DESTROY
#undef TPL_GET
