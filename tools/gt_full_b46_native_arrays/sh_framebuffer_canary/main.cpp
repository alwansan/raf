// Authored-only explicit framebuffer attachment and lane diagnostic.
#include <vulkan/vulkan.h>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Color=std::array<float,4>;
constexpr uint32_t W=8,H=8;
constexpr VkDeviceSize Bytes=W*H*sizeof(Color);
constexpr VkFormat Format=VK_FORMAT_R32G32B32A32_SFLOAT;
const Color Clear={-1,-2,-3,-4}, Base={0.125f,0.25f,0.5f,0.75f};
void need(bool ok,const char* stage){if(!ok)throw std::runtime_error(stage);}
void ck(VkResult r,const char* stage){if(r!=VK_SUCCESS){std::cerr<<stage<<" VkResult="<<r<<"\n";throw std::runtime_error(stage);}}
struct Context {
    VkInstance instance{};VkPhysicalDevice gpu{};VkDevice dev{};VkQueue queue{};
    VkCommandPool pool{};VkPipelineLayout layout{};VkShaderModule vs{},fs{};
    uint32_t family{};
    uint32_t memtype(uint32_t bits,VkMemoryPropertyFlags props) {
        VkPhysicalDeviceMemoryProperties m{};vkGetPhysicalDeviceMemoryProperties(gpu,&m);
        for(uint32_t i=0;i<m.memoryTypeCount;i++)
            if((bits&(1u<<i))&&(m.memoryTypes[i].propertyFlags&props)==props)return i;
        throw std::runtime_error("memory_type");
    }
    VkDeviceMemory alloc(VkMemoryRequirements r,VkMemoryPropertyFlags flags) {
        VkMemoryAllocateInfo a{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};a.allocationSize=r.size;a.memoryTypeIndex=memtype(r.memoryTypeBits,flags);
        VkDeviceMemory m{};ck(vkAllocateMemory(dev,&a,nullptr,&m),"allocate_memory");return m;
    }
    VkShaderModule shader(const char* path) {
        std::ifstream f(path,std::ios::binary|std::ios::ate);need(bool(f),"shader_open");
        auto n=f.tellg();need(n>0&&n<=1048576&&n%4==0,"shader_bound");
        std::vector<uint32_t> words(static_cast<size_t>(n)/4);f.seekg(0);
        need(bool(f.read(reinterpret_cast<char*>(words.data()),static_cast<std::streamsize>(n))),"shader_read");
        VkShaderModuleCreateInfo c{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};c.codeSize=words.size()*4;c.pCode=words.data();
        VkShaderModule m{};ck(vkCreateShaderModule(dev,&c,nullptr,&m),"shader_module");return m;
    }
    Context(const char* v,const char* f) {
        VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="GT-authored-output-canary";app.apiVersion=VK_API_VERSION_1_1;
        VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ci.pApplicationInfo=&app;
        ck(vkCreateInstance(&ci,nullptr,&instance),"instance");
        uint32_t n=0;ck(vkEnumeratePhysicalDevices(instance,&n,nullptr),"gpu_count");need(n>0&&n<=16,"gpu_bound");
        std::vector<VkPhysicalDevice> g(n);ck(vkEnumeratePhysicalDevices(instance,&n,g.data()),"gpu_list");
        uint32_t cpu=0;for(auto x:g){VkPhysicalDeviceProperties pr{};vkGetPhysicalDeviceProperties(x,&pr);if(pr.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU){gpu=x;cpu++;}}
        need(cpu==1,"unique_cpu_vulkan");VkPhysicalDeviceProperties pr{};vkGetPhysicalDeviceProperties(gpu,&pr);
        need(pr.apiVersion>=VK_API_VERSION_1_1&&pr.limits.maxColorAttachments>=2,"cpu_capability");
        VkFormatProperties fmt{};vkGetPhysicalDeviceFormatProperties(gpu,Format,&fmt);
        VkFormatFeatureFlags required=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        need((fmt.optimalTilingFeatures&required)==required,"float_attachment_format");
        n=0;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&n,nullptr);need(n>0&&n<=64,"queue_bound");
        std::vector<VkQueueFamilyProperties> q(n);vkGetPhysicalDeviceQueueFamilyProperties(gpu,&n,q.data());
        bool found=false;for(uint32_t i=0;i<n;i++)if(q[i].queueCount&&(q[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;found=true;break;}
        need(found,"graphics_queue");
        float priority=1;VkDeviceQueueCreateInfo qc{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qc.queueFamilyIndex=family;qc.queueCount=1;qc.pQueuePriorities=&priority;
        VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;
        ck(vkCreateDevice(gpu,&dc,nullptr,&dev),"device");vkGetDeviceQueue(dev,family,0,&queue);
        VkCommandPoolCreateInfo pc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pc.queueFamilyIndex=family;
        ck(vkCreateCommandPool(dev,&pc,nullptr,&pool),"command_pool");
        VkPushConstantRange range{VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color)};
        VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.pushConstantRangeCount=1;lc.pPushConstantRanges=&range;
        ck(vkCreatePipelineLayout(dev,&lc,nullptr,&layout),"pipeline_layout");
        vs=shader(v);fs=shader(f);
        std::cout<<"GT_SH_ATTACHMENT_CPU_VULKAN=true\n";
    }
    ~Context(){if(dev){vkDeviceWaitIdle(dev);if(vs)vkDestroyShaderModule(dev,vs,nullptr);if(fs)vkDestroyShaderModule(dev,fs,nullptr);if(layout)vkDestroyPipelineLayout(dev,layout,nullptr);if(pool)vkDestroyCommandPool(dev,pool,nullptr);vkDestroyDevice(dev,nullptr);}if(instance)vkDestroyInstance(instance,nullptr);}
};
struct Target {
    Context& c;VkImage image{};VkDeviceMemory imem{};VkImageView view{};VkBuffer buf{};VkDeviceMemory bmem{};
    explicit Target(Context& x):c(x) {
        VkImageCreateInfo i{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};i.imageType=VK_IMAGE_TYPE_2D;i.format=Format;i.extent={W,H,1};i.mipLevels=1;i.arrayLayers=1;i.samples=VK_SAMPLE_COUNT_1_BIT;i.tiling=VK_IMAGE_TILING_OPTIMAL;
        i.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;i.sharingMode=VK_SHARING_MODE_EXCLUSIVE;i.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
        ck(vkCreateImage(c.dev,&i,nullptr,&image),"image");VkMemoryRequirements m{};vkGetImageMemoryRequirements(c.dev,image,&m);imem=c.alloc(m,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
        ck(vkBindImageMemory(c.dev,image,imem,0),"bind_image");
        VkImageViewCreateInfo v{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};v.image=image;v.viewType=VK_IMAGE_VIEW_TYPE_2D;v.format=Format;v.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        ck(vkCreateImageView(c.dev,&v,nullptr,&view),"image_view");
        VkBufferCreateInfo b{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};b.size=Bytes;b.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;b.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        ck(vkCreateBuffer(c.dev,&b,nullptr,&buf),"readback_buffer");vkGetBufferMemoryRequirements(c.dev,buf,&m);bmem=c.alloc(m,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
        ck(vkBindBufferMemory(c.dev,buf,bmem,0),"bind_buffer");
    }
    ~Target(){vkDestroyBuffer(c.dev,buf,nullptr);vkFreeMemory(c.dev,bmem,nullptr);vkDestroyImageView(c.dev,view,nullptr);vkDestroyImage(c.dev,image,nullptr);vkFreeMemory(c.dev,imem,nullptr);}
    void dump(const std::string& path){
        void* m=nullptr;ck(vkMapMemory(c.dev,bmem,0,Bytes,0,&m),"readback_map");
        std::ofstream f(path,std::ios::binary|std::ios::trunc);bool ok=bool(f.write(static_cast<char*>(m),Bytes));vkUnmapMemory(c.dev,bmem);need(ok,"readback_write");
    }
};
void transition(VkCommandBuffer cmd,VkImage im,VkImageLayout old,VkImageLayout next,VkPipelineStageFlags src,VkPipelineStageFlags dst,VkAccessFlags sa,VkAccessFlags da) {
    VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};b.oldLayout=old;b.newLayout=next;b.srcAccessMask=sa;b.dstAccessMask=da;b.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=im;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    vkCmdPipelineBarrier(cmd,src,dst,0,0,nullptr,0,nullptr,1,&b);
}
void run(Context& c,int id,const std::string& dir,uint32_t slot0,uint32_t slot1,Color input,bool draw){
    Target a(c),b(c);std::array<Target*,2> targets{&a,&b};
    need(slot0==VK_ATTACHMENT_UNUSED||slot0<2,"slot0");need(slot1==VK_ATTACHMENT_UNUSED||slot1<2,"slot1");need(slot0!=slot1,"slot_alias");
    std::array<VkAttachmentDescription,2> at{};for(auto& x:at){x.format=Format;x.samples=VK_SAMPLE_COUNT_1_BIT;x.loadOp=VK_ATTACHMENT_LOAD_OP_LOAD;x.storeOp=VK_ATTACHMENT_STORE_OP_STORE;x.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;x.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;x.initialLayout=x.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;}
    std::array<VkAttachmentReference,2> refs{{{slot0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL},{slot1,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL}}};
    VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=2;sub.pColorAttachments=refs.data();
    VkRenderPassCreateInfo rpci{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};rpci.attachmentCount=2;rpci.pAttachments=at.data();rpci.subpassCount=1;rpci.pSubpasses=&sub;
    VkRenderPass rp{};ck(vkCreateRenderPass(c.dev,&rpci,nullptr,&rp),"render_pass");
    VkImageView views[]={a.view,b.view};VkFramebufferCreateInfo fbci{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fbci.renderPass=rp;fbci.attachmentCount=2;fbci.pAttachments=views;fbci.width=W;fbci.height=H;fbci.layers=1;
    VkFramebuffer fb{};ck(vkCreateFramebuffer(c.dev,&fbci,nullptr,&fb),"framebuffer");
    VkPipelineShaderStageCreateInfo stages[2]{};for(auto& x:stages){x.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;x.pName="main";}
    stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=c.vs;stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=c.fs;
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport viewport{0,0,float(W),float(H),0,1};VkRect2D scissor{{0,0},{W,H}};
    VkPipelineViewportStateCreateInfo vp{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};vp.viewportCount=1;vp.pViewports=&viewport;vp.scissorCount=1;vp.pScissors=&scissor;
    VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};rs.polygonMode=VK_POLYGON_MODE_FILL;rs.cullMode=VK_CULL_MODE_NONE;rs.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;rs.lineWidth=1;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
    std::array<VkPipelineColorBlendAttachmentState,2> blend{};for(auto& x:blend)x.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT;
    VkPipelineColorBlendStateCreateInfo bs{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};bs.attachmentCount=2;bs.pAttachments=blend.data();
    VkGraphicsPipelineCreateInfo gp{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};gp.stageCount=2;gp.pStages=stages;gp.pVertexInputState=&vi;gp.pInputAssemblyState=&ia;gp.pViewportState=&vp;gp.pRasterizationState=&rs;gp.pMultisampleState=&ms;gp.pColorBlendState=&bs;gp.layout=c.layout;gp.renderPass=rp;
    VkPipeline pipe{};ck(vkCreateGraphicsPipelines(c.dev,VK_NULL_HANDLE,1,&gp,nullptr,&pipe),"graphics_pipeline");
    VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=c.pool;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;
    VkCommandBuffer cmd{};ck(vkAllocateCommandBuffers(c.dev,&ca,&cmd),"command_buffer");
    VkCommandBufferBeginInfo cb{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};cb.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;ck(vkBeginCommandBuffer(cmd,&cb),"begin");
    VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};VkClearColorValue clear{};std::memcpy(clear.float32,Clear.data(),sizeof(Color));
    for(auto t:targets){
        transition(cmd,t->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,VK_ACCESS_TRANSFER_WRITE_BIT);
        vkCmdClearColorImage(cmd,t->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&clear,1,&range);
        transition(cmd,t->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_COLOR_ATTACHMENT_READ_BIT|VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT);
    }
    VkRenderPassBeginInfo rb{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};rb.renderPass=rp;rb.framebuffer=fb;rb.renderArea=scissor;
    vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);
    if(draw){vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);vkCmdPushConstants(cmd,c.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color),input.data());vkCmdDraw(cmd,3,1,0,0);}
    vkCmdEndRenderPass(cmd);
    for(auto t:targets){
        transition(cmd,t->image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT|VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT);
        VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={W,H,1};
        vkCmdCopyImageToBuffer(cmd,t->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,t->buf,1,&copy);
        VkBufferMemoryBarrier mb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};mb.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;mb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;mb.srcQueueFamilyIndex=mb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;mb.buffer=t->buf;mb.offset=0;mb.size=Bytes;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&mb,0,nullptr);
    }
    ck(vkEndCommandBuffer(cmd),"end");VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;
    ck(vkQueueSubmit(c.queue,1,&si,VK_NULL_HANDLE),"submit");ck(vkQueueWaitIdle(c.queue),"wait");
    a.dump(dir+"/case-"+std::to_string(id)+"-a.bin");b.dump(dir+"/case-"+std::to_string(id)+"-b.bin");
    vkFreeCommandBuffers(c.dev,c.pool,1,&cmd);vkDestroyPipeline(c.dev,pipe,nullptr);vkDestroyFramebuffer(c.dev,fb,nullptr);vkDestroyRenderPass(c.dev,rp,nullptr);
}
int main(int argc,char** argv){
    try {
        need(argc==4,"arguments");Context c(argv[1],argv[2]);std::string d=argv[3];
        run(c,0,d,0,1,Base,false);run(c,1,d,0,1,Base,true);
        for(int lane=0;lane<4;lane++){Color v=Base;v[lane]+=0.0625f;run(c,2+lane,d,0,1,v,true);}
        run(c,6,d,0,1,Base,true);run(c,7,d,1,0,Base,true);
        run(c,8,d,VK_ATTACHMENT_UNUSED,1,Base,true);run(c,9,d,0,VK_ATTACHMENT_UNUSED,Base,true);
        std::cout<<"GT_SH_ATTACHMENT_CASES_COMPLETED=10\n";return 0;
    }catch(const std::exception& e){std::cerr<<"GT_SH_ATTACHMENT_FAILURE="<<e.what()<<"\n";return 2;}
}
