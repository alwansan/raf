/* Authored storage texel buffers. No original assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "namespace_spirv.h"
#define ALLOCATION_BYTES 320
#ifndef QA_DECLARED_WRITE_CAPABILITY
#define QA_DECLARED_WRITE_CAPABILITY 0
#endif
_Static_assert(QA_DECLARED_WRITE_CAPABILITY==0 || QA_DECLARED_WRITE_CAPABILITY==1,"formatless policy");
#define VK(call) do { VkResult r=(call); if(r!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)r);return 1;} } while(0)
#define REQUIRE(t) do { if(!(t)){fprintf(stderr,"Failed: %s\n",#t);return 1;} } while(0)
static uint32_t mt(const VkPhysicalDeviceMemoryProperties *mp,uint32_t mask,VkMemoryPropertyFlags flags) {
    for(uint32_t i=0;i<mp->memoryTypeCount;i++)
        if((mask&(1u<<i)) && (mp->memoryTypes[i].propertyFlags&flags)==flags) return i;
    return UINT32_MAX;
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


typedef struct { VkBuffer buffer; VkDeviceMemory memory; VkBufferView view; uint32_t memory_type; } Texel;
static int make_texel(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,VkDeviceSize bytes,Texel *t){
    VkBufferCreateInfo ci={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=ALLOCATION_BYTES,.usage=VK_BUFFER_USAGE_STORAGE_TEXEL_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK(vkCreateBuffer(d,&ci,NULL,&t->buffer));
    VkMemoryRequirements mr;vkGetBufferMemoryRequirements(d,t->buffer,&mr);
    uint32_t k=mt(mp,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    if(k==UINT32_MAX)k=mt(mp,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
    REQUIRE(k!=UINT32_MAX);t->memory_type=k;
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=k};
    VK(vkAllocateMemory(d,&ai,NULL,&t->memory));VK(vkBindBufferMemory(d,t->buffer,t->memory,0));
    VkBufferViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_BUFFER_VIEW_CREATE_INFO,.buffer=t->buffer,.format=fmt,.offset=0,.range=bytes};
    VK(vkCreateBufferView(d,&vi,NULL,&t->view));return 0;
}
static int run_texel(VkDevice d,VkQueue q,uint32_t family,const VkPhysicalDeviceMemoryProperties *mp){
    const unsigned sizes[2]={256,128};
    Texel t[2]={{0}};
    REQUIRE(make_texel(d,mp,VK_FORMAT_R32G32B32A32_SFLOAT,sizes[0],&t[0])==0);
    REQUIRE(make_texel(d,mp,VK_FORMAT_R16G16B16A16_SFLOAT,sizes[1],&t[1])==0);
    VkDescriptorSetLayoutBinding bindings[2]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER,.descriptorCount=2};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkWriteDescriptorSet writes[2]={0};
    for(uint32_t i=0;i<2;i++)writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=i,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER,.pTexelBufferView=&t[i].view};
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
    VkBufferMemoryBarrier barriers[2]={0};
    for(unsigned i=0;i<2;i++){
        vkCmdFillBuffer(cb,t[i].buffer,0,ALLOCATION_BYTES,0xa5a5a5a5u);
        barriers[i]=(VkBufferMemoryBarrier){.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=t[i].buffer,.size=VK_WHOLE_SIZE};
    }
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,0,NULL,2,barriers,0,NULL);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,compute);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    vkCmdDispatch(cb,2,2,1);
    for(unsigned i=0;i<2;i++){
        barriers[i].srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT;
        barriers[i].dstAccessMask=VK_ACCESS_HOST_READ_BIT;
    }
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,2,barriers,0,NULL);
    VK(vkEndCommandBuffer(cb));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;VK(vkCreateFence(d,&fi,NULL,&fence));
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
    VK(vkQueueSubmit(q,1,&si,fence));VK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(30000000000)));
    unsigned guards=0;
    for(unsigned i=0;i<2;i++){
        void *mapped;VK(vkMapMemory(d,t[i].memory,0,VK_WHOLE_SIZE,0,&mapped));
        if(!(mp->memoryTypes[t[i].memory_type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)){
            VkMappedMemoryRange mr={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=t[i].memory,.size=VK_WHOLE_SIZE};
            VK(vkInvalidateMappedMemoryRanges(d,1,&mr));
        }
        const unsigned char *p=mapped;
        for(int y=0;y<4;y++)for(int x=0;x<4;x++){
            const int a[4]={x+4*y,2*x-y,3*y+x,1+x-y},b[4]={2*x+4*y,x-y,2*y+x,1+2*x-y};
            for(int k=0;k<4;k++){float got=scalar(p,4*(4*y+x)+k,i==1);REQUIRE(isfinite(got)&&got==(float)(i?b[k]:a[k]));}
        }
        printf("TEX_ROW slot=%u format=%s bytes=",i,i?"rgba16f":"rgba32f");
        for(unsigned k=0;k<sizes[i];k++)printf("%02x",(unsigned)p[k]);
        printf("\n");
        for(unsigned k=sizes[i];k<ALLOCATION_BYTES;k++){REQUIRE(p[k]==0xa5u);guards++;}
        vkUnmapMemory(d,t[i].memory);
    }
    REQUIRE(guards==256);
    vkDestroyFence(d,fence,NULL);vkDestroyCommandPool(d,cp,NULL);
    vkDestroyPipeline(d,compute,NULL);vkDestroyShaderModule(d,module,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    for(unsigned i=0;i<2;i++){vkDestroyBufferView(d,t[i].view,NULL);vkDestroyBuffer(d,t[i].buffer,NULL);vkFreeMemory(d,t[i].memory,NULL);}
    printf("TEX_PASS dispatches=1 texels=32 scalar_values=128 guard_bytes=256\n");
    return 0;
}
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IOLBF,0);
    REQUIRE(argc==1 || (argc==2 && strcmp(argv[1],"--deny-write")==0));
    const int deny=argc==2;
    REQUIRE(!deny || QA_DECLARED_WRITE_CAPABILITY);
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="Authored formatless storage texel buffers",.apiVersion=VK_API_VERSION_1_3};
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
    printf("TEX_DEVICE name=%s api=%u.%u.%u queue=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),family);
    REQUIRE(props.apiVersion>=VK_API_VERSION_1_3 && props.limits.maxTexelBufferElements>=16);
    PFN_vkGetPhysicalDeviceFormatProperties2 query=(PFN_vkGetPhysicalDeviceFormatProperties2)vkGetInstanceProcAddr(inst,"vkGetPhysicalDeviceFormatProperties2");
    REQUIRE(query!=NULL);
    const VkFormat formats[2]={VK_FORMAT_R32G32B32A32_SFLOAT,VK_FORMAT_R16G16B16A16_SFLOAT};
    unsigned all_formatless=1;
    for(unsigned i=0;i<2;i++){
        VkFormatProperties3 fp3={.sType=VK_STRUCTURE_TYPE_FORMAT_PROPERTIES_3};
        VkFormatProperties2 fp2={.sType=VK_STRUCTURE_TYPE_FORMAT_PROPERTIES_2,.pNext=&fp3};
        query(phys,formats[i],&fp2);
        const unsigned storage=!!(fp3.bufferFeatures&VK_FORMAT_FEATURE_2_STORAGE_TEXEL_BUFFER_BIT);
        const unsigned formatless=!!(fp3.bufferFeatures&VK_FORMAT_FEATURE_2_STORAGE_WRITE_WITHOUT_FORMAT_BIT);
        printf("TEX_FORMAT slot=%u storage=%u write_without_format=%u\n",i,storage,formatless);
        REQUIRE(storage);
        all_formatless &= formatless;
    }
    VkPhysicalDeviceFeatures supported;vkGetPhysicalDeviceFeatures(phys,&supported);
    printf("TEX_FEATURES read_without_format=%u write_without_format=%u extended_formats=%u\n",supported.shaderStorageImageReadWithoutFormat,supported.shaderStorageImageWriteWithoutFormat,supported.shaderStorageImageExtendedFormats);
    /* Gate before device/pipeline creation. The explicit format-feature contract uses
       RGBA32F and RGBA16F, both storage formats without shader format.
       No read-without-format capability is required or enabled. */
    const unsigned eligible=all_formatless && supported.shaderStorageImageWriteWithoutFormat;
    printf("TEX_ELIGIBLE global_write=%u all_format_write=%u eligible=%u\n",
           supported.shaderStorageImageWriteWithoutFormat,all_formatless,eligible);
    /* All dispatched modules have independently verified concrete image
       formats. The unused declared capability still gets a conservative
       global feature gate. Per-format formatless eligibility is recorded,
       never used to admit an Unknown-format operation here. */
    printf("TEX_CAP_POLICY declared_write=%u actual_unknown_writes=0 global_write=%u\n",
           (unsigned)QA_DECLARED_WRITE_CAPABILITY,supported.shaderStorageImageWriteWithoutFormat);
    if(QA_DECLARED_WRITE_CAPABILITY && (deny || !supported.shaderStorageImageWriteWithoutFormat)){
        printf("TEX_POLICY_REJECT reason=%s dispatches=0 device_created=0\n",deny?"deliberate_feature_denial":"unsupported_write_without_format");
        vkDestroyInstance(inst,NULL);
        return 3;
    }
    VkPhysicalDeviceFeatures enabled={.shaderStorageImageExtendedFormats=supported.shaderStorageImageExtendedFormats,
        .shaderStorageImageWriteWithoutFormat=QA_DECLARED_WRITE_CAPABILITY?VK_TRUE:VK_FALSE};
    printf("TEX_ENABLE read_without_format=%u write_without_format=%u required_write=%u\n",
           enabled.shaderStorageImageReadWithoutFormat,enabled.shaderStorageImageWriteWithoutFormat,(unsigned)QA_DECLARED_WRITE_CAPABILITY);
    float priority=1;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(phys,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(phys,&mp);
    int rc=run_texel(d,q,family,&mp);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    return rc;
}
