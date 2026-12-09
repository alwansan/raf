// Explicit, lab-only Vulkan layer. Only the authored WM02 raster canary is
// admitted. This is NOT a production observer and does not support general
// general graphics usage, arbitrary layout changes, update templates, GPU writes or noncoherent UBOs.
#include "descriptor_tracker_multiset.hpp"
#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <mutex>
#include <string>
#include <type_traits>
#include <unordered_map>

#define API VKAPI_ATTR
#define CALL VKAPI_CALL
#define EXPORT extern "C" __attribute__((visibility("default")))
EXPORT API PFN_vkVoidFunction CALL vkGetInstanceProcAddr(VkInstance,const char*);
EXPORT API PFN_vkVoidFunction CALL vkGetDeviceProcAddr(VkDevice,const char*);
namespace {
template<class T>wm02_multiset::Handle id(T x){
    if constexpr(std::is_pointer_v<T>)return reinterpret_cast<uintptr_t>(x);
    else return static_cast<uint64_t>(x);
}
template<class T>void* key(T x){return x?*reinterpret_cast<void**>(x):nullptr;}
void require(bool b){if(!b)throw std::runtime_error("unsupported_calibration_call");}
struct Instance {
    VkInstance instance;
    PFN_vkGetInstanceProcAddr gipa;
    PFN_GetPhysicalDeviceProcAddr gdpa;
    std::string root;
};
struct Device{
    VkDevice device;PFN_vkGetDeviceProcAddr next;
    VkPhysicalDeviceMemoryProperties properties{};
    std::unique_ptr<wm02_multiset::Tracker> tracker;
    std::string root;bool bad=false;bool captured=false;
    std::map<wm02_multiset::Handle,wm02_multiset::Handle> pipeline_layout;
    std::map<wm02_multiset::Handle,wm02_multiset::Handle> bound_pipeline;
    std::map<wm02_multiset::Handle,bool> index_bound;
    uint32_t partial_bind_calls=0,indexed_draws=0;
    std::mutex mutex;
};
std::mutex global;
std::unordered_map<void*,Instance> instances;
std::unordered_map<void*,std::shared_ptr<Device>> devices;
std::unordered_map<VkPhysicalDevice,void*> physical_owners;
std::shared_ptr<Device> device(void* k){
    std::lock_guard<std::mutex> lock(global);
    auto it=devices.find(k);return it==devices.end()?nullptr:it->second;
}
template<class T>T next(const std::shared_ptr<Device>& d,const char* n){
    return d?reinterpret_cast<T>(d->next(d->device,n)):nullptr;
}
template<class T>T* link_info(const void* head,VkStructureType type){
    auto p=static_cast<const VkBaseInStructure*>(head);
    while(p){
        if(p->sType==type){auto q=reinterpret_cast<const T*>(p);if(q->function==VK_LAYER_LINK_INFO)return const_cast<T*>(q);}
        p=p->pNext;
    }
    return nullptr;
}
void failure(Device& d,const char* stage)noexcept{
    d.bad=true;
    if(d.root.empty())return;
    try{std::ofstream f(d.root+"/capture-error",std::ios::app);f<<stage<<"\n";}catch(...){}
}
template<class F>void track(const std::shared_ptr<Device>& d,const char* stage,F fn)noexcept{
    if(!d||!d->tracker)return;
    std::lock_guard<std::mutex> lock(d->mutex);
    if(d->bad)return;
    try{fn(*d->tracker,*d);}catch(...){failure(*d,stage);}
}
wm02_multiset::Kind kind(VkDescriptorType t){
    switch(t){
        case VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:return wm02_multiset::Kind::uniform;
        case VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC:return wm02_multiset::Kind::uniform_dynamic;
        case VK_DESCRIPTOR_TYPE_STORAGE_BUFFER:return wm02_multiset::Kind::opaque_static;
        default:throw std::runtime_error("unsupported_descriptor");
    }
}
API VkResult CALL create_instance(const VkInstanceCreateInfo* c,const VkAllocationCallbacks* a,VkInstance* o){
    auto l=link_info<VkLayerInstanceCreateInfo>(c->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
    if(!l||!l->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto p=l->u.pLayerInfo->pfnNextGetPhysicalDeviceProcAddr;
    l->u.pLayerInfo=l->u.pLayerInfo->pNext;
    auto f=reinterpret_cast<PFN_vkCreateInstance>(g(VK_NULL_HANDLE,"vkCreateInstance"));
    if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(c,a,o);
    if(r==VK_SUCCESS){
        const char* root=std::getenv("WM02_INDEXED_CAPTURE_DIR");
        const char* name=c->pApplicationInfo?c->pApplicationInfo->pApplicationName:nullptr;
        std::string selected=(root&&*root&&name&&std::strcmp(name,"WM02 authored indexed multiset canary")==0)?root:"";
        std::lock_guard<std::mutex> lock(global);instances.emplace(key(*o),Instance{*o,g,p,selected});
    }
    return r;
}
API void CALL destroy_instance(VkInstance i,const VkAllocationCallbacks* a){
    PFN_vkDestroyInstance f=nullptr;
    {std::lock_guard<std::mutex> lock(global);auto q=instances.find(key(i));if(q!=instances.end()){
        f=reinterpret_cast<PFN_vkDestroyInstance>(q->second.gipa(i,"vkDestroyInstance"));
        for(auto p=physical_owners.begin();p!=physical_owners.end();){if(p->second==q->first)p=physical_owners.erase(p);else ++p;}
        instances.erase(q);
    }}
    if(f)f(i,a);
}
API VkResult CALL enumerate_physical(VkInstance i,uint32_t* n,VkPhysicalDevice* p){
    PFN_vkEnumeratePhysicalDevices f=nullptr;
    {std::lock_guard<std::mutex> lock(global);auto q=instances.find(key(i));if(q!=instances.end())f=reinterpret_cast<PFN_vkEnumeratePhysicalDevices>(q->second.gipa(i,"vkEnumeratePhysicalDevices"));}
    if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(i,n,p);
    if((r==VK_SUCCESS||r==VK_INCOMPLETE)&&p){std::lock_guard<std::mutex> lock(global);for(uint32_t j=0;j<*n;++j)physical_owners[p[j]]=key(i);}
    return r;
}
API VkResult CALL create_device(VkPhysicalDevice p,const VkDeviceCreateInfo* c,const VkAllocationCallbacks* a,VkDevice* o){
    auto l=link_info<VkLayerDeviceCreateInfo>(c->pNext,VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO);
    if(!l||!l->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;auto gd=l->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    Instance i{};
    {std::lock_guard<std::mutex> lock(global);auto q=physical_owners.find(p);if(q==physical_owners.end())return VK_ERROR_INITIALIZATION_FAILED;
        auto r=instances.find(q->second);if(r==instances.end())return VK_ERROR_INITIALIZATION_FAILED;i=r->second;}
    auto f=reinterpret_cast<PFN_vkCreateDevice>(g(i.instance,"vkCreateDevice"));
    if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    l->u.pLayerInfo=l->u.pLayerInfo->pNext;
    auto r=f(p,c,a,o);
    if(r==VK_SUCCESS){
        auto d=std::make_shared<Device>();d->device=*o;d->next=gd;d->root=i.root;
        if(!d->root.empty()){
            try{
                auto prop=reinterpret_cast<PFN_vkGetPhysicalDeviceProperties>(i.gipa(i.instance,"vkGetPhysicalDeviceProperties"));
                auto mem=reinterpret_cast<PFN_vkGetPhysicalDeviceMemoryProperties>(i.gipa(i.instance,"vkGetPhysicalDeviceMemoryProperties"));
                require(prop&&mem);
                VkPhysicalDeviceProperties properties{};prop(p,&properties);mem(p,&d->properties);
                require(properties.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU);
                d->tracker=std::make_unique<wm02_multiset::Tracker>(std::max<VkDeviceSize>(1,properties.limits.minUniformBufferOffsetAlignment));
            }catch(...){failure(*d,"create_tracker");}
        }
        std::lock_guard<std::mutex> lock(global);devices.emplace(key(*o),d);
    }
    return r;
}
API void CALL destroy_device(VkDevice h,const VkAllocationCallbacks* a){
    auto d=device(key(h));auto f=next<PFN_vkDestroyDevice>(d,"vkDestroyDevice");
    {std::lock_guard<std::mutex> lock(global);devices.erase(key(h));}
    if(f)f(h,a);
}
API VkResult CALL create_layout(VkDevice h,const VkDescriptorSetLayoutCreateInfo* c,const VkAllocationCallbacks* a,VkDescriptorSetLayout* o){
    auto d=device(key(h));auto f=next<PFN_vkCreateDescriptorSetLayout>(d,"vkCreateDescriptorSetLayout");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"create_layout",[&](auto& t,auto&){
        require(!c->pNext&&!c->flags&&c->bindingCount<=wm02_multiset::MAX_SLOTS);
        std::vector<wm02_multiset::Binding> bs;
        for(uint32_t j=0;j<c->bindingCount;++j){const auto& b=c->pBindings[j];require(!b.pImmutableSamplers);bs.push_back({b.binding,kind(b.descriptorType),b.descriptorCount});}
        t.create_layout(id(*o),bs);
    });return r;
}
API VkResult CALL create_pipeline_layout(VkDevice h,const VkPipelineLayoutCreateInfo* c,const VkAllocationCallbacks* a,VkPipelineLayout* o){
    auto d=device(key(h));auto f=next<PFN_vkCreatePipelineLayout>(d,"vkCreatePipelineLayout");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"create_pipeline_layout",[&](auto& t,auto&){
        require(!c->pNext&&!c->flags&&c->setLayoutCount<=32);
        std::vector<wm02_multiset::Handle> ls;for(uint32_t j=0;j<c->setLayoutCount;++j)ls.push_back(id(c->pSetLayouts[j]));
        t.create_pipeline_layout(id(*o),ls);
    });return r;
}
API VkResult CALL create_graphics(VkDevice h,VkPipelineCache cache,uint32_t n,const VkGraphicsPipelineCreateInfo* c,const VkAllocationCallbacks* a,VkPipeline* o){
    auto d=device(key(h));auto f=next<PFN_vkCreateGraphicsPipelines>(d,"vkCreateGraphicsPipelines");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,cache,n,c,a,o);if(r==VK_SUCCESS)track(d,"create_graphics",[&](auto&,auto& s){
        require(n>0&&n<=32);for(uint32_t j=0;j<n;++j){require(!c[j].pNext&&o[j]&&c[j].layout);require(s.pipeline_layout.emplace(id(o[j]),id(c[j].layout)).second);}
    });return r;
}
API VkResult CALL create_descriptor_pool(VkDevice h,const VkDescriptorPoolCreateInfo* c,const VkAllocationCallbacks* a,VkDescriptorPool* o){
    auto d=device(key(h));auto f=next<PFN_vkCreateDescriptorPool>(d,"vkCreateDescriptorPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"create_descriptor_pool",[&](auto& t,auto&){require(!c->pNext);t.create_descriptor_pool(id(*o));});return r;
}
API VkResult CALL allocate_sets(VkDevice h,const VkDescriptorSetAllocateInfo* c,VkDescriptorSet* o){
    auto d=device(key(h));auto f=next<PFN_vkAllocateDescriptorSets>(d,"vkAllocateDescriptorSets");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,o);if(r==VK_SUCCESS)track(d,"allocate_sets",[&](auto& t,auto&){
        require(!c->pNext&&c->descriptorSetCount<=wm02_multiset::MAX_OBJECTS);
        for(uint32_t j=0;j<c->descriptorSetCount;++j)t.allocate_set(id(o[j]),id(c->descriptorPool),id(c->pSetLayouts[j]));
    });return r;
}
API VkResult CALL free_sets(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* sets){
    auto d=device(key(h));auto f=next<PFN_vkFreeDescriptorSets>(d,"vkFreeDescriptorSets");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,p,n,sets);if(r==VK_SUCCESS)track(d,"free_sets",[&](auto& t,auto&){for(uint32_t j=0;j<n;++j)t.free_set(id(sets[j]),id(p));});return r;
}
API VkResult CALL reset_descriptor_pool(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags flags){
    auto d=device(key(h));auto f=next<PFN_vkResetDescriptorPool>(d,"vkResetDescriptorPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,p,flags);if(r==VK_SUCCESS)track(d,"reset_descriptor_pool",[&](auto& t,auto&){t.reset_descriptor_pool(id(p));});return r;
}
API void CALL update_sets(VkDevice h,uint32_t nw,const VkWriteDescriptorSet* w,uint32_t nc,const VkCopyDescriptorSet* c){
    auto d=device(key(h));auto f=next<PFN_vkUpdateDescriptorSets>(d,"vkUpdateDescriptorSets");if(!f)return;f(h,nw,w,nc,c);
    track(d,"update_sets",[&](auto& t,auto&){
        require(nw<=wm02_multiset::MAX_SLOTS&&nc<=wm02_multiset::MAX_SLOTS);
        for(uint32_t j=0;j<nw;++j){
            const auto& row=w[j];auto k=kind(row.descriptorType);
            require(!row.pNext&&row.pBufferInfo&&row.descriptorCount>0&&row.descriptorCount<=wm02_multiset::MAX_SLOTS&&row.dstArrayElement<=UINT32_MAX-row.descriptorCount);
            for(uint32_t n=0;n<row.descriptorCount;++n){
                wm02_multiset::Slot pos{row.dstBinding,row.dstArrayElement+n};
                if(k==wm02_multiset::Kind::opaque_static)t.write_opaque(id(row.dstSet),pos);
                else {const auto& b=row.pBufferInfo[n];t.write_uniform(id(row.dstSet),pos,id(b.buffer),b.offset,b.range);}
            }
        }
        for(uint32_t j=0;j<nc;++j){const auto& row=c[j];require(!row.pNext);t.copy(id(row.srcSet),{row.srcBinding,row.srcArrayElement},id(row.dstSet),{row.dstBinding,row.dstArrayElement},row.descriptorCount);}
    });
}
API VkResult CALL create_buffer(VkDevice h,const VkBufferCreateInfo* c,const VkAllocationCallbacks* a,VkBuffer* o){
    auto d=device(key(h));auto f=next<PFN_vkCreateBuffer>(d,"vkCreateBuffer");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"create_buffer",[&](auto& t,auto&){require(!c->pNext&&!c->flags);t.create_buffer(id(*o),c->size);});return r;
}
API VkResult CALL allocate_memory(VkDevice h,const VkMemoryAllocateInfo* c,const VkAllocationCallbacks* a,VkDeviceMemory* o){
    auto d=device(key(h));auto f=next<PFN_vkAllocateMemory>(d,"vkAllocateMemory");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"allocate_memory",[&](auto& t,auto& s){
        require(!c->pNext&&c->memoryTypeIndex<s.properties.memoryTypeCount);
        auto flags=s.properties.memoryTypes[c->memoryTypeIndex].propertyFlags;
        t.allocate_memory(id(*o),c->allocationSize,(flags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)!=0);
    });return r;
}
API VkResult CALL bind_memory(VkDevice h,VkBuffer b,VkDeviceMemory m,VkDeviceSize offset){
    auto d=device(key(h));auto f=next<PFN_vkBindBufferMemory>(d,"vkBindBufferMemory");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,b,m,offset);if(r==VK_SUCCESS)track(d,"bind_memory",[&](auto& t,auto&){t.bind_buffer_memory(id(b),id(m),offset);});return r;
}
API VkResult CALL map_memory(VkDevice h,VkDeviceMemory m,VkDeviceSize offset,VkDeviceSize size,VkMemoryMapFlags flags,void** o){
    auto d=device(key(h));auto f=next<PFN_vkMapMemory>(d,"vkMapMemory");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,m,offset,size,flags,o);if(r==VK_SUCCESS)track(d,"map_memory",[&](auto& t,auto&){require(!flags);t.map_memory(id(m),offset,size,static_cast<const uint8_t*>(*o));});return r;
}
API void CALL unmap_memory(VkDevice h,VkDeviceMemory m){
    auto d=device(key(h));auto f=next<PFN_vkUnmapMemory>(d,"vkUnmapMemory");if(!f)return;
    track(d,"unmap_memory",[&](auto& t,auto&){t.unmap_memory(id(m));});f(h,m);
}
API VkResult CALL create_command_pool(VkDevice h,const VkCommandPoolCreateInfo* c,const VkAllocationCallbacks* a,VkCommandPool* o){
    auto d=device(key(h));auto f=next<PFN_vkCreateCommandPool>(d,"vkCreateCommandPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,a,o);if(r==VK_SUCCESS)track(d,"create_command_pool",[&](auto& t,auto&){require(!c->pNext);t.create_command_pool(id(*o));});return r;
}
API VkResult CALL allocate_commands(VkDevice h,const VkCommandBufferAllocateInfo* c,VkCommandBuffer* o){
    auto d=device(key(h));auto f=next<PFN_vkAllocateCommandBuffers>(d,"vkAllocateCommandBuffers");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,c,o);if(r==VK_SUCCESS)track(d,"allocate_commands",[&](auto& t,auto&){
        require(!c->pNext&&c->level==VK_COMMAND_BUFFER_LEVEL_PRIMARY&&c->commandBufferCount<=wm02_multiset::MAX_OBJECTS);
        for(uint32_t j=0;j<c->commandBufferCount;++j)t.allocate_command(id(o[j]),id(c->commandPool));
    });return r;
}
API void CALL free_commands(VkDevice h,VkCommandPool p,uint32_t n,const VkCommandBuffer* commands){
    auto d=device(key(h));auto f=next<PFN_vkFreeCommandBuffers>(d,"vkFreeCommandBuffers");if(!f)return;
    track(d,"free_commands",[&](auto& t,auto& s){for(uint32_t j=0;j<n;++j){t.free_command(id(commands[j]),id(p));s.bound_pipeline.erase(id(commands[j]));s.index_bound.erase(id(commands[j]));}});f(h,p,n,commands);
}
API VkResult CALL begin_command(VkCommandBuffer c,const VkCommandBufferBeginInfo* b){
    auto d=device(key(c));auto f=next<PFN_vkBeginCommandBuffer>(d,"vkBeginCommandBuffer");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(c,b);if(r==VK_SUCCESS)track(d,"begin_command",[&](auto& t,auto& s){require(!b->pNext&&b->flags==VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT);t.begin(id(c));s.bound_pipeline.erase(id(c));s.index_bound.erase(id(c));});return r;
}
API VkResult CALL end_command(VkCommandBuffer c){
    auto d=device(key(c));auto f=next<PFN_vkEndCommandBuffer>(d,"vkEndCommandBuffer");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(c);if(r==VK_SUCCESS)track(d,"end_command",[&](auto& t,auto&){t.end(id(c));});return r;
}
API VkResult CALL reset_command(VkCommandBuffer c,VkCommandBufferResetFlags flags){
    auto d=device(key(c));auto f=next<PFN_vkResetCommandBuffer>(d,"vkResetCommandBuffer");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(c,flags);if(r==VK_SUCCESS)track(d,"reset_command",[&](auto& t,auto& s){t.reset_command(id(c));s.bound_pipeline.erase(id(c));s.index_bound.erase(id(c));});return r;
}
API VkResult CALL reset_command_pool(VkDevice h,VkCommandPool p,VkCommandPoolResetFlags flags){
    auto d=device(key(h));auto f=next<PFN_vkResetCommandPool>(d,"vkResetCommandPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,p,flags);if(r==VK_SUCCESS)track(d,"reset_command_pool",[&](auto& t,auto& s){t.reset_command_pool(id(p));s.bound_pipeline.clear();s.index_bound.clear();});return r;
}
API void CALL bind_pipeline(VkCommandBuffer c,VkPipelineBindPoint point,VkPipeline p){
    auto d=device(key(c));auto f=next<PFN_vkCmdBindPipeline>(d,"vkCmdBindPipeline");if(!f)return;f(c,point,p);
    track(d,"bind_pipeline",[&](auto&,auto& s){require(point==VK_PIPELINE_BIND_POINT_GRAPHICS&&s.pipeline_layout.count(id(p)));s.bound_pipeline[id(c)]=id(p);});
}
API void CALL bind_sets(VkCommandBuffer c,VkPipelineBindPoint point,VkPipelineLayout p,uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd,const uint32_t* dynamic){
    auto d=device(key(c));auto f=next<PFN_vkCmdBindDescriptorSets>(d,"vkCmdBindDescriptorSets");if(!f)return;f(c,point,p,first,n,sets,nd,dynamic);
    track(d,"bind_sets",[&](auto& t,auto& s){
        require(point==VK_PIPELINE_BIND_POINT_GRAPHICS&&n<=32&&nd<=wm02_multiset::MAX_SLOTS);
        std::vector<wm02_multiset::Handle> ids;std::vector<uint32_t> dyn;
        for(uint32_t j=0;j<n;++j)ids.push_back(id(sets[j]));for(uint32_t j=0;j<nd;++j)dyn.push_back(dynamic[j]);
        require(n==1&&nd==1&&s.partial_bind_calls<3);
        require(first==(s.partial_bind_calls==0?1u:0u));
        t.bind_sets(id(c),id(p),first,ids,dyn);
        ++s.partial_bind_calls;
    });
}
API void CALL bind_index(VkCommandBuffer c,VkBuffer b,VkDeviceSize offset,VkIndexType type){
    auto d=device(key(c));auto f=next<PFN_vkCmdBindIndexBuffer>(d,"vkCmdBindIndexBuffer");if(!f)return;f(c,b,offset,type);
    track(d,"bind_index",[&](auto&,auto& s){require(b&&offset==sizeof(uint16_t)&&type==VK_INDEX_TYPE_UINT16&&!s.index_bound.count(id(c)));s.index_bound[id(c)]=true;});
}
API void CALL draw(VkCommandBuffer c,uint32_t count,uint32_t instances,uint32_t first,uint32_t base){
    auto d=device(key(c));auto f=next<PFN_vkCmdDraw>(d,"vkCmdDraw");if(!f)return;f(c,count,instances,first,base);
    track(d,"unexpected_nonindexed_draw",[&](auto&,auto&){require(false);});
}
API void CALL draw_indexed(VkCommandBuffer c,uint32_t count,uint32_t instances,uint32_t first,int32_t vertex,uint32_t base){
    auto d=device(key(c));auto f=next<PFN_vkCmdDrawIndexed>(d,"vkCmdDrawIndexed");if(!f)return;f(c,count,instances,first,vertex,base);
    track(d,"draw_indexed",[&](auto& t,auto& s){
        require(count==3&&instances==1&&first==0&&vertex==0&&base==0&&s.index_bound.count(id(c))&&s.indexed_draws<2&&s.partial_bind_calls==s.indexed_draws+2);
        t.record(id(c),s.pipeline_layout.at(s.bound_pipeline.at(id(c))));++s.indexed_draws;
    });
}
API VkResult CALL submit(VkQueue q,uint32_t n,const VkSubmitInfo* info,VkFence fence){
    auto d=device(key(q));auto f=next<PFN_vkQueueSubmit>(d,"vkQueueSubmit");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    std::vector<uint8_t> bytes;
    track(d,"submit_snapshot",[&](auto& t,auto& s){
        require(!s.captured&&s.partial_bind_calls==3&&s.indexed_draws==2&&n==1&&fence&&info&&!info->pNext&&info->commandBufferCount==1&&!info->waitSemaphoreCount&&!info->signalSemaphoreCount);
        auto snapshots=t.submit(id(info->pCommandBuffers[0]));require(snapshots.size()==2);
        for(size_t i=0;i<snapshots.size();++i){
            const auto& snap=snapshots[i];require(snap.draw==i&&snap.opaque_slots==0&&snap.rows.size()==2&&snap.coherent_host_snapshot_only&&!snap.gpu_consumption_verified);
            for(size_t j=0;j<2;++j){
                const auto& row=snap.rows[j];require(row.set==j&&row.binding==3&&row.element==0&&row.range==16&&row.bytes.size()==16);
                bytes.insert(bytes.end(),row.bytes.begin(),row.bytes.end());
            }
        }
        require(bytes.size()==64);
    });
    auto r=f(q,n,info,fence);
    if(r==VK_SUCCESS)track(d,"submit_capture",[&](auto&,auto& s){
        require(bytes.size()==64&&!s.captured);
        std::ofstream out(s.root+"/snapshot.bin",std::ios::binary|std::ios::trunc);
        out.write(reinterpret_cast<const char*>(bytes.data()),bytes.size());out.close();require(bool(out));s.captured=true;
    });
    return r;
}
// Destroy hooks invalidate tracked lifetimes before forwarding. No raw
// handles, descriptor data or memory bytes go to stdout.
#define DESTROY(fn,VkType,api,body) \
API void CALL fn(VkDevice h,VkType x,const VkAllocationCallbacks* a){ \
 auto d=device(key(h));auto f=next<PFN_##api>(d,#api);if(!f)return; \
 if(x)track(d,#fn,[&](auto& t,auto& s){(void)t;(void)s;body;});f(h,x,a); }
DESTROY(destroy_layout,VkDescriptorSetLayout,vkDestroyDescriptorSetLayout,t.destroy_layout(id(x)))
DESTROY(destroy_pipeline_layout,VkPipelineLayout,vkDestroyPipelineLayout,t.destroy_pipeline_layout(id(x)))
DESTROY(destroy_descriptor_pool,VkDescriptorPool,vkDestroyDescriptorPool,t.destroy_descriptor_pool(id(x)))
DESTROY(destroy_buffer,VkBuffer,vkDestroyBuffer,t.destroy_buffer(id(x)))
DESTROY(free_memory,VkDeviceMemory,vkFreeMemory,t.free_memory(id(x)))
DESTROY(destroy_command_pool,VkCommandPool,vkDestroyCommandPool,t.destroy_command_pool(id(x));s.bound_pipeline.clear();s.index_bound.clear())
DESTROY(destroy_pipeline,VkPipeline,vkDestroyPipeline,require(s.pipeline_layout.erase(id(x))==1))
#undef DESTROY
#define HOOK(api,fn) if(std::strcmp(n,#api)==0)return reinterpret_cast<PFN_vkVoidFunction>(fn)
PFN_vkVoidFunction device_hook(const char* n){
    HOOK(vkGetDeviceProcAddr,vkGetDeviceProcAddr);HOOK(vkDestroyDevice,destroy_device);
    HOOK(vkCreateDescriptorSetLayout,create_layout);HOOK(vkDestroyDescriptorSetLayout,destroy_layout);
    HOOK(vkCreatePipelineLayout,create_pipeline_layout);HOOK(vkDestroyPipelineLayout,destroy_pipeline_layout);
    HOOK(vkCreateGraphicsPipelines,create_graphics);HOOK(vkDestroyPipeline,destroy_pipeline);
    HOOK(vkCreateDescriptorPool,create_descriptor_pool);HOOK(vkDestroyDescriptorPool,destroy_descriptor_pool);HOOK(vkResetDescriptorPool,reset_descriptor_pool);
    HOOK(vkAllocateDescriptorSets,allocate_sets);HOOK(vkFreeDescriptorSets,free_sets);HOOK(vkUpdateDescriptorSets,update_sets);
    HOOK(vkCreateBuffer,create_buffer);HOOK(vkDestroyBuffer,destroy_buffer);HOOK(vkAllocateMemory,allocate_memory);HOOK(vkFreeMemory,free_memory);
    HOOK(vkBindBufferMemory,bind_memory);HOOK(vkMapMemory,map_memory);HOOK(vkUnmapMemory,unmap_memory);
    HOOK(vkCreateCommandPool,create_command_pool);HOOK(vkDestroyCommandPool,destroy_command_pool);HOOK(vkResetCommandPool,reset_command_pool);
    HOOK(vkAllocateCommandBuffers,allocate_commands);HOOK(vkFreeCommandBuffers,free_commands);HOOK(vkBeginCommandBuffer,begin_command);HOOK(vkEndCommandBuffer,end_command);HOOK(vkResetCommandBuffer,reset_command);
    HOOK(vkCmdBindPipeline,bind_pipeline);HOOK(vkCmdBindDescriptorSets,bind_sets);HOOK(vkCmdBindIndexBuffer,bind_index);HOOK(vkCmdDraw,draw);HOOK(vkCmdDrawIndexed,draw_indexed);HOOK(vkQueueSubmit,submit);
    return nullptr;
}
API PFN_vkVoidFunction CALL physical_proc(VkInstance h,const char* n){
    std::lock_guard<std::mutex> lock(global);auto i=instances.find(key(h));
    if(i==instances.end())return nullptr;
    return i->second.gdpa?i->second.gdpa(h,n):i->second.gipa(h,n);
}
} // namespace
EXPORT API PFN_vkVoidFunction CALL vkGetDeviceProcAddr(VkDevice h,const char* n){
    if(!n)return nullptr;if(auto f=device_hook(n))return f;
    auto d=device(key(h));return d?d->next(h,n):nullptr;
}
EXPORT API PFN_vkVoidFunction CALL vkGetInstanceProcAddr(VkInstance h,const char* n){
    if(!n)return nullptr;
    HOOK(vkGetInstanceProcAddr,vkGetInstanceProcAddr);HOOK(vkCreateInstance,create_instance);
    HOOK(vkDestroyInstance,destroy_instance);HOOK(vkEnumeratePhysicalDevices,enumerate_physical);HOOK(vkCreateDevice,create_device);
    if(auto f=device_hook(n))return f;
    std::lock_guard<std::mutex> lock(global);auto i=instances.find(key(h));return i==instances.end()?nullptr:i->second.gipa(h,n);
}
#undef HOOK
EXPORT API VkResult CALL vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface* n){
    if(!n||n->sType!=LAYER_NEGOTIATE_INTERFACE_STRUCT||n->loaderLayerInterfaceVersion<2)return VK_ERROR_INITIALIZATION_FAILED;
    n->loaderLayerInterfaceVersion=2;n->pfnGetInstanceProcAddr=vkGetInstanceProcAddr;n->pfnGetDeviceProcAddr=vkGetDeviceProcAddr;n->pfnGetPhysicalDeviceProcAddr=physical_proc;return VK_SUCCESS;
}
