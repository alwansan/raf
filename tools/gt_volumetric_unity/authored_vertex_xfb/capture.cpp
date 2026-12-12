// Authored-only Vulkan transform-feedback capture of actual vertex output interfaces.
#include <vulkan/vulkan.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
constexpr uint32_t N=56,R=3,VB=32,UB=144,STRIDE=24,GUARD=24;
constexpr VkDeviceSize CAPTURE=VkDeviceSize(N)*R*STRIDE;
std::atomic_uint errors{0},warnings{0};
void need(bool b,const char* s){if(!b)throw std::runtime_error(s);}
void ck(VkResult r,const char* s){if(r!=VK_SUCCESS)throw std::runtime_error(std::string(s)+" "+std::to_string(r));}
VKAPI_ATTR VkBool32 VKAPI_CALL report(VkDebugUtilsMessageSeverityFlagBitsEXT s,VkDebugUtilsMessageTypeFlagsEXT,const VkDebugUtilsMessengerCallbackDataEXT* d,void*){
    if(s&VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT){++errors;std::cerr<<"AUTHORED_VALIDATION "<<d->pMessage<<"\n";}
    if(s&VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT)++warnings;
    return VK_FALSE;
}
std::vector<uint8_t> read(const std::string& p,size_t expected=0){
    std::ifstream f(p,std::ios::binary|std::ios::ate);need(bool(f),"read_open");
    auto n=f.tellg();need(n>0&&n<=1048576&&(!expected||size_t(n)==expected),"read_size");
    std::vector<uint8_t> b(static_cast<size_t>(n));f.seekg(0);need(bool(f.read(reinterpret_cast<char*>(b.data()),n)),"read_bytes");return b;
}
struct Buffer {
    VkBuffer b{};VkDeviceMemory mem{};void* map{};VkDevice d{};
    Buffer(VkDevice dev,VkPhysicalDevice phys,VkDeviceSize size,VkBufferUsageFlags usage):d(dev){
        VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=size;ci.usage=usage;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        ck(vkCreateBuffer(d,&ci,nullptr,&b),"buffer");
        VkMemoryRequirements req{};vkGetBufferMemoryRequirements(d,b,&req);
        VkPhysicalDeviceMemoryProperties props{};vkGetPhysicalDeviceMemoryProperties(phys,&props);
        uint32_t index=props.memoryTypeCount;const auto flags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        for(uint32_t i=0;i<props.memoryTypeCount;i++)if((req.memoryTypeBits&(1u<<i))&&(props.memoryTypes[i].propertyFlags&flags)==flags){index=i;break;}
        need(index<props.memoryTypeCount,"host_coherent");
        VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=req.size;ma.memoryTypeIndex=index;
        ck(vkAllocateMemory(d,&ma,nullptr,&mem),"allocate");ck(vkBindBufferMemory(d,b,mem,0),"bind");
        ck(vkMapMemory(d,mem,0,size,0,&map),"map");
    }
    ~Buffer(){if(map)vkUnmapMemory(d,mem);if(b)vkDestroyBuffer(d,b,nullptr);if(mem)vkFreeMemory(d,mem,nullptr);}
};
bool has(const std::vector<VkExtensionProperties>& a,const char* s){return std::any_of(a.begin(),a.end(),[&](const auto& p){return std::strcmp(p.extensionName,s)==0;});}
int main(int argc,char** argv){
 try {
    need(argc==2,"usage: probe fixture-directory");
    std::string root=argv[1];
    auto vb=read(root+"/vertex.bin",N*R*VB),ub=read(root+"/uniform.bin",N*UB),code=read(root+"/capture.spv");
    need(code.size()%4==0,"spirv_size");
    std::vector<uint32_t> words(code.size()/4);std::memcpy(words.data(),code.data(),code.size());need(words[0]==0x07230203,"spirv_magic");
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="GT-authored-vertex-xfb";app.apiVersion=VK_API_VERSION_1_1;
    const char* layer="VK_LAYER_KHRONOS_validation";const char* debugExt=VK_EXT_DEBUG_UTILS_EXTENSION_NAME;
    VkDebugUtilsMessengerCreateInfoEXT dbg{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
    dbg.messageSeverity=VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT;
    dbg.messageType=VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT|VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;dbg.pfnUserCallback=report;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;ici.pNext=&dbg;ici.enabledLayerCount=1;ici.ppEnabledLayerNames=&layer;ici.enabledExtensionCount=1;ici.ppEnabledExtensionNames=&debugExt;
    VkInstance inst{};ck(vkCreateInstance(&ici,nullptr,&inst),"instance");
    auto createDebug=reinterpret_cast<PFN_vkCreateDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(inst,"vkCreateDebugUtilsMessengerEXT"));
    auto destroyDebug=reinterpret_cast<PFN_vkDestroyDebugUtilsMessengerEXT>(vkGetInstanceProcAddr(inst,"vkDestroyDebugUtilsMessengerEXT"));
    need(createDebug&&destroyDebug,"debug_functions");VkDebugUtilsMessengerEXT messenger{};ck(createDebug(inst,&dbg,nullptr,&messenger),"debug_messenger");
    uint32_t count=0;ck(vkEnumeratePhysicalDevices(inst,&count,nullptr),"device_count");need(count>0&&count<32,"device_bound");
    std::vector<VkPhysicalDevice> devs(count);ck(vkEnumeratePhysicalDevices(inst,&count,devs.data()),"devices");
    VkPhysicalDevice phys{};unsigned cpus=0;VkPhysicalDeviceProperties prop{};
    for(auto p:devs){VkPhysicalDeviceProperties t{};vkGetPhysicalDeviceProperties(p,&t);if(t.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU){phys=p;prop=t;++cpus;}}
    need(cpus==1&&prop.apiVersion>=VK_API_VERSION_1_1,"unique_cpu_vulkan11");
    uint32_t exn=0;ck(vkEnumerateDeviceExtensionProperties(phys,nullptr,&exn,nullptr),"extensions_count");
    std::vector<VkExtensionProperties> exts(exn);ck(vkEnumerateDeviceExtensionProperties(phys,nullptr,&exn,exts.data()),"extensions");
    need(has(exts,VK_EXT_TRANSFORM_FEEDBACK_EXTENSION_NAME),"xfb_extension");
    need(prop.apiVersion>=VK_API_VERSION_1_2||has(exts,VK_KHR_SHADER_FLOAT_CONTROLS_EXTENSION_NAME),"float_controls_query");
    VkPhysicalDeviceTransformFeedbackFeaturesEXT xf{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TRANSFORM_FEEDBACK_FEATURES_EXT};
    VkPhysicalDeviceFeatures2 f2{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};f2.pNext=&xf;vkGetPhysicalDeviceFeatures2(phys,&f2);need(xf.transformFeedback,"xfb_feature");xf.geometryStreams=VK_FALSE;
    VkPhysicalDeviceFloatControlsProperties fc{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FLOAT_CONTROLS_PROPERTIES};
    VkPhysicalDeviceTransformFeedbackPropertiesEXT xp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TRANSFORM_FEEDBACK_PROPERTIES_EXT};xp.pNext=&fc;
    VkPhysicalDeviceProperties2 pp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};pp.pNext=&xp;vkGetPhysicalDeviceProperties2(phys,&pp);
    need(xp.maxTransformFeedbackBuffers>=1&&xp.maxTransformFeedbackStreams>=1&&xp.maxTransformFeedbackBufferSize>=CAPTURE&&xp.maxTransformFeedbackBufferDataStride>=STRIDE&&xp.maxTransformFeedbackBufferDataSize>=STRIDE&&xp.maxTransformFeedbackStreamDataSize>=STRIDE,"xfb_limits");
    VkFormatProperties fmt{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R32G32B32A32_SFLOAT,&fmt);need(fmt.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT,"vertex_format");
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(phys,&nq,nullptr);need(nq>0&&nq<64,"queues");
    std::vector<VkQueueFamilyProperties> qs(nq);vkGetPhysicalDeviceQueueFamilyProperties(phys,&nq,qs.data());
    uint32_t q=nq;for(uint32_t i=0;i<nq;i++)if(qs[i].queueCount&&(qs[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){q=i;break;}need(q<nq,"graphics_queue");
    float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=q;qi.queueCount=1;qi.pQueuePriorities=&priority;
    const char* ext=VK_EXT_TRANSFORM_FEEDBACK_EXTENSION_NAME;
    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.pNext=&xf;dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&qi;dci.enabledExtensionCount=1;dci.ppEnabledExtensionNames=&ext;
    VkDevice dev{};ck(vkCreateDevice(phys,&dci,nullptr,&dev),"device");VkQueue queue{};vkGetDeviceQueue(dev,q,0,&queue);
    auto bindXfb=reinterpret_cast<PFN_vkCmdBindTransformFeedbackBuffersEXT>(vkGetDeviceProcAddr(dev,"vkCmdBindTransformFeedbackBuffersEXT"));
    auto beginXfb=reinterpret_cast<PFN_vkCmdBeginTransformFeedbackEXT>(vkGetDeviceProcAddr(dev,"vkCmdBeginTransformFeedbackEXT"));
    auto endXfb=reinterpret_cast<PFN_vkCmdEndTransformFeedbackEXT>(vkGetDeviceProcAddr(dev,"vkCmdEndTransformFeedbackEXT"));need(bindXfb&&beginXfb&&endXfb,"xfb_functions");
    VkDeviceSize alignment=std::max<VkDeviceSize>(1,prop.limits.minUniformBufferOffsetAlignment);
    VkDeviceSize stride=(UB+alignment-1)/alignment*alignment;need(stride*N<=UINT32_MAX&&UB<=prop.limits.maxUniformBufferRange,"uniform_limits");
    {
    Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),uniform(dev,phys,stride*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFORM_FEEDBACK_BUFFER_BIT_EXT);
    std::memcpy(vertex.map,vb.data(),vb.size());std::memset(uniform.map,0x5a,stride*N);
    for(uint32_t i=0;i<N;i++)std::memcpy(static_cast<uint8_t*>(uniform.map)+stride*i,ub.data()+UB*i,UB);
    std::memset(output.map,0xa5,CAPTURE+2*GUARD);
    VkDescriptorSetLayoutBinding binding{3,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr};
    VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=1;sl.pBindings=&binding;
    VkDescriptorSetLayout setLayout{};ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&setLayout),"set_layout");
    VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1};VkDescriptorPoolCreateInfo dp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dp.maxSets=1;dp.poolSizeCount=1;dp.pPoolSizes=&ps;
    VkDescriptorPool descPool{};ck(vkCreateDescriptorPool(dev,&dp,nullptr,&descPool),"descriptor_pool");
    VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=descPool;da.descriptorSetCount=1;da.pSetLayouts=&setLayout;VkDescriptorSet set{};ck(vkAllocateDescriptorSets(dev,&da,&set),"descriptor_set");
    VkDescriptorBufferInfo bi{uniform.b,0,UB};VkWriteDescriptorSet wr{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr.dstSet=set;wr.dstBinding=3;wr.descriptorCount=1;wr.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;wr.pBufferInfo=&bi;vkUpdateDescriptorSets(dev,1,&wr,0,nullptr);
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=1;pli.pSetLayouts=&setLayout;VkPipelineLayout layout{};ck(vkCreatePipelineLayout(dev,&pli,nullptr,&layout),"pipeline_layout");
    VkShaderModuleCreateInfo sm{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};sm.codeSize=code.size();sm.pCode=words.data();VkShaderModule mod{};ck(vkCreateShaderModule(dev,&sm,nullptr,&mod),"module");
    VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;
    VkRenderPassCreateInfo rpci{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};rpci.subpassCount=1;rpci.pSubpasses=&sub;VkRenderPass pass{};ck(vkCreateRenderPass(dev,&rpci,nullptr,&pass),"renderpass");
    VkFramebufferCreateInfo fbci{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fbci.renderPass=pass;fbci.width=1;fbci.height=1;fbci.layers=1;VkFramebuffer fb{};ck(vkCreateFramebuffer(dev,&fbci,nullptr,&fb),"framebuffer");
    VkPipelineShaderStageCreateInfo stage{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO};stage.stage=VK_SHADER_STAGE_VERTEX_BIT;stage.module=mod;stage.pName="main";
    VkVertexInputBindingDescription vbdesc{0,VB,VK_VERTEX_INPUT_RATE_VERTEX};
    VkVertexInputAttributeDescription attrs[2]={{2,0,VK_FORMAT_R32G32B32A32_SFLOAT,0},{5,0,VK_FORMAT_R32G32B32A32_SFLOAT,16}};
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};vi.vertexBindingDescriptionCount=1;vi.pVertexBindingDescriptions=&vbdesc;vi.vertexAttributeDescriptionCount=2;vi.pVertexAttributeDescriptions=attrs;
    VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};rs.rasterizerDiscardEnable=VK_TRUE;rs.polygonMode=VK_POLYGON_MODE_FILL;rs.lineWidth=1;
    VkViewport vp{0,0,1,1,0,1};VkRect2D sc{{0,0},{1,1}};
    VkPipelineViewportStateCreateInfo vs{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};vs.viewportCount=1;vs.pViewports=&vp;vs.scissorCount=1;vs.pScissors=&sc;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
    VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};
    VkGraphicsPipelineCreateInfo gp{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};gp.stageCount=1;gp.pStages=&stage;gp.pVertexInputState=&vi;gp.pInputAssemblyState=&ia;gp.pViewportState=&vs;gp.pRasterizationState=&rs;gp.pMultisampleState=&ms;gp.pColorBlendState=&blend;gp.layout=layout;gp.renderPass=pass;
    VkPipeline pipe{};ck(vkCreateGraphicsPipelines(dev,VK_NULL_HANDLE,1,&gp,nullptr,&pipe),"pipeline");
    VkCommandPoolCreateInfo cp{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cp.queueFamilyIndex=q;VkCommandPool pool{};ck(vkCreateCommandPool(dev,&cp,nullptr,&pool),"command_pool");
    VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=pool;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;VkCommandBuffer cmd{};ck(vkAllocateCommandBuffers(dev,&ca,&cmd),"command_buffer");
    VkCommandBufferBeginInfo cb{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};ck(vkBeginCommandBuffer(cmd,&cb),"begin");
    VkRenderPassBeginInfo rb{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};rb.renderPass=pass;rb.framebuffer=fb;rb.renderArea=sc;
    vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);
    VkDeviceSize zero=0,off=GUARD,sz=CAPTURE;vkCmdBindVertexBuffers(cmd,0,1,&vertex.b,&zero);bindXfb(cmd,0,1,&output.b,&off,&sz);beginXfb(cmd,0,0,nullptr,nullptr);
    for(uint32_t i=0;i<N;i++){uint32_t dyn=static_cast<uint32_t>(i*stride);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&set,1,&dyn);vkCmdDraw(cmd,R,1,i*R,0);}
    endXfb(cmd,0,0,nullptr,nullptr);vkCmdEndRenderPass(cmd);
    VkBufferMemoryBarrier mb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};mb.srcAccessMask=VK_ACCESS_TRANSFORM_FEEDBACK_WRITE_BIT_EXT;mb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;mb.srcQueueFamilyIndex=mb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;mb.buffer=output.b;mb.offset=0;mb.size=VK_WHOLE_SIZE;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFORM_FEEDBACK_BIT_EXT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&mb,0,nullptr);
    ck(vkEndCommandBuffer(cmd),"end");VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;ck(vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE),"submit");ck(vkQueueWaitIdle(queue),"wait");
    std::ofstream cap(root+"/capture.bin",std::ios::binary|std::ios::trunc);need(bool(cap.write(static_cast<const char*>(output.map),CAPTURE+2*GUARD)),"capture_write");cap.close();
    vkDestroyCommandPool(dev,pool,nullptr);vkDestroyPipeline(dev,pipe,nullptr);vkDestroyFramebuffer(dev,fb,nullptr);vkDestroyRenderPass(dev,pass,nullptr);vkDestroyShaderModule(dev,mod,nullptr);vkDestroyPipelineLayout(dev,layout,nullptr);vkDestroyDescriptorPool(dev,descPool,nullptr);vkDestroyDescriptorSetLayout(dev,setLayout,nullptr);
    }
    vkDestroyDevice(dev,nullptr);destroyDebug(inst,messenger,nullptr);vkDestroyInstance(inst,nullptr);
    need(errors.load()==0,"validation_errors");
    std::ofstream o(root+"/caps.json");
    o<<std::boolalpha<<"{\"cpu_vulkan\":true,\"transform_feedback\":true,\"rte_float32_supported\":"<<bool(fc.shaderRoundingModeRTEFloat32)
     <<",\"signed_zero_inf_nan_float32_supported\":"<<bool(fc.shaderSignedZeroInfNanPreserveFloat32)<<",\"denorm_preserve_float32_supported\":"<<bool(fc.shaderDenormPreserveFloat32)
     <<",\"denorm_flush_float32_supported\":"<<bool(fc.shaderDenormFlushToZeroFloat32)<<",\"validation_errors\":"<<errors.load()<<",\"validation_warnings\":"<<warnings.load()<<"}\n";
    need(bool(o),"caps_write");std::cout<<"GT_AUTHORED_XFB_NATIVE_COMPLETE\n";return 0;
 }catch(const std::exception& e){std::cerr<<"GT_AUTHORED_XFB_FAILURE "<<e.what()<<"\n";return 2;}
}
