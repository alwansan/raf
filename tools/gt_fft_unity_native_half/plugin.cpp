// Bounded diagnostic: Unity-owned VkImages, Unity recording command buffer.
// No replacement of Unity shaders, device feature changes, queue submission,
// or SPIR-V editing. Retain plugin resources until device shutdown.
#include "IUnityGraphics.h"
#include "IUnityGraphicsVulkan.h"
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <mutex>
#include <string>
#include <vector>
#include <memory>
#include <dlfcn.h>

namespace {
constexpr int Event=7615;
IUnityGraphics* graphics=nullptr;
IUnityGraphicsVulkan* vk=nullptr;
std::mutex mutex;
struct Request {
    void* tex[3]{};
    UnityRenderBuffer buffers[3]{};
    // Report only bounded enums, booleans, extents; never native addresses.
    struct Obs {int accessed=0,format=0,layout=0,usage=0,aspect=0,width=0,height=0,depth=0,type=0,samples=0,layers=0,mips=0,image_present=0,mismatch=0;};
    Obs observations[3][3]{};
    int route[3]{};
    int barriers[3][8]{};
    int barrier_verified[3]{};
    bool all_render_buffers=false;
    std::vector<uint32_t> words;
    int format=0,pass=0;
    std::atomic<int> status{1};
    VkDevice device{};
    VkImageView views[3]{};
    VkShaderModule module{};
    VkDescriptorSetLayout setLayout{};
    VkPipelineLayout pipelineLayout{};
    VkDescriptorPool pool{};
    VkPipeline pipeline{};
    void cleanup(){
        if(!device)return;
        if(pipeline)vkDestroyPipeline(device,pipeline,nullptr);
        if(pool)vkDestroyDescriptorPool(device,pool,nullptr);
        if(pipelineLayout)vkDestroyPipelineLayout(device,pipelineLayout,nullptr);
        if(setLayout)vkDestroyDescriptorSetLayout(device,setLayout,nullptr);
        if(module)vkDestroyShaderModule(device,module,nullptr);
        for(auto view:views)if(view)vkDestroyImageView(device,view,nullptr);
        device=VK_NULL_HANDLE;
    }
};
std::vector<std::unique_ptr<Request>> requests;
bool feature_enabled(VkDevice device){
    const char* dir=std::getenv("GT_FFT_FEATURE_DIR");
    if(!dir)return false;
    std::ifstream f(std::string(dir)+"/device-"+std::to_string(reinterpret_cast<uintptr_t>(device)));
    char flag=0;return bool(f>>flag)&&flag=='1';
}
int mismatch(const UnityVulkanImage& a,VkFormat fmt,uint32_t height,VkImageUsageFlags usage){
    return (!a.image?1:0)|(a.format!=fmt?2:0)|(a.extent.width!=512?4:0)|(a.extent.height!=height?8:0)|
           (a.extent.depth!=1?16:0)|(a.type!=VK_IMAGE_TYPE_2D?32:0)|(a.samples!=VK_SAMPLE_COUNT_1_BIT?64:0)|
           (a.layers!=1?128:0)|(a.mipCount!=1?256:0)|(!(a.aspect&VK_IMAGE_ASPECT_COLOR_BIT)?512:0)|((a.usage&usage)!=usage?1024:0);
}
void record(Request::Obs& o,bool ok,const UnityVulkanImage& a,VkFormat fmt,uint32_t h,VkImageUsageFlags usage){
    o.accessed=ok?1:0;
    if(!ok)return;
    o.format=int(a.format);o.layout=int(a.layout);o.usage=int(a.usage);o.aspect=int(a.aspect);
    o.width=int(a.extent.width);o.height=int(a.extent.height);o.depth=int(a.extent.depth);
    o.type=int(a.type);o.samples=int(a.samples);o.layers=a.layers;o.mips=a.mipCount;o.image_present=a.image?1:0;
    o.mismatch=mismatch(a,fmt,h,usage);
}
void UNITY_INTERFACE_API render(int event,void* data){
    auto r=static_cast<Request*>(data);
    if(event!=Event||!r)return;
    auto fail=[&](int n){r->status.store(-n,std::memory_order_release);};
    if(!vk||r->status.load()!=1){fail(1);return;}
    auto inst=vk->Instance();
    if(!inst.device||!inst.physicalDevice||!feature_enabled(inst.device)){fail(2);return;}
    auto d=inst.device;r->device=d;
    VkFormat fmt=r->format==2?VK_FORMAT_R16G16_SFLOAT:VK_FORMAT_R16G16B16A16_SFLOAT;
    VkFormatProperties props{};vkGetPhysicalDeviceFormatProperties(inst.physicalDevice,fmt,&props);
    if((props.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT)==0){fail(3);return;}
    vk->EnsureOutsideRenderPass();
    // All images are single mip/layer; use the explicit color subresource.
    const VkImageSubresource subresource{VK_IMAGE_ASPECT_COLOR_BIT,0,0};
    UnityVulkanImage images[3]{};
    VkImageLayout requested[3]{};
    VkAccessFlags accesses[3]{};
    for(int i=0;i<3;i++){
        const auto layout=i==2?VK_IMAGE_LAYOUT_GENERAL:VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
        const VkAccessFlags access=i==2?VK_ACCESS_SHADER_WRITE_BIT:VK_ACCESS_SHADER_READ_BIT;
        const VkImageUsageFlags usage=i==2?VK_IMAGE_USAGE_STORAGE_BIT:VK_IMAGE_USAGE_SAMPLED_BIT;
        const auto expected=i==0?(r->pass==0?VK_FORMAT_R32G32B32A32_SFLOAT:fmt):(i==1?VK_FORMAT_R16G16B16A16_SFLOAT:fmt);
        const uint32_t height=i==1?8u:512u;
        UnityVulkanImage observed{},rb{};
        bool textureOk=vk->AccessTexture(r->tex[i],&subresource,VK_IMAGE_LAYOUT_UNDEFINED,0,0,kUnityVulkanResourceAccess_ObserveOnly,&observed);
        record(r->observations[i][0],textureOk,observed,expected,height,usage);
        bool bufferOk=false;
        if(r->buffers[i]){
            bufferOk=vk->AccessRenderBufferTexture(r->buffers[i],&subresource,VK_IMAGE_LAYOUT_UNDEFINED,0,0,kUnityVulkanResourceAccess_ObserveOnly,&rb);
            record(r->observations[i][1],bufferOk,rb,expected,height,usage);
        }
        // If both entry points expose an image, their VkImage must agree.
        if(textureOk&&bufferOk&&observed.image!=rb.image){fail(40+i);return;}
        // The new experiment uses explicitly Unity-owned render buffers.
        // A failed observe-only query does not authorize an unchecked barrier.
        bool useBuffer=r->all_render_buffers;
        const auto& before=useBuffer?rb:observed;
        if(!(useBuffer?bufferOk:textureOk)){fail(50+i);return;}
        if(mismatch(before,expected,height,usage)){fail(60+i);return;}
        r->route[i]=useBuffer?2:1;
        bool accessed=useBuffer?
            vk->AccessRenderBufferTexture(r->buffers[i],&subresource,layout,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,access,kUnityVulkanResourceAccess_PipelineBarrier,&images[i]):
            vk->AccessTexture(r->tex[i],&subresource,layout,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,access,kUnityVulkanResourceAccess_PipelineBarrier,&images[i]);
        record(r->observations[i][2],accessed,images[i],expected,height,usage);
        if(!accessed){fail(70+i);return;}
        if(mismatch(images[i],expected,height,usage)||images[i].image!=before.image){fail(80+i);return;}
        // A zero returned layout is not evidence of a usable transition.
        // Only the independently observed barrier below can admit it.
        if(images[i].layout!=VK_IMAGE_LAYOUT_UNDEFINED&&images[i].layout!=layout){fail(90+i);return;}
        requested[i]=layout;accesses[i]=access;
        VkImageViewCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
        ci.image=images[i].image;ci.viewType=VK_IMAGE_VIEW_TYPE_2D;ci.format=expected;
        ci.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        if(vkCreateImageView(d,&ci,nullptr,&r->views[i])!=VK_SUCCESS){fail(20+i);return;}
    }
    if(images[0].image==images[1].image||images[0].image==images[2].image||images[1].image==images[2].image){fail(23);return;}
    // AccessTexture invalidates previously acquired recording state. Query only
    // after all three resource accesses, before any descriptor update/dispatch.
    UnityVulkanRecordingState state{};
    if(!vk->CommandRecordingState(&state,kUnityVulkanGraphicsQueueAccess_DontCare)||!state.commandBuffer||state.renderPass!=VK_NULL_HANDLE){fail(36);return;}
    // Query the already loaded observation layer in this process. No second
    // instance/device, no inserted barriers or guessed image layout.
    void* handle=dlopen("/opt/gt-fft-layer/libGTfftCapture.so",RTLD_NOW|RTLD_NOLOAD);
    if(!handle){fail(100);return;}
    using Query=int(*)(VkCommandBuffer,VkImage,int*,int);
    auto query=reinterpret_cast<Query>(dlsym(handle,"GTFFTBarrierEvidence"));
    if(!query){dlclose(handle);fail(101);return;}
    bool all=true;
    for(int i=0;i<3;i++){
        int* b=r->barriers[i];
        bool found=query(state.commandBuffer,images[i].image,b,8)==1;
        bool ok=found&&b[0]==1&&b[1]!=VK_IMAGE_LAYOUT_UNDEFINED&&b[2]==requested[i]&&
            (uint32_t(b[3])&(VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_ALL_COMMANDS_BIT))&&
            (uint32_t(b[4])&accesses[i])==accesses[i]&&b[5]==1&&b[6]==1&&b[7]==1;
        r->barrier_verified[i]=ok?1:0;all=all&&ok;
    }
    dlclose(handle);
    if(!all){fail(102);return;}
    VkDescriptorSetLayoutBinding bindings[3]{};
    for(uint32_t i=0;i<3;i++){bindings[i].binding=i;bindings[i].descriptorCount=1;bindings[i].descriptorType=i==2?VK_DESCRIPTOR_TYPE_STORAGE_IMAGE:VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;bindings[i].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;}
    VkDescriptorSetLayoutCreateInfo sc{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sc.bindingCount=3;sc.pBindings=bindings;
    if(vkCreateDescriptorSetLayout(d,&sc,nullptr,&r->setLayout)!=VK_SUCCESS){fail(30);return;}
    VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.setLayoutCount=1;lc.pSetLayouts=&r->setLayout;
    if(vkCreatePipelineLayout(d,&lc,nullptr,&r->pipelineLayout)!=VK_SUCCESS){fail(31);return;}
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,1}};
    VkDescriptorPoolCreateInfo pc{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pc.maxSets=1;pc.poolSizeCount=2;pc.pPoolSizes=sizes;
    if(vkCreateDescriptorPool(d,&pc,nullptr,&r->pool)!=VK_SUCCESS){fail(32);return;}
    VkDescriptorSetAllocateInfo ac{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ac.descriptorPool=r->pool;ac.descriptorSetCount=1;ac.pSetLayouts=&r->setLayout;
    VkDescriptorSet set{};
    if(vkAllocateDescriptorSets(d,&ac,&set)!=VK_SUCCESS){fail(33);return;}
    VkDescriptorImageInfo infos[3]{};VkWriteDescriptorSet writes[3]{};
    for(uint32_t i=0;i<3;i++){
        infos[i].imageView=r->views[i];infos[i].imageLayout=requested[i];
        writes[i].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;writes[i].dstSet=set;writes[i].dstBinding=i;
        writes[i].descriptorCount=1;writes[i].descriptorType=bindings[i].descriptorType;writes[i].pImageInfo=&infos[i];
    }
    vkUpdateDescriptorSets(d,3,writes,0,nullptr);
    VkShaderModuleCreateInfo mc{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};mc.codeSize=r->words.size()*4;mc.pCode=r->words.data();
    if(vkCreateShaderModule(d,&mc,nullptr,&r->module)!=VK_SUCCESS){fail(34);return;}
    VkComputePipelineCreateInfo cc{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
    cc.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;cc.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;cc.stage.module=r->module;cc.stage.pName="main";cc.layout=r->pipelineLayout;
    if(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&cc,nullptr,&r->pipeline)!=VK_SUCCESS){fail(35);return;}
    // Ensure Unity did not switch command buffers while building resources.
    UnityVulkanRecordingState finalState{};
    if(!vk->CommandRecordingState(&finalState,kUnityVulkanGraphicsQueueAccess_DontCare)||finalState.commandBuffer!=state.commandBuffer||finalState.renderPass!=VK_NULL_HANDLE){fail(103);return;}
    vkCmdBindPipeline(state.commandBuffer,VK_PIPELINE_BIND_POINT_COMPUTE,r->pipeline);
    vkCmdBindDescriptorSets(state.commandBuffer,VK_PIPELINE_BIND_POINT_COMPUTE,r->pipelineLayout,0,1,&set,0,nullptr);
    vkCmdDispatch(state.commandBuffer,1,512,1);
    r->status.store(2,std::memory_order_release);
}
void UNITY_INTERFACE_API device_event(UnityGfxDeviceEventType type){
    if(type==kUnityGfxDeviceEventInitialize&&graphics&&graphics->GetRenderer()==kUnityGfxRendererVulkan&&vk){
        UnityVulkanPluginEventConfig cfg{};
        cfg.renderPassPrecondition=kUnityVulkanRenderPass_EnsureOutside;
        cfg.graphicsQueueAccess=kUnityVulkanGraphicsQueueAccess_DontCare;
        cfg.flags=kUnityVulkanEventConfigFlag_EnsurePreviousFrameSubmission|kUnityVulkanEventConfigFlag_ModifiesCommandBuffersState|kUnityVulkanEventConfigFlag_SyncWorkerThreads;
        vk->ConfigureEvent(Event,&cfg);
    }else if(type==kUnityGfxDeviceEventShutdown){
        std::lock_guard<std::mutex> lock(mutex);
        // Never free resources still referenced by Unity GPU commands.
        if(vk){auto inst=vk->Instance();if(inst.device&&vkDeviceWaitIdle(inst.device)==VK_SUCCESS)for(auto& r:requests)r->cleanup();}
        requests.clear();
    }
}
}
extern "C" {
void UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API UnityPluginLoad(IUnityInterfaces* interfaces){
    graphics=interfaces->Get<IUnityGraphics>();vk=interfaces->Get<IUnityGraphicsVulkan>();
    if(graphics){graphics->RegisterDeviceEventCallback(device_event);device_event(kUnityGfxDeviceEventInitialize);}
}
void UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API UnityPluginUnload(){
    if(graphics)graphics->UnregisterDeviceEventCallback(device_event);
    graphics=nullptr;vk=nullptr;
}
UnityRenderingEventAndData UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API GTEvent(){return render;}
void* UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API GTPrepare(void* a,void* b,void* c,void* ra,void* rb,void* rc,const unsigned char* bytes,int length,int fmt,int pass,int useBuffers){
    if(!a||!b||!c||!bytes||length<20||length>1024*1024||length%4||(fmt!=2&&fmt!=4)||(pass!=0&&pass!=1))return nullptr;
    std::lock_guard<std::mutex> lock(mutex);
    if(requests.size()>=16)return nullptr;
    if(useBuffers!=0&&useBuffers!=1)return nullptr;
    if(useBuffers&&(!ra||!rb||!rc))return nullptr;
    auto r=std::make_unique<Request>();r->tex[0]=a;r->tex[1]=b;r->tex[2]=c;r->format=fmt;r->pass=pass;
    r->buffers[0]=static_cast<UnityRenderBuffer>(ra);r->buffers[1]=static_cast<UnityRenderBuffer>(rb);r->buffers[2]=static_cast<UnityRenderBuffer>(rc);
    r->all_render_buffers=useBuffers!=0;
    r->words.resize(length/4);std::memcpy(r->words.data(),bytes,length);
    if(r->words[0]!=0x07230203)return nullptr;
    auto p=r.get();requests.push_back(std::move(r));return p;
}
int UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API GTStatus(void* p){return p?static_cast<Request*>(p)->status.load(std::memory_order_acquire):-100;}
int UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API GTObserve(void* p,int role,int phase,int* out,int count){
    if(!p||role<0||role>2||phase<0||phase>2||!out||count!=15)return 0;
    auto r=static_cast<Request*>(p);
    if(r->status.load(std::memory_order_acquire)==1)return 0;
    const auto& o=r->observations[role][phase];
    const int a[]={o.accessed,o.format,o.layout,o.usage,o.aspect,o.width,o.height,o.depth,o.type,o.samples,o.layers,o.mips,o.image_present,o.mismatch,r->route[role]};
    std::memcpy(out,a,sizeof(a));return 1;
}
int UNITY_INTERFACE_EXPORT UNITY_INTERFACE_API GTBarrier(void* p,int role,int* out,int count){
    if(!p||role<0||role>2||!out||count!=9)return 0;
    auto r=static_cast<Request*>(p);
    if(r->status.load(std::memory_order_acquire)==1)return 0;
    std::memcpy(out,r->barriers[role],8*sizeof(int));out[8]=r->barrier_verified[role];return 1;
}
}
