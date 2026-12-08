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
    const char* p=std::getenv("GT_SH_MULTISET_TRACE_FILE");if(!p)return;
    const std::string path(p),suffix="/gt-sh-multiset-observer/trace.tsv";
    if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
    {std::lock_guard<std::mutex> l(obs_mu);
     if(obs_fd>=0){obs_bad=true;return;}
     obs_fd=open(p,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);}
    trace("BEGIN",1);
}
void obs_finish(){trace("END",1);std::lock_guard<std::mutex> l(obs_mu);if(obs_fd>=0)close(obs_fd);obs_fd=-1;}
#define D(h,api) auto d=dev(h);auto f=downstream<PFN_##api>(d,#api)
VKAPI_ATTR VkResult VKAPI_CALL ms_dsl(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    D(h,vkCreateDescriptorSetLayout);auto r=f(h,i,a,out);if(r==VK_SUCCESS){
        if(i->pNext||i->flags||i->bindingCount<1||i->bindingCount>2){trace("BAD",1);return r;}
        trace("DSL",hid(*out),i->bindingCount);
        for(uint32_t j=0;j<i->bindingCount;j++){auto& b=i->pBindings[j];if(b.pImmutableSamplers||b.stageFlags!=VK_SHADER_STAGE_FRAGMENT_BIT){trace("BAD",2);continue;}trace("SLOT",hid(*out),b.binding,uint32_t(b.descriptorType),b.descriptorCount);}
    }return r;
}
VKAPI_ATTR void VKAPI_CALL ms_dsl_drop(VkDevice h,VkDescriptorSetLayout l,const VkAllocationCallbacks* a){D(h,vkDestroyDescriptorSetLayout);f(h,l,a);trace("DSL_DROP",hid(l));}
VKAPI_ATTR VkResult VKAPI_CALL ms_pl(VkDevice h,const VkPipelineLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkPipelineLayout* out){
    D(h,vkCreatePipelineLayout);auto r=f(h,i,a,out);if(r==VK_SUCCESS){if(i->pNext||i->flags||i->setLayoutCount!=2||i->pushConstantRangeCount)trace("BAD",3);else trace("PL",hid(*out),hid(i->pSetLayouts[0]),hid(i->pSetLayouts[1]));}return r;
}
VKAPI_ATTR void VKAPI_CALL ms_pl_drop(VkDevice h,VkPipelineLayout p,const VkAllocationCallbacks* a){D(h,vkDestroyPipelineLayout);f(h,p,a);trace("PL_DROP",hid(p));}
VKAPI_ATTR VkResult VKAPI_CALL ms_pool(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){D(h,vkCreateDescriptorPool);auto r=f(h,i,a,out);if(r==VK_SUCCESS){if(i->pNext||i->flags||i->maxSets!=2)trace("BAD",4);else trace("DP",hid(*out));}return r;}
VKAPI_ATTR void VKAPI_CALL ms_pool_drop(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){D(h,vkDestroyDescriptorPool);f(h,p,a);trace("DP_DROP",hid(p));}
VKAPI_ATTR VkResult VKAPI_CALL ms_alloc(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){D(h,vkAllocateDescriptorSets);auto r=f(h,i,out);if(r==VK_SUCCESS){if(i->pNext||i->descriptorSetCount!=2)trace("BAD",5);else for(uint32_t j=0;j<2;j++)trace("SET",hid(i->descriptorPool),hid(out[j]),hid(i->pSetLayouts[j]));}return r;}
VKAPI_ATTR void VKAPI_CALL ms_update(VkDevice h,uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c){
    D(h,vkUpdateDescriptorSets);f(h,n,w,k,c);
    if(k||n!=3||!w){trace("BAD",6);return;}
    for(uint32_t i=0;i<n;i++){auto& x=w[i];if(x.pNext||x.descriptorType!=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC||!x.pBufferInfo||x.descriptorCount<1||x.descriptorCount>2){trace("BAD",7);continue;}
        for(uint32_t j=0;j<x.descriptorCount;j++){auto& b=x.pBufferInfo[j];trace("WRITE",hid(x.dstSet),x.dstBinding,x.dstArrayElement+j,hid(b.buffer),b.offset,b.range);}
    }
}
VKAPI_ATTR void VKAPI_CALL ms_bind(VkCommandBuffer c,VkPipelineBindPoint p,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd,const uint32_t* dyn){
    D(c,vkCmdBindDescriptorSets);f(c,p,l,first,n,sets,nd,dyn);
    if(p!=VK_PIPELINE_BIND_POINT_GRAPHICS||n<1||n>2||nd<1||nd>4||!sets||!dyn){trace("BAD",8);return;}
    std::ostringstream row;for(uint32_t j=0;j<n;j++)row<<' '<<hid(sets[j]);for(uint32_t j=0;j<nd;j++)row<<' '<<dyn[j];
    trace("BIND",hid(c),hid(l),first,n,nd,row.str().substr(1));
}
VKAPI_ATTR VkResult VKAPI_CALL ms_cp(VkDevice h,const VkCommandPoolCreateInfo* i,const VkAllocationCallbacks* a,VkCommandPool* out){D(h,vkCreateCommandPool);auto r=f(h,i,a,out);if(r==VK_SUCCESS){if(i->pNext||i->flags)trace("BAD",9);else trace("CP",hid(*out));}return r;}
VKAPI_ATTR void VKAPI_CALL ms_cp_drop(VkDevice h,VkCommandPool p,const VkAllocationCallbacks* a){D(h,vkDestroyCommandPool);f(h,p,a);trace("CP_DROP",hid(p));}
VKAPI_ATTR VkResult VKAPI_CALL ms_cp_reset(VkDevice h,VkCommandPool p,VkCommandPoolResetFlags flags){D(h,vkResetCommandPool);auto r=f(h,p,flags);if(r==VK_SUCCESS){if(flags)trace("BAD",10);else trace("RESET",hid(p));}return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_cmd_alloc(VkDevice h,const VkCommandBufferAllocateInfo* i,VkCommandBuffer* out){D(h,vkAllocateCommandBuffers);auto r=f(h,i,out);if(r==VK_SUCCESS){if(i->pNext||i->commandBufferCount!=1)trace("BAD",11);else trace("CMD",hid(i->commandPool),hid(*out),uint32_t(i->level));}return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_end(VkCommandBuffer c){D(c,vkEndCommandBuffer);auto r=f(c);if(r==VK_SUCCESS)trace("CMD_END",hid(c));return r;}
VKAPI_ATTR void VKAPI_CALL ms_execute(VkCommandBuffer c,uint32_t n,const VkCommandBuffer* s){D(c,vkCmdExecuteCommands);f(c,n,s);if(n!=1||!s)trace("BAD",12);else trace("EXEC",hid(c),hid(s[0]));}
VKAPI_ATTR VkResult VKAPI_CALL ms_submit(VkQueue q,uint32_t n,const VkSubmitInfo* i,VkFence fence){D(q,vkQueueSubmit);auto r=f(q,n,i,fence);if(r==VK_SUCCESS){if(n!=1||!i||i[0].pNext||i[0].commandBufferCount!=1||i[0].waitSemaphoreCount||i[0].signalSemaphoreCount||fence)trace("BAD",13);else trace("SUBMIT",hid(q),hid(i[0].pCommandBuffers[0]));}return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_wait(VkQueue q){D(q,vkQueueWaitIdle);auto r=f(q);if(r==VK_SUCCESS)trace("WAIT",hid(q));return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_dp_reset(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags flags){D(h,vkResetDescriptorPool);auto r=f(h,p,flags);trace("BAD",14);return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_ds_free(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){D(h,vkFreeDescriptorSets);auto r=f(h,p,n,s);trace("BAD",15);return r;}
VKAPI_ATTR VkResult VKAPI_CALL ms_cmd_reset(VkCommandBuffer c,VkCommandBufferResetFlags flags){D(c,vkResetCommandBuffer);auto r=f(c,flags);trace("BAD",16);return r;}
#undef D
