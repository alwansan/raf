/* Authored FFT512 periodic surface sampling and foam signal. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "fft512_surface_spirv.h"
#define VK(call) do {VkResult r=(call);if(r!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)r);return 1;}}while(0)
#define REQUIRE(t) do{if(!(t)){fprintf(stderr,"Failed: %s\n",#t);return 1;}}while(0)
typedef struct {VkBuffer buffer;VkDeviceMemory memory;void *mapped;int coherent;} Buffer;
static int make_buffer(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkDeviceSize size, VkBufferUsageFlags usage,Buffer *b){
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=size,.usage=usage,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK(vkCreateBuffer(d,&bi,NULL,&b->buffer));
    VkMemoryRequirements mr;vkGetBufferMemoryRequirements(d,b->buffer,&mr);
    uint32_t type=UINT32_MAX;
    for(uint32_t i=0;i<mp->memoryTypeCount;i++){
        VkMemoryPropertyFlags f=mp->memoryTypes[i].propertyFlags;
        if((mr.memoryTypeBits&(1u<<i))&&(f&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){
            if(type==UINT32_MAX)type=i;
            if(f&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT){type=i;break;}
        }
    }
    REQUIRE(type!=UINT32_MAX);
    b->coherent=!!(mp->memoryTypes[type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=type};
    VK(vkAllocateMemory(d,&ai,NULL,&b->memory));VK(vkBindBufferMemory(d,b->buffer,b->memory,0));
    VK(vkMapMemory(d,b->memory,0,VK_WHOLE_SIZE,0,&b->mapped));return 0;
}
static int sync_host(VkDevice d,Buffer *b,int invalidate){
    if(!b->coherent){
        VkMappedMemoryRange range={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=b->memory,.offset=0,.size=VK_WHOLE_SIZE};
        if(invalidate){VK(vkInvalidateMappedMemoryRanges(d,1,&range));}
        else{VK(vkFlushMappedMemoryRanges(d,1,&range));}
    }
    return 0;
}
static void free_buffer(VkDevice d,Buffer *b){vkUnmapMemory(d,b->memory);vkDestroyBuffer(d,b->buffer,NULL);vkFreeMemory(d,b->memory,NULL);}
static void barrier(VkCommandBuffer cb,VkBuffer b,VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to){
    VkBufferMemoryBarrier mb={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=b,.offset=0,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,1,&mb,0,NULL);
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
typedef struct { VkImage image; VkDeviceMemory memory; VkImageView view; } Image;
static uint32_t mt(const VkPhysicalDeviceMemoryProperties *mp,uint32_t mask,VkMemoryPropertyFlags flags) {
    for(uint32_t i=0;i<mp->memoryTypeCount;i++)
        if((mask&(1u<<i)) && (mp->memoryTypes[i].propertyFlags&flags)==flags) return i;
    return UINT32_MAX;
}
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={512,512,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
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
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}


static int begin_cb(VkDevice d,VkCommandPool cp,VkCommandBuffer *cb){
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VK(vkAllocateCommandBuffers(d,&ca,cb));
    VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK(vkBeginCommandBuffer(*cb,&bi));return 0;
}
static int finish_cb(VkDevice d,VkQueue q,VkCommandPool cp,VkCommandBuffer cb){
    VK(vkEndCommandBuffer(cb));
    VkFence f;VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VK(vkCreateFence(d,&fi,NULL,&f));
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
    VK(vkQueueSubmit(q,1,&si,f));VK(vkWaitForFences(d,1,&f,VK_TRUE,UINT64_C(20000000000)));
    vkDestroyFence(d,f,NULL);vkFreeCommandBuffers(d,cp,1,&cb);return 0;
}



enum {N=512,PIXELS=N*N,WORDS=4*PIXELS+4};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_STORAGE_BIT|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;
typedef struct {double x,y;} Complex;
typedef struct {unsigned kx,ky;double re,im;} Impulse;
static const Impulse spectrum[]={{0,0,6,2},{3,7,1.125,-0.625},{17,7,-0.5,0.875},{509,505,0.75,0.25},{13,251,-0.375,-0.875},{257,129,0.625,-0.25}};
static Complex phase_lut[N];
static void init_oracle(void){
    for(unsigned i=0;i<N;i++){double t=6.283185307179586476925286766559*(double)i/N;phase_lut[i]=(Complex){cos(t),sin(t)};}
}
/* Independent sparse direct DFT: no bit reversal or butterfly stages. */
static Complex reference(unsigned x,unsigned y,int frame,int negative,int row){
    Complex out={0,0};
    for(unsigned i=0;i<sizeof(spectrum)/sizeof(spectrum[0]);i++){
        Impulse a=spectrum[i];if(row&&a.ky!=y)continue;
        double re=a.re,im=a.im;
        if(frame){if(i==0){re+=5;im-=3;}else{re=-a.im;im=a.re;}}
        unsigned k=(a.kx*x+(row?0:a.ky*y))&(N-1);
        Complex w=phase_lut[k];if(negative)w.y=-w.y;
        out.x+=re*w.x-im*w.y;out.y+=re*w.y+im*w.x;
    }
    return out;
}
static double heights[PIXELS];
static void init_heights(void){
    for(int y=0;y<N;y++)for(int x=0;x<N;x++)heights[y*N+x]=reference((unsigned)x,(unsigned)y,1,0,0).x;
}
static int address(int x,int clamp){
    return clamp?(x<0?0:x>=N?N-1:x):((x%N)+N)%N;
}
static double height_at(int x,int y,int clamp){return heights[address(y,clamp)*N+address(x,clamp)];}
static double filtered(int x,int y,int mode){
    int clamp=mode==1;
    if(mode==2)return height_at(x,y,0);
    /* Independent bilinear reference. UV is (xy + 0.75,0.875)/512. */
    return (height_at(x,y,clamp)*0.75+height_at(x+1,y,clamp)*0.25)*0.625+
           (height_at(x,y+1,clamp)*0.75+height_at(x+1,y+1,clamp)*0.25)*0.375;
}
static void surface_reference(int x,int y,int mode,double out[4]){
    double h=filtered(x,y,mode),l=filtered(x-1,y,mode),r=filtered(x+1,y,mode),
           b=filtered(x,y-1,mode),t=filtered(x,y+1,mode);
    double dx=(r-l)*0.5,dy=(t-b)*0.5,n=sqrt(1.0+dx*dx+dy*dy);
    if(mode==3){double tmp=dx;dx=dy;dy=tmp;}
    out[0]=h;out[1]=-dx/n;out[2]=-dy/n;out[3]=fmin(1.0,fabs(l+r+b+t-4*h)*0.25);
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=N&&ip.maxExtent.height>=N&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("FFTS_CAP format=%s query=%d admitted=%d\n",name,(int)r,ok);return ok;
}
typedef struct {
    VkDescriptorSetLayout transform_ds,sample_ds;
    VkPipelineLayout transform_layout,sample_layout;
    VkShaderModule transform_mod,sample_mod;
    VkPipeline transform,sample;
    VkDescriptorPool pool;VkDescriptorSet sets[5];
    VkSampler samplers[3];
} Stages;
static int stages_create(VkDevice d,Stages *s,const uint32_t *code,size_t size,const Image images[2],const Buffer *out){
    VkDescriptorSetLayoutBinding tb[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=tb};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->transform_ds));
    VkDescriptorSetLayoutBinding sb[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    di.bindingCount=2;di.pBindings=sb;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->sample_ds));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=12};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&s->transform_ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->transform_layout));
    li.pSetLayouts=&s->sample_ds;pr.size=4;
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->sample_layout));
    REQUIRE(pipeline(d,s->transform_layout,code,size,&s->transform_mod,&s->transform)==0);
    REQUIRE(pipeline(d,s->sample_layout,sample_spv,sizeof(sample_spv),&s->sample_mod,&s->sample)==0);
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,4},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,3},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,3}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=5,.poolSizeCount=3,.pPoolSizes=sizes};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetLayout layouts[]={s->transform_ds,s->transform_ds,s->sample_ds,s->sample_ds,s->sample_ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=s->pool,.descriptorSetCount=5,.pSetLayouts=layouts};
    VK(vkAllocateDescriptorSets(d,&da,s->sets));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    for(int k=0;k<3;k++){
        sc.magFilter=sc.minFilter=k==2?VK_FILTER_NEAREST:VK_FILTER_LINEAR;
        sc.addressModeU=sc.addressModeV=sc.addressModeW=k==1?VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE:VK_SAMPLER_ADDRESS_MODE_REPEAT;
        VK(vkCreateSampler(d,&sc,NULL,&s->samplers[k]));
    }
    for(int k=0;k<2;k++){
        VkDescriptorImageInfo ii[]={{.imageView=images[1-k].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL},{.imageView=images[k].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL}};
        VkWriteDescriptorSet wr[2]={0};
        for(uint32_t j=0;j<2;j++)wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[k],.dstBinding=j,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.pImageInfo=&ii[j]};
        vkUpdateDescriptorSets(d,2,wr,0,NULL);
    }
    for(int k=0;k<3;k++){
        VkDescriptorImageInfo ii={.sampler=s->samplers[k],.imageView=images[1].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        VkDescriptorBufferInfo bi={.buffer=out->buffer,.range=(VkDeviceSize)WORDS*sizeof(uint32_t)};
        VkWriteDescriptorSet wr[]={
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[2+k],.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii},
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[2+k],.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi}};
        vkUpdateDescriptorSets(d,2,wr,0,NULL);
    }
    return 0;
}
static void stages_free(VkDevice d,Stages *s){
    vkDestroyPipeline(d,s->transform,NULL);vkDestroyPipeline(d,s->sample,NULL);
    vkDestroyShaderModule(d,s->transform_mod,NULL);vkDestroyShaderModule(d,s->sample_mod,NULL);
    vkDestroyPipelineLayout(d,s->transform_layout,NULL);vkDestroyPipelineLayout(d,s->sample_layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->transform_ds,NULL);vkDestroyDescriptorSetLayout(d,s->sample_ds,NULL);for(int k=0;k<3;k++)vkDestroySampler(d,s->samplers[k],NULL);
}
static void transforms(VkCommandBuffer cb,const Stages *s,const Image im[2],int mode){
    VkImageLayout old=mode==0?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
    VkPipelineStageFlags oldstage=mode==0?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT;
    VkAccessFlags oldaccess=mode==0?0:VK_ACCESS_SHADER_READ_BIT;
    VkClearColorValue clear={.float32={-17,19,0,0}};
    VkImageSubresourceRange sub={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1};
    for(int k=0;k<2;k++){
        image_barrier(cb,im[k].image,old,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,oldaccess,VK_ACCESS_TRANSFER_WRITE_BIT,oldstage,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdClearColorImage(cb,im[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&clear,1,&sub);
        image_barrier(cb,im[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->transform);
    uint32_t push[]={0,1,0};vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->transform_layout,0,1,&s->sets[0],0,NULL);
    vkCmdPushConstants(cb,s->transform_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);vkCmdDispatch(cb,N,1,1);
    image_barrier(cb,im[0].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    image_barrier(cb,im[1].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_SHADER_READ_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    push[0]=1;vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->transform_layout,0,1,&s->sets[1],0,NULL);
    vkCmdPushConstants(cb,s->transform_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);vkCmdDispatch(cb,N,1,1);
    for(int k=0;k<2;k++)image_barrier(cb,im[k].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
        VK_ACCESS_SHADER_WRITE_BIT|VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
        VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
}
static double difference(const float got[4],const double want[4]){
    double e=0;for(int k=0;k<4;k++)e=fmax(e,fabs((double)got[k]-want[k]));return e;
}
static int observe(VkDevice d,VkQueue q,VkCommandPool cp,const Stages *s,const Image im[2],Buffer *out,const char *fmt,const char *name,int mode,double tolerance,uint32_t *baseline){
    uint32_t *words=out->mapped;
    for(unsigned i=0;i<WORDS;i++)words[i]=0xdead0000u+i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    if(mode==0)transforms(cb,s,im,0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->sample);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->sample_layout,0,1,&s->sets[2+(mode==1?1:mode==2?2:0)],0,NULL);
    uint32_t swap=mode==3;vkCmdPushConstants(cb,s->sample_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&swap);
    vkCmdDispatch(cb,N/8,N/8,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,out,1)==0);
    unsigned bad=0,guards=0,separated=0,detected=0,seam=0,interior=0,restoration_bad=0;
    double max_error=0;
    for(int y=0;y<N;y++)for(int x=0;x<N;x++){
        unsigned i=(unsigned)(y*N+x);float got[4];memcpy(got,words+4*i,sizeof(got));
        for(int k=0;k<4;k++)REQUIRE(isfinite(got[k]));
        double want[4],intended[4];surface_reference(x,y,mode,want);surface_reference(x,y,0,intended);
        double e=difference(got,want);bad+=e>tolerance;max_error=fmax(max_error,e);
        double gap=0;for(int k=0;k<4;k++)gap=fmax(gap,fabs(want[k]-intended[k]));
        if(gap>0.1){
            separated++;detected+=difference(got,intended)>0.05;
            if(x==0||x>=N-2||y==0||y>=N-2)seam++;else interior++;
        }
        if(mode==4)restoration_bad+=memcmp(words+4*i,baseline+4*i,4*sizeof(uint32_t))!=0;
    }
    if(mode==0)memcpy(baseline,words,4u*PIXELS*sizeof(uint32_t));
    for(unsigned i=4*PIXELS;i<WORDS;i++)guards+=words[i]!=0xdead0000u+i;
    const unsigned sep_expected[]={0,2459,261672,180576,0},seam_expected[]={0,2459,3061,1997,0};
    printf("FFTS_CASE format=%s name=%s pixels=%d expected_bad=%u separated=%u detected=%u seam=%u interior=%u guard_bad=%u restoration_bad=%u max_micro=%u producer_groups=%d\n",
           fmt,name,PIXELS,bad,separated,detected,seam,interior,guards,restoration_bad,(unsigned)ceil(max_error*1000000.0),mode==0?2*N:0);
    REQUIRE(bad==0&&separated==sep_expected[mode]&&detected==separated&&seam==seam_expected[mode]&&seam+interior==separated&&guards==0&&restoration_bad==0&&max_error<=tolerance);
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,const char *name,const uint32_t *code,size_t size){
    Image im[2]={0};Buffer out={0};
    REQUIRE(make_image_usage(d,mp,fmt,usage,&im[0])==0);REQUIRE(make_image_usage(d,mp,fmt,usage,&im[1])==0);
    REQUIRE(make_buffer(d,mp,(VkDeviceSize)WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    Stages s={0};REQUIRE(stages_create(d,&s,code,size,im,&out)==0);
    const char *cases[]={"repeat_linear","clamp_linear","repeat_nearest","swapped_slopes","restored"};
    double tolerance=fmt==VK_FORMAT_R16G16_SFLOAT||fmt==VK_FORMAT_R16G16B16A16_SFLOAT?0.04:0.0005;
    uint32_t *baseline=malloc(4u*PIXELS*sizeof(uint32_t));REQUIRE(baseline!=NULL);
    for(int k=0;k<5;k++)REQUIRE(observe(d,q,cp,&s,im,&out,name,cases[k],k,tolerance,baseline)==0);
    free(baseline);
    stages_free(d,&s);free_buffer(d,&out);
    for(int k=0;k<2;k++){vkDestroyImageView(d,im[k].view,NULL);vkDestroyImage(d,im[k].image,NULL);vkFreeMemory(d,im[k].memory,NULL);}
    printf("FFTS_FORMAT_PASS format=%s cases=5 pixels=%d filtered_taps=%d restored_pixels=%d\n",name,5*PIXELS,25*PIXELS,PIXELS);return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored FFT512 periodic surface",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties qp[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,qp);
        for(uint32_t j=0;j<count;j++)if(qp[j].queueCount&&(qp[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    VkPhysicalDeviceFeatures features;vkGetPhysicalDeviceFeatures(physical,&features);
    printf("FFTS_BACKEND device=%s api=%u.%u.%u max_invocations=%u max_shared=%u extended=%d\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations,props.limits.maxComputeSharedMemorySize,!!features.shaderStorageImageExtendedFormats);
    REQUIRE(features.shaderStorageImageExtendedFormats&&props.limits.maxComputeWorkGroupInvocations>=64&&props.limits.maxComputeWorkGroupSize[0]>=64&&props.limits.maxComputeWorkGroupSize[1]>=8&&props.limits.maxComputeWorkGroupCount[0]>=N&&props.limits.maxComputeWorkGroupCount[1]>=N/8&&props.limits.maxComputeSharedMemorySize>=N*8&&props.limits.maxStorageBufferRange>=WORDS*sizeof(uint32_t));
    const VkFormat formats[]={VK_FORMAT_R16G16_SFLOAT,VK_FORMAT_R32G32_SFLOAT,VK_FORMAT_R16G16B16A16_SFLOAT,VK_FORMAT_R32G32B32A32_SFLOAT};
    const char *names[]={"rg16f","rg32f","rgba16f","rgba32f"};
    const uint32_t *codes[]={fft_rg16f_spv,fft_rg32f_spv,fft_rgba16f_spv,fft_rgba32f_spv};
    const size_t sizes[]={sizeof(fft_rg16f_spv),sizeof(fft_rg32f_spv),sizeof(fft_rgba16f_spv),sizeof(fft_rgba32f_spv)};
    for(int i=0;i<4;i++)REQUIRE(admit(physical,formats[i],names[i]));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures enabled={.shaderStorageImageExtendedFormats=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    init_oracle();init_heights();
    for(int i=0;i<4;i++)REQUIRE(run(d,q,cp,&mp,formats[i],names[i],codes[i],sizes[i])==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("FFTS_PASS formats=4 cases=20 size=512x512 pixels=5242880 filtered_taps=26214400 restored_pixels=1048576 producer_reused=true");return 0;
}
