// Authored public fixture. Actual loader commands; no Unity, assets, shaders,
// queue submission, layout assumptions or game-data access.
#include <vulkan/vulkan.h>
#include <dlfcn.h>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <vector>

using Query = int(*)(VkCommandBuffer,VkImage,int*,int);
static unsigned passed = 0;
static void require(bool ok, const char* label) {
    if (!ok) { std::printf("FAIL %s\n",label); std::fflush(stdout); std::exit(2); }
}
static void check(bool ok, const char* label) {
    require(ok,label); ++passed; std::printf("CHECK %s\n",label); std::fflush(stdout);
}
static void vkcheck(VkResult r,const char* label) { require(r==VK_SUCCESS,label); }
struct Image { VkImage image{}; VkDeviceMemory memory{}; };
static Image make_image(VkPhysicalDevice gpu,VkDevice dev) {
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    ci.imageType=VK_IMAGE_TYPE_2D; ci.format=VK_FORMAT_R8G8B8A8_UNORM;
    ci.extent={4,4,1}; ci.mipLevels=2; ci.arrayLayers=1; ci.samples=VK_SAMPLE_COUNT_1_BIT;
    ci.tiling=VK_IMAGE_TILING_OPTIMAL; ci.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_STORAGE_BIT;
    ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE; ci.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
    Image im; vkcheck(vkCreateImage(dev,&ci,nullptr,&im.image),"create_image");
    VkMemoryRequirements req{}; vkGetImageMemoryRequirements(dev,im.image,&req);
    VkPhysicalDeviceMemoryProperties mp{}; vkGetPhysicalDeviceMemoryProperties(gpu,&mp);
    uint32_t ix=mp.memoryTypeCount;
    for(uint32_t i=0;i<mp.memoryTypeCount;++i) if(req.memoryTypeBits&(1u<<i)){ix=i;break;}
    require(ix<mp.memoryTypeCount,"memory_type");
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize=req.size; ai.memoryTypeIndex=ix;
    vkcheck(vkAllocateMemory(dev,&ai,nullptr,&im.memory),"allocate_memory");
    vkcheck(vkBindImageMemory(dev,im.image,im.memory,0),"bind_memory"); return im;
}
static void barrier(PFN_vkCmdPipelineBarrier fn,VkCommandBuffer cmd,VkImage im,uint32_t mip,
                    VkImageLayout oldLayout,VkImageLayout newLayout,
                    VkPipelineStageFlags src,VkPipelineStageFlags dst,VkAccessFlags sa,VkAccessFlags da) {
    VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    b.srcAccessMask=sa;b.dstAccessMask=da;b.oldLayout=oldLayout;b.newLayout=newLayout;
    b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;
    b.image=im;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,mip,1,0,1};
    fn(cmd,src,dst,0,0,nullptr,0,nullptr,1,&b);
}
static bool missing(Query q,VkCommandBuffer c,VkImage i) {
    std::array<int,8> v; v.fill(-1234); const auto original=v;
    return q(c,i,v.data(),int(v.size()))==0 && v==original;
}
static bool matches(Query q,VkCommandBuffer c,VkImage i,VkImageLayout oldLayout,VkImageLayout newLayout,
                    VkPipelineStageFlags dst,VkAccessFlags da,bool valid) {
    std::array<int,8> v{};
    const std::array<int,8> expected={1,int(oldLayout),int(newLayout),int(dst),int(da),1,1,valid?1:0};
    return q(c,i,v.data(),int(v.size()))==1 && v==expected;
}
int main(int argc,char** argv) {
    require(argc==2,"argument_count");
    const char* layer="VK_LAYER_GT_fft_capture";
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="GT authored barrier observer";app.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;ici.enabledLayerCount=1;ici.ppEnabledLayerNames=&layer;
    VkInstance instance{};vkcheck(vkCreateInstance(&ici,nullptr,&instance),"create_instance");
    uint32_t count=0;vkcheck(vkEnumeratePhysicalDevices(instance,&count,nullptr),"enumerate_count");require(count>0&&count<=16,"device_count");
    std::vector<VkPhysicalDevice> gpus(count);vkcheck(vkEnumeratePhysicalDevices(instance,&count,gpus.data()),"enumerate_devices");
    VkPhysicalDevice gpu{};for(auto g:gpus){VkPhysicalDeviceProperties props{};vkGetPhysicalDeviceProperties(g,&props);if(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU){gpu=g;break;}}
    require(gpu!=VK_NULL_HANDLE,"cpu_device_required");
    uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,nullptr);require(nq>0&&nq<=64,"queue_count");
    std::vector<VkQueueFamilyProperties> qp(nq);vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,qp.data());
    uint32_t qi=nq;for(uint32_t j=0;j<nq;++j)if(qp[j].queueCount&&(qp[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){qi=j;break;}
    require(qi<nq,"compute_queue");float priority=1.f;
    VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qci.queueFamilyIndex=qi;qci.queueCount=1;qci.pQueuePriorities=&priority;
    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&qci;
    VkDevice dev{};vkcheck(vkCreateDevice(gpu,&dci,nullptr,&dev),"create_device");
    void* lib=dlopen(argv[1],RTLD_NOW|RTLD_NOLOAD);require(lib!=nullptr,"loaded_layer");
    auto query=reinterpret_cast<Query>(dlsym(lib,"GTFFTBarrierEvidence"));require(query!=nullptr,"observer_symbol");
    auto via_device=reinterpret_cast<PFN_vkCmdPipelineBarrier>(vkGetDeviceProcAddr(dev,"vkCmdPipelineBarrier"));require(via_device!=nullptr,"device_barrier_symbol");
    VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pci.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;pci.queueFamilyIndex=qi;
    VkCommandPool pool{};vkcheck(vkCreateCommandPool(dev,&pci,nullptr,&pool),"command_pool");
    VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=pool;cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cai.commandBufferCount=2;
    VkCommandBuffer cmds[2]{};vkcheck(vkAllocateCommandBuffers(dev,&cai,cmds),"command_buffers");
    auto a=cmds[0],b=cmds[1]; Image x=make_image(gpu,dev),y=make_image(gpu,dev);
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vkcheck(vkBeginCommandBuffer(a,&bi),"begin_a");vkcheck(vkBeginCommandBuffer(b,&bi),"begin_b");
    constexpr auto U=VK_IMAGE_LAYOUT_UNDEFINED,T=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,R=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,G=VK_IMAGE_LAYOUT_GENERAL;
    constexpr auto TOP=VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,TRANSFER=VK_PIPELINE_STAGE_TRANSFER_BIT,COMPUTE=VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT;
    constexpr auto TW=VK_ACCESS_TRANSFER_WRITE_BIT,SR=VK_ACCESS_SHADER_READ_BIT,SW=VK_ACCESS_SHADER_WRITE_BIT;
    check(missing(query,a,x.image),"initial_absent");
    VkMemoryBarrier mem{VK_STRUCTURE_TYPE_MEMORY_BARRIER};mem.srcAccessMask=TW;mem.dstAccessMask=SR;
    vkCmdPipelineBarrier(a,TRANSFER,COMPUTE,0,1,&mem,0,nullptr,0,nullptr);
    check(missing(query,a,x.image),"memory_only_absent");
    barrier(vkCmdPipelineBarrier,a,x.image,0,U,T,TOP,TRANSFER,0,TW);
    check(matches(query,a,x.image,U,T,TRANSFER,TW,false),"undefined_not_admitted");
    barrier(via_device,a,x.image,0,T,R,TRANSFER,COMPUTE,TW,SR);
    check(matches(query,a,x.image,T,R,COMPUTE,SR,true),"device_proc_positive");
    check(missing(query,a,y.image),"other_image_absent");
    check(missing(query,b,x.image),"other_command_absent");
    barrier(vkCmdPipelineBarrier,a,x.image,0,R,G,COMPUTE,COMPUTE,SR,SW);
    check(matches(query,a,x.image,R,G,COMPUTE,SW,true),"loader_symbol_latest");
    barrier(via_device,a,y.image,1,U,T,TOP,TRANSFER,0,TW);
    check(missing(query,a,y.image),"nonzero_mip_absent");
    barrier(via_device,a,y.image,0,U,T,TOP,TRANSFER,0,TW);
    barrier(via_device,a,y.image,0,T,R,TRANSFER,COMPUTE,TW,SR);
    check(matches(query,a,y.image,T,R,COMPUTE,SR,true),"second_image_positive");
    check(matches(query,a,x.image,R,G,COMPUTE,SW,true),"first_image_retained");
    // No command is submitted. The independent recording starts from UNDEFINED.
    barrier(via_device,b,x.image,0,U,T,TOP,TRANSFER,0,TW);
    check(matches(query,b,x.image,U,T,TRANSFER,TW,false),"second_command_positive");
    check(matches(query,a,x.image,R,G,COMPUTE,SW,true),"first_command_retained");
    vkcheck(vkEndCommandBuffer(a),"end_a");vkcheck(vkResetCommandBuffer(a,0),"reset_a");vkcheck(vkBeginCommandBuffer(a,&bi),"rebegin_a");
    check(missing(query,a,x.image)&&missing(query,a,y.image),"rebegin_clears_evidence");
    check(matches(query,b,x.image,U,T,TRANSFER,TW,false),"rebegin_isolated");
    vkcheck(vkEndCommandBuffer(a),"end_a_again");vkcheck(vkEndCommandBuffer(b),"end_b");
    vkFreeCommandBuffers(dev,pool,2,cmds);vkDestroyCommandPool(dev,pool,nullptr);
    for(auto im:{x,y}){vkDestroyImage(dev,im.image,nullptr);vkFreeMemory(dev,im.memory,nullptr);}
    dlclose(lib);vkDestroyDevice(dev,nullptr);vkDestroyInstance(instance,nullptr);
    check(passed==14,"clean_teardown");
    std::printf("PASS %u\n",passed);return 0;
}
