/* Original synthetic two-pass Vulkan storage-image test, no game inputs. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "compute_spirv.h"
#ifdef QA_COMPLEX_FFT
#include "fft_expected.h"
#define CHANNELS 2
#define FORMAT32_NAME "rg32f"
#define FORMAT16_NAME "rg16f"
#define FORMAT32 VK_FORMAT_R32G32_SFLOAT
#define FORMAT16 VK_FORMAT_R16G16_SFLOAT
#else
#define CHANNELS 4
#define FORMAT32_NAME "rgba32f"
#define FORMAT16_NAME "rgba16f"
#define FORMAT32 VK_FORMAT_R32G32B32A32_SFLOAT
#define FORMAT16 VK_FORMAT_R16G16B16A16_SFLOAT
#endif

#ifdef QA_FFT_SAMPLE
#include "fft_sample_spirv.h"
#define IMAGE_USAGE (VK_IMAGE_USAGE_STORAGE_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT)
#ifdef QA_FFT_RASTER
#ifdef QA_FFT_BLEND
#define READBACK_SIZE 2304
#else
#define READBACK_SIZE 2048
#endif
#else
#define READBACK_SIZE 1280
#endif
#else
#define IMAGE_USAGE (VK_IMAGE_USAGE_STORAGE_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT)
#define READBACK_SIZE 768
#endif
#ifdef RAFT_ANDROID_JNI_LOG
#include <android/log.h>
#define printf(...) __android_log_print(ANDROID_LOG_INFO,"RaftQaCompute",__VA_ARGS__)
#define fprintf(stream,...) __android_log_print(ANDROID_LOG_ERROR,"RaftQaCompute",__VA_ARGS__)
#endif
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
#ifndef QA_COMPLEX_FFT
static void authored(int x,int y,float *v) {
    v[0]=x+4*y; v[1]=2*x-y; v[2]=3*y+x; v[3]=1+x-y;
}
static void transformed(int x,int y,float *v) {
    float a[4];authored((y+1)&3,3-x,a);
    v[0]=a[2]+1;v[1]=a[0]-a[1];v[2]=a[3]*2;v[3]=a[1]-2;
}
#endif
static int check(const unsigned char *p,int fp16,int stage,int control) {
    int bad=0;
    for(int y=0;y<4;y++)for(int x=0;x<4;x++) {
        float want[CHANNELS];
#ifdef QA_COMPLEX_FFT
        const float *reference=stage==0?fft_first[y*4+x]:fft_second[y*4+x];
        for(int k=0;k<CHANNELS;k++)want[k]=reference[k];
#else
        if(stage==0)authored(x,y,want);else transformed(x,y,want);
#endif
        if(control && x==2 && y==1)for(int k=0;k<CHANNELS;k++)want[k]=-99.f;
        int pixel_bad=0;
        for(int k=0;k<CHANNELS;k++){
            float value=scalar(p,(y*4+x)*CHANNELS+k,fp16);
            if(!isfinite(value)||value!=want[k])pixel_bad=1;
        }
        bad+=pixel_bad;
    }
    return bad;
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
#ifdef QA_FFT_SAMPLE
#include "fft_sample_stage.h"
#endif
#ifdef QA_FFT_RASTER
#include "fft_raster_stage.h"
#define REQUIRED_QUEUE (VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT)
#else
#define REQUIRED_QUEUE VK_QUEUE_COMPUTE_BIT
#endif
static int run_format(VkPhysicalDevice physical,VkDevice d,VkQueue q,uint32_t family,
                      const VkPhysicalDeviceMemoryProperties *mp,int fp16) {
    const char *name=fp16?FORMAT16_NAME:FORMAT32_NAME;
    VkFormat fmt=fp16?FORMAT16:FORMAT32;
#ifdef QA_COMPLEX_FFT
    VkPhysicalDeviceFeatures features;
    vkGetPhysicalDeviceFeatures(physical,&features);
    if(!features.shaderStorageImageExtendedFormats){
        printf("COMPUTE_FORMAT_UNSUPPORTED format=%s reason=extended_storage_formats\n",name);
        return fp16?0:1;
    }
#endif
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(physical,fmt,&fp);
    VkImageFormatProperties ip;
    VkResult cap=vkGetPhysicalDeviceImageFormatProperties(physical,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,
        IMAGE_USAGE,0,&ip);
    printf("COMPUTE_FORMAT_CAP format=%s storage=%u image_query=%d\n",name,
           !!(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT),(int)cap);
    if(!(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT)||cap==VK_ERROR_FORMAT_NOT_SUPPORTED){
        printf("COMPUTE_FORMAT_UNSUPPORTED format=%s\n",name);return fp16?0:1;
    }
    REQUIRE(cap==VK_SUCCESS && ip.maxExtent.width>=4 && ip.maxExtent.height>=4);
#ifdef QA_FFT_SAMPLE
    VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
    if((fp.optimalTilingFeatures&needed)!=needed){
        printf("COMPUTE_FORMAT_UNSUPPORTED format=%s reason=linear_sampling\n",name);return fp16?0:1;
    }
    printf("FFT_SAMPLE_CAP format=%s sampled=1 linear=1\n",name);
#endif
    Image a={0},b={0};
    REQUIRE(make_image(d,mp,fmt,&a)==0 && make_image(d,mp,fmt,&b)==0);
#ifdef QA_FFT_SAMPLE
    SampleStage sample={0};
    REQUIRE(make_sample_stage(d,mp,fmt,&b,fp16,&sample)==0);
#endif
#ifdef QA_FFT_RASTER
    RasterStage raster={0};
    REQUIRE(make_raster(physical,d,mp,&b,sample.sampler,&raster)==0);
#endif
    /* Slots aligned for both texel sizes. A, normal B, partial B. */
    VkBuffer buf; VkDeviceMemory mem;
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=READBACK_SIZE,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE};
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
    VkDescriptorImageInfo infos[2]={{.imageView=a.view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL},{.imageView=b.view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL}};
    VkWriteDescriptorSet writes[2]={0};
    for(uint32_t i=0;i<2;i++)writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=i,
        .descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.pImageInfo=&infos[i]};
    vkUpdateDescriptorSets(d,2,writes,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule m1,m2;VkPipeline p1,p2;
    REQUIRE(pipeline(d,layout,fp16?first16:first32,fp16?sizeof(first16):sizeof(first32),&m1,&p1)==0);
    REQUIRE(pipeline(d,layout,fp16?second16:second32,fp16?sizeof(second16):sizeof(second32),&m2,&p2)==0);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VkCommandBuffer cb;VK(vkAllocateCommandBuffers(d,&ca,&cb));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK(vkBeginCommandBuffer(cb,&begin));
    barrier(cb,a.image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_GENERAL,0,VK_ACCESS_SHADER_WRITE_BIT,
            VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,p1);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    vkCmdDispatch(cb,2,2,1);
    barrier(cb,a.image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    VkClearColorValue sentinel={.float32={-99,-99,-99,-99}};
    VkImageSubresourceRange range={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1};
    for(uint32_t i=0;i<2;i++){
#ifdef QA_FFT_SAMPLE
        barrier(cb,b.image,i?VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            i?VK_ACCESS_SHADER_READ_BIT:0,VK_ACCESS_TRANSFER_WRITE_BIT,
            i?(VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT
#ifdef QA_FFT_RASTER
               |VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT
#endif
              ):VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
#else
        barrier(cb,b.image,i?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            i?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_TRANSFER_WRITE_BIT,i?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
#endif
        vkCmdClearColorImage(cb,b.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&sentinel,1,&range);
        barrier(cb,b.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,p2);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
        vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&i);
        vkCmdDispatch(cb,2,2,1);
        barrier(cb,b.image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_WRITE_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        copy(cb,b.image,buf,256*(i+1));
#ifdef QA_FFT_SAMPLE
        record_sample(cb,&sample,b.image,buf,i);
#endif
#ifdef QA_FFT_RASTER
        record_raster(cb,&raster,b.image,buf,i);
#endif
    }
#ifdef QA_FFT_RASTER
    record_raster(cb,&raster,b.image,buf,2);
#ifdef QA_FFT_BLEND
    record_raster(cb,&raster,b.image,buf,3);
#endif
#endif
    barrier(cb,a.image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    copy(cb,a.image,buf,0);
    VkBufferMemoryBarrier bb={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=buf,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,1,&bb,0,NULL);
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
    int bad_a=check(p,fp16,0,0),bad_b=check(p+256,fp16,1,0);
    int bad_control=check(p+512,fp16,1,1),rejected=check(p+512,fp16,1,0);
    printf("COMPUTE_READBACK format=%s first_bad=%d second_bad=%d sentinel_bad=%d control_positive_mismatches=%d\n",
        name,bad_a,bad_b,bad_control,rejected);
#ifdef QA_FFT_SAMPLE
    int sample_normal=sample_bad(p+768,fp16,0),sample_control=sample_bad(p+1024,fp16,1);
    int sample_rejected=sample_bad(p+1024,fp16,0);
    printf("FFT_SAMPLE_READBACK format=%s normal_bad=%d sentinel_bad=%d propagated_mismatches=%d\n",
           name,sample_normal,sample_control,sample_rejected);
#endif
#ifdef QA_FFT_RASTER
    int raster_normal=raster_bad(p+1280,0),raster_control=raster_bad(p+1536,1);
    int raster_propagated=raster_bad(p+1536,0),raster_clear=raster_bad(p+1792,2);
    int raster_no_draw_rejected=raster_bad(p+1792,0);
#ifdef QA_FFT_BLEND
    int unblended_bad=raster_bad(p+2048,3),unblended_rejected=raster_bad(p+2048,1);
    printf("FFT_BLEND_DISABLED_CONTROL source=%s unblended_bad=%d rejected_as_blended=%d\n",name,unblended_bad,unblended_rejected);
#endif
    printf("FFT_RASTER_READBACK source=%s normal_bad=%d control_bad=%d propagated=%d no_draw_bad=%d no_draw_rejected=%d\n",
        name,raster_normal,raster_control,raster_propagated,raster_clear,raster_no_draw_rejected);
#endif
    /* Emit only initialized texel bytes; never compare padding. */
    for(unsigned stage=0;stage<3;stage++){
        printf("FMT_ROW format=%s stage=%u bytes=",name,stage);
        for(unsigned k=0;k<16u*CHANNELS*(fp16?2u:4u);k++)
            printf("%02x",(unsigned)p[256u*stage+k]);
        printf("\n");
    }
    vkUnmapMemory(d,mem);vkDestroyFence(d,fence,NULL);vkDestroyCommandPool(d,cp,NULL);
    vkDestroyPipeline(d,p2,NULL);vkDestroyPipeline(d,p1,NULL);vkDestroyShaderModule(d,m2,NULL);vkDestroyShaderModule(d,m1,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
 #ifdef QA_FFT_RASTER
    destroy_raster(d,&raster);
#endif
#ifdef QA_FFT_SAMPLE
    destroy_sample(d,&sample);
#endif
    vkDestroyImageView(d,b.view,NULL);vkDestroyImage(d,b.image,NULL);vkFreeMemory(d,b.memory,NULL);
    vkDestroyImageView(d,a.view,NULL);vkDestroyImage(d,a.image,NULL);vkFreeMemory(d,a.memory,NULL);
    vkDestroyBuffer(d,buf,NULL);vkFreeMemory(d,mem,NULL);
    REQUIRE(!bad_a && !bad_b && !bad_control && rejected==1);
#ifdef QA_FFT_SAMPLE
    REQUIRE(!sample_normal && !sample_control && sample_rejected==4);
    printf("FFT_SAMPLE_PASS format=%s normal_pixels=16 control_pixels=16 propagated_sentinel=4\n",name);
#endif
#ifdef QA_FFT_RASTER
#ifdef QA_FFT_BLEND
    REQUIRE(!raster_normal&&!raster_control&&raster_propagated==4&&!raster_clear&&raster_no_draw_rejected==12);
    REQUIRE(!unblended_bad&&unblended_rejected==12);
    printf("FFT_BLEND_PASS source=%s attachment=rgba32f blended_pixels=16 control_pixels=16 no_draw_rejected=12 blend_disabled_rejected=12 propagated_sentinel=4\n",name);
#else
    REQUIRE(!raster_normal&&!raster_control&&raster_propagated==4&&!raster_clear&&raster_no_draw_rejected==16);
    printf("FFT_RASTER_PASS source=%s attachment=rgba32f drawn_pixels=16 control_pixels=16 no_draw_pixels=16 propagated_sentinel=4\n",name);
#endif
#endif
    printf("COMPUTE_FORMAT_PASS format=%s first_pixels=16 second_pixels=16 control_pixels=16 sentinel=1\n",name);return 0;
}
#ifdef RAFT_ANDROID_JNI_LOG
int raft_vulkan_probe_main(void) {
#else
int main(void) {
    setvbuf(stdout,NULL,_IOLBF,0);
#endif
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="Synthetic compute",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ii={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};
    VkInstance inst;VK(vkCreateInstance(&ii,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n);
    VkPhysicalDevice *devices=calloc(n,sizeof(*devices));REQUIRE(devices);
    VK(vkEnumeratePhysicalDevices(inst,&n,devices));VkPhysicalDevice phys=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n && !phys;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);if(!count)continue;
        VkQueueFamilyProperties *props=calloc(count,sizeof(*props));REQUIRE(props);
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,props);
        for(uint32_t j=0;j<count;j++)if(props[j].queueCount&&((props[j].queueFlags&REQUIRED_QUEUE)==REQUIRED_QUEUE)){phys=devices[i];family=j;break;}
        free(props);
    }
    free(devices);REQUIRE(phys);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(phys,&props);
    printf("COMPUTE_DEVICE name=%s api=%u.%u.%u queue=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),family);
    VkPhysicalDeviceFeatures supported;vkGetPhysicalDeviceFeatures(phys,&supported);
    VkPhysicalDeviceFeatures enabled={.shaderStorageImageExtendedFormats=supported.shaderStorageImageExtendedFormats};
    float priority=1;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(phys,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(phys,&mp);
    int rc=run_format(phys,d,q,family,&mp,0);
    if(!rc)rc=run_format(phys,d,q,family,&mp,1);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    if(!rc)printf("COMPUTE_PROBE_COMPLETE mandatory_%s=true optional_%s_reported=true\n",FORMAT32_NAME,FORMAT16_NAME);
    return rc;
}
