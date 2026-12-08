// Authored CPU Vulkan metadata fixture: no original source, no draw, no submission.
#include <vulkan/vulkan.h>
#include <array>
#include <vector>
#include <iostream>
#include <stdexcept>
#include <cstdint>
static void ok(VkResult r,const char* stage){if(r!=VK_SUCCESS)throw std::runtime_error(stage);}
static void need(bool b,const char* stage){if(!b)throw std::runtime_error(stage);}
static VkDescriptorSetLayout layout(VkDevice d,const std::vector<VkDescriptorSetLayoutBinding>& b){
    VkDescriptorSetLayoutCreateInfo i{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};i.bindingCount=uint32_t(b.size());i.pBindings=b.data();
    VkDescriptorSetLayout h{};ok(vkCreateDescriptorSetLayout(d,&i,nullptr,&h),"layout");return h;
}
static VkDescriptorSetLayoutBinding binding(uint32_t n,VkDescriptorType t,uint32_t c=1){
    return {n,t,c,t==VK_DESCRIPTOR_TYPE_INPUT_ATTACHMENT?VK_SHADER_STAGE_FRAGMENT_BIT:VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
}
int main(){try{
    VkApplicationInfo ai{VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.pApplicationName="GT authored slots";ai.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&ai;
    VkInstance ins{};ok(vkCreateInstance(&ii,nullptr,&ins),"instance");
    uint32_t count=0;ok(vkEnumeratePhysicalDevices(ins,&count,nullptr),"physical_count");need(count>0&&count<=16,"physical_extent");
    std::vector<VkPhysicalDevice> phys(count);ok(vkEnumeratePhysicalDevices(ins,&count,phys.data()),"physical");
    VkPhysicalDevice p{};VkPhysicalDeviceProperties props{};
    for(auto h:phys){vkGetPhysicalDeviceProperties(h,&props);if(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU){p=h;break;}}
    need(p!=VK_NULL_HANDLE&&props.apiVersion>=VK_API_VERSION_1_1,"cpu_vulkan_1_1");
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(p,&nq,nullptr);need(nq>0&&nq<=128,"queue_extent");
    std::vector<VkQueueFamilyProperties> qs(nq);vkGetPhysicalDeviceQueueFamilyProperties(p,&nq,qs.data());
    uint32_t family=nq;for(uint32_t j=0;j<nq;j++)if(qs[j].queueCount&&(qs[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){family=j;break;}need(family<nq,"compute_family");
    float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;
    VkDevice d{};ok(vkCreateDevice(p,&di,nullptr,&d),"device");
    auto create=reinterpret_cast<PFN_vkCreateDescriptorUpdateTemplate>(vkGetDeviceProcAddr(d,"vkCreateDescriptorUpdateTemplate"));
    auto update=reinterpret_cast<PFN_vkUpdateDescriptorSetWithTemplate>(vkGetDeviceProcAddr(d,"vkUpdateDescriptorSetWithTemplate"));
    auto destroy=reinterpret_cast<PFN_vkDestroyDescriptorUpdateTemplate>(vkGetDeviceProcAddr(d,"vkDestroyDescriptorUpdateTemplate"));
    need(create&&update&&destroy,"template_functions");
    const std::array<VkDescriptorType,11> types={VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,VK_DESCRIPTOR_TYPE_UNIFORM_TEXEL_BUFFER,VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_INPUT_ATTACHMENT};
    std::vector<VkDescriptorSetLayoutBinding> allBindings;std::vector<VkDescriptorUpdateTemplateEntry> allEntries;
    // Reverse declaration and entry order; each entry uses an independent padded region.
    for(int j=10;j>=0;j--){allBindings.push_back(binding(uint32_t(j),types[j]));allEntries.push_back({uint32_t(j),0,1,types[j],size_t(j)*64,64});}
    auto all=layout(d,allBindings);
    auto empty=layout(d,{});
    auto a=layout(d,{binding(9,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2),binding(2,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC,2),binding(4,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER)});
    auto b=layout(d,{binding(7,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC),binding(1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC)});
    auto makeTemplate=[&](VkDescriptorSetLayout h,const std::vector<VkDescriptorUpdateTemplateEntry>& entries){
        VkDescriptorUpdateTemplateCreateInfo ti{VK_STRUCTURE_TYPE_DESCRIPTOR_UPDATE_TEMPLATE_CREATE_INFO};ti.descriptorUpdateEntryCount=uint32_t(entries.size());ti.pDescriptorUpdateEntries=entries.data();ti.templateType=VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET;ti.descriptorSetLayout=h;
        VkDescriptorUpdateTemplate t{};ok(create(d,&ti,nullptr,&t),"template_create");return t;
    };
    auto allTemplate=makeTemplate(all,allEntries);
    auto partial=makeTemplate(a,{{9,1,1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,0,sizeof(VkDescriptorBufferInfo)}});
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1},{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,3},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC,3}};
    VkDescriptorPoolCreateInfo pi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pi.maxSets=2;pi.poolSizeCount=3;pi.pPoolSizes=sizes;
    VkDescriptorPool pool{};ok(vkCreateDescriptorPool(d,&pi,nullptr,&pool),"pool");
    VkDescriptorSetLayout setLayouts[]={a,b};VkDescriptorSetAllocateInfo si{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};si.descriptorPool=pool;si.descriptorSetCount=2;si.pSetLayouts=setLayouts;
    VkDescriptorSet sets[2]{};ok(vkAllocateDescriptorSets(d,&si,sets),"allocate_sets");
    VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=4096;bi.usage=VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
    VkBuffer buf{};ok(vkCreateBuffer(d,&bi,nullptr,&buf),"buffer");
    VkMemoryRequirements req{};vkGetBufferMemoryRequirements(d,buf,&req);VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(p,&mp);
    uint32_t type=mp.memoryTypeCount;for(uint32_t j=0;j<mp.memoryTypeCount;j++)if(req.memoryTypeBits&(uint32_t(1)<<j)){type=j;break;}need(type<mp.memoryTypeCount,"memory_type");
    VkMemoryAllocateInfo mi{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};mi.allocationSize=req.size;mi.memoryTypeIndex=type;
    VkDeviceMemory memory{};ok(vkAllocateMemory(d,&mi,nullptr,&memory),"allocate_memory");ok(vkBindBufferMemory(d,buf,memory,0),"bind_memory");
    const VkDescriptorBufferInfo infos[2]={{buf,0,16},{buf,0,16}};
    auto write=[&](VkDescriptorSet s,uint32_t n,VkDescriptorType t,uint32_t c){
        VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstSet=s;w.dstBinding=n;w.descriptorCount=c;w.descriptorType=t;w.pBufferInfo=infos;vkUpdateDescriptorSets(d,1,&w,0,nullptr);
    };
    write(sets[0],9,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2);write(sets[0],2,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC,2);write(sets[0],4,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1);
    write(sets[1],7,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1);write(sets[1],1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC,1);
    VkDescriptorSetLayout pipelineLayouts[]={empty,a,b};VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=3;pli.pSetLayouts=pipelineLayouts;
    VkPipelineLayout pl{};ok(vkCreatePipelineLayout(d,&pli,nullptr,&pl),"pipeline_layout");
    VkCommandPoolCreateInfo cpi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpi.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;cpi.queueFamilyIndex=family;
    VkCommandPool cp{};ok(vkCreateCommandPool(d,&cpi,nullptr,&cp),"command_pool");
    VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=cp;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;
    VkCommandBuffer cmd{};ok(vkAllocateCommandBuffers(d,&ca,&cmd),"command_allocate");
    VkCommandBufferBeginInfo cb{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    uint32_t offsets[6]={0,0,0,0,0,0};
    ok(vkBeginCommandBuffer(cmd,&cb),"begin");
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,1,2,sets,6,offsets);
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,1,1,sets,4,offsets);
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,2,1,sets+1,2,offsets+4);
    ok(vkEndCommandBuffer(cmd),"end");
    ok(vkResetCommandBuffer(cmd,0),"reset");
    update(d,sets[0],partial,infos+1);
    ok(vkBeginCommandBuffer(cmd,&cb),"begin_after_update");
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,1,2,sets,6,offsets);
    ok(vkEndCommandBuffer(cmd),"end_after_update");
    vkFreeCommandBuffers(d,cp,1,&cmd);vkDestroyCommandPool(d,cp,nullptr);vkDestroyPipelineLayout(d,pl,nullptr);
    destroy(d,partial,nullptr);destroy(d,allTemplate,nullptr);vkDestroyDescriptorPool(d,pool,nullptr);
    vkDestroyDescriptorSetLayout(d,b,nullptr);vkDestroyDescriptorSetLayout(d,a,nullptr);vkDestroyDescriptorSetLayout(d,empty,nullptr);vkDestroyDescriptorSetLayout(d,all,nullptr);
    vkDestroyBuffer(d,buf,nullptr);vkFreeMemory(d,memory,nullptr);vkDestroyDevice(d,nullptr);vkDestroyInstance(ins,nullptr);
    std::cout<<"GT_SH_SLOT_NATIVE_CPU_VULKAN=1\nGT_SH_SLOT_NATIVE_FIXTURE_COMPLETE=1\n";return 0;
}catch(const std::exception& e){std::cerr<<"GT_SH_SLOT_NATIVE_INCONCLUSIVE="<<e.what()<<"\n";return 2;}}
