// Runner-private, read-only Vulkan explicit layer. No shader or draw data to stdout.
#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

namespace {
using Bytes=std::vector<uint32_t>;
struct Instance { VkInstance handle; PFN_vkGetInstanceProcAddr next; };
struct Stage { std::shared_ptr<Bytes> code; std::string entry; };
struct Pipeline {
    Stage vertex,fragment;
    std::vector<VkVertexInputBindingDescription> bindings;
    std::vector<VkVertexInputAttributeDescription> attrs;
    bool complete=false,dynamic=false;
};
struct Command { VkPipeline graphics=VK_NULL_HANDLE; std::map<uint32_t,VkDeviceSize> bound; };
struct Device {
    VkDevice handle; PFN_vkGetDeviceProcAddr next;
    std::unordered_map<VkShaderModule,std::shared_ptr<Bytes>> shaders;
    std::unordered_map<VkPipeline,Pipeline> pipes;
    std::unordered_map<VkCommandBuffer,Command> commands;
    size_t kept=0;
};
std::mutex mu;
std::unordered_map<void*,Instance> instances;
std::unordered_map<void*,std::shared_ptr<Device>> devices;
uint32_t serial=0;
constexpr size_t MAX_MODULE=2*1024*1024,MAX_TOTAL=128*1024*1024,MAX_OBJECTS=16384;
template<class T> void* key(T obj){return obj?*reinterpret_cast<void**>(obj):nullptr;}
std::shared_ptr<Device> device(void* k){
    std::lock_guard<std::mutex> lock(mu);
    auto i=devices.find(k);return i==devices.end()?nullptr:i->second;
}
template<class F> F next(const std::shared_ptr<Device>& d,const char* name){
    return d?reinterpret_cast<F>(d->next(d->handle,name)):nullptr;
}
template<class T> T* chain(const void* p,VkStructureType typ){
    auto* node=static_cast<const VkBaseInStructure*>(p);
    while(node){
        if(node->sType==typ){
            auto* info=reinterpret_cast<const T*>(node);
            if(info->function==VK_LAYER_LINK_INFO)return const_cast<T*>(info);
        }
        node=node->pNext;
    }
    return nullptr;
}
bool safe_marker(const std::string& s){
    return !s.empty()&&s.size()<=80&&std::all_of(s.begin(),s.end(),[](unsigned char c){
        return (c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-';
    });
}
std::string quote(const std::string& s){
    std::string out="\"";
    for(unsigned char c:s){if(c=='"'||c=='\\')out+='\\';if(c<32||c>126)return "\"\"";out+=char(c);}
    return out+"\"";
}
void fail_capture(const char* root) noexcept {
    try{std::ofstream f(std::string(root)+"/capture-error");f<<"capture_failed\n";}catch(...){}
}
bool write_module(const std::string& path,const Stage& s){
    if(!s.code||s.code->empty())return false;
    std::ofstream f(path,std::ios::binary|std::ios::trunc);
    f.write(reinterpret_cast<const char*>(s.code->data()),s.code->size()*4);
    f.close();return bool(f);
}
void observe(const std::shared_ptr<Device>& d,VkCommandBuffer cmd,const char* kind,uint32_t count,uint32_t inst) noexcept {
    const char* root=std::getenv("GT_LIVE_CAPTURE_DIR");if(!root||!*root)return;
    try{
        std::string marker;std::ifstream m(std::string(root)+"/marker");if(!std::getline(m,marker))return;
        if(!safe_marker(marker)){fail_capture(root);return;}
        std::lock_guard<std::mutex> lock(mu);
        if(!d||serial>=256){fail_capture(root);return;}
        auto c=d->commands.find(cmd);
        if(c==d->commands.end()){fail_capture(root);return;}
        auto p=d->pipes.find(c->second.graphics);
        if(p==d->pipes.end()){fail_capture(root);return;}
        const Pipeline& pipe=p->second;
        std::string stem=marker+"-"+std::to_string(serial++),path=std::string(root)+"/"+stem;
        bool complete=pipe.complete&&!pipe.dynamic&&write_module(path+".vert.spv",pipe.vertex)&&write_module(path+".frag.spv",pipe.fragment);
        std::ofstream f(path+".json",std::ios::trunc);
        f<<"{\"schema\":1,\"marker\":"<<quote(marker)<<",\"kind\":"<<quote(kind)
         <<",\"count\":"<<count<<",\"instances\":"<<inst<<",\"complete\":"<<(complete?"true":"false")
         <<",\"dynamic_vertex\":"<<(pipe.dynamic?"true":"false")<<",\"vertex_entry\":"<<quote(pipe.vertex.entry)
         <<",\"fragment_entry\":"<<quote(pipe.fragment.entry)<<",\"bindings\":[";
        bool sep=false;
        for(const auto& x:pipe.bindings){if(sep)f<<",";sep=true;f<<"["<<x.binding<<","<<x.stride<<","<<uint32_t(x.inputRate)<<"]";}
        f<<"],\"attributes\":[";sep=false;
        for(const auto& x:pipe.attrs){if(sep)f<<",";sep=true;f<<"["<<x.location<<","<<x.binding<<","<<uint32_t(x.format)<<","<<x.offset<<"]";}
        f<<"],\"bound\":[";sep=false;
        for(const auto& x:c->second.bound){if(sep)f<<",";sep=true;f<<"["<<x.first<<","<<x.second<<"]";}
        f<<"]}\n";f.close();if(!f)fail_capture(root);
    }catch(...){fail_capture(root);}
}
VKAPI_ATTR VkResult VKAPI_CALL create_instance(const VkInstanceCreateInfo* ci,const VkAllocationCallbacks* a,VkInstance* out){
    auto* link=chain<VkLayerInstanceCreateInfo>(ci->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
    if(!link||!link->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=link->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto fn=reinterpret_cast<PFN_vkCreateInstance>(g(VK_NULL_HANDLE,"vkCreateInstance"));
    link->u.pLayerInfo=link->u.pLayerInfo->pNext;
    if(!fn)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(ci,a,out);
    if(r==VK_SUCCESS){std::lock_guard<std::mutex> l(mu);instances[key(*out)]={*out,g};}
    return r;
}
VKAPI_ATTR void VKAPI_CALL destroy_instance(VkInstance i,const VkAllocationCallbacks* a){
    PFN_vkDestroyInstance fn=nullptr;
    {std::lock_guard<std::mutex> l(mu);auto it=instances.find(key(i));if(it!=instances.end()){
        fn=reinterpret_cast<PFN_vkDestroyInstance>(it->second.next(i,"vkDestroyInstance"));instances.erase(it);}}
    if(fn)fn(i,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_device(VkPhysicalDevice p,const VkDeviceCreateInfo* ci,const VkAllocationCallbacks* a,VkDevice* out){
    auto* link=chain<VkLayerDeviceCreateInfo>(ci->pNext,VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO);
    if(!link||!link->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=link->u.pLayerInfo->pfnNextGetInstanceProcAddr;auto dg=link->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    VkInstance i=VK_NULL_HANDLE;
    {std::lock_guard<std::mutex> l(mu);auto it=instances.find(key(p));if(it!=instances.end())i=it->second.handle;}
    if(!i)return VK_ERROR_INITIALIZATION_FAILED;
    auto fn=reinterpret_cast<PFN_vkCreateDevice>(g(i,"vkCreateDevice"));link->u.pLayerInfo=link->u.pLayerInfo->pNext;
    if(!fn)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(p,ci,a,out);
    if(r==VK_SUCCESS){auto d=std::make_shared<Device>();d->handle=*out;d->next=dg;std::lock_guard<std::mutex> l(mu);devices[key(*out)]=d;}
    return r;
}
VKAPI_ATTR void VKAPI_CALL destroy_device(VkDevice h,const VkAllocationCallbacks* a){
    auto d=device(key(h));auto fn=next<PFN_vkDestroyDevice>(d,"vkDestroyDevice");
    {std::lock_guard<std::mutex> l(mu);devices.erase(key(h));}
    if(fn)fn(h,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_shader(VkDevice h,const VkShaderModuleCreateInfo* ci,const VkAllocationCallbacks* a,VkShaderModule* out){
    auto d=device(key(h));auto fn=next<PFN_vkCreateShaderModule>(d,"vkCreateShaderModule");if(!fn)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(h,ci,a,out);
    if(r==VK_SUCCESS&&ci->pCode&&ci->codeSize>=20&&ci->codeSize%4==0&&ci->codeSize<=MAX_MODULE&&ci->pCode[0]==0x07230203u){
        try{std::lock_guard<std::mutex> l(mu);if(d->shaders.size()<MAX_OBJECTS&&d->kept+ci->codeSize<=MAX_TOTAL){
            d->shaders[*out]=std::make_shared<Bytes>(ci->pCode,ci->pCode+ci->codeSize/4);d->kept+=ci->codeSize;}}catch(...){}
    }
    return r;
}
VKAPI_ATTR void VKAPI_CALL destroy_shader(VkDevice h,VkShaderModule m,const VkAllocationCallbacks* a){
    auto d=device(key(h));auto fn=next<PFN_vkDestroyShaderModule>(d,"vkDestroyShaderModule");
    if(d){std::lock_guard<std::mutex> l(mu);d->shaders.erase(m);}if(fn)fn(h,m,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_pipelines(VkDevice h,VkPipelineCache cache,uint32_t count,const VkGraphicsPipelineCreateInfo* ci,const VkAllocationCallbacks* a,VkPipeline* out){
    auto d=device(key(h));auto fn=next<PFN_vkCreateGraphicsPipelines>(d,"vkCreateGraphicsPipelines");if(!fn)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(h,cache,count,ci,a,out);
    if(r!=VK_SUCCESS)return r;
    try{
        std::lock_guard<std::mutex> l(mu);
        for(uint32_t k=0;k<count&&d->pipes.size()<MAX_OBJECTS;k++){
            const auto& g=ci[k];Pipeline p;
            if(g.stageCount==2&&g.pStages&&g.pVertexInputState){
                for(uint32_t j=0;j<g.stageCount;j++){
                    const auto& s=g.pStages[j];auto m=d->shaders.find(s.module);
                    if(m==d->shaders.end()||!s.pName||std::strlen(s.pName)>128||(s.pSpecializationInfo&&(s.pSpecializationInfo->mapEntryCount||s.pSpecializationInfo->dataSize)))continue;
                    Stage st{m->second,s.pName};
                    if(s.stage==VK_SHADER_STAGE_VERTEX_BIT)p.vertex=st;
                    if(s.stage==VK_SHADER_STAGE_FRAGMENT_BIT)p.fragment=st;
                }
                const auto& vi=*g.pVertexInputState;
                if(vi.vertexBindingDescriptionCount<=32&&vi.vertexAttributeDescriptionCount<=32&&
                   (!vi.vertexBindingDescriptionCount||vi.pVertexBindingDescriptions)&&(!vi.vertexAttributeDescriptionCount||vi.pVertexAttributeDescriptions)){
                    if(vi.vertexBindingDescriptionCount)p.bindings.assign(vi.pVertexBindingDescriptions,vi.pVertexBindingDescriptions+vi.vertexBindingDescriptionCount);
                    if(vi.vertexAttributeDescriptionCount)p.attrs.assign(vi.pVertexAttributeDescriptions,vi.pVertexAttributeDescriptions+vi.vertexAttributeDescriptionCount);
                    p.complete=bool(p.vertex.code)&&bool(p.fragment.code);
                }
                if(g.pDynamicState)for(uint32_t j=0;j<g.pDynamicState->dynamicStateCount;j++){
                    auto state=g.pDynamicState->pDynamicStates[j];
                    if(uint32_t(state)==uint32_t(VK_DYNAMIC_STATE_VERTEX_INPUT_BINDING_STRIDE_EXT)||state==VK_DYNAMIC_STATE_VERTEX_INPUT_EXT)p.dynamic=true;
                }
            }
            d->pipes[out[k]]=std::move(p);
        }
    }catch(...){}
    return r;
}
VKAPI_ATTR void VKAPI_CALL destroy_pipeline(VkDevice h,VkPipeline p,const VkAllocationCallbacks* a){
    auto d=device(key(h));auto fn=next<PFN_vkDestroyPipeline>(d,"vkDestroyPipeline");
    if(d){std::lock_guard<std::mutex> l(mu);d->pipes.erase(p);}if(fn)fn(h,p,a);
}
VKAPI_ATTR VkResult VKAPI_CALL begin_command(VkCommandBuffer c,const VkCommandBufferBeginInfo* i){
    auto d=device(key(c));auto fn=next<PFN_vkBeginCommandBuffer>(d,"vkBeginCommandBuffer");if(!fn)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(c,i);if(r==VK_SUCCESS){std::lock_guard<std::mutex> l(mu);if(d->commands.size()<MAX_OBJECTS||d->commands.count(c))d->commands[c]=Command{};}return r;
}
VKAPI_ATTR void VKAPI_CALL free_commands(VkDevice h,VkCommandPool p,uint32_t n,const VkCommandBuffer* c){
    auto d=device(key(h));auto fn=next<PFN_vkFreeCommandBuffers>(d,"vkFreeCommandBuffers");
    if(d){std::lock_guard<std::mutex> l(mu);for(uint32_t i=0;i<n;i++)d->commands.erase(c[i]);}if(fn)fn(h,p,n,c);
}
VKAPI_ATTR void VKAPI_CALL bind_pipeline(VkCommandBuffer c,VkPipelineBindPoint point,VkPipeline p){
    auto d=device(key(c));auto fn=next<PFN_vkCmdBindPipeline>(d,"vkCmdBindPipeline");
    if(d&&point==VK_PIPELINE_BIND_POINT_GRAPHICS){std::lock_guard<std::mutex> l(mu);auto it=d->commands.find(c);if(it!=d->commands.end())it->second.graphics=p;}
    if(fn)fn(c,point,p);
}
void track_buffers(const std::shared_ptr<Device>& d,VkCommandBuffer c,uint32_t first,uint32_t n,const VkBuffer* b,const VkDeviceSize* off){
    if(!d||!b||!off||first>32||n>32||first+n>32)return;
    std::lock_guard<std::mutex> l(mu);auto it=d->commands.find(c);if(it==d->commands.end())return;
    for(uint32_t i=0;i<n;i++){if(b[i])it->second.bound[first+i]=off[i];else it->second.bound.erase(first+i);}
}
VKAPI_ATTR void VKAPI_CALL bind_buffers(VkCommandBuffer c,uint32_t first,uint32_t n,const VkBuffer* b,const VkDeviceSize* off){
    auto d=device(key(c));auto fn=next<PFN_vkCmdBindVertexBuffers>(d,"vkCmdBindVertexBuffers");
    track_buffers(d,c,first,n,b,off);if(fn)fn(c,first,n,b,off);
}
VKAPI_ATTR void VKAPI_CALL bind_buffers2(VkCommandBuffer c,uint32_t first,uint32_t n,const VkBuffer* b,const VkDeviceSize* off,const VkDeviceSize* sizes,const VkDeviceSize* strides){
    auto d=device(key(c));auto fn=next<PFN_vkCmdBindVertexBuffers2EXT>(d,"vkCmdBindVertexBuffers2");
    track_buffers(d,c,first,n,b,off);if(fn)fn(c,first,n,b,off,sizes,strides);
}
VKAPI_ATTR void VKAPI_CALL bind_buffers2ext(VkCommandBuffer c,uint32_t first,uint32_t n,const VkBuffer* b,const VkDeviceSize* off,const VkDeviceSize* sizes,const VkDeviceSize* strides){
    auto d=device(key(c));auto fn=next<PFN_vkCmdBindVertexBuffers2EXT>(d,"vkCmdBindVertexBuffers2EXT");
    track_buffers(d,c,first,n,b,off);if(fn)fn(c,first,n,b,off,sizes,strides);
}
VKAPI_ATTR void VKAPI_CALL draw(VkCommandBuffer c,uint32_t n,uint32_t inst,uint32_t first,uint32_t base){
    auto d=device(key(c));auto fn=next<PFN_vkCmdDraw>(d,"vkCmdDraw");observe(d,c,"draw",n,inst);if(fn)fn(c,n,inst,first,base);
}
VKAPI_ATTR void VKAPI_CALL draw_indexed(VkCommandBuffer c,uint32_t n,uint32_t inst,uint32_t first,int32_t vertex,uint32_t base){
    auto d=device(key(c));auto fn=next<PFN_vkCmdDrawIndexed>(d,"vkCmdDrawIndexed");observe(d,c,"draw_indexed",n,inst);if(fn)fn(c,n,inst,first,vertex,base);
}
VKAPI_ATTR void VKAPI_CALL draw_indirect(VkCommandBuffer c,VkBuffer b,VkDeviceSize off,uint32_t n,uint32_t stride){
    auto d=device(key(c));auto fn=next<PFN_vkCmdDrawIndirect>(d,"vkCmdDrawIndirect");observe(d,c,"draw_indirect",n,0);if(fn)fn(c,b,off,n,stride);
}
VKAPI_ATTR void VKAPI_CALL draw_indexed_indirect(VkCommandBuffer c,VkBuffer b,VkDeviceSize off,uint32_t n,uint32_t stride){
    auto d=device(key(c));auto fn=next<PFN_vkCmdDrawIndexedIndirect>(d,"vkCmdDrawIndexedIndirect");observe(d,c,"draw_indexed_indirect",n,0);if(fn)fn(c,b,off,n,stride);
}
PFN_vkVoidFunction device_hook(const char* n){
#define GT_HOOK(name,fn) if(std::strcmp(n,name)==0)return reinterpret_cast<PFN_vkVoidFunction>(fn)
    GT_HOOK("vkDestroyDevice",destroy_device);GT_HOOK("vkCreateShaderModule",create_shader);GT_HOOK("vkDestroyShaderModule",destroy_shader);
    GT_HOOK("vkCreateGraphicsPipelines",create_pipelines);GT_HOOK("vkDestroyPipeline",destroy_pipeline);
    GT_HOOK("vkBeginCommandBuffer",begin_command);GT_HOOK("vkFreeCommandBuffers",free_commands);GT_HOOK("vkCmdBindPipeline",bind_pipeline);
    GT_HOOK("vkCmdBindVertexBuffers",bind_buffers);GT_HOOK("vkCmdBindVertexBuffers2",bind_buffers2);GT_HOOK("vkCmdBindVertexBuffers2EXT",bind_buffers2ext);
    GT_HOOK("vkCmdDraw",draw);GT_HOOK("vkCmdDrawIndexed",draw_indexed);GT_HOOK("vkCmdDrawIndirect",draw_indirect);GT_HOOK("vkCmdDrawIndexedIndirect",draw_indexed_indirect);
#undef GT_HOOK
    return nullptr;
}
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetDeviceProcAddr(VkDevice h,const char* n){
    if(!n)return nullptr;
    if(std::strcmp(n,"vkGetDeviceProcAddr")==0)return reinterpret_cast<PFN_vkVoidFunction>(vkGetDeviceProcAddr);
    auto d=device(key(h));if(!d)return nullptr;
    auto f=d->next(h,n);if(!f)return nullptr;
    auto hook=device_hook(n);return hook?hook:f;
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance i,const char* n){
    if(!n)return nullptr;
#define GT_HOOK(name,fn) if(std::strcmp(n,name)==0)return reinterpret_cast<PFN_vkVoidFunction>(fn)
    GT_HOOK("vkGetInstanceProcAddr",vkGetInstanceProcAddr);GT_HOOK("vkGetDeviceProcAddr",vkGetDeviceProcAddr);
    GT_HOOK("vkCreateInstance",create_instance);GT_HOOK("vkDestroyInstance",destroy_instance);GT_HOOK("vkCreateDevice",create_device);
#undef GT_HOOK
    if(!i)return nullptr;
    PFN_vkGetInstanceProcAddr g=nullptr;
    {std::lock_guard<std::mutex> l(mu);auto it=instances.find(key(i));if(it!=instances.end())g=it->second.next;}
    if(!g)return nullptr;
    auto f=g(i,n);if(!f)return nullptr;
    auto hook=device_hook(n);return hook?hook:f;
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface* v){
    if(!v||v->loaderLayerInterfaceVersion<1)return VK_ERROR_INITIALIZATION_FAILED;
    v->loaderLayerInterfaceVersion=1;
    v->pfnGetInstanceProcAddr=vkGetInstanceProcAddr;v->pfnGetDeviceProcAddr=vkGetDeviceProcAddr;
    v->pfnGetPhysicalDeviceProcAddr=nullptr;return VK_SUCCESS;
}
