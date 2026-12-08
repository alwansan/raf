// Authored CPU Vulkan fixture. Records descriptor binds, never draws or submits.
#include <vulkan/vulkan.h>
#include <array>
#include <vector>
#include <iostream>
#include <stdexcept>
#include <cstddef>
static void need(bool b,const char* m){if(!b)throw std::runtime_error(m);}
static void ok(VkResult r,const char* m){need(r==VK_SUCCESS,m);}
int main(){try{
    VkApplicationInfo ai{VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.pApplicationName="GT authored samplers";ai.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&ai;
    VkInstance ins{};ok(vkCreateInstance(&ii,nullptr,&ins),"instance");
    uint32_t n=0;ok(vkEnumeratePhysicalDevices(ins,&n,nullptr),"physical count");need(n&&n<=16,"physical extent");
    std::vector<VkPhysicalDevice> phys(n);ok(vkEnumeratePhysicalDevices(ins,&n,phys.data()),"physical");
    VkPhysicalDevice p{};VkPhysicalDeviceProperties props{};
    for(auto x:phys){vkGetPhysicalDeviceProperties(x,&props);if(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU){p=x;break;}}
    need(p&&props.apiVersion>=VK_API_VERSION_1_1&&props.limits.maxSamplerAnisotropy>=16,"CPU Vulkan anisotropy");
    VkPhysicalDeviceFeatures available{};vkGetPhysicalDeviceFeatures(p,&available);need(available.samplerAnisotropy,"anisotropy feature");
    VkPhysicalDeviceFeatures features{};features.samplerAnisotropy=VK_TRUE;
    uint32_t qn=0;vkGetPhysicalDeviceQueueFamilyProperties(p,&qn,nullptr);need(qn&&qn<=128,"queue extent");
    std::vector<VkQueueFamilyProperties> queues(qn);vkGetPhysicalDeviceQueueFamilyProperties(p,&qn,queues.data());
    uint32_t family=qn;for(uint32_t j=0;j<qn;j++)if(queues[j].queueCount&&(queues[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){family=j;break;}need(family<qn,"compute queue");
    float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;di.pEnabledFeatures=&features;
    VkDevice d{};ok(vkCreateDevice(p,&di,nullptr,&d),"device");
    auto sampler=[&](bool aniso,float max,VkFilter filter){
        VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=filter;si.minFilter=filter;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.anisotropyEnable=aniso;si.maxAnisotropy=max;si.maxLod=0;
        VkSampler s{};ok(vkCreateSampler(d,&si,nullptr,&s),"sampler");return s;
    };
    VkSampler a=sampler(false,1,VK_FILTER_NEAREST),b=sampler(true,16,VK_FILTER_LINEAR),c=sampler(false,1,VK_FILTER_LINEAR);
    VkDescriptorSetLayoutBinding bindings[]={{3,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_COMPUTE_BIT,&b},{0,VK_DESCRIPTOR_TYPE_SAMPLER,2,VK_SHADER_STAGE_COMPUTE_BIT,nullptr},{4,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr},{2,VK_DESCRIPTOR_TYPE_SAMPLER,1,VK_SHADER_STAGE_COMPUTE_BIT,&c},{1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr}};
    VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=5;li.pBindings=bindings;
    VkDescriptorSetLayout layout{};ok(vkCreateDescriptorSetLayout(d,&li,nullptr,&layout),"layout");
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_SAMPLER,6},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,4},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2}};
    VkDescriptorPoolCreateInfo pi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pi.flags=VK_DESCRIPTOR_POOL_CREATE_FREE_DESCRIPTOR_SET_BIT;pi.maxSets=2;pi.poolSizeCount=3;pi.pPoolSizes=sizes;
    VkDescriptorPool pool{};ok(vkCreateDescriptorPool(d,&pi,nullptr,&pool),"pool");
    auto allocate=[&](uint32_t count,VkDescriptorSet* out){VkDescriptorSetLayout ls[]={layout,layout};VkDescriptorSetAllocateInfo x{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};x.descriptorPool=pool;x.descriptorSetCount=count;x.pSetLayouts=ls;ok(vkAllocateDescriptorSets(d,&x,out),"allocate");};
    VkDescriptorSet sets[2]{};allocate(2,sets);auto s=sets[0],t=sets[1];
    VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=VK_FORMAT_R8G8B8A8_UNORM;im.extent={1,1,1};im.mipLevels=1;im.arrayLayers=1;im.samples=VK_SAMPLE_COUNT_1_BIT;im.tiling=VK_IMAGE_TILING_OPTIMAL;im.usage=VK_IMAGE_USAGE_SAMPLED_BIT;im.sharingMode=VK_SHARING_MODE_EXCLUSIVE;im.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
    VkImage image{};ok(vkCreateImage(d,&im,nullptr,&image),"image");
    VkMemoryRequirements req{};vkGetImageMemoryRequirements(d,image,&req);VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(p,&mp);
    uint32_t mt=mp.memoryTypeCount;for(uint32_t j=0;j<mp.memoryTypeCount;j++)if(req.memoryTypeBits&(uint32_t(1)<<j)){mt=j;break;}need(mt<mp.memoryTypeCount,"memory type");
    VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=req.size;ma.memoryTypeIndex=mt;VkDeviceMemory mem{};ok(vkAllocateMemory(d,&ma,nullptr,&mem),"memory");ok(vkBindImageMemory(d,image,mem,0),"bind image");
    VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=image;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=im.format;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    VkImageView view{};ok(vkCreateImageView(d,&vi,nullptr,&view),"view");
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=1;pli.pSetLayouts=&layout;VkPipelineLayout pl{};ok(vkCreatePipelineLayout(d,&pli,nullptr,&pl),"pipeline layout");
    VkCommandPoolCreateInfo cpi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpi.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;cpi.queueFamilyIndex=family;VkCommandPool cp{};ok(vkCreateCommandPool(d,&cpi,nullptr,&cp),"command pool");
    VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=cp;cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cai.commandBufferCount=1;VkCommandBuffer cmd{};ok(vkAllocateCommandBuffers(d,&cai,&cmd),"command");
    auto checkpoint=[&](VkDescriptorSet set){VkCommandBufferBeginInfo cb{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};ok(vkBeginCommandBuffer(cmd,&cb),"begin");vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,nullptr);ok(vkEndCommandBuffer(cmd),"end");ok(vkResetCommandBuffer(cmd,0),"reset cmd");};
    auto info=[&](VkSampler x,bool imageUsed){return VkDescriptorImageInfo{x,imageUsed?view:VK_NULL_HANDLE,imageUsed?VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED};};
    auto write=[&](VkDescriptorSet set,uint32_t binding,uint32_t first,uint32_t count,VkDescriptorType type,const VkDescriptorImageInfo* images){VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstSet=set;w.dstBinding=binding;w.dstArrayElement=first;w.descriptorCount=count;w.descriptorType=type;w.pImageInfo=images;vkUpdateDescriptorSets(d,1,&w,0,nullptr);};
    auto copy=[&](uint32_t dst){VkCopyDescriptorSet x{VK_STRUCTURE_TYPE_COPY_DESCRIPTOR_SET};x.srcSet=s;x.srcBinding=0;x.srcArrayElement=1;x.dstSet=t;x.dstBinding=0;x.dstArrayElement=dst;x.descriptorCount=1;vkUpdateDescriptorSets(d,0,nullptr,1,&x);};
    checkpoint(s);
    const VkDescriptorImageInfo ab[]={info(a,false),info(b,false)},comb=info(b,true),imm=info(VK_NULL_HANDLE,true),other=info(VK_NULL_HANDLE,true);
    write(s,0,0,2,VK_DESCRIPTOR_TYPE_SAMPLER,ab);write(s,1,0,1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,&comb);write(s,3,0,1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,&imm);write(s,4,0,1,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,&other);
    checkpoint(s);
    copy(0);checkpoint(t);
    struct Payload{VkDescriptorImageInfo sep;std::array<unsigned char,32> padding;VkDescriptorImageInfo comb;VkDescriptorImageInfo imm;};
    Payload payload{info(c,false),{},info(a,true),info(VK_NULL_HANDLE,true)};
    VkDescriptorUpdateTemplateEntry entries[]={{0,1,1,VK_DESCRIPTOR_TYPE_SAMPLER,offsetof(Payload,sep),sizeof(VkDescriptorImageInfo)},{1,0,1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,offsetof(Payload,comb),sizeof(VkDescriptorImageInfo)},{3,0,1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,offsetof(Payload,imm),sizeof(VkDescriptorImageInfo)}};
    VkDescriptorUpdateTemplateCreateInfo ti{VK_STRUCTURE_TYPE_DESCRIPTOR_UPDATE_TEMPLATE_CREATE_INFO};ti.descriptorUpdateEntryCount=3;ti.pDescriptorUpdateEntries=entries;ti.templateType=VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET;ti.descriptorSetLayout=layout;
    VkDescriptorUpdateTemplate tpl{};ok(vkCreateDescriptorUpdateTemplate(d,&ti,nullptr,&tpl),"template");vkUpdateDescriptorSetWithTemplate(d,s,tpl,&payload);
    checkpoint(s);copy(1);checkpoint(t);
    const auto cc=info(c,false),aa=info(a,true);
    write(s,0,1,1,VK_DESCRIPTOR_TYPE_SAMPLER,&cc);write(s,1,0,1,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,&aa);checkpoint(s);
    vkDestroyDescriptorUpdateTemplate(d,tpl,nullptr);ok(vkFreeDescriptorSets(d,pool,1,&t),"free set");allocate(1,&t);checkpoint(t);
    ok(vkResetDescriptorPool(d,pool,0),"reset pool");allocate(1,&s);checkpoint(s);
    vkDestroyCommandPool(d,cp,nullptr);vkDestroyPipelineLayout(d,pl,nullptr);vkDestroyDescriptorPool(d,pool,nullptr);vkDestroyDescriptorSetLayout(d,layout,nullptr);
    vkDestroyImageView(d,view,nullptr);vkDestroyImage(d,image,nullptr);vkFreeMemory(d,mem,nullptr);vkDestroySampler(d,c,nullptr);vkDestroySampler(d,b,nullptr);vkDestroySampler(d,a,nullptr);vkDestroyDevice(d,nullptr);vkDestroyInstance(ins,nullptr);
    std::cout<<"GT_SH_SAMPLER_NATIVE_CPU_VULKAN=1\nGT_SH_SAMPLER_NATIVE_FIXTURE_COMPLETE=1\n";return 0;
}catch(const std::exception& e){std::cerr<<"GT_SH_SAMPLER_NATIVE_INCONCLUSIVE="<<e.what()<<'\n';return 2;}}
