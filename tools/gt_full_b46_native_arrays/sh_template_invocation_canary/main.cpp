#include <vulkan/vulkan.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
static void need(bool ok,const char* why){if(!ok){std::fprintf(stderr,"GT_SH_TEMPLATE_FIXTURE_FAIL=%s\n",why);std::exit(2);}}
static void vk(VkResult r,const char* why){need(r==VK_SUCCESS,why);}
template<class T>T proc(VkDevice d,const char* n){return reinterpret_cast<T>(vkGetDeviceProcAddr(d,n));}
int main(int argc,char** argv){
    need(argc==2,"args");std::string mode=argv[1];need(mode=="calls"||mode=="lookup"||mode=="disabled","mode");
    bool enabled=mode!="disabled";
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;
    VkInstance instance{};vk(vkCreateInstance(&ici,nullptr,&instance),"instance");
    uint32_t n=0;vk(vkEnumeratePhysicalDevices(instance,&n,nullptr),"gpu_count");need(n>0&&n<32,"gpu_extent");
    std::vector<VkPhysicalDevice> gpus(n);vk(vkEnumeratePhysicalDevices(instance,&n,gpus.data()),"gpus");
    VkPhysicalDevice gpu{};for(auto g:gpus){VkPhysicalDeviceProperties p{};vkGetPhysicalDeviceProperties(g,&p);if(p.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU&&p.apiVersion>=VK_API_VERSION_1_1){gpu=g;break;}}
    need(gpu!=VK_NULL_HANDLE,"cpu_vulkan_1_1");
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,nullptr);need(nq>0&&nq<128,"queue_count");
    std::vector<VkQueueFamilyProperties> qs(nq);vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,qs.data());uint32_t qi=nq;
    for(uint32_t j=0;j<nq;j++)if(qs[j].queueCount&&(qs[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){qi=j;break;}need(qi<nq,"compute_queue");
    const char* exts[]={VK_KHR_DESCRIPTOR_UPDATE_TEMPLATE_EXTENSION_NAME,VK_KHR_PUSH_DESCRIPTOR_EXTENSION_NAME};
    uint32_t ne=0;vk(vkEnumerateDeviceExtensionProperties(gpu,nullptr,&ne,nullptr),"ext_count");need(ne<4096,"ext_extent");
    std::vector<VkExtensionProperties> ep(ne);vk(vkEnumerateDeviceExtensionProperties(gpu,nullptr,&ne,ep.data()),"ext_list");
    if(enabled)for(auto ext:exts){bool found=false;for(const auto& e:ep)if(std::strcmp(e.extensionName,ext)==0)found=true;need(found,"required_extension");}
    float priority=1;VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qci.queueFamilyIndex=qi;qci.queueCount=1;qci.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qci;di.enabledExtensionCount=enabled?2:0;di.ppEnabledExtensionNames=enabled?exts:nullptr;
    VkDevice d{};vk(vkCreateDevice(gpu,&di,nullptr,&d),"device");
    auto create=proc<PFN_vkCreateDescriptorUpdateTemplate>(d,"vkCreateDescriptorUpdateTemplate");
    auto createK=proc<PFN_vkCreateDescriptorUpdateTemplateKHR>(d,"vkCreateDescriptorUpdateTemplateKHR");
    auto update=proc<PFN_vkUpdateDescriptorSetWithTemplate>(d,"vkUpdateDescriptorSetWithTemplate");
    auto updateK=proc<PFN_vkUpdateDescriptorSetWithTemplateKHR>(d,"vkUpdateDescriptorSetWithTemplateKHR");
    auto destroy=proc<PFN_vkDestroyDescriptorUpdateTemplate>(d,"vkDestroyDescriptorUpdateTemplate");
    auto destroyK=proc<PFN_vkDestroyDescriptorUpdateTemplateKHR>(d,"vkDestroyDescriptorUpdateTemplateKHR");
    auto push=proc<PFN_vkCmdPushDescriptorSetKHR>(d,"vkCmdPushDescriptorSetKHR");
    auto pushT=proc<PFN_vkCmdPushDescriptorSetWithTemplateKHR>(d,"vkCmdPushDescriptorSetWithTemplateKHR");
    need(create&&update&&destroy,"core_proc");
    if(enabled)need(createK&&updateK&&destroyK&&push&&pushT,"enabled_proc");
    else need(!push&&!pushT,"disabled_push_proc");
    need(!vkGetDeviceProcAddr(d,"vkGTAuthoredUnavailableCanary"),"unknown_proc");
    // More lookup-only traffic even in calls mode; never infer invocation from lookup.
    for(int j=0;j<3;j++)need(proc<PFN_vkUpdateDescriptorSetWithTemplate>(d,"vkUpdateDescriptorSetWithTemplate")!=nullptr,"repeat_lookup");
    if(mode=="calls"){
        VkDescriptorSetLayoutBinding binding{0,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
        VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=1;li.pBindings=&binding;
        VkDescriptorSetLayout regular{},pushed{};vk(vkCreateDescriptorSetLayout(d,&li,nullptr,&regular),"regular_layout");
        li.flags=VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR;vk(vkCreateDescriptorSetLayout(d,&li,nullptr,&pushed),"push_layout");
        VkPipelineLayoutCreateInfo pi{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pi.setLayoutCount=1;pi.pSetLayouts=&pushed;
        VkPipelineLayout layout{};vk(vkCreatePipelineLayout(d,&pi,nullptr,&layout),"pipeline_layout");
        VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1};VkDescriptorPoolCreateInfo pci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pci.maxSets=1;pci.poolSizeCount=1;pci.pPoolSizes=&ps;
        VkDescriptorPool pool{};vk(vkCreateDescriptorPool(d,&pci,nullptr,&pool),"pool");
        VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ai.descriptorPool=pool;ai.descriptorSetCount=1;ai.pSetLayouts=&regular;
        VkDescriptorSet ds{};vk(vkAllocateDescriptorSets(d,&ai,&ds),"set");
        VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=64;bi.usage=VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        VkBuffer buffer{};vk(vkCreateBuffer(d,&bi,nullptr,&buffer),"buffer");
        VkMemoryRequirements mr{};vkGetBufferMemoryRequirements(d,buffer,&mr);VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(gpu,&mp);
        uint32_t mi=mp.memoryTypeCount;for(uint32_t j=0;j<mp.memoryTypeCount;j++)if(mr.memoryTypeBits&(uint32_t(1)<<j)){mi=j;break;}need(mi<mp.memoryTypeCount,"memory_type");
        VkMemoryAllocateInfo mai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};mai.allocationSize=mr.size;mai.memoryTypeIndex=mi;
        VkDeviceMemory mem{};vk(vkAllocateMemory(d,&mai,nullptr,&mem),"memory");vk(vkBindBufferMemory(d,buffer,mem,0),"memory_bind");
        VkDescriptorBufferInfo data{buffer,0,64};
        VkDescriptorUpdateTemplateEntry entry{0,0,1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,0,sizeof(VkDescriptorBufferInfo)};
        VkDescriptorUpdateTemplateCreateInfo ti{VK_STRUCTURE_TYPE_DESCRIPTOR_UPDATE_TEMPLATE_CREATE_INFO};ti.descriptorUpdateEntryCount=1;ti.pDescriptorUpdateEntries=&entry;ti.templateType=VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET;ti.descriptorSetLayout=regular;
        VkDescriptorUpdateTemplate a{},b{},p{};vk(create(d,&ti,nullptr,&a),"create_core");vk(createK(d,&ti,nullptr,&b),"create_khr");
        updateK(d,ds,a,&data);update(d,ds,b,&data);
        ti.templateType=VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_PUSH_DESCRIPTORS_KHR;ti.descriptorSetLayout=VK_NULL_HANDLE;ti.pipelineBindPoint=VK_PIPELINE_BIND_POINT_COMPUTE;ti.pipelineLayout=layout;ti.set=0;
        vk(create(d,&ti,nullptr,&p),"create_push_template");
        VkCommandPoolCreateInfo ci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};ci.queueFamilyIndex=qi;
        VkCommandPool cp{};vk(vkCreateCommandPool(d,&ci,nullptr,&cp),"command_pool");
        VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=cp;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;
        VkCommandBuffer cmd{};vk(vkAllocateCommandBuffers(d,&ca,&cmd),"command");
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vk(vkBeginCommandBuffer(cmd,&begin),"begin");
        VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstBinding=0;w.descriptorCount=1;w.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER;w.pBufferInfo=&data;
        push(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&w);pushT(cmd,p,layout,0,&data);
        vk(vkEndCommandBuffer(cmd),"end");
        VkQueue queue{};vkGetDeviceQueue(d,qi,0,&queue);VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};submit.commandBufferCount=1;submit.pCommandBuffers=&cmd;
        vk(vkQueueSubmit(queue,1,&submit,VK_NULL_HANDLE),"submit");vk(vkQueueWaitIdle(queue),"wait");
        destroyK(d,a,nullptr);destroy(d,b,nullptr);destroyK(d,p,nullptr);
        vkDestroyCommandPool(d,cp,nullptr);vkDestroyDescriptorPool(d,pool,nullptr);vkDestroyPipelineLayout(d,layout,nullptr);
        vkDestroyDescriptorSetLayout(d,pushed,nullptr);vkDestroyDescriptorSetLayout(d,regular,nullptr);vkDestroyBuffer(d,buffer,nullptr);vkFreeMemory(d,mem,nullptr);
    }
    vkDestroyDevice(d,nullptr);vkDestroyInstance(instance,nullptr);
    std::printf("GT_SH_TEMPLATE_FIXTURE_MODE=%s\n",mode.c_str());
    std::puts("GT_SH_TEMPLATE_CPU_VULKAN_PASS=1");return 0;
}
