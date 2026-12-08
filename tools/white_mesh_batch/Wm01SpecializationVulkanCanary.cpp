// Authored real Vulkan canary. No game modules, data, Unity or Android guest.
#include <vulkan/vulkan.h>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <cstdio>

#define VK_OK(x) do { VkResult r=(x); if(r!=VK_SUCCESS){std::cerr<<"Vulkan failure "<<#x<<" result="<<int(r)<<"\n";std::abort();} }while(0)
constexpr uint32_t W=16,H=16,PIXELS=W*H*4;
static std::vector<uint32_t> words(const std::string& path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);assert(f);
    auto n=f.tellg();assert(n>0&&n%4==0&&n<65536);f.seekg(0);
    std::vector<uint32_t> v(size_t(n)/4);f.read(reinterpret_cast<char*>(v.data()),n);assert(f);return v;
}
int main(int argc,char**argv){
    assert(argc==5);std::string dir=argv[1],out=argv[2],trace=argv[3],arm=argv[4];
    assert(arm=="off"||arm=="on");
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="WM01 authored specialization";app.apiVersion=VK_API_VERSION_1_1;
    const char* layer="VK_LAYER_GT_fire34_draw_observer";VkInstanceCreateInfo ic{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&app;
    if(arm=="on"){ic.enabledLayerCount=1;ic.ppEnabledLayerNames=&layer;}
    VkInstance inst;VK_OK(vkCreateInstance(&ic,nullptr,&inst));
    uint32_t n=0;VK_OK(vkEnumeratePhysicalDevices(inst,&n,nullptr));assert(n==1);
    VkPhysicalDevice phy;VK_OK(vkEnumeratePhysicalDevices(inst,&n,&phy));
    VkPhysicalDeviceProperties props{};vkGetPhysicalDeviceProperties(phy,&props);
    assert(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU&&std::string(props.deviceName).find("llvmpipe")!=std::string::npos);
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(phy,&nq,nullptr);std::vector<VkQueueFamilyProperties> qs(nq);vkGetPhysicalDeviceQueueFamilyProperties(phy,&nq,qs.data());
    uint32_t qi=0;while(qi<nq&&!(qs[qi].queueFlags&VK_QUEUE_GRAPHICS_BIT))++qi;assert(qi<nq);
    float priority=1;VkDeviceQueueCreateInfo qc{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qc.queueFamilyIndex=qi;qc.queueCount=1;qc.pQueuePriorities=&priority;
    VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;
    VkDevice d;VK_OK(vkCreateDevice(phy,&dc,nullptr,&d));VkQueue queue;vkGetDeviceQueue(d,qi,0,&queue);
    VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(phy,&mp);
    auto allocate=[&](VkMemoryRequirements req,VkMemoryPropertyFlags flags){
        uint32_t i=0;while(i<mp.memoryTypeCount&&(!(req.memoryTypeBits&(1u<<i))||(mp.memoryTypes[i].propertyFlags&flags)!=flags))++i;assert(i<mp.memoryTypeCount);
        VkMemoryAllocateInfo a{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};a.allocationSize=req.size;a.memoryTypeIndex=i;VkDeviceMemory m;VK_OK(vkAllocateMemory(d,&a,nullptr,&m));return m;
    };
    auto buffer=[&](VkDeviceSize size,VkBufferUsageFlags usage,VkDeviceMemory& mem){
        VkBufferCreateInfo b{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};b.size=size;b.usage=usage;b.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        VkBuffer h;VK_OK(vkCreateBuffer(d,&b,nullptr,&h));VkMemoryRequirements req;vkGetBufferMemoryRequirements(d,h,&req);
        mem=allocate(req,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);VK_OK(vkBindBufferMemory(d,h,mem,0));return h;
    };
    VkDeviceMemory idxmem,readmem;VkBuffer idx=buffer(6,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,idxmem),read=buffer(PIXELS,VK_BUFFER_USAGE_TRANSFER_DST_BIT,readmem);
    void* p=nullptr;VK_OK(vkMapMemory(d,idxmem,0,6,0,&p));uint16_t ii[3]={0,1,2};std::memcpy(p,ii,6);vkUnmapMemory(d,idxmem);
    VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=VK_FORMAT_R8G8B8A8_UNORM;im.extent={W,H,1};im.mipLevels=1;im.arrayLayers=1;im.samples=VK_SAMPLE_COUNT_1_BIT;im.tiling=VK_IMAGE_TILING_OPTIMAL;im.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;im.sharingMode=VK_SHARING_MODE_EXCLUSIVE;im.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
    VkImage image;VK_OK(vkCreateImage(d,&im,nullptr,&image));VkMemoryRequirements ir;vkGetImageMemoryRequirements(d,image,&ir);VkDeviceMemory immem=allocate(ir,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);VK_OK(vkBindImageMemory(d,image,immem,0));
    VkImageViewCreateInfo vc{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vc.image=image;vc.viewType=VK_IMAGE_VIEW_TYPE_2D;vc.format=im.format;vc.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};VkImageView view;VK_OK(vkCreateImageView(d,&vc,nullptr,&view));
    VkAttachmentDescription at{};at.format=im.format;at.samples=VK_SAMPLE_COUNT_1_BIT;at.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;at.storeOp=VK_ATTACHMENT_STORE_OP_STORE;at.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;at.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;at.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;at.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
    VkAttachmentReference ar{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=1;sub.pColorAttachments=&ar;
    VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
    VkRenderPassCreateInfo rp{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};rp.attachmentCount=1;rp.pAttachments=&at;rp.subpassCount=1;rp.pSubpasses=&sub;rp.dependencyCount=1;rp.pDependencies=&dep;VkRenderPass pass;VK_OK(vkCreateRenderPass(d,&rp,nullptr,&pass));
    VkFramebufferCreateInfo fb{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fb.renderPass=pass;fb.attachmentCount=1;fb.pAttachments=&view;fb.width=W;fb.height=H;fb.layers=1;VkFramebuffer frame;VK_OK(vkCreateFramebuffer(d,&fb,nullptr,&frame));
    VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};VkPipelineLayout layout;VK_OK(vkCreatePipelineLayout(d,&lc,nullptr,&layout));
    auto module=[&](const char* name){auto v=words(dir+"/"+name);VkShaderModuleCreateInfo s{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};s.codeSize=v.size()*4;s.pCode=v.data();VkShaderModule m;VK_OK(vkCreateShaderModule(d,&s,nullptr,&m));return m;};
    VkShaderModule vs=module("vert.spv"),fs=module("frag.spv");
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport vp{0,0,float(W),float(H),0,1};VkRect2D sc{{0,0},{W,H}};VkPipelineViewportStateCreateInfo vps{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};vps.viewportCount=1;vps.pViewports=&vp;vps.scissorCount=1;vps.pScissors=&sc;
    VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};rs.polygonMode=VK_POLYGON_MODE_FILL;rs.cullMode=VK_CULL_MODE_NONE;rs.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;rs.lineWidth=1;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
    VkPipelineColorBlendAttachmentState ba{};ba.colorWriteMask=15;VkPipelineColorBlendStateCreateInfo bs{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};bs.attachmentCount=1;bs.pAttachments=&ba;
    std::array<VkPipeline,3> pipes{};
    for(int k=0;k<3;k++){
        // Same raw modules; different stage-local specialization values.
        // Offsets intentionally nonzero; unmapped data must not be retained.
        uint32_t v[2]={0xdecafbadu,k==1?3u:1u},f[2]={k==1?4u:2u,0xabcdef01u};
        VkSpecializationMapEntry ve{7,4,4},fe{11,0,4};
        VkSpecializationInfo svi{1,&ve,sizeof v,v},sfi{1,&fe,sizeof f,f};
        VkPipelineShaderStageCreateInfo st[2]{};st[0].sType=st[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        st[0].stage=VK_SHADER_STAGE_VERTEX_BIT;st[0].module=vs;st[0].pName="main";st[0].pSpecializationInfo=&svi;
        st[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;st[1].module=fs;st[1].pName="main";st[1].pSpecializationInfo=&sfi;
        VkGraphicsPipelineCreateInfo pc{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};pc.stageCount=2;pc.pStages=st;pc.pVertexInputState=&vi;pc.pInputAssemblyState=&ia;pc.pViewportState=&vps;pc.pRasterizationState=&rs;pc.pMultisampleState=&ms;pc.pColorBlendState=&bs;pc.layout=layout;pc.renderPass=pass;
        VK_OK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&pc,nullptr,&pipes[k]));
    }
    // Exercise observer retention after original shader handles are destroyed.
    vkDestroyShaderModule(d,vs,nullptr);vkDestroyShaderModule(d,fs,nullptr);
    VkCommandPoolCreateInfo poolc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};poolc.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;poolc.queueFamilyIndex=qi;VkCommandPool pool;VK_OK(vkCreateCommandPool(d,&poolc,nullptr,&pool));
    VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=pool;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;VkCommandBuffer cmd;VK_OK(vkAllocateCommandBuffers(d,&ca,&cmd));
    std::ofstream pixels(out,std::ios::binary);assert(pixels);
    const char* arms[]={"a0","b0","a1"};const char* suffix[]={"e0","d","r","e1"};
    for(int k=0;k<3;k++)for(int j=0;j<4;j++){
        bool draw=j==1||j==2;std::string marker=std::string(arms[k])+"v0"+suffix[j];
        {std::ofstream m(trace+"/marker.tmp");m<<marker<<"\n";assert(m);}assert(std::rename((trace+"/marker.tmp").c_str(),(trace+"/marker").c_str())==0);
        VK_OK(vkResetCommandBuffer(cmd,0));VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};VK_OK(vkBeginCommandBuffer(cmd,&begin));
        VkClearValue clear{};clear.color.float32[3]=1;VkRenderPassBeginInfo rb{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};rb.renderPass=pass;rb.framebuffer=frame;rb.renderArea=sc;rb.clearValueCount=1;rb.pClearValues=&clear;
        vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);
        if(draw){vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipes[k]);vkCmdBindIndexBuffer(cmd,idx,0,VK_INDEX_TYPE_UINT16);vkCmdDrawIndexed(cmd,3,1,0,0,0);}
        vkCmdEndRenderPass(cmd);
        VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={W,H,1};vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read,1,&copy);
        VkBufferMemoryBarrier bb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};bb.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;bb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;bb.srcQueueFamilyIndex=bb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;bb.buffer=read;bb.offset=0;bb.size=PIXELS;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&bb,0,nullptr);
        VK_OK(vkEndCommandBuffer(cmd));VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};submit.commandBufferCount=1;submit.pCommandBuffers=&cmd;VK_OK(vkQueueSubmit(queue,1,&submit,VK_NULL_HANDLE));VK_OK(vkQueueWaitIdle(queue));
        assert(std::remove((trace+"/marker").c_str())==0);
        VK_OK(vkMapMemory(d,readmem,0,PIXELS,0,&p));pixels.write(static_cast<char*>(p),PIXELS);vkUnmapMemory(d,readmem);assert(pixels);
    }
    pixels.close();assert(pixels);
    VK_OK(vkDeviceWaitIdle(d));vkFreeCommandBuffers(d,pool,1,&cmd);vkDestroyCommandPool(d,pool,nullptr);
    for(auto pp:pipes)vkDestroyPipeline(d,pp,nullptr);vkDestroyPipelineLayout(d,layout,nullptr);vkDestroyFramebuffer(d,frame,nullptr);vkDestroyRenderPass(d,pass,nullptr);vkDestroyImageView(d,view,nullptr);vkDestroyImage(d,image,nullptr);vkFreeMemory(d,immem,nullptr);
    vkDestroyBuffer(d,idx,nullptr);vkFreeMemory(d,idxmem,nullptr);vkDestroyBuffer(d,read,nullptr);vkFreeMemory(d,readmem,nullptr);vkDestroyDevice(d,nullptr);vkDestroyInstance(inst,nullptr);
    std::cout<<"WM01_SPECIALIZATION_VULKAN_CANARY=PASS arm="<<arm<<" frames=12 cpu_vulkan=true clean_exit=true\n";
}
