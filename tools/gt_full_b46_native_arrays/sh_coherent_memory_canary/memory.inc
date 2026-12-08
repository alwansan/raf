// Strict single-device authored fixture subset. Never read unmapped or unknown ranges.
// Only the eight known 32-byte uniform slots are read; never read padding or other buffers.
struct MemState {VkDeviceSize size{},off{},extent{};VkMemoryPropertyFlags flags{};const unsigned char* mapped{};};
struct UniformState {VkDeviceSize size{},off{};VkDeviceMemory mem{};};
std::mutex mem_mu;
VkPhysicalDeviceMemoryProperties props{};
std::unordered_map<VkDeviceMemory,MemState> tracked_mem;
std::unordered_map<VkBuffer,UniformState> tracked_uniform;
bool memory_on=false;
void memory_init(const Instance& i,VkPhysicalDevice gpu){
    if(obs_fd<0)return;
    auto f=reinterpret_cast<PFN_vkGetPhysicalDeviceMemoryProperties>(i.gipa(i.instance,"vkGetPhysicalDeviceMemoryProperties"));
    if(!f){trace("UNSUPPORTED",22);return;}
    f(gpu,&props);if(props.memoryTypeCount==0||props.memoryTypeCount>VK_MAX_MEMORY_TYPES){trace("UNSUPPORTED",23);return;}
    memory_on=true;
}
void memory_finish(){
    if(memory_on&&(!tracked_mem.empty()||!tracked_uniform.empty()))trace("UNSUPPORTED",24);
    memory_on=false;
}
void memory_add(VkDeviceMemory m,const VkMemoryAllocateInfo* i){
    if(!memory_on)return;std::lock_guard<std::mutex> l(mem_mu);
    if(i->pNext||i->memoryTypeIndex>=props.memoryTypeCount||i->allocationSize==0||tracked_mem.size()>=64||tracked_mem.count(m)){trace("UNSUPPORTED",25);return;}
    auto f=props.memoryTypes[i->memoryTypeIndex].propertyFlags;
    tracked_mem.emplace(m,MemState{i->allocationSize,0,0,f,nullptr});
    trace("MEM_TYPE",hid(m),uint32_t(f));
}
void memory_remove(VkDeviceMemory m){
    if(!memory_on)return;std::lock_guard<std::mutex> l(mem_mu);
    auto i=tracked_mem.find(m);if(i==tracked_mem.end()||i->second.mapped){trace("UNSUPPORTED",26);return;}
    tracked_mem.erase(i);
}
void uniform_add(VkBuffer b,const VkBufferCreateInfo* i){
    if(!memory_on||!(i->usage&VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT))return;std::lock_guard<std::mutex> l(mem_mu);
    if(i->pNext||i->usage!=VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT||i->size==0||tracked_uniform.size()>=4||tracked_uniform.count(b)){trace("UNSUPPORTED",27);return;}
    tracked_uniform.emplace(b,UniformState{i->size,0,VK_NULL_HANDLE});
}
void uniform_remove(VkBuffer b){
    if(!memory_on)return;std::lock_guard<std::mutex> l(mem_mu);tracked_uniform.erase(b);
}
void uniform_bind(VkBuffer b,VkDeviceMemory m,VkDeviceSize off){
    if(!memory_on)return;std::lock_guard<std::mutex> l(mem_mu);auto i=tracked_uniform.find(b);if(i==tracked_uniform.end())return;
    auto j=tracked_mem.find(m);
    if(j==tracked_mem.end()||i->second.mem||off>j->second.size||i->second.size>j->second.size-off){trace("UNSUPPORTED",28);return;}
    i->second.mem=m;i->second.off=off;
}
VKAPI_ATTR VkResult VKAPI_CALL mem_map(VkDevice h,VkDeviceMemory m,VkDeviceSize off,VkDeviceSize size,VkMemoryMapFlags flags,void** out){
    auto d=dev(h);auto f=downstream<PFN_vkMapMemory>(d,"vkMapMemory");auto r=f(h,m,off,size,flags,out);
    if(memory_on&&r==VK_SUCCESS){
        std::lock_guard<std::mutex> l(mem_mu);auto i=tracked_mem.find(m);
        if(i==tracked_mem.end()||i->second.mapped||!out||!*out||flags||off>=i->second.size){trace("UNSUPPORTED",29);return r;}
        auto& s=i->second;VkDeviceSize n=size==VK_WHOLE_SIZE?s.size-off:size;
        if(!n||n>s.size-off||!(s.flags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){trace("UNSUPPORTED",30);return r;}
        s.off=off;s.extent=n;s.mapped=static_cast<const unsigned char*>(*out);
        trace("MAP",hid(m),off,n,uint32_t(flags));
    }return r;
}
VKAPI_ATTR void VKAPI_CALL mem_unmap(VkDevice h,VkDeviceMemory m){
    if(memory_on){
        std::lock_guard<std::mutex> l(mem_mu);auto i=tracked_mem.find(m);
        if(i==tracked_mem.end()||!i->second.mapped)trace("UNSUPPORTED",31);
        else{i->second.mapped=nullptr;i->second.off=i->second.extent=0;trace("UNMAP",hid(m));}
    }
    auto d=dev(h);downstream<PFN_vkUnmapMemory>(d,"vkUnmapMemory")(h,m);
}
VKAPI_ATTR VkResult VKAPI_CALL mem_wait(VkQueue q){
    auto d=dev(q);auto r=downstream<PFN_vkQueueWaitIdle>(d,"vkQueueWaitIdle")(q);if(r==VK_SUCCESS)trace("WAIT",hid(q));return r;
}
void memory_snapshot(uint32_t phase,VkCommandBuffer cmd){
    if(!memory_on)return;std::lock_guard<std::mutex> l(mem_mu);
    if(tracked_uniform.size()!=1){trace("UNSUPPORTED",32);return;}
    const auto& it=*tracked_uniform.begin();const auto& b=it.second;
    auto j=tracked_mem.find(b.mem);
    if(j==tracked_mem.end()||b.size%8||b.size<256||b.size>32768||!b.off){trace("UNSUPPORTED",33);return;}
    const auto& m=j->second;auto stride=b.size/8;
    constexpr VkMemoryPropertyFlags required=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    if(!m.mapped||(m.flags&required)!=required||b.off<m.off||b.off-m.off>m.extent||b.size>m.extent-(b.off-m.off)){trace("UNSUPPORTED",34);return;}
    // Coherent mapped host pointer in the authored single-thread, queue-idle-before-free fixture.
    // The independently replayed lifetime/extent and pixel result are required for admission.
    trace("SNAP",phase,hid(cmd),hid(it.first),hid(b.mem),b.off,stride);
    for(uint32_t slot=0;slot<8;slot++)for(uint32_t part=0;part<2;part++){
        uint32_t w[4]{};std::memcpy(w,m.mapped+(b.off-m.off)+slot*stride+part*16,sizeof(w));
        trace("SAMPLE",phase,hid(cmd),slot,part,w[0],w[1],w[2],w[3]);
    }
}
