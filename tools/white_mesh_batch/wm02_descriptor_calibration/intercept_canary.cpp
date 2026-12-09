// Authored synthetic Vulkan calibration. No original shader or scene data.
// GPU reads dynamic UBOs from two copied/updated sets; host writes occur
// after command recording, before submit. No layer interception claim.
#include <vulkan/vulkan.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <filesystem>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Word=std::array<uint32_t,4>;
std::atomic<uint32_t> validation_errors{0};
VKAPI_ATTR VkBool32 VKAPI_CALL validation(VkDebugUtilsMessageSeverityFlagBitsEXT severity,VkDebugUtilsMessageTypeFlagsEXT,const VkDebugUtilsMessengerCallbackDataEXT*,void*){
    if(severity&VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT)++validation_errors;
    return VK_FALSE;
}
void need(bool b,const char* stage){if(!b)throw std::runtime_error(stage);}
void vk(VkResult r,const char* stage){need(r==VK_SUCCESS,stage);}
VkDeviceSize alignup(VkDeviceSize n,VkDeviceSize a){need(a>0&&n<1048576&&a<1048576,"alignment");return ((n+a-1)/a)*a;}
struct Buffer{
    VkBuffer h=VK_NULL_HANDLE;VkDeviceMemory mem=VK_NULL_HANDLE;
    VkDeviceSize bind=0,size=0,allocation=0;uint8_t* map=nullptr;bool coherent=false;
};
Buffer buffer(VkDevice d,const VkPhysicalDeviceMemoryProperties& mp,VkDeviceSize bytes,VkBufferUsageFlags usage){
    Buffer b;b.size=bytes;
    VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=bytes;ci.usage=usage;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
    vk(vkCreateBuffer(d,&ci,nullptr,&b.h),"create_buffer");
    VkMemoryRequirements rq{};vkGetBufferMemoryRequirements(d,b.h,&rq);
    b.bind=rq.alignment;b.allocation=rq.size+b.bind;need(b.bind>0&&b.allocation<1048576,"buffer_memory_bounds");
    uint32_t type=UINT32_MAX;
    for(uint32_t i=0;i<mp.memoryTypeCount;++i){
        auto flags=mp.memoryTypes[i].propertyFlags;
        if(!(rq.memoryTypeBits&(1u<<i))||!(flags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT))continue;
        if(type==UINT32_MAX||(flags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))type=i;
        if(flags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)break;
    }
    need(type!=UINT32_MAX,"host_visible_memory");
    b.coherent=(mp.memoryTypes[type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)!=0;
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ai.allocationSize=b.allocation;ai.memoryTypeIndex=type;
    vk(vkAllocateMemory(d,&ai,nullptr,&b.mem),"allocate_memory");
    vk(vkBindBufferMemory(d,b.h,b.mem,b.bind),"bind_memory_nonzero");
    void* ptr=nullptr;vk(vkMapMemory(d,b.mem,0,VK_WHOLE_SIZE,0,&ptr),"map_memory");need(ptr!=nullptr,"map_pointer");
    b.map=static_cast<uint8_t*>(ptr);std::memset(b.map,0,static_cast<size_t>(b.allocation));return b;
}
void flush(VkDevice d,const Buffer& b){
    if(!b.coherent){VkMappedMemoryRange r{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};r.memory=b.mem;r.offset=0;r.size=VK_WHOLE_SIZE;vk(vkFlushMappedMemoryRanges(d,1,&r),"flush");}
}
void invalidate(VkDevice d,const Buffer& b){
    if(!b.coherent){VkMappedMemoryRange r{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};r.memory=b.mem;r.offset=0;r.size=VK_WHOLE_SIZE;vk(vkInvalidateMappedMemoryRanges(d,1,&r),"invalidate");}
}
void destroy(VkDevice d,Buffer& b){vkUnmapMemory(d,b.mem);vkDestroyBuffer(d,b.h,nullptr);vkFreeMemory(d,b.mem,nullptr);}
Word read(const Buffer& b,VkDeviceSize off){
    need(off>=b.bind&&off+sizeof(Word)<=b.bind+b.size,"read_bounds");
    Word w{};std::memcpy(w.data(),b.map+off,sizeof w);return w;
}
void write(Buffer& b,VkDeviceSize off,const Word& w){
    need(off>=b.bind&&off+sizeof(Word)<=b.bind+b.size,"write_bounds");std::memcpy(b.map+off,w.data(),sizeof w);
}
std::vector<uint32_t> spirv(const char* path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);need(bool(f),"shader_open");
    auto n=f.tellg();need(n>=20&&n<=262144&&n%4==0,"shader_size");
    std::vector<uint32_t> v(static_cast<size_t>(n)/4);f.seekg(0);f.read(reinterpret_cast<char*>(v.data()),n);
    need(bool(f)&&v[0]==0x07230203,"shader_read");return v;
}
int main(int argc,char** argv){
try{
    need(argc==2,"arguments");
    const char* capture=std::getenv("WM02_AUTHORED_CAPTURE_DIR");
    const char* output=std::getenv("WM02_AUTHORED_RESULT_DIR");
    bool observed=capture&&*capture;
    need(output&&*output,"authored_result_directory");
    if(observed)need(std::filesystem::is_directory(capture)&&!std::filesystem::exists(std::string(capture)+"/snapshot.bin")&&!std::filesystem::exists(std::string(capture)+"/capture-error"),"fresh_capture_directory");
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="WM02 authored descriptor canary";app.apiVersion=VK_API_VERSION_1_1;
    const char* layers[]={"VK_LAYER_KHRONOS_validation","VK_LAYER_WM02_authored_descriptor_observer"};const char* extensions[]={VK_EXT_DEBUG_UTILS_EXTENSION_NAME};
    VkDebugUtilsMessengerCreateInfoEXT debug{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
    debug.messageSeverity=VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
    debug.messageType=VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
    debug.pfnUserCallback=validation;
    VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&app;ii.enabledLayerCount=observed?2:1;ii.ppEnabledLayerNames=layers;ii.enabledExtensionCount=1;ii.ppEnabledExtensionNames=extensions;ii.pNext=&debug;VkInstance instance;
    vk(vkCreateInstance(&ii,nullptr,&instance),"instance_validation_enabled");
    auto create_debug=reinterpret_cast<PFN_vkCreateDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(instance,"vkCreateDebugUtilsMessengerEXT"));
    auto destroy_debug=reinterpret_cast<PFN_vkDestroyDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(instance,"vkDestroyDebugUtilsMessengerEXT"));
    need(create_debug&&destroy_debug,"debug_utils");
    VkDebugUtilsMessengerEXT messenger;vk(create_debug(instance,&debug,nullptr,&messenger),"debug_messenger");
    uint32_t count=0;vk(vkEnumeratePhysicalDevices(instance,&count,nullptr),"enumerate_count");need(count==1,"single_icd");
    VkPhysicalDevice physical;vk(vkEnumeratePhysicalDevices(instance,&count,&physical),"enumerate_device");
    VkPhysicalDeviceProperties props{};vkGetPhysicalDeviceProperties(physical,&props);
    std::string dev=props.deviceName;need(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU&&(dev.find("llvmpipe")!=std::string::npos||dev.find("lavapipe")!=std::string::npos),"lavapipe_only");
    VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&nq,nullptr);need(nq>0&&nq<=64,"queue_count");
    std::vector<VkQueueFamilyProperties> queues(nq);vkGetPhysicalDeviceQueueFamilyProperties(physical,&nq,queues.data());
    uint32_t family=0;while(family<nq&&!(queues[family].queueFlags&VK_QUEUE_COMPUTE_BIT))++family;need(family<nq,"compute_queue");
    float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;VkDevice device;
    vk(vkCreateDevice(physical,&di,nullptr,&device),"device");
    VkQueue queue;vkGetDeviceQueue(device,family,0,&queue);
    VkDeviceSize a=alignup(std::max<VkDeviceSize>(sizeof(Word),16),std::max<VkDeviceSize>(props.limits.minUniformBufferOffsetAlignment,1));
    need(a>=16&&a<=4096,"ubo_alignment");
    Buffer u=buffer(device,mp,a*8,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT);
    Buffer out=buffer(device,mp,2*sizeof(Word),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
    for(uint32_t i=0;i<8;++i)write(u,u.bind+a*i,Word{0x1000u+i,0x2000u+i,0x3000u+i,0x4000u+i});
    std::array<VkDescriptorSetLayoutBinding,2> bindings{};
    bindings[0]={3,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
    bindings[1]={5,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
    VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=2;li.pBindings=bindings.data();
    VkDescriptorSetLayout layout;vk(vkCreateDescriptorSetLayout(device,&li,nullptr,&layout),"layout");
    VkPushConstantRange pc{VK_SHADER_STAGE_COMPUTE_BIT,0,4};VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=1;pli.pSetLayouts=&layout;pli.pushConstantRangeCount=1;pli.pPushConstantRanges=&pc;
    VkPipelineLayout pl;vk(vkCreatePipelineLayout(device,&pli,nullptr,&pl),"pipeline_layout");
    auto words=spirv(argv[1]);VkShaderModuleCreateInfo si{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};si.codeSize=words.size()*4;si.pCode=words.data();
    VkShaderModule sm;vk(vkCreateShaderModule(device,&si,nullptr,&sm),"module");
    VkComputePipelineCreateInfo pi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pi.layout=pl;pi.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;pi.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;pi.stage.module=sm;pi.stage.pName="main";
    VkPipeline pipe;vk(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pi,nullptr,&pipe),"compute_pipeline");
    std::array<VkDescriptorPoolSize,2> sizes{{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,2}}};
    VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpi.maxSets=2;dpi.poolSizeCount=2;dpi.pPoolSizes=sizes.data();
    VkDescriptorPool pool;vk(vkCreateDescriptorPool(device,&dpi,nullptr,&pool),"pool");
    VkDescriptorSetLayout layouts[2]={layout,layout};VkDescriptorSetAllocateInfo dai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dai.descriptorPool=pool;dai.descriptorSetCount=2;dai.pSetLayouts=layouts;
    VkDescriptorSet sets[2];vk(vkAllocateDescriptorSets(device,&dai,sets),"sets");
    VkDescriptorBufferInfo ub{u.h,a,sizeof(Word)},ob{out.h,0,2*sizeof(Word)};
    VkWriteDescriptorSet w[2]{};for(auto& x:w){x.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;x.dstSet=sets[0];x.descriptorCount=1;}
    w[0].dstBinding=3;w[0].descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;w[0].pBufferInfo=&ub;
    w[1].dstBinding=5;w[1].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;w[1].pBufferInfo=&ob;
    vkUpdateDescriptorSets(device,2,w,0,nullptr);
    VkCopyDescriptorSet copy[2]{};
    for(uint32_t i=0;i<2;++i){copy[i].sType=VK_STRUCTURE_TYPE_COPY_DESCRIPTOR_SET;copy[i].srcSet=sets[0];copy[i].dstSet=sets[1];copy[i].srcBinding=copy[i].dstBinding=bindings[i].binding;copy[i].descriptorCount=1;}
    vkUpdateDescriptorSets(device,0,nullptr,2,copy);
    // Update original before recording; copied set must retain old base.
    ub.offset=2*a;vkUpdateDescriptorSets(device,1,w,0,nullptr);
    VkCommandPoolCreateInfo cpi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpi.queueFamilyIndex=family;
    VkCommandPool cp;vk(vkCreateCommandPool(device,&cpi,nullptr,&cp),"command_pool");
    VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=cp;cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cai.commandBufferCount=1;
    VkCommandBuffer cmd;vk(vkAllocateCommandBuffers(device,&cai,&cmd),"command_allocate");
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    vk(vkBeginCommandBuffer(cmd,&bi),"command_begin");vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);
    VkDeviceSize base[2]={a,2*a};uint32_t dyn[2]={static_cast<uint32_t>(2*a),static_cast<uint32_t>(3*a)};
    Word record[2],submit[2],readback[2];VkDeviceSize offsets[2]{};
    for(uint32_t i=0;i<2;++i){
        // Authored call-site prediction, not an intercepted API trace.
        offsets[i]=u.bind+base[i]+dyn[i];
        record[i]=read(u,offsets[i]);
        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&sets[1-i],1,&dyn[i]);
        vkCmdPushConstants(cmd,pl,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&i);vkCmdDispatch(cmd,1,1,1);
    }
    VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,nullptr,0,nullptr);
    vk(vkEndCommandBuffer(cmd),"command_end");
    // Intentionally write distinct values after recording but before queue submission.
    for(uint32_t i=0;i<2;++i){
        Word later{0xa101u+i,0xb202u+i,0xc303u+i,0xd404u+i};write(u,offsets[i],later);submit[i]=read(u,offsets[i]);
        need(record[i]!=submit[i],"record_submit_discriminator");
        need(submit[i]!=read(u,u.bind+base[i])&&submit[i]!=read(u,u.bind+dyn[i]),"base_dynamic_discriminator");
    }
    flush(device,u);flush(device,out);
    VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;vk(vkCreateFence(device,&fi,nullptr,&fence),"fence");
    VkSubmitInfo sub{VK_STRUCTURE_TYPE_SUBMIT_INFO};sub.commandBufferCount=1;sub.pCommandBuffers=&cmd;
    vk(vkQueueSubmit(queue,1,&sub,fence),"submit");vk(vkWaitForFences(device,1,&fence,VK_TRUE,10000000000ull),"fence_wait");
    invalidate(device,out);
    for(uint32_t i=0;i<2;++i){readback[i]=read(out,out.bind+i*sizeof(Word));need(readback[i]==submit[i]&&readback[i]!=record[i],"gpu_readback_exact");}
    need(readback[0]!=readback[1],"distinct_dispatch_values");
    bool uc=u.coherent,oc=out.coherent;
    vkDestroyFence(device,fence,nullptr);vkDestroyCommandPool(device,cp,nullptr);vkDestroyDescriptorPool(device,pool,nullptr);
    vkDestroyPipeline(device,pipe,nullptr);vkDestroyShaderModule(device,sm,nullptr);vkDestroyPipelineLayout(device,pl,nullptr);vkDestroyDescriptorSetLayout(device,layout,nullptr);
    destroy(device,out);destroy(device,u);vkDestroyDevice(device,nullptr);
    destroy_debug(instance,messenger,nullptr);vkDestroyInstance(instance,nullptr);
    need(validation_errors.load()==0,"validation_errors");
    if(observed){
        std::string root(capture);
        need(!std::filesystem::exists(root+"/capture-error"),"layer_reported_unsupported");
        std::ifstream f(root+"/snapshot.bin",std::ios::binary|std::ios::ate);
        need(bool(f)&&f.tellg()==static_cast<std::streamoff>(sizeof readback),"layer_snapshot_size");
        std::array<Word,2> intercepted{};f.seekg(0);
        f.read(reinterpret_cast<char*>(intercepted.data()),sizeof readback);
        need(bool(f)&&intercepted[0]==readback[0]&&intercepted[1]==readback[1],"intercepted_snapshot_gpu_match");
    }
    {
        std::ofstream f(std::string(output)+"/gpu-readback.bin",std::ios::binary|std::ios::trunc);
        f.write(reinterpret_cast<const char*>(readback),sizeof readback);f.close();need(bool(f),"authored_readback_file");
    }
    std::cout<<"WM02_DESCRIPTOR_CALIBRATION {\"status\":\"OBSERVED_AUTHORED_VULKAN_DYNAMIC_UBO_CALIBRATION\",\"dispatches\":2,\"exact_gpu_readback_words\":8,\"descriptor_copies\":2,\"copied_set_base_retained\":true,\"updated_original_base_observed\":true,\"nonzero_buffer_memory_binding\":true,\"base_plus_dynamic_offset_verified\":true,\"post_record_pre_submit_host_write_observed\":true,\"record_time_values_rejected\":true,\"input_host_coherent\":"<<(uc?"true":"false")<<",\"output_host_coherent\":"<<(oc?"true":"false")<<",\"explicit_input_flush\":"<<(uc?"false":"true")<<",\"explicit_output_invalidate\":"<<(oc?"false":"true")<<",\"lavapipe\":true,\"khronos_validation_enabled\":true,\"validation_errors\":0,\"layer_interception_verified\":"<<(observed?"true":"false")<<",\"layer_snapshot_matches_gpu\":"<<(observed?"true":"false")<<",\"layer_snapshot_words\":"<<(observed?8:0)<<",\"authored_layer_enabled\":"<<(observed?"true":"false")<<",\"android_runtime\":false,\"actual_case2_values_verified\":false,\"game_runtime\":false,\"XAPK\":false}\n";
    return 0;
}catch(const std::exception& e){std::cerr<<"WM02_DESCRIPTOR_CALIBRATION_FAILURE="<<e.what()<<"\n";return 2;}
}
