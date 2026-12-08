// Authored graphics-only Vulkan observer derived from the previously exercised FFT layer. Private bounded module bytes.
// Loader chaining follows Khronos Vulkan-Loader LoaderLayerInterface.md.
#include <vulkan/vulkan.h>
#include <vulkan/vk_layer.h>
#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>
#include <fcntl.h>
#include <unistd.h>

namespace {
struct Instance {
    VkInstance instance{};
    PFN_vkGetInstanceProcAddr gipa{};
    PFN_GetPhysicalDeviceProcAddr pgpa{};
    PFN_vkDestroyInstance destroy{};
};
using Words=std::vector<uint32_t>;
struct Stage {
    std::shared_ptr<const Words> code;
    std::string entry;
};
struct Pipeline {
    Stage vertex,fragment;
};
uint32_t serial=0;
struct Device {
    VkDevice device{};
    PFN_vkGetDeviceProcAddr gdpa{};
    std::unordered_map<std::string,PFN_vkVoidFunction> next;
    std::unordered_map<VkShaderModule,std::shared_ptr<const Words>> modules;
    std::unordered_map<VkPipeline,Pipeline> pipelines;
    std::unordered_map<VkCommandBuffer,VkPipeline> bound;
    size_t kept=0;
};
std::mutex mu;
std::unordered_map<void*,Instance> instances;
std::unordered_map<void*,std::shared_ptr<Device>> devices;
template<class T> void* key(T value){return value?*reinterpret_cast<void* const*>(value):nullptr;}
template<class T> Instance inst(T handle){
    std::lock_guard<std::mutex> lock(mu);
    auto it=instances.find(key(handle));return it==instances.end()?Instance{}:it->second;
}
template<class T> std::shared_ptr<Device> dev(T handle){
    std::lock_guard<std::mutex> lock(mu);
    auto it=devices.find(key(handle));return it==devices.end()?nullptr:it->second;
}
template<class F> F downstream(const std::shared_ptr<Device>& d,const char* name){
    auto i=d->next.find(name);
    return i==d->next.end()?nullptr:reinterpret_cast<F>(i->second);
}
template<class T,class C> T* link_info(const C* c,VkStructureType st){
    auto p=reinterpret_cast<const VkBaseInStructure*>(c->pNext);
    while(p){
        if(p->sType==st){
            auto q=reinterpret_cast<const T*>(p);
            if(q->function==VK_LAYER_LINK_INFO)return const_cast<T*>(q);
        }
        p=p->pNext;
    }
    return nullptr;
}
bool token(const std::string& s,size_t limit){
    return !s.empty()&&s.size()<=limit&&std::all_of(s.begin(),s.end(),[](unsigned char c){return std::isalnum(c)||c=='-'||c=='_';});
}
bool exclusive_write(const std::string& p,const void* data,size_t size){
    int fd=open(p.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return false;
    auto b=static_cast<const char*>(data);size_t off=0;
    while(off<size){ssize_t n=write(fd,b+off,size-off);if(n<=0){close(fd);return false;}off+=size_t(n);}
    return close(fd)==0;
}
void capture(const Pipeline& p,const char* kind,uint32_t count,uint32_t instances_count) {
    const char* root=std::getenv("GT_SH_CAPTURE_DIR");
    if(!root||std::strcmp(root,"/github/workspace/gt-mip-import-private/vktrace")!=0)return;
    if(count!=3||instances_count!=1)return;
    std::string dir(root),label,extra;
    std::ifstream marker(dir+"/capture.marker");
    if(!(marker>>label)||marker>>extra||!token(label,48))return;
    if(label.size()!=6||label.substr(0,5)!="case-"||label[5]<'0'||label[5]>'9')return;
    std::lock_guard<std::mutex> lock(mu);
    const char failure='1';
    if(!p.vertex.code||!p.fragment.code||!token(p.vertex.entry,128)||!token(p.fragment.entry,128)||serial>=64){
        exclusive_write(dir+"/capture-error",&failure,1);return;
    }
    std::string stem=dir+"/"+label+"-"+std::to_string(serial++);
    bool ok=exclusive_write(stem+".vert.spv",p.vertex.code->data(),p.vertex.code->size()*sizeof(uint32_t))&&
        exclusive_write(stem+".frag.spv",p.fragment.code->data(),p.fragment.code->size()*sizeof(uint32_t));
    std::string meta=label+" "+kind+" "+std::to_string(count)+" "+std::to_string(instances_count)+" "+p.vertex.entry+" "+p.fragment.entry+"\n";
    if(!ok||!exclusive_write(stem+".meta",meta.data(),meta.size()))exclusive_write(dir+"/capture-error",&failure,1);
}
PFN_vkVoidFunction device_intercept(const char*);
VKAPI_ATTR VkResult VKAPI_CALL create_instance(const VkInstanceCreateInfo* c,const VkAllocationCallbacks* a,VkInstance* out){
    auto chain=link_info<VkLayerInstanceCreateInfo>(c,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
    if(!chain||!chain->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=chain->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto pg=chain->u.pLayerInfo->pfnNextGetPhysicalDeviceProcAddr;
    auto next=reinterpret_cast<PFN_vkCreateInstance>(g(nullptr,"vkCreateInstance"));
    chain->u.pLayerInfo=chain->u.pLayerInfo->pNext;
    if(!next)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult result=next(c,a,out);
    if(result==VK_SUCCESS){
        auto destroy=reinterpret_cast<PFN_vkDestroyInstance>(g(*out,"vkDestroyInstance"));
        if(!destroy)return VK_ERROR_INITIALIZATION_FAILED;
        std::lock_guard<std::mutex> lock(mu);instances[key(*out)]={*out,g,pg,destroy};
    }
    return result;
}
VKAPI_ATTR void VKAPI_CALL destroy_instance(VkInstance h,const VkAllocationCallbacks* a){
    auto i=inst(h);if(!i.gipa)return;
    auto next=i.destroy;
    {std::lock_guard<std::mutex> lock(mu);instances.erase(key(h));}
    if(next)next(h,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_device(VkPhysicalDevice gpu,const VkDeviceCreateInfo* c,const VkAllocationCallbacks* a,VkDevice* out){
    auto i=inst(gpu);
    auto chain=link_info<VkLayerDeviceCreateInfo>(c,VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO);
    if(!i.instance||!chain||!chain->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;
    auto g=chain->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto dg=chain->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    auto next=reinterpret_cast<PFN_vkCreateDevice>(g(i.instance,"vkCreateDevice"));
    chain->u.pLayerInfo=chain->u.pLayerInfo->pNext;
    if(!next||!dg)return VK_ERROR_INITIALIZATION_FAILED;
    VkResult result=next(gpu,c,a,out);
    if(result==VK_SUCCESS){
        auto d=std::make_shared<Device>();d->device=*out;d->gdpa=dg;
        // Resolve each downstream core entry once, while the loader is still
        // initializing the chain. Do not resolve intercepted commands again
        // through the live device dispatch table after vkCreateDevice returns.
        static const char* names[]={"vkDestroyDevice","vkCreateShaderModule","vkDestroyShaderModule",
            "vkCreateGraphicsPipelines","vkDestroyPipeline","vkBeginCommandBuffer","vkFreeCommandBuffers",
            "vkCmdBindPipeline","vkCmdDraw","vkCmdDrawIndexed"};
        for(const char* name:names){
            auto p=dg(*out,name);
            if(!p||p==device_intercept(name)){
                auto destroy=reinterpret_cast<PFN_vkDestroyDevice>(dg(*out,"vkDestroyDevice"));
                if(destroy&&reinterpret_cast<PFN_vkVoidFunction>(destroy)!=device_intercept("vkDestroyDevice"))destroy(*out,a);
                return VK_ERROR_INITIALIZATION_FAILED;
            }
            d->next.emplace(name,p);
        }
        std::lock_guard<std::mutex> lock(mu);devices[key(*out)]=d;
    }
    return result;
}
VKAPI_ATTR void VKAPI_CALL destroy_device(VkDevice h,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto next=downstream<PFN_vkDestroyDevice>(d,"vkDestroyDevice");
    {std::lock_guard<std::mutex> lock(mu);devices.erase(key(h));}
    if(next)next(h,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_shader(VkDevice h,const VkShaderModuleCreateInfo* c,const VkAllocationCallbacks* a,VkShaderModule* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;
    auto result=downstream<PFN_vkCreateShaderModule>(d,"vkCreateShaderModule")(h,c,a,out);
    if(result==VK_SUCCESS&&c->pCode&&c->codeSize>=20&&c->codeSize<=1048576&&c->codeSize%4==0&&c->pCode[0]==0x07230203){
        std::lock_guard<std::mutex> lock(mu);
        if(d->modules.size()<4096&&d->kept+c->codeSize<=128u*1024u*1024u){d->modules[*out]=std::make_shared<Words>(c->pCode,c->pCode+c->codeSize/4);d->kept+=c->codeSize;}
    }
    return result;
}
VKAPI_ATTR void VKAPI_CALL destroy_shader(VkDevice h,VkShaderModule s,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;
    {std::lock_guard<std::mutex> lock(mu);d->modules.erase(s);}
    downstream<PFN_vkDestroyShaderModule>(d,"vkDestroyShaderModule")(h,s,a);
}
VKAPI_ATTR VkResult VKAPI_CALL create_graphics(VkDevice h,VkPipelineCache cache,uint32_t n,const VkGraphicsPipelineCreateInfo* c,const VkAllocationCallbacks* a,VkPipeline* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;
    auto result=downstream<PFN_vkCreateGraphicsPipelines>(d,"vkCreateGraphicsPipelines")(h,cache,n,c,a,out);
    if(result!=VK_SUCCESS)return result;
    std::lock_guard<std::mutex> lock(mu);
    for(uint32_t j=0;j<n&&d->pipelines.size()<4096;j++){
        if(!out[j]||!c[j].pStages||c[j].stageCount!=2)continue;
        Pipeline p;
        for(uint32_t k=0;k<c[j].stageCount;k++){
            auto& row=c[j].pStages[k];
            auto it=d->modules.find(row.module);
            if(it==d->modules.end()||!row.pName)continue;
            if(row.stage==VK_SHADER_STAGE_VERTEX_BIT)p.vertex={it->second,row.pName};
            if(row.stage==VK_SHADER_STAGE_FRAGMENT_BIT)p.fragment={it->second,row.pName};
        }
        if(p.vertex.code&&p.fragment.code)d->pipelines[out[j]]=p;
    }
    return result;
}
VKAPI_ATTR void VKAPI_CALL destroy_pipeline(VkDevice h,VkPipeline p,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;
    {std::lock_guard<std::mutex> lock(mu);d->pipelines.erase(p);}
    downstream<PFN_vkDestroyPipeline>(d,"vkDestroyPipeline")(h,p,a);
}
VKAPI_ATTR VkResult VKAPI_CALL begin_cmd(VkCommandBuffer c,const VkCommandBufferBeginInfo* i){
    auto d=dev(c);if(!d)return VK_ERROR_INITIALIZATION_FAILED;
    {std::lock_guard<std::mutex> lock(mu);d->bound.erase(c);}
    return downstream<PFN_vkBeginCommandBuffer>(d,"vkBeginCommandBuffer")(c,i);
}
VKAPI_ATTR void VKAPI_CALL free_cmd(VkDevice h,VkCommandPool pool,uint32_t n,const VkCommandBuffer* c){
    auto d=dev(h);if(!d)return;
    {std::lock_guard<std::mutex> lock(mu);for(uint32_t j=0;j<n;j++)d->bound.erase(c[j]);}
    downstream<PFN_vkFreeCommandBuffers>(d,"vkFreeCommandBuffers")(h,pool,n,c);
}
VKAPI_ATTR void VKAPI_CALL bind_pipeline(VkCommandBuffer c,VkPipelineBindPoint point,VkPipeline p){
    auto d=dev(c);if(!d)return;
    downstream<PFN_vkCmdBindPipeline>(d,"vkCmdBindPipeline")(c,point,p);
    if(point==VK_PIPELINE_BIND_POINT_GRAPHICS){
        std::lock_guard<std::mutex> lock(mu);
        if(d->bound.size()<4096||d->bound.count(c))d->bound[c]=p;
    }
}
void observe(const std::shared_ptr<Device>& d,VkCommandBuffer c,const char* kind,uint32_t count,uint32_t instances_count){
    Pipeline p;
    {std::lock_guard<std::mutex> lock(mu);auto b=d->bound.find(c);if(b!=d->bound.end()){auto q=d->pipelines.find(b->second);if(q!=d->pipelines.end())p=q->second;}}
    capture(p,kind,count,instances_count);
}
VKAPI_ATTR void VKAPI_CALL draw(VkCommandBuffer c,uint32_t n,uint32_t inst,uint32_t first,uint32_t base){
    auto d=dev(c);if(!d)return;
    downstream<PFN_vkCmdDraw>(d,"vkCmdDraw")(c,n,inst,first,base);
    try{observe(d,c,"draw",n,inst);}catch(...){}
}
VKAPI_ATTR void VKAPI_CALL draw_indexed(VkCommandBuffer c,uint32_t n,uint32_t inst,uint32_t first,int32_t offset,uint32_t base){
    auto d=dev(c);if(!d)return;
    downstream<PFN_vkCmdDrawIndexed>(d,"vkCmdDrawIndexed")(c,n,inst,first,offset,base);
    try{observe(d,c,"draw_indexed",n,inst);}catch(...){}
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gipa(VkInstance,const char*);
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gdpa(VkDevice,const char*);
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL pgpa(VkInstance h,const char* name){
    if(!h||!name)return nullptr;
    auto i=inst(h);return i.pgpa?i.pgpa(h,name):nullptr;
}
PFN_vkVoidFunction device_intercept(const char* n){
#define HOOK(s,f) if(std::strcmp(n,s)==0)return reinterpret_cast<PFN_vkVoidFunction>(f)
    HOOK("vkGetDeviceProcAddr",gdpa);
    HOOK("vkDestroyDevice",destroy_device);
    HOOK("vkCreateShaderModule",create_shader);
    HOOK("vkDestroyShaderModule",destroy_shader);
    HOOK("vkCreateGraphicsPipelines",create_graphics);
    HOOK("vkDestroyPipeline",destroy_pipeline);
    HOOK("vkBeginCommandBuffer",begin_cmd);
    HOOK("vkFreeCommandBuffers",free_cmd);
    HOOK("vkCmdBindPipeline",bind_pipeline);
    HOOK("vkCmdDraw",draw);
    HOOK("vkCmdDrawIndexed",draw_indexed);
#undef HOOK
    return nullptr;
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gdpa(VkDevice h,const char* n){
    if(!n||!h)return nullptr;
    if(std::strcmp(n,"vkGetDeviceProcAddr")==0)return reinterpret_cast<PFN_vkVoidFunction>(gdpa);
    auto d=dev(h);
    if(auto p=device_intercept(n))return d&&d->next.count(n)?p:nullptr;
    return d?d->gdpa(h,n):nullptr;
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL gipa(VkInstance h,const char* n){
    if(!n)return nullptr;
#define HOOK(s,f) if(std::strcmp(n,s)==0)return reinterpret_cast<PFN_vkVoidFunction>(f)
    HOOK("vkGetInstanceProcAddr",gipa);
    HOOK("vkCreateInstance",create_instance);
    if(!h)return nullptr;
    HOOK("vk_layerGetPhysicalDeviceProcAddr",pgpa);
    HOOK("vkDestroyInstance",destroy_instance);
    HOOK("vkCreateDevice",create_device);
#undef HOOK
    if(auto p=device_intercept(n))return p;
    auto i=inst(h);return i.gipa?i.gipa(h,n):nullptr;
}
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL
vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface* version){
    if(!version||version->sType!=LAYER_NEGOTIATE_INTERFACE_STRUCT||version->loaderLayerInterfaceVersion<2)return VK_ERROR_INITIALIZATION_FAILED;
    version->loaderLayerInterfaceVersion=2;
    version->pfnGetInstanceProcAddr=gipa;version->pfnGetDeviceProcAddr=gdpa;version->pfnGetPhysicalDeviceProcAddr=pgpa;
    return VK_SUCCESS;
}
