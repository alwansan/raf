/* Authored mixed RGBA32F/RGBA16F split witness. No original inputs. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "namespace_spirv.h"
#define IMAGE_USAGE (VK_IMAGE_USAGE_STORAGE_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT)
#define READBACK_SIZE 512
#ifndef QA_REQUIRE_FORMATLESS_WRITE
#define QA_REQUIRE_FORMATLESS_WRITE 0
#endif
_Static_assert(QA_REQUIRE_FORMATLESS_WRITE==0 || QA_REQUIRE_FORMATLESS_WRITE==1,"formatless policy");
#define VK(call) do { VkResult r=(call); if(r!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)r);return 1;} } while(0)
#define REQUIRE(t) do { if(!(t)){fprintf(stderr,"Failed: %s\n",#t);return 1;} } while(0)
typedef struct { VkImage image; VkDeviceMemory memory; VkImageView view; } Image;
static uint32_t mt(const VkPhysicalDeviceMemoryProperties *mp,uint32_t mask,VkMemoryPropertyFlags flags) {
    for(uint32_t i=0;i<mp->memoryTypeCount;i++)
        if((mask&(1u<<i)) && (mp->memoryTypes[i].propertyFlags&flags)==flags) return i;
    return UINT32_MAX;
}
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={4,4,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
        .tiling=VK_IMAGE_TILING_OPTIMAL,.usage=usage,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
    VK(vkCreateImage(d,&ci,NULL,&im->image));
    VkMemoryRequirements mr; vkGetImageMemoryRequirements(d,im->image,&mr);
    uint32_t t=mt(mp,mr.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    if(t==UINT32_MAX)t=mt(mp,mr.memoryTypeBits,0);
    REQUIRE(t!=UINT32_MAX);
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=t};
    VK(vkAllocateMemory(d,&ai,NULL,&im->memory)); VK(vkBindImageMemory(d,im->image,im->memory,0));
    VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=im->image,
        .viewType=VK_IMAGE_VIEW_TYPE_2D,.format=format,
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static int make_image(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,Image *im) {
    return make_image_usage(d,mp,format,IMAGE_USAGE,im);
}
static void barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}
static void copy(VkCommandBuffer cb,VkImage im,VkBuffer buf,VkDeviceSize offset) {
    VkBufferImageCopy c={.bufferOffset=offset,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},
                        .imageExtent={4,4,1}};
    vkCmdCopyImageToBuffer(cb,im,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,buf,1,&c);
}
static float half(uint16_t v) {
    int e=(v>>10)&31; float m=(float)(v&1023)/1024.f;
    float f=e==0?ldexpf(m,-14):e==31?(m?NAN:INFINITY):ldexpf(1.f+m,e-15);
    return v&0x8000?-f:f;
}
static float scalar(const unsigned char *p,int index,int fp16) {
    if(fp16){uint16_t h;memcpy(&h,p+2*index,2);return half(h);}
    float f;memcpy(&f,p+4*index,4);return f;
}
static int pipeline(VkDevice d,VkPipelineLayout layout,const uint32_t *code,size_t size,
                    VkShaderModule *module,VkPipeline *out) {
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=size,.pCode=code};
    VK(vkCreateShaderModule(d,&mi,NULL,module));
    VkComputePipelineCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
        .stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=*module,.pName="main"},
        .layout=layout};
    VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&ci,NULL,out)); return 0;
}

static int run_mixed(VkPhysicalDevice physical,VkDevice d,VkQueue q,uint32_t family,
                     const VkPhysicalDeviceMemoryProperties *mp) {
    const VkFormat formats[2]={VK_FORMAT_R32G32B32A32_SFLOAT,VK_FORMAT_R16G16B16A16_SFLOAT};
    const char *names[2]={"rgba32f","rgba16f"};
    const unsigned offsets[2]={0,320},sizes[2]={256,128};
    Image images[2]={{0}};
    for(unsigned i=0;i<2;i++){
        VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(physical,formats[i],&fp);
        VkImageFormatProperties ip;
        VkResult cap=vkGetPhysicalDeviceImageFormatProperties(physical,formats[i],VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,IMAGE_USAGE,0,&ip);
        printf("MIX_FORMAT slot=%u format=%s storage=%u image_query=%d\n",i,names[i],!!(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT),(int)cap);
        REQUIRE(cap==VK_SUCCESS && (fp.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT) && ip.maxExtent.width>=4 && ip.maxExtent.height>=4);
        REQUIRE(make_image(d,mp,formats[i],&images[i])==0);
    }
    VkBuffer buf;VkDeviceMemory mem;
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=READBACK_SIZE,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK(vkCreateBuffer(d,&bi,NULL,&buf));VkMemoryRequirements br;vkGetBufferMemoryRequirements(d,buf,&br);
    uint32_t t=mt(mp,br.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    if(t==UINT32_MAX)t=mt(mp,br.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
    REQUIRE(t!=UINT32_MAX);
    VkMemoryAllocateInfo ma={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=br.size,.memoryTypeIndex=t};
    VK(vkAllocateMemory(d,&ma,NULL,&mem));VK(vkBindBufferMemory(d,buf,mem,0));
    VkDescriptorSetLayoutBinding bindings[2]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=2};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkDescriptorImageInfo infos[2]={{.imageView=images[0].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL},{.imageView=images[1].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL}};
    VkWriteDescriptorSet writes[2]={0};
    for(uint32_t i=0;i<2;i++)writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=i,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.pImageInfo=&infos[i]};
    vkUpdateDescriptorSets(d,2,writes,0,NULL);
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule module;VkPipeline compute;
    REQUIRE(pipeline(d,layout,namespace_spv,sizeof(namespace_spv),&module,&compute)==0);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VkCommandBuffer cb;VK(vkAllocateCommandBuffers(d,&ca,&cb));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK(vkBeginCommandBuffer(cb,&begin));
    vkCmdFillBuffer(cb,buf,0,READBACK_SIZE,0xa5a5a5a5u);
    VkBufferMemoryBarrier fill={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=buf,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,1,&fill,0,NULL);
    VkClearColorValue clear={.float32={-99,-99,-99,-99}};
    VkImageSubresourceRange range={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1};
    for(unsigned i=0;i<2;i++){
        barrier(cb,images[i].image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdClearColorImage(cb,images[i].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&clear,1,&range);
        barrier(cb,images[i].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,compute);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    vkCmdDispatch(cb,2,2,1);
    for(unsigned i=0;i<2;i++){
        barrier(cb,images[i].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        copy(cb,images[i].image,buf,offsets[i]);
    }
    VkBufferMemoryBarrier readback={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=buf,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,1,&readback,0,NULL);
    VK(vkEndCommandBuffer(cb));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;VK(vkCreateFence(d,&fi,NULL,&fence));
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
    VK(vkQueueSubmit(q,1,&si,fence));VK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(30000000000)));
    void *mapped;VK(vkMapMemory(d,mem,0,VK_WHOLE_SIZE,0,&mapped));
    if(!(mp->memoryTypes[t].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)){
        VkMappedMemoryRange mr={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=mem,.size=VK_WHOLE_SIZE};
        VK(vkInvalidateMappedMemoryRanges(d,1,&mr));
    }
    const unsigned char *p=mapped;
    for(unsigned i=0;i<2;i++){
        for(int y=0;y<4;y++)for(int x=0;x<4;x++){
            const int wide[4]={x+4*y,2*x-y,3*y+x,1+x-y};
            const int narrow[4]={2*x+4*y,x-y,2*y+x,1+2*x-y};
            for(int k=0;k<4;k++){
                const float got=scalar(p+offsets[i],4*(4*y+x)+k,i==1);
                REQUIRE(isfinite(got)&&got==(float)(i?narrow[k]:wide[k]));
            }
        }
        printf("MIX_ROW slot=%u format=%s bytes=",i,names[i]);
        for(unsigned k=0;k<sizes[i];k++)printf("%02x",(unsigned)p[offsets[i]+k]);
        printf("\n");
    }
    unsigned guards=0;
    for(unsigned i=0;i<READBACK_SIZE;i++)if((i>=256&&i<320)||i>=448){
        REQUIRE(p[i]==0xa5u);guards++;
    }
    REQUIRE(guards==128);
    vkUnmapMemory(d,mem);vkDestroyFence(d,fence,NULL);vkDestroyCommandPool(d,cp,NULL);
    vkDestroyPipeline(d,compute,NULL);vkDestroyShaderModule(d,module,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    for(unsigned i=0;i<2;i++){
        vkDestroyImageView(d,images[i].view,NULL);vkDestroyImage(d,images[i].image,NULL);vkFreeMemory(d,images[i].memory,NULL);
    }
    vkDestroyBuffer(d,buf,NULL);vkFreeMemory(d,mem,NULL);
    printf("MIX_PASS dispatches=1 images=2 pixels=32 scalar_values=128 guard_bytes=128\n");
    return 0;
}
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IOLBF,0);
    REQUIRE(argc==1 || (argc==2 && strcmp(argv[1],"--deny-write")==0));
    const int deny=argc==2;
    REQUIRE(!deny || QA_REQUIRE_FORMATLESS_WRITE);
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="Authored mixed-format image split",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ii={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};
    VkInstance inst;VK(vkCreateInstance(&ii,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n);
    VkPhysicalDevice *devices=calloc(n,sizeof(*devices));REQUIRE(devices);
    VK(vkEnumeratePhysicalDevices(inst,&n,devices));VkPhysicalDevice phys=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n && !phys;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);if(!count)continue;
        VkQueueFamilyProperties *props=calloc(count,sizeof(*props));REQUIRE(props);
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,props);
        for(uint32_t j=0;j<count;j++)if(props[j].queueCount&&((props[j].queueFlags&VK_QUEUE_COMPUTE_BIT)==VK_QUEUE_COMPUTE_BIT)){phys=devices[i];family=j;break;}
        free(props);
    }
    free(devices);REQUIRE(phys);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(phys,&props);
    printf("MIX_DEVICE name=%s api=%u.%u.%u queue=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),family);
    VkPhysicalDeviceFeatures supported;vkGetPhysicalDeviceFeatures(phys,&supported);
    printf("MIX_FEATURES read_without_format=%u write_without_format=%u extended_formats=%u\n",supported.shaderStorageImageReadWithoutFormat,supported.shaderStorageImageWriteWithoutFormat,supported.shaderStorageImageExtendedFormats);
    /* Gate before device/pipeline creation. The Vulkan 1.0 contract uses
       RGBA32F and RGBA16F, both storage formats without shader format.
       No read-without-format capability is required or enabled. */
    if(QA_REQUIRE_FORMATLESS_WRITE && (deny || !supported.shaderStorageImageWriteWithoutFormat)){
        printf("FW_POLICY_REJECT reason=%s dispatches=0 device_created=0\n",deny?"deliberate_feature_denial":"unsupported_write_without_format");
        vkDestroyInstance(inst,NULL);
        return 3;
    }
    VkPhysicalDeviceFeatures enabled={.shaderStorageImageExtendedFormats=supported.shaderStorageImageExtendedFormats,
        .shaderStorageImageWriteWithoutFormat=QA_REQUIRE_FORMATLESS_WRITE?VK_TRUE:VK_FALSE};
    printf("FW_ENABLE read_without_format=%u write_without_format=%u required_write=%u\n",
           enabled.shaderStorageImageReadWithoutFormat,enabled.shaderStorageImageWriteWithoutFormat,(unsigned)QA_REQUIRE_FORMATLESS_WRITE);
    float priority=1;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(phys,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(phys,&mp);
    int rc=run_mixed(phys,d,q,family,&mp);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    return rc;
}
