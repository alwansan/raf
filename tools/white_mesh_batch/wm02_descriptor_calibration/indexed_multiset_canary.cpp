// Authored synthetic Vulkan calibration. No original shader or scene data.
// Two actual indexed draws; two dynamic UBO sets, partial binding and rebind.
// Four integer pixels expose both UBO rows per draw, without arithmetic aliasing.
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
    need(argc==3,"arguments");
    const char* capture=std::getenv("WM02_INDEXED_CAPTURE_DIR");
    const char* output=std::getenv("WM02_INDEXED_RESULT_DIR");
    bool observed=capture&&*capture;
    need(output&&*output,"authored_result_directory");
    if(observed)need(std::filesystem::is_directory(capture)&&!std::filesystem::exists(std::string(capture)+"/snapshot.bin")&&!std::filesystem::exists(std::string(capture)+"/capture-error"),"fresh_capture_directory");
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="WM02 authored indexed multiset canary";app.apiVersion=VK_API_VERSION_1_1;
    const char* layers[]={"VK_LAYER_KHRONOS_validation","VK_LAYER_WM02_authored_indexed_multiset_observer"};const char* extensions[]={VK_EXT_DEBUG_UTILS_EXTENSION_NAME};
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
    uint32_t family=0;while(family<nq&&!(queues[family].queueFlags&VK_QUEUE_GRAPHICS_BIT))++family;need(family<nq,"graphics_queue");
    float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;VkDevice device;
    vk(vkCreateDevice(physical,&di,nullptr,&device),"device");
    VkQueue queue;vkGetDeviceQueue(device,family,0,&queue);
    VkDeviceSize a=alignup(std::max<VkDeviceSize>(sizeof(Word),16),std::max<VkDeviceSize>(props.limits.minUniformBufferOffsetAlignment,1));
    need(a>=16&&a<=4096,"ubo_alignment");
    Buffer u=buffer(device,mp,a*8,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT);
    Buffer out=buffer(device,mp,4*sizeof(Word),VK_BUFFER_USAGE_TRANSFER_DST_BIT);
    Buffer idx=buffer(device,mp,4*sizeof(uint16_t),VK_BUFFER_USAGE_INDEX_BUFFER_BIT);
    const uint16_t indices[4]={65535,2,0,1};std::memcpy(idx.map+idx.bind,indices,sizeof indices);
    for(uint32_t i=0;i<8;++i)write(u,u.bind+a*i,Word{0x1000u+i,0x2000u+i,0x3000u+i,0x4000u+i});
    VkFormat format=VK_FORMAT_R32G32B32A32_UINT;
    VkFormatProperties fp{};vkGetPhysicalDeviceFormatProperties(physical,format,&fp);
    need((fp.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT),"integer_color_format");
    VkImageCreateInfo ic{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ic.imageType=VK_IMAGE_TYPE_2D;ic.format=format;ic.extent={4,1,1};ic.mipLevels=1;ic.arrayLayers=1;ic.samples=VK_SAMPLE_COUNT_1_BIT;ic.tiling=VK_IMAGE_TILING_OPTIMAL;ic.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;ic.sharingMode=VK_SHARING_MODE_EXCLUSIVE;ic.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
    VkImage image;vk(vkCreateImage(device,&ic,nullptr,&image),"image");
    VkMemoryRequirements ir{};vkGetImageMemoryRequirements(device,image,&ir);
    uint32_t it=UINT32_MAX;
    for(uint32_t i=0;i<mp.memoryTypeCount;++i)if((ir.memoryTypeBits&(1u<<i))&&(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)){it=i;break;}
    need(it!=UINT32_MAX,"image_memory_type");
    VkMemoryAllocateInfo ia{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ia.allocationSize=ir.size;ia.memoryTypeIndex=it;VkDeviceMemory im;
    vk(vkAllocateMemory(device,&ia,nullptr,&im),"image_memory");vk(vkBindImageMemory(device,image,im,0),"image_bind");
    VkImageViewCreateInfo iv{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};iv.image=image;iv.viewType=VK_IMAGE_VIEW_TYPE_2D;iv.format=format;iv.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    VkImageView view;vk(vkCreateImageView(device,&iv,nullptr,&view),"image_view");
    VkAttachmentDescription attachment{};attachment.format=format;attachment.samples=VK_SAMPLE_COUNT_1_BIT;attachment.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;attachment.storeOp=VK_ATTACHMENT_STORE_OP_STORE;attachment.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;attachment.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;attachment.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;attachment.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
    VkAttachmentReference color{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription pass{};pass.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;pass.colorAttachmentCount=1;pass.pColorAttachments=&color;
    VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
    VkRenderPassCreateInfo rp{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};rp.attachmentCount=1;rp.pAttachments=&attachment;rp.subpassCount=1;rp.pSubpasses=&pass;rp.dependencyCount=1;rp.pDependencies=&dep;
    VkRenderPass render;vk(vkCreateRenderPass(device,&rp,nullptr,&render),"render_pass");
    VkFramebufferCreateInfo fb{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fb.renderPass=render;fb.attachmentCount=1;fb.pAttachments=&view;fb.width=4;fb.height=1;fb.layers=1;
    VkFramebuffer frame;vk(vkCreateFramebuffer(device,&fb,nullptr,&frame),"framebuffer");
    VkDescriptorSetLayoutBinding binding{3,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr};
    VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=1;li.pBindings=&binding;
    VkDescriptorSetLayout layout;vk(vkCreateDescriptorSetLayout(device,&li,nullptr,&layout),"layout");
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};VkDescriptorSetLayout pipeline_layouts[2]={layout,layout};pli.setLayoutCount=2;pli.pSetLayouts=pipeline_layouts;
    VkPipelineLayout pl;vk(vkCreatePipelineLayout(device,&pli,nullptr,&pl),"pipeline_layout");
    auto module=[&](const char* file){auto words=spirv(file);VkShaderModuleCreateInfo ci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};ci.codeSize=words.size()*4;ci.pCode=words.data();VkShaderModule m;vk(vkCreateShaderModule(device,&ci,nullptr,&m),"shader_module");return m;};
    VkShaderModule vs=module(argv[1]),fs=module(argv[2]);
    VkPipelineShaderStageCreateInfo stages[2]{};
    stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[0].module=vs;stages[1].module=fs;stages[0].pName=stages[1].pName="main";
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo assembly{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};assembly.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport viewport{0,0,4,1,0,1};VkRect2D scissor{{0,0},{4,1}};
    VkPipelineViewportStateCreateInfo vp{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};vp.viewportCount=1;vp.pViewports=&viewport;vp.scissorCount=1;vp.pScissors=&scissor;
    VkPipelineRasterizationStateCreateInfo raster{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};raster.polygonMode=VK_POLYGON_MODE_FILL;raster.cullMode=VK_CULL_MODE_NONE;raster.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;raster.lineWidth=1;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
    VkPipelineColorBlendAttachmentState blend_attachment{};blend_attachment.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT;
    VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};blend.attachmentCount=1;blend.pAttachments=&blend_attachment;
    VkDynamicState ds=VK_DYNAMIC_STATE_SCISSOR;VkPipelineDynamicStateCreateInfo dynamic_state{VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO};dynamic_state.dynamicStateCount=1;dynamic_state.pDynamicStates=&ds;
    VkGraphicsPipelineCreateInfo pi{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};pi.stageCount=2;pi.pStages=stages;pi.pVertexInputState=&vi;pi.pInputAssemblyState=&assembly;pi.pViewportState=&vp;pi.pRasterizationState=&raster;pi.pMultisampleState=&ms;pi.pColorBlendState=&blend;pi.pDynamicState=&dynamic_state;pi.layout=pl;pi.renderPass=render;pi.subpass=0;
    VkPipeline pipe;vk(vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,1,&pi,nullptr,&pipe),"graphics_pipeline");
    VkDescriptorPoolSize pool_size{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,3};VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpi.maxSets=3;dpi.poolSizeCount=1;dpi.pPoolSizes=&pool_size;
    VkDescriptorPool pool;vk(vkCreateDescriptorPool(device,&dpi,nullptr,&pool),"pool");
    VkDescriptorSetLayout layouts[3]={layout,layout,layout};VkDescriptorSetAllocateInfo dai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dai.descriptorPool=pool;dai.descriptorSetCount=3;dai.pSetLayouts=layouts;
    VkDescriptorSet sets[3];vk(vkAllocateDescriptorSets(device,&dai,sets),"sets");
    VkDescriptorBufferInfo ub{u.h,a,sizeof(Word)};VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstSet=sets[0];w.dstBinding=3;w.descriptorCount=1;w.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;w.pBufferInfo=&ub;
    vkUpdateDescriptorSets(device,1,&w,0,nullptr);
    VkCopyDescriptorSet copy{VK_STRUCTURE_TYPE_COPY_DESCRIPTOR_SET};copy.srcSet=sets[0];copy.dstSet=sets[1];copy.srcBinding=copy.dstBinding=3;copy.descriptorCount=1;
    vkUpdateDescriptorSets(device,0,nullptr,1,&copy);
    ub.offset=2*a;vkUpdateDescriptorSets(device,1,&w,0,nullptr);
    w.dstSet=sets[2];ub.offset=6*a;vkUpdateDescriptorSets(device,1,&w,0,nullptr);
    VkCommandPoolCreateInfo cpi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpi.queueFamilyIndex=family;
    VkCommandPool cp;vk(vkCreateCommandPool(device,&cpi,nullptr,&cp),"command_pool");
    VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=cp;cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cai.commandBufferCount=1;
    VkCommandBuffer cmd;vk(vkAllocateCommandBuffers(device,&cai,&cmd),"command_allocate");
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    vk(vkBeginCommandBuffer(cmd,&bi),"command_begin");
    VkClearValue clear{};VkRenderPassBeginInfo ri{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};ri.renderPass=render;ri.framebuffer=frame;ri.renderArea={{0,0},{4,1}};ri.clearValueCount=1;ri.pClearValues=&clear;
    vkCmdBeginRenderPass(cmd,&ri,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);
    VkDeviceSize base[2]={a,2*a};uint32_t dyn[2]={static_cast<uint32_t>(2*a),static_cast<uint32_t>(3*a)};
    uint32_t retained_dyn=static_cast<uint32_t>(a);
    Word record[4],submit[4],readback[4];VkDeviceSize offsets[4]{};
    vkCmdBindIndexBuffer(cmd,idx.h,sizeof(uint16_t),VK_INDEX_TYPE_UINT16);
    // Reverse partial bind: set1 is established first and deliberately never
    // rebound. Set0 changes independently between the two indexed draws.
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pl,1,1,&sets[2],1,&retained_dyn);
    for(uint32_t i=0;i<2;++i){
        offsets[2*i]=u.bind+base[i]+dyn[i];offsets[2*i+1]=u.bind+6*a+retained_dyn;
        record[2*i]=read(u,offsets[2*i]);record[2*i+1]=read(u,offsets[2*i+1]);
        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pl,0,1,&sets[1-i],1,&dyn[i]);
        VkRect2D tile{{static_cast<int32_t>(2*i),0},{2,1}};vkCmdSetScissor(cmd,0,1,&tile);
        vkCmdDrawIndexed(cmd,3,1,0,0,0);
    }
    vkCmdEndRenderPass(cmd);
    VkBufferImageCopy region{};region.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};region.imageExtent={4,1,1};
    vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.h,1,&region);
    VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,nullptr,0,nullptr);
    vk(vkEndCommandBuffer(cmd),"command_end");
    // Intentionally write distinct values after recording but before queue submission.
    need(offsets[0]!=offsets[2]&&offsets[0]!=offsets[1]&&offsets[2]!=offsets[1]&&offsets[1]==offsets[3],"offset_partition");
    for(uint32_t i=0;i<3;++i){
        Word later{0xa101u+i,0xb202u+i,0xc303u+i,0xd404u+i};write(u,offsets[i],later);
    }
    for(uint32_t i=0;i<4;++i){submit[i]=read(u,offsets[i]);need(record[i]!=submit[i],"record_submit_discriminator");}
    for(uint32_t i=0;i<2;++i)
        need(submit[2*i]!=read(u,u.bind+base[i])&&submit[2*i]!=read(u,u.bind+dyn[i]),"base_dynamic_discriminator");
    need(submit[1]!=read(u,u.bind+6*a)&&submit[1]!=read(u,u.bind+retained_dyn),"retained_base_dynamic_discriminator");
    flush(device,u);flush(device,out);flush(device,idx);
    VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;vk(vkCreateFence(device,&fi,nullptr,&fence),"fence");
    VkSubmitInfo sub{VK_STRUCTURE_TYPE_SUBMIT_INFO};sub.commandBufferCount=1;sub.pCommandBuffers=&cmd;
    vk(vkQueueSubmit(queue,1,&sub,fence),"submit");vk(vkWaitForFences(device,1,&fence,VK_TRUE,10000000000ull),"fence_wait");
    invalidate(device,out);
    for(uint32_t i=0;i<4;++i){readback[i]=read(out,out.bind+i*sizeof(Word));need(readback[i]==submit[i]&&readback[i]!=record[i],"gpu_readback_exact");}
    need(readback[0]!=readback[2]&&readback[0]!=readback[1]&&readback[2]!=readback[1]&&readback[1]==readback[3],"partial_bind_raster_values");
    bool uc=u.coherent&&idx.coherent,oc=out.coherent;
    vkDestroyFence(device,fence,nullptr);vkDestroyCommandPool(device,cp,nullptr);vkDestroyDescriptorPool(device,pool,nullptr);
    vkDestroyPipeline(device,pipe,nullptr);vkDestroyShaderModule(device,vs,nullptr);vkDestroyShaderModule(device,fs,nullptr);vkDestroyPipelineLayout(device,pl,nullptr);vkDestroyDescriptorSetLayout(device,layout,nullptr);
    vkDestroyFramebuffer(device,frame,nullptr);vkDestroyRenderPass(device,render,nullptr);vkDestroyImageView(device,view,nullptr);vkDestroyImage(device,image,nullptr);vkFreeMemory(device,im,nullptr);
    destroy(device,idx);destroy(device,out);destroy(device,u);vkDestroyDevice(device,nullptr);
    destroy_debug(instance,messenger,nullptr);vkDestroyInstance(instance,nullptr);
    need(validation_errors.load()==0,"validation_errors");
    if(observed){
        std::string root(capture);
        need(!std::filesystem::exists(root+"/capture-error"),"layer_reported_unsupported");
        std::ifstream f(root+"/snapshot.bin",std::ios::binary|std::ios::ate);
        need(bool(f)&&f.tellg()==static_cast<std::streamoff>(sizeof readback),"layer_snapshot_size");
        std::array<Word,4> intercepted{};f.seekg(0);
        f.read(reinterpret_cast<char*>(intercepted.data()),sizeof readback);
        need(bool(f)&&std::equal(intercepted.begin(),intercepted.end(),readback),"intercepted_snapshot_gpu_match");
    }
    {
        std::ofstream f(std::string(output)+"/gpu-readback.bin",std::ios::binary|std::ios::trunc);
        f.write(reinterpret_cast<const char*>(readback),sizeof readback);f.close();need(bool(f),"authored_readback_file");
    }
    std::cout<<"WM02_INDEXED_MULTISET_CALIBRATION {\"status\":\"OBSERVED_AUTHORED_VULKAN_INDEXED_MULTISET_UBO_CALIBRATION\",\"draws\":2,\"indexed_draws\":2,\"descriptor_sets_per_draw\":2,\"partial_bind_calls\":3,\"retained_set_raster_exact\":true,\"integer_pixels\":4,\"exact_gpu_readback_words\":16,\"descriptor_copies\":1,\"copied_set_base_retained\":true,\"updated_original_base_observed\":true,\"nonzero_buffer_memory_binding\":true,\"base_plus_dynamic_offset_verified\":true,\"post_record_pre_submit_host_write_observed\":true,\"record_time_values_rejected\":true,\"input_host_coherent\":"<<(uc?"true":"false")<<",\"output_host_coherent\":"<<(oc?"true":"false")<<",\"explicit_input_flush\":"<<(uc?"false":"true")<<",\"explicit_output_invalidate\":"<<(oc?"false":"true")<<",\"lavapipe\":true,\"khronos_validation_enabled\":true,\"validation_errors\":0,\"layer_interception_verified\":"<<(observed?"true":"false")<<",\"layer_snapshot_matches_gpu\":"<<(observed?"true":"false")<<",\"layer_snapshot_words\":"<<(observed?16:0)<<",\"authored_layer_enabled\":"<<(observed?"true":"false")<<",\"android_runtime\":false,\"actual_case2_values_verified\":false,\"game_runtime\":false,\"XAPK\":false}\n";
    return 0;
}catch(const std::exception& e){std::cerr<<"WM02_INDEXED_MULTISET_CALIBRATION_FAILURE="<<e.what()<<"\n";return 2;}
}
