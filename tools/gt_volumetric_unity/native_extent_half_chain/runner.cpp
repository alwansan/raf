// Authored source-free Vulkan 1.1 calibration. No game modules or payloads.
// A single submission renders an 8x8 half attachment, copies it on-device,
// samples the copied image with two raster consumers, and finally reads back.
#include <vulkan/vulkan.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

static constexpr uint32_t W=PW,H=PH,FW=CW,FH=CH,GUARD=32;
static_assert(W==FW/2&&H==FH/2&&W>0&&H>0&&FW<=64&&FH<=64);
static constexpr VkDeviceSize HALF=W*H*8,FULL=FW*FH*16;
static constexpr std::array<VkDeviceSize,4> OFF={GUARD,GUARD+HALF+GUARD,GUARD+2*HALF+2*GUARD,GUARD+2*HALF+FULL+3*GUARD};
static constexpr VkDeviceSize TOTAL=OFF[3]+FULL+GUARD;
static uint32_t warnings=0,errors=0;
static void need(bool b,const char* label){if(!b)throw std::runtime_error(label);}
static void ck(VkResult r,const char* label){need(r==VK_SUCCESS,label);}
static VKAPI_ATTR VkBool32 VKAPI_CALL debug(VkDebugUtilsMessageSeverityFlagBitsEXT s,VkDebugUtilsMessageTypeFlagsEXT,const VkDebugUtilsMessengerCallbackDataEXT* data,void*){
    if(s&VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT)++errors;
    if(s&VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT)++warnings;
    if(data&&data->pMessage&&errors+warnings<=8)std::cerr<<"AUTHORED_VALIDATION "<<data->pMessage<<"\n";
    return VK_FALSE;
}
static std::vector<uint32_t> words(const std::string& p){
    std::ifstream f(p,std::ios::binary|std::ios::ate);
    need(bool(f),"spv_open");auto n=f.tellg();need(n>=20&&n<=1048576&&n%4==0,"spv_extent");
    std::vector<uint32_t> a(size_t(n)/4);f.seekg(0);f.read(reinterpret_cast<char*>(a.data()),n);
    need(bool(f)&&a[0]==0x07230203,"spv_read");return a;
}
struct Image {VkImage image{};VkDeviceMemory memory{};VkImageView view{};VkFramebuffer fb{};};
struct Context {
    VkInstance instance{};VkDebugUtilsMessengerEXT messenger{};
    VkPhysicalDevice phys{};VkDevice dev{};VkQueue queue{};uint32_t family{};
    VkPhysicalDeviceMemoryProperties mem{};
    VkCommandPool pool{};VkCommandBuffer cmd{};VkFence fence{};
    VkBuffer output{};VkDeviceMemory output_mem{};VkDeviceSize output_alloc{};
    VkRenderPass halfpass{},fullpass{};
    VkDescriptorSetLayout setlayout{};VkDescriptorPool descriptors{};VkDescriptorSet set{};
    VkPipelineLayout producer_layout{},consumer_layout{};
    VkPipeline producer{},consumer{};VkShaderModule vs{},fs{},cs{};VkSampler sampler{};
    std::array<Image,4> im{};
    uint32_t memory_type(uint32_t bits,VkMemoryPropertyFlags want){
        for(uint32_t i=0;i<mem.memoryTypeCount;i++)if((bits&(1u<<i))&&(mem.memoryTypes[i].propertyFlags&want)==want)return i;
        throw std::runtime_error("memory_type");
    }
    void init(){
        uint32_t n=0;ck(vkEnumerateInstanceLayerProperties(&n,nullptr),"layers_count");
        std::vector<VkLayerProperties> layers(n);ck(vkEnumerateInstanceLayerProperties(&n,layers.data()),"layers");
        need(std::any_of(layers.begin(),layers.end(),[](auto& x){return !std::strcmp(x.layerName,"VK_LAYER_KHRONOS_validation");}),"validation_layer");
        const char* layer="VK_LAYER_KHRONOS_validation";
        auto has=[&](const char* provider,const char* name){
            uint32_t k=0;ck(vkEnumerateInstanceExtensionProperties(provider,&k,nullptr),"ext_count");
            std::vector<VkExtensionProperties> e(k);ck(vkEnumerateInstanceExtensionProperties(provider,&k,e.data()),"extensions");
            return std::any_of(e.begin(),e.end(),[&](auto& x){return !std::strcmp(x.extensionName,name);});
        };
        need(has(nullptr,VK_EXT_DEBUG_UTILS_EXTENSION_NAME)||has(layer,VK_EXT_DEBUG_UTILS_EXTENSION_NAME),"debug_extension");
        need(has(layer,VK_EXT_VALIDATION_FEATURES_EXTENSION_NAME)||has(nullptr,VK_EXT_VALIDATION_FEATURES_EXTENSION_NAME),"sync_extension");
        const char* extensions[]={VK_EXT_DEBUG_UTILS_EXTENSION_NAME,VK_EXT_VALIDATION_FEATURES_EXTENSION_NAME};
        VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="GT authored resident half calibration";app.apiVersion=VK_API_VERSION_1_1;
        VkDebugUtilsMessengerCreateInfoEXT dbg{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
        dbg.messageSeverity=VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
        dbg.messageType=VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
        dbg.pfnUserCallback=debug;
        VkValidationFeatureEnableEXT sync=VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION_EXT;
        VkValidationFeaturesEXT features{VK_STRUCTURE_TYPE_VALIDATION_FEATURES_EXT};features.enabledValidationFeatureCount=1;features.pEnabledValidationFeatures=&sync;
        features.pNext=&dbg;
        VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ci.pApplicationInfo=&app;ci.enabledLayerCount=1;ci.ppEnabledLayerNames=&layer;ci.enabledExtensionCount=2;ci.ppEnabledExtensionNames=extensions;ci.pNext=&features;
        ck(vkCreateInstance(&ci,nullptr,&instance),"instance");
        auto create=reinterpret_cast<PFN_vkCreateDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(instance,"vkCreateDebugUtilsMessengerEXT"));
        need(create!=nullptr,"debug_create_proc");ck(create(instance,&dbg,nullptr,&messenger),"debug_create");
        ck(vkEnumeratePhysicalDevices(instance,&n,nullptr),"physical_count");need(n==1,"one_physical_device");
        ck(vkEnumeratePhysicalDevices(instance,&n,&phys),"physical_device");
        VkPhysicalDeviceProperties prop{};vkGetPhysicalDeviceProperties(phys,&prop);
        need(prop.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU&&prop.apiVersion>=VK_API_VERSION_1_1,"software_vulkan11");
        vkGetPhysicalDeviceMemoryProperties(phys,&mem);
        vkGetPhysicalDeviceQueueFamilyProperties(phys,&n,nullptr);std::vector<VkQueueFamilyProperties> families(n);vkGetPhysicalDeviceQueueFamilyProperties(phys,&n,families.data());
        family=n;for(uint32_t i=0;i<n;i++)if(families[i].queueCount&&(families[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}
        need(family<n,"graphics_queue");
        float priority=1.f;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
        VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;
        ck(vkCreateDevice(phys,&di,nullptr,&dev),"device");vkGetDeviceQueue(dev,family,0,&queue);
        VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;
        ck(vkCreateCommandPool(dev,&pi,nullptr,&pool),"pool");
        VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=pool;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ai.commandBufferCount=1;
        ck(vkAllocateCommandBuffers(dev,&ai,&cmd),"command");
        VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};ck(vkCreateFence(dev,&fi,nullptr,&fence),"fence");
    }
    VkRenderPass pass(VkFormat fmt){
        VkAttachmentDescription a{};a.format=fmt;a.samples=VK_SAMPLE_COUNT_1_BIT;a.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a.storeOp=VK_ATTACHMENT_STORE_OP_STORE;a.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a.initialLayout=a.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;
        VkAttachmentReference ar{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
        VkSubpassDescription s{};s.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;s.colorAttachmentCount=1;s.pColorAttachments=&ar;
        VkRenderPassCreateInfo ci{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};ci.attachmentCount=1;ci.pAttachments=&a;ci.subpassCount=1;ci.pSubpasses=&s;
        VkRenderPass p{};ck(vkCreateRenderPass(dev,&ci,nullptr,&p),"render_pass");return p;
    }
    void image(Image& a,VkFormat fmt,VkImageUsageFlags usage,VkRenderPass rp){
        const uint32_t w=fmt==VK_FORMAT_R32G32B32A32_SFLOAT?FW:W,h=fmt==VK_FORMAT_R32G32B32A32_SFLOAT?FH:H;
        VkFormatProperties fp{};vkGetPhysicalDeviceFormatProperties(phys,fmt,&fp);
        VkFormatFeatureFlags req=0;
        if(usage&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT)req|=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT;
        if(usage&VK_IMAGE_USAGE_TRANSFER_SRC_BIT)req|=VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
        if(usage&VK_IMAGE_USAGE_TRANSFER_DST_BIT)req|=VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        if(usage&VK_IMAGE_USAGE_SAMPLED_BIT)req|=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
        need((fp.optimalTilingFeatures&req)==req,"optimal_format_features");
        VkImageFormatProperties ip{};ck(vkGetPhysicalDeviceImageFormatProperties(phys,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip),"image_format");
        need(ip.maxExtent.width>=w&&ip.maxExtent.height>=h&&(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT),"image_extent");
        VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ci.imageType=VK_IMAGE_TYPE_2D;ci.format=fmt;ci.extent={w,h,1};ci.mipLevels=1;ci.arrayLayers=1;ci.samples=VK_SAMPLE_COUNT_1_BIT;ci.tiling=VK_IMAGE_TILING_OPTIMAL;ci.usage=usage;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;ci.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
        ck(vkCreateImage(dev,&ci,nullptr,&a.image),"image");
        VkMemoryRequirements mr{};vkGetImageMemoryRequirements(dev,a.image,&mr);
        VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=memory_type(mr.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
        ck(vkAllocateMemory(dev,&ma,nullptr,&a.memory),"image_memory");ck(vkBindImageMemory(dev,a.image,a.memory,0),"image_bind");
        VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=a.image;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=fmt;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        ck(vkCreateImageView(dev,&vi,nullptr,&a.view),"view");
        if(rp){
            VkFramebufferCreateInfo fi{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fi.renderPass=rp;fi.attachmentCount=1;fi.pAttachments=&a.view;fi.width=w;fi.height=h;fi.layers=1;
            ck(vkCreateFramebuffer(dev,&fi,nullptr,&a.fb),"framebuffer");
        }
    }
    VkShaderModule module(const std::string& p){
        auto a=words(p);VkShaderModuleCreateInfo ci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};ci.codeSize=a.size()*4;ci.pCode=a.data();
        VkShaderModule m{};ck(vkCreateShaderModule(dev,&ci,nullptr,&m),"shader_module");return m;
    }
    VkPipelineLayout layout(bool sample){
        VkPushConstantRange push{VK_SHADER_STAGE_FRAGMENT_BIT,0,4};
        VkPipelineLayoutCreateInfo ci{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};ci.pushConstantRangeCount=1;ci.pPushConstantRanges=&push;
        if(sample){ci.setLayoutCount=1;ci.pSetLayouts=&setlayout;}
        VkPipelineLayout p{};ck(vkCreatePipelineLayout(dev,&ci,nullptr,&p),"pipeline_layout");return p;
    }
    VkPipeline pipeline(VkShaderModule frag,VkRenderPass rp,VkPipelineLayout pl){
        VkPipelineShaderStageCreateInfo stages[2]{};
        stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=vs;stages[0].pName="main";
        stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=frag;stages[1].pName="main";
        VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
        VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
        const uint32_t w=rp==fullpass?FW:W,h=rp==fullpass?FH:H;
        VkViewport viewport{0,0,float(w),float(h),0,1};VkRect2D scissor{{0,0},{w,h}};
        VkPipelineViewportStateCreateInfo vp{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};vp.viewportCount=1;vp.pViewports=&viewport;vp.scissorCount=1;vp.pScissors=&scissor;
        VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};rs.polygonMode=VK_POLYGON_MODE_FILL;rs.cullMode=VK_CULL_MODE_NONE;rs.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;rs.lineWidth=1.f;
        VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
        VkPipelineColorBlendAttachmentState blend{};blend.colorWriteMask=15;
        VkPipelineColorBlendStateCreateInfo cb{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};cb.attachmentCount=1;cb.pAttachments=&blend;
        VkGraphicsPipelineCreateInfo ci{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};ci.stageCount=2;ci.pStages=stages;ci.pVertexInputState=&vi;ci.pInputAssemblyState=&ia;ci.pViewportState=&vp;ci.pRasterizationState=&rs;ci.pMultisampleState=&ms;ci.pColorBlendState=&cb;ci.layout=pl;ci.renderPass=rp;ci.subpass=0;
        VkPipeline p{};ck(vkCreateGraphicsPipelines(dev,VK_NULL_HANDLE,1,&ci,nullptr,&p),"pipeline");return p;
    }
    void resources(const std::string& root){
        halfpass=pass(VK_FORMAT_R16G16B16A16_SFLOAT);fullpass=pass(VK_FORMAT_R32G32B32A32_SFLOAT);
        image(im[0],VK_FORMAT_R16G16B16A16_SFLOAT,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,halfpass);
        image(im[1],VK_FORMAT_R16G16B16A16_SFLOAT,VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,VK_NULL_HANDLE);
        for(int i=2;i<4;i++)image(im[i],VK_FORMAT_R32G32B32A32_SFLOAT,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,fullpass);
        VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=TOTAL;bi.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        ck(vkCreateBuffer(dev,&bi,nullptr,&output),"output");
        VkMemoryRequirements mr{};vkGetBufferMemoryRequirements(dev,output,&mr);output_alloc=mr.size;
        VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=memory_type(mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        ck(vkAllocateMemory(dev,&ma,nullptr,&output_mem),"output_memory");ck(vkBindBufferMemory(dev,output,output_mem,0),"output_bind");
        void* ptr{};ck(vkMapMemory(dev,output_mem,0,output_alloc,0,&ptr),"output_init");std::memset(ptr,0xa5,TOTAL);vkUnmapMemory(dev,output_mem);
        VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=si.minFilter=VK_FILTER_LINEAR;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxLod=0;
        ck(vkCreateSampler(dev,&si,nullptr,&sampler),"sampler");
        VkDescriptorSetLayoutBinding b{0,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr};
        VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=1;li.pBindings=&b;ck(vkCreateDescriptorSetLayout(dev,&li,nullptr,&setlayout),"set_layout");
        VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1};VkDescriptorPoolCreateInfo pi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pi.maxSets=1;pi.poolSizeCount=1;pi.pPoolSizes=&ps;
        ck(vkCreateDescriptorPool(dev,&pi,nullptr,&descriptors),"descriptor_pool");
        VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ai.descriptorPool=descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&setlayout;
        ck(vkAllocateDescriptorSets(dev,&ai,&set),"descriptor_set");
        VkDescriptorImageInfo ii{sampler,im[1].view,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};VkWriteDescriptorSet wr{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr.dstSet=set;wr.dstBinding=0;wr.descriptorCount=1;wr.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;wr.pImageInfo=&ii;vkUpdateDescriptorSets(dev,1,&wr,0,nullptr);
        vs=module(root+"/full.vert.spv");fs=module(root+"/producer.frag.spv");cs=module(root+"/consumer.frag.spv");
        producer_layout=layout(false);consumer_layout=layout(true);
        producer=pipeline(fs,halfpass,producer_layout);consumer=pipeline(cs,fullpass,consumer_layout);
    }
    void barrier(Image& a,VkImageLayout old,VkImageLayout next,VkPipelineStageFlags src,VkPipelineStageFlags dst,VkAccessFlags sa,VkAccessFlags da){
        VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};b.oldLayout=old;b.newLayout=next;b.srcAccessMask=sa;b.dstAccessMask=da;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=a.image;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        vkCmdPipelineBarrier(cmd,src,dst,0,0,nullptr,0,nullptr,1,&b);
    }
    void render(int index,VkPipeline pipe,VkPipelineLayout pl,VkRenderPass rp,uint32_t push,bool bind){
        auto& a=im[index];
        barrier(a,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT);
        VkClearValue clear{};for(float& v:clear.color.float32)v=-32768.f;
        VkRenderPassBeginInfo ri{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};ri.renderPass=rp;ri.framebuffer=a.fb;ri.renderArea={{0,0},{index>=2?FW:W,index>=2?FH:H}};ri.clearValueCount=1;ri.pClearValues=&clear;
        vkCmdBeginRenderPass(cmd,&ri,VK_SUBPASS_CONTENTS_INLINE);
        vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);
        if(bind)vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pl,0,1,&set,0,nullptr);
        vkCmdPushConstants(cmd,pl,VK_SHADER_STAGE_FRAGMENT_BIT,0,4,&push);vkCmdDraw(cmd,3,1,0,0);
        vkCmdEndRenderPass(cmd);
        barrier(a,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT);
    }
    void readback(int index){
        VkBufferImageCopy b{};b.bufferOffset=OFF[index];b.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};b.imageExtent={index>=2?FW:W,index>=2?FH:H,1};
        vkCmdCopyImageToBuffer(cmd,im[index].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,output,1,&b);
    }
    void execute(uint32_t state,bool reverse,const std::string& target){
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};begin.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        ck(vkBeginCommandBuffer(cmd,&begin),"begin");
        render(0,producer,producer_layout,halfpass,state,false);
        barrier(im[1],VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,VK_ACCESS_TRANSFER_WRITE_BIT);
        std::array<VkImageCopy,H> copies{};
        uint32_t n=reverse?H:1;
        for(uint32_t y=0;y<n;y++){
            auto& c=copies[y];c.srcSubresource=c.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};
            c.srcOffset={0,reverse?int32_t(H-1-y):0,0};c.dstOffset={0,reverse?int32_t(y):0,0};c.extent={W,reverse?1u:H,1};
        }
        vkCmdCopyImage(cmd,im[0].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,im[1].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,n,copies.data());
        // Capture source and copied raw half data with no host access.
        readback(0);
        barrier(im[1],VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT);
        readback(1);
        barrier(im[1],VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT);
        render(2,consumer,consumer_layout,fullpass,0,true);readback(2);
        render(3,consumer,consumer_layout,fullpass,1,true);readback(3);
        VkBufferMemoryBarrier b{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};b.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;b.dstAccessMask=VK_ACCESS_HOST_READ_BIT;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.buffer=output;b.offset=0;b.size=TOTAL;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&b,0,nullptr);
        ck(vkEndCommandBuffer(cmd),"end");
        VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;
        ck(vkQueueSubmit(queue,1,&si,fence),"submit");ck(vkWaitForFences(dev,1,&fence,VK_TRUE,30000000000ull),"wait");
        // Only after the fence: host reads diagnostic data. Nothing is re-uploaded.
        void* ptr{};ck(vkMapMemory(dev,output_mem,0,output_alloc,0,&ptr),"readback_map");
        std::ofstream f(target,std::ios::binary|std::ios::trunc);need(bool(f),"readback_open");f.write(static_cast<char*>(ptr),TOTAL);f.close();vkUnmapMemory(dev,output_mem);need(bool(f),"readback_write");
    }
    ~Context(){
        if(dev){
            vkDeviceWaitIdle(dev);
            if(producer)vkDestroyPipeline(dev,producer,nullptr);if(consumer)vkDestroyPipeline(dev,consumer,nullptr);
            if(producer_layout)vkDestroyPipelineLayout(dev,producer_layout,nullptr);if(consumer_layout)vkDestroyPipelineLayout(dev,consumer_layout,nullptr);
            for(auto m:{vs,fs,cs})if(m)vkDestroyShaderModule(dev,m,nullptr);
            if(descriptors)vkDestroyDescriptorPool(dev,descriptors,nullptr);if(setlayout)vkDestroyDescriptorSetLayout(dev,setlayout,nullptr);if(sampler)vkDestroySampler(dev,sampler,nullptr);
            for(auto& a:im){if(a.fb)vkDestroyFramebuffer(dev,a.fb,nullptr);if(a.view)vkDestroyImageView(dev,a.view,nullptr);if(a.image)vkDestroyImage(dev,a.image,nullptr);if(a.memory)vkFreeMemory(dev,a.memory,nullptr);}
            if(halfpass)vkDestroyRenderPass(dev,halfpass,nullptr);if(fullpass)vkDestroyRenderPass(dev,fullpass,nullptr);
            if(output)vkDestroyBuffer(dev,output,nullptr);if(output_mem)vkFreeMemory(dev,output_mem,nullptr);
            if(fence)vkDestroyFence(dev,fence,nullptr);if(pool)vkDestroyCommandPool(dev,pool,nullptr);
            vkDestroyDevice(dev,nullptr);
        }
        if(messenger){auto destroy=reinterpret_cast<PFN_vkDestroyDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(instance,"vkDestroyDebugUtilsMessengerEXT"));if(destroy)destroy(instance,messenger,nullptr);}
        if(instance)vkDestroyInstance(instance,nullptr);
    }
};
int main(int argc,char** argv){
    try{
        need(argc==5,"args");std::string state=argv[2],order=argv[3];need(state=="0"||state=="1","state");need(order=="identity"||order=="reverse","order");
        {Context c;c.init();c.resources(argv[1]);c.execute(state=="1"?1:0,order=="reverse",argv[4]);}
        std::cout<<"validation_errors="<<errors<<" validation_warnings="<<warnings<<"\n";
        need(errors==0&&warnings==0,"validation");
        return 0;
    }catch(const std::exception& e){std::cerr<<"GT_GPU_RESIDENT_CHAIN_FAILED "<<e.what()<<"\n";return 2;}
}
