// Authored fixture-only event observer. Raw handles stay in ephemeral private trace.
std::mutex obs_mu;
int obs_fd=-1;
size_t obs_bytes=0;
bool obs_bad=false;
template<class T> uint64_t hid(T h){
    if constexpr(std::is_pointer_v<T>)return uint64_t(reinterpret_cast<uintptr_t>(h));
    else return uint64_t(h);
}
template<class... T> void trace(const char* op,T... xs) noexcept {
    std::lock_guard<std::mutex> l(obs_mu);
    if(obs_fd<0||obs_bad)return;
    try{
        std::ostringstream o;o<<op;((o<<' '<<xs),...);o<<'\n';auto s=o.str();
        if(s.size()>4096||obs_bytes+s.size()>1048576){obs_bad=true;return;}
        size_t off=0;while(off<s.size()){auto n=write(obs_fd,s.data()+off,s.size()-off);if(n<=0){obs_bad=true;return;}off+=size_t(n);}
        obs_bytes+=s.size();
    }catch(...){obs_bad=true;}
}
void obs_start(){
    const char* p=std::getenv("GT_SH_TEMPLATE_META_TRACE");if(!p)return;
    const std::string path(p),suffix="/gt-sh-template-metadata/trace.tsv";
    if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
    {std::lock_guard<std::mutex> l(obs_mu);
     if(obs_fd>=0){obs_bad=true;return;}
     obs_fd=open(p,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);}
    trace("BEGIN",1);
}
void obs_finish(){trace("END",1);std::lock_guard<std::mutex> l(obs_mu);if(obs_fd>=0)close(obs_fd);obs_fd=-1;}

#define META(h,api) auto d=dev(h);auto f=downstream<PFN_##api>(d,#api)
VKAPI_ATTR VkResult VKAPI_CALL meta_dsl(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    META(h,vkCreateDescriptorSetLayout);auto r=f(h,i,a,out);
    if(r==VK_SUCCESS){if(!i||i->pNext||i->bindingCount!=2||!i->pBindings){trace("BAD",1);return r;}
        trace("DSL",hid(*out),uint32_t(i->flags));
        for(uint32_t j=0;j<i->bindingCount;j++){auto& b=i->pBindings[j];if(b.pImmutableSamplers){trace("BAD",2);continue;}trace("SLOT",hid(*out),b.binding,uint32_t(b.descriptorType),b.descriptorCount,uint32_t(b.stageFlags));}}
    return r;
}
VKAPI_ATTR void VKAPI_CALL meta_dsl_drop(VkDevice h,VkDescriptorSetLayout l,const VkAllocationCallbacks* a){META(h,vkDestroyDescriptorSetLayout);f(h,l,a);trace("DSL_DROP",hid(l));}
VKAPI_ATTR VkResult VKAPI_CALL meta_pl(VkDevice h,const VkPipelineLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkPipelineLayout* out){META(h,vkCreatePipelineLayout);auto r=f(h,i,a,out);if(r==VK_SUCCESS){if(!i||i->pNext||i->flags||i->setLayoutCount!=1||!i->pSetLayouts||i->pushConstantRangeCount)trace("BAD",3);else trace("PL",hid(*out),hid(i->pSetLayouts[0]));}return r;}
VKAPI_ATTR void VKAPI_CALL meta_pl_drop(VkDevice h,VkPipelineLayout l,const VkAllocationCallbacks* a){META(h,vkDestroyPipelineLayout);f(h,l,a);trace("PL_DROP",hid(l));}
VKAPI_ATTR VkResult VKAPI_CALL meta_pool(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){META(h,vkCreateDescriptorPool);auto r=f(h,i,a,out);if(r==VK_SUCCESS){if(!i||i->pNext||i->flags||i->maxSets!=1)trace("BAD",4);else trace("POOL",hid(*out));}return r;}
VKAPI_ATTR void VKAPI_CALL meta_pool_drop(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){META(h,vkDestroyDescriptorPool);f(h,p,a);trace("POOL_DROP",hid(p));}
VKAPI_ATTR VkResult VKAPI_CALL meta_alloc(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){META(h,vkAllocateDescriptorSets);auto r=f(h,i,out);if(r==VK_SUCCESS){if(!i||i->pNext||i->descriptorSetCount!=1||!i->pSetLayouts)trace("BAD",5);else trace("SET",hid(i->descriptorPool),hid(*out),hid(i->pSetLayouts[0]));}return r;}
void meta_create(unsigned alias,const VkDescriptorUpdateTemplateCreateInfo* i,VkDescriptorUpdateTemplate out){
    if(!i||i->pNext||i->flags||i->descriptorUpdateEntryCount!=2||!i->pDescriptorUpdateEntries){trace("BAD",6);return;}
    bool push=i->templateType==VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_PUSH_DESCRIPTORS_KHR;
    if(!push&&i->templateType!=VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET){trace("BAD",7);return;}
    trace("T",alias,hid(out),uint32_t(push),push?hid(i->pipelineLayout):hid(i->descriptorSetLayout),push?uint32_t(i->pipelineBindPoint):0,push?i->set:0);
    for(uint32_t j=0;j<i->descriptorUpdateEntryCount;j++){auto& e=i->pDescriptorUpdateEntries[j];trace("E",hid(out),e.dstBinding,e.dstArrayElement,e.descriptorCount,uint32_t(e.descriptorType),e.offset,e.stride);}
}
#undef META
// Authored-only count observer: no descriptor data, handles, or memory exported.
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
void tpl_finish(){
    const char* raw=std::getenv("GT_SH_TEMPLATE_REPORT");if(!raw)return;
    std::string path(raw),suffix="/gt-sh-template-canary/trace.tsv";
    if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
    std::lock_guard<std::mutex> l(tpl_mu);
    std::string s="GT_SH_TEMPLATE_INVOCATION_V1\n";
    for(size_t j=0;j<tpl_n;j++){
        auto c=tpl_counts[j];
        s+=std::string(tpl_names[j])+" "+std::to_string(c.query)+" "+std::to_string(c.available)+" "+std::to_string(c.call)+" "+std::to_string(c.returned)+" "+std::to_string(c.success)+" "+std::to_string(c.missing)+"\n";
    }
    s+="END 1\n";exclusive_write(path,s.data(),s.size());
}
#define TPL_GET(index,handle,api) auto state=dev(handle);auto fn=state?downstream<PFN_##api>(state,#api):nullptr;tpl_enter(index,fn!=nullptr)
#define TPL_CREATE(index,wrapper,api) VKAPI_ATTR VkResult VKAPI_CALL wrapper(VkDevice h,const VkDescriptorUpdateTemplateCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorUpdateTemplate* out){TPL_GET(index,h,api);if(!fn)return VK_ERROR_EXTENSION_NOT_PRESENT;auto r=fn(h,i,a,out);tpl_exit(index,r==VK_SUCCESS);if(r==VK_SUCCESS)meta_create(index,i,*out);return r;}
#define TPL_UPDATE(index,wrapper,api) VKAPI_ATTR void VKAPI_CALL wrapper(VkDevice h,VkDescriptorSet s,VkDescriptorUpdateTemplate t,const void* p){TPL_GET(index,h,api);if(!fn)return;fn(h,s,t,p);tpl_exit(index,false);trace("UPDATE",index,hid(s),hid(t));}
#define TPL_DESTROY(index,wrapper,api) VKAPI_ATTR void VKAPI_CALL wrapper(VkDevice h,VkDescriptorUpdateTemplate t,const VkAllocationCallbacks* a){TPL_GET(index,h,api);if(!fn)return;fn(h,t,a);tpl_exit(index,false);trace("DROP",index,hid(t));}
TPL_CREATE(0,tpl_create,vkCreateDescriptorUpdateTemplate)
TPL_CREATE(1,tpl_create_khr,vkCreateDescriptorUpdateTemplateKHR)
TPL_UPDATE(2,tpl_update,vkUpdateDescriptorSetWithTemplate)
TPL_UPDATE(3,tpl_update_khr,vkUpdateDescriptorSetWithTemplateKHR)
TPL_DESTROY(4,tpl_destroy,vkDestroyDescriptorUpdateTemplate)
TPL_DESTROY(5,tpl_destroy_khr,vkDestroyDescriptorUpdateTemplateKHR)
VKAPI_ATTR void VKAPI_CALL tpl_push(VkCommandBuffer c,VkPipelineBindPoint b,VkPipelineLayout l,uint32_t set,uint32_t count,const VkWriteDescriptorSet* w){
    TPL_GET(6,c,vkCmdPushDescriptorSetKHR);if(!fn)return;fn(c,b,l,set,count,w);tpl_exit(6,false);trace("PUSH",hid(l),uint32_t(b),set,count);
}
VKAPI_ATTR void VKAPI_CALL tpl_push_template(VkCommandBuffer c,VkDescriptorUpdateTemplate t,VkPipelineLayout l,uint32_t set,const void* p){
    TPL_GET(7,c,vkCmdPushDescriptorSetWithTemplateKHR);if(!fn)return;fn(c,t,l,set,p);tpl_exit(7,false);trace("PUSH_T",hid(t),hid(l),set);
}
#undef TPL_CREATE
#undef TPL_UPDATE
#undef TPL_DESTROY
#undef TPL_GET
