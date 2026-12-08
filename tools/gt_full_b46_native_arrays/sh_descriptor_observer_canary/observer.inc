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
    const char* p=std::getenv("GT_SH_DESCRIPTOR_TRACE_FILE");if(!p)return;
    const std::string path(p),suffix="/gt-sh-descriptor-observer/trace.tsv";
    if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
    {std::lock_guard<std::mutex> l(obs_mu);
     if(obs_fd>=0){obs_bad=true;return;}
     obs_fd=open(p,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);}
    trace("BEGIN",1);
}
void obs_finish(){trace("END",1);std::lock_guard<std::mutex> l(obs_mu);if(obs_fd>=0)close(obs_fd);obs_fd=-1;}
#define D(h,api) auto d=dev(h);auto f=downstream<PFN_##api>(d,#api)
VKAPI_ATTR VkResult VKAPI_CALL obs_alloc(VkDevice h,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* a,VkDeviceMemory* out){
    D(h,vkAllocateMemory);auto r=f(h,i,a,out);if(r==VK_SUCCESS)trace("MEM",hid(*out),i->allocationSize);return r;
}
VKAPI_ATTR void VKAPI_CALL obs_free(VkDevice h,VkDeviceMemory m,const VkAllocationCallbacks* a){
    D(h,vkFreeMemory);f(h,m,a);if(m)trace("MEM_DROP",hid(m));
}
VKAPI_ATTR VkResult VKAPI_CALL obs_buffer(VkDevice h,const VkBufferCreateInfo* i,const VkAllocationCallbacks* a,VkBuffer* out){
    D(h,vkCreateBuffer);auto r=f(h,i,a,out);if(r==VK_SUCCESS)trace("BUF",hid(*out),i->size,uint32_t(i->usage));return r;
}
VKAPI_ATTR void VKAPI_CALL obs_destroy_buffer(VkDevice h,VkBuffer b,const VkAllocationCallbacks* a){
    D(h,vkDestroyBuffer);f(h,b,a);if(b)trace("BUF_DROP",hid(b));
}
VKAPI_ATTR VkResult VKAPI_CALL obs_bind_memory(VkDevice h,VkBuffer b,VkDeviceMemory m,VkDeviceSize off){
    D(h,vkBindBufferMemory);auto r=f(h,b,m,off);if(r==VK_SUCCESS)trace("BUF_MEM",hid(b),hid(m),off);return r;
}
VKAPI_ATTR VkResult VKAPI_CALL obs_dsl(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    D(h,vkCreateDescriptorSetLayout);auto r=f(h,i,a,out);
    if(r==VK_SUCCESS){
        if(i->pNext||i->flags||i->bindingCount!=2){trace("UNSUPPORTED",2);return r;}
        trace("DSL",hid(*out),i->bindingCount);
        for(uint32_t j=0;j<i->bindingCount;j++){const auto& b=i->pBindings[j];trace("DSL_BIND",hid(*out),b.binding,uint32_t(b.descriptorType),b.descriptorCount,uint32_t(b.stageFlags),uint32_t(b.pImmutableSamplers!=nullptr));}
    }return r;
}
VKAPI_ATTR void VKAPI_CALL obs_destroy_dsl(VkDevice h,VkDescriptorSetLayout x,const VkAllocationCallbacks* a){
    D(h,vkDestroyDescriptorSetLayout);f(h,x,a);if(x)trace("DSL_DROP",hid(x));
}
VKAPI_ATTR VkResult VKAPI_CALL obs_pl(VkDevice h,const VkPipelineLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkPipelineLayout* out){
    D(h,vkCreatePipelineLayout);auto r=f(h,i,a,out);
    if(r==VK_SUCCESS){if(i->pNext||i->flags||i->setLayoutCount!=1||i->pushConstantRangeCount!=0)trace("UNSUPPORTED",3);else trace("PL",hid(*out),hid(i->pSetLayouts[0]));}return r;
}
VKAPI_ATTR void VKAPI_CALL obs_destroy_pl(VkDevice h,VkPipelineLayout x,const VkAllocationCallbacks* a){
    D(h,vkDestroyPipelineLayout);f(h,x,a);if(x)trace("PL_DROP",hid(x));
}
VKAPI_ATTR VkResult VKAPI_CALL obs_pool(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){
    D(h,vkCreateDescriptorPool);auto r=f(h,i,a,out);if(r==VK_SUCCESS)trace("POOL",hid(*out),i->maxSets,uint32_t(i->flags));return r;
}
VKAPI_ATTR void VKAPI_CALL obs_destroy_pool(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){
    D(h,vkDestroyDescriptorPool);f(h,p,a);if(p)trace("POOL_DROP",hid(p));
}
VKAPI_ATTR VkResult VKAPI_CALL obs_sets(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){
    D(h,vkAllocateDescriptorSets);auto r=f(h,i,out);
    if(r==VK_SUCCESS){if(i->pNext||i->descriptorSetCount!=2)trace("UNSUPPORTED",4);else for(uint32_t j=0;j<i->descriptorSetCount;j++)trace("SET",hid(i->descriptorPool),hid(out[j]),hid(i->pSetLayouts[j]));}return r;
}
VKAPI_ATTR void VKAPI_CALL obs_update(VkDevice h,uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c){
    D(h,vkUpdateDescriptorSets);f(h,n,w,k,c);
    if(n>64||k>64){trace("UNSUPPORTED",5);return;}
    for(uint32_t i=0;i<n;i++){const auto& x=w[i];
        if(x.pNext||x.descriptorCount!=1||!x.pBufferInfo||(x.descriptorType!=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER&&x.descriptorType!=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC)){trace("UNSUPPORTED",6);continue;}
        const auto& b=*x.pBufferInfo;
        trace("WRITE",hid(x.dstSet),x.dstBinding,x.dstArrayElement,x.descriptorCount,uint32_t(x.descriptorType),hid(b.buffer),b.offset,b.range);
    }
    for(uint32_t i=0;i<k;i++){const auto& x=c[i];if(x.pNext)trace("UNSUPPORTED",7);else trace("COPY",hid(x.srcSet),x.srcBinding,x.srcArrayElement,hid(x.dstSet),x.dstBinding,x.dstArrayElement,x.descriptorCount);}
}
VKAPI_ATTR void VKAPI_CALL obs_bind_sets(VkCommandBuffer c,VkPipelineBindPoint p,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd,const uint32_t* dyn){
    D(c,vkCmdBindDescriptorSets);f(c,p,l,first,n,sets,nd,dyn);
    if(p!=VK_PIPELINE_BIND_POINT_GRAPHICS||first!=0||n!=1||nd!=1||!sets||!dyn){trace("UNSUPPORTED",8);return;}
    trace("SET_BIND",hid(c),uint32_t(p),hid(l),first,hid(sets[0]),dyn[0]);
}
VKAPI_ATTR VkResult VKAPI_CALL obs_end_cmd(VkCommandBuffer c){
    D(c,vkEndCommandBuffer);auto r=f(c);if(r==VK_SUCCESS)trace("CMD_END",hid(c));return r;
}
VKAPI_ATTR VkResult VKAPI_CALL obs_submit(VkQueue q,uint32_t n,const VkSubmitInfo* i,VkFence fence){
    D(q,vkQueueSubmit);auto r=f(q,n,i,fence);
    if(r==VK_SUCCESS){
        if(n!=1||i[0].pNext||i[0].commandBufferCount!=1||i[0].waitSemaphoreCount||i[0].signalSemaphoreCount)trace("UNSUPPORTED",9);
        else trace("SUBMIT",hid(q),hid(i[0].pCommandBuffers[0]));
    }return r;
}
// Known unsupported lifetime/secondary paths are explicit nonadmissions in this authored fixture.
VKAPI_ATTR VkResult VKAPI_CALL obs_reset_pool(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags flags){D(h,vkResetDescriptorPool);auto r=f(h,p,flags);trace("UNSUPPORTED",10);return r;}
VKAPI_ATTR VkResult VKAPI_CALL obs_free_sets(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){D(h,vkFreeDescriptorSets);auto r=f(h,p,n,s);trace("UNSUPPORTED",11);return r;}
VKAPI_ATTR VkResult VKAPI_CALL obs_reset_cmd(VkCommandBuffer c,VkCommandBufferResetFlags flags){D(c,vkResetCommandBuffer);auto r=f(c,flags);trace("UNSUPPORTED",12);return r;}
VKAPI_ATTR VkResult VKAPI_CALL obs_reset_cmd_pool(VkDevice h,VkCommandPool p,VkCommandPoolResetFlags flags){D(h,vkResetCommandPool);auto r=f(h,p,flags);trace("UNSUPPORTED",13);return r;}
VKAPI_ATTR void VKAPI_CALL obs_execute(VkCommandBuffer c,uint32_t n,const VkCommandBuffer* s){D(c,vkCmdExecuteCommands);f(c,n,s);trace("UNSUPPORTED",14);}
#undef D
