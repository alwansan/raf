/* Authored bloom producer to actual UNORM/sRGB color attachment. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_bloom_output_spirv.h"
#define VK(call) do {VkResult vk_call_status_=(call);if(vk_call_status_!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)vk_call_status_);return 1;}}while(0)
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t w,uint32_t h,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={w,h,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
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



enum {N=8,PIXELS=64,READ_BYTES=4*PIXELS+16};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_STORAGE_BIT|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;
typedef struct {double c[4];} Color;
typedef struct {Color source[64],prefilter[16],coarse[4],composite[64];} Reference;
static Color source_at(int x,int y){
    return (Color){{((3*x+5*y)%8)*0.5,((x+2*y)%8)*0.375,((5*x+y)%8)*0.25,((x+y)%4)*0.25}};
}
static double threshold(double v){return fmax(0.0,v-1.0);}
static int clamp_index(int i,int n){return i<0?0:i>=n?n-1:i;}
static double lookup(const Color *a,int n,int x,int y,int k){return a[clamp_index(y,n)*n+clamp_index(x,n)].c[k];}
static double linear(const Color *a,int n,int x,int y,int k){
    double u=(x+0.5)*n/N-0.5,v=(y+0.5)*n/N-0.5;
    int i=(int)floor(u),j=(int)floor(v);double f=u-i,g=v-j;
    return (lookup(a,n,i,j,k)*(1-f)+lookup(a,n,i+1,j,k)*f)*(1-g)+
           (lookup(a,n,i,j+1,k)*(1-f)+lookup(a,n,i+1,j+1,k)*f)*g;
}
/* Independent direct CPU construction, not a GPU intermediate readback oracle. */
static void reference(int mode,Reference *r){
    memset(r,0,sizeof(*r));
    for(int y=0;y<N;y++)for(int x=0;x<N;x++)r->source[y*N+x]=source_at(x,y);
    for(int y=0;y<4;y++)for(int x=0;x<4;x++)for(int k=0;k<3;k++){
        double sum=0;
        for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){
            double v=r->source[(2*y+dy)*N+2*x+dx].c[k];
            if(mode==2)v=fmin(1.0,v);
            sum+=mode==1?v:threshold(v);
        }
        r->prefilter[y*4+x].c[k]=mode==1?threshold(sum*0.25):sum*0.25;
    }
    for(int y=0;y<2;y++)for(int x=0;x<2;x++)for(int k=0;k<3;k++){
        double sum=0;
        for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++)sum+=r->prefilter[(2*y+dy)*4+2*x+dx].c[k];
        r->coarse[y*2+x].c[k]=sum*0.25;
    }
    for(int y=0;y<N;y++)for(int x=0;x<N;x++){
        int i=y*N+x;r->composite[i]=r->source[i];
        if(mode!=4)for(int k=0;k<3;k++){
            r->composite[i].c[k]+=0.5*linear(r->prefilter,4,x,y,k)+
                0.25*linear(mode==3?r->prefilter:r->coarse,mode==3?4:2,x,y,k);
        }
    }
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|
        VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=N&&ip.maxExtent.height>=N&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VBO_CAP format=%s query=%d admitted=%d linear=1\n",name,(int)r,ok);return ok;
}
typedef struct {
    VkDescriptorSetLayout stage_ds,sample_ds;
    VkPipelineLayout stage_layout,sample_layout;
    VkShaderModule stage_mod;
    VkPipeline stage;
    VkDescriptorPool pool;VkDescriptorSet sets[4];VkSampler sampler;
} Stages;
static int stages_create(VkDevice d,Stages *s,const uint32_t *code,size_t size,const Image images[3]){
    VkDescriptorSetLayoutBinding tb[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=tb};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->stage_ds));
    VkDescriptorSetLayoutBinding sb[3]={0};
    for(uint32_t k=0;k<3;k++)sb[k]=(VkDescriptorSetLayoutBinding){.binding=k,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    di.bindingCount=3;di.pBindings=sb;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->sample_ds));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=8};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&s->stage_ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->stage_layout));
    li.pSetLayouts=&s->sample_ds;pr.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT;
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->sample_layout));
    REQUIRE(pipeline(d,s->stage_layout,code,size,&s->stage_mod,&s->stage)==0);
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,6},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,3}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=4,.poolSizeCount=2,.pPoolSizes=sizes};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetLayout layouts[]={s->stage_ds,s->stage_ds,s->stage_ds,s->sample_ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=s->pool,.descriptorSetCount=4,.pSetLayouts=layouts};
    VK(vkAllocateDescriptorSets(d,&da,s->sets));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_LINEAR,.minFilter=VK_FILTER_LINEAR,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
        .addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0};
    VK(vkCreateSampler(d,&sc,NULL,&s->sampler));
    for(int k=0;k<3;k++){
        int src=k==0?2:k-1;
        VkDescriptorImageInfo ii[]={{.imageView=images[src].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL},{.imageView=images[k].view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL}};
        VkWriteDescriptorSet wr[2]={0};
        for(uint32_t j=0;j<2;j++)wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[k],.dstBinding=j,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.pImageInfo=&ii[j]};
        vkUpdateDescriptorSets(d,2,wr,0,NULL);
    }
    VkDescriptorImageInfo ii[3];VkWriteDescriptorSet wr[3]={0};
    for(uint32_t k=0;k<3;k++){
        ii[k]=(VkDescriptorImageInfo){.sampler=s->sampler,.imageView=images[k].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        wr[k]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[3],.dstBinding=k,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[k]};
    }
    vkUpdateDescriptorSets(d,3,wr,0,NULL);
    return 0;
}
static void stages_free(VkDevice d,Stages *s){
    vkDestroyPipeline(d,s->stage,NULL);vkDestroyShaderModule(d,s->stage_mod,NULL);
    vkDestroyPipelineLayout(d,s->stage_layout,NULL);vkDestroyPipelineLayout(d,s->sample_layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->stage_ds,NULL);vkDestroyDescriptorSetLayout(d,s->sample_ds,NULL);vkDestroySampler(d,s->sampler,NULL);
}
static void produce(VkCommandBuffer cb,const Stages *s,const Image im[3],int mode){
    VkImageLayout old=VK_IMAGE_LAYOUT_UNDEFINED;
    VkPipelineStageFlags oldstage=VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT;
    VkAccessFlags oldaccess=0;
    VkClearColorValue clear={.float32={-17,-17,-17,-17}};
    VkImageSubresourceRange sub={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1};
    for(int k=0;k<3;k++){
        image_barrier(cb,im[k].image,old,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,oldaccess,VK_ACCESS_TRANSFER_WRITE_BIT,oldstage,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdClearColorImage(cb,im[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&clear,1,&sub);
        image_barrier(cb,im[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->stage);
    for(uint32_t k=0;k<3;k++){
        uint32_t push[]={k,(uint32_t)mode};
        if(k==2)image_barrier(cb,im[2].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_GENERAL,
            VK_ACCESS_SHADER_READ_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->stage_layout,0,1,&s->sets[k],0,NULL);
        vkCmdPushConstants(cb,s->stage_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);
        vkCmdDispatch(cb,k==0?2:1,k==0?2:1,1);
        if(k<2)image_barrier(cb,im[k].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_GENERAL,
            VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    for(int k=0;k<3;k++)image_barrier(cb,im[k].image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
        VK_ACCESS_SHADER_WRITE_BIT|VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
        VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
}
typedef struct {
    Image out;
    VkRenderPass pass;
    VkFramebuffer framebuffer;
    VkShaderModule vertex,fragment;
    VkPipeline pipeline;
} Raster;
static const VkImageUsageFlags raster_usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static int make_raster(VkPhysicalDevice physical,VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,const Stages *s,VkFormat fmt,Raster *r,const char *src,const char *dst){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(physical,fmt,&fp);
    REQUIRE((fp.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT));
    VkImageFormatProperties ip;VK(vkGetPhysicalDeviceImageFormatProperties(physical,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,raster_usage,0,&ip));
    REQUIRE(ip.maxExtent.width>=N&&ip.maxExtent.height>=N&&(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT));
    REQUIRE(make_image_usage(d,mp,fmt,raster_usage,N,N,&r->out)==0);
    printf("VBO_TARGET source=%s target=%s color_attachment=1 transfer_src=1\n",src,dst);
    VkAttachmentDescription att={
        .format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&att,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&r->pass));
    VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=r->pass,
        .attachmentCount=1,.pAttachments=&r->out.view,.width=N,.height=N,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&r->framebuffer));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(output_vert_spv),.pCode=output_vert_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&r->vertex));
    mi.codeSize=sizeof(output_frag_spv);mi.pCode=output_frag_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&r->fragment));
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,
         .module=r->vertex,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,
         .module=r->fragment,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.width=N,.height=N,.maxDepth=1};
    VkRect2D scissor={.extent={N,N}};
    VkPipelineViewportStateCreateInfo vs={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
        .viewportCount=1,.pViewports=&viewport,.scissorCount=1,.pScissors=&scissor};
    VkPipelineRasterizationStateCreateInfo rs={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
        .polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,
        .frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
        .rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend={.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|
        VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT};

    blend.blendEnable=VK_FALSE;
    VkPipelineColorBlendStateCreateInfo bs={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&blend};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,
        .pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,
        .pColorBlendState=&bs,.layout=s->sample_layout,.renderPass=r->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&r->pipeline));

    return 0;
}


static void destroy_raster(VkDevice d,Raster *r){
    vkDestroyPipeline(d,r->pipeline,NULL);vkDestroyShaderModule(d,r->fragment,NULL);vkDestroyShaderModule(d,r->vertex,NULL);
    vkDestroyFramebuffer(d,r->framebuffer,NULL);vkDestroyRenderPass(d,r->pass,NULL);
    vkDestroyImageView(d,r->out.view,NULL);vkDestroyImage(d,r->out.image,NULL);vkFreeMemory(d,r->out.memory,NULL);
}
static double gamma_encode(double x){return x<=0.0031308?12.92*x:1.055*pow(x,1.0/2.4)-0.055;}
static int quantize(double x){return (int)floor(fmax(0.0,fmin(1.0,x))*255.0+0.5);}
static void output_reference(const Reference *ref,int i,int mode,int srgb,int want[4]){
    for(int k=0;k<3;k++){
        double h=mode==3?ref->source[i].c[k]:ref->composite[i].c[k];
        if(mode==2)h=fmin(h,1.0);
        double e=h*(mode==5?1.0:1.5),t=1.0-1.0/(1.0+e);
        double g=mode==1?(srgb?gamma_encode(gamma_encode(t)):t):gamma_encode(t);
        want[k]=quantize(g);
    }
    double a=ref->source[i].c[3];want[3]=quantize(mode==4?gamma_encode(a):a);
}
static int render(VkDevice d,VkQueue q,VkCommandPool cp,const Stages *s,Raster *r,Buffer *read,const Reference *ref,
                  const char *src,const char *dst,const char *name,int srgb,int mode,uint8_t baseline[256]){
    memset(read->mapped,0xa5,READ_BYTES);REQUIRE(sync_host(d,read,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    image_barrier(cb,r->out.image,mode==0?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
        mode==0?0:VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
        mode==0?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
    VkClearValue clear={.color={.float32={0,1,1,1}}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=r->pass,.framebuffer=r->framebuffer,.renderArea={.extent={N,N}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,r->pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->sample_layout,0,1,&s->sets[3],0,NULL);
    uint32_t push[]={(uint32_t)mode,(uint32_t)srgb};
    vkCmdPushConstants(cb,s->sample_layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(push),push);
    vkCmdDraw(cb,3,1,0,0);vkCmdEndRenderPass(cb);
    image_barrier(cb,r->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
        VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,read->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={N,N,1}};
    vkCmdCopyImageToBuffer(cb,r->out.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read->buffer,1,&copy);
    barrier(cb,read->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,read,1)==0);
    const uint8_t *p=read->mapped;int bad=0,stable=0,detected=0,alpha_bad=0,alpha_changed=0,guards=0,restore_bad=0,max_error=0;
    for(int i=0;i<PIXELS;i++){
        int want[4],base[4];output_reference(ref,i,mode,srgb,want);output_reference(ref,i,0,srgb,base);
        int error=0,sep=0,hit=0;
        for(int k=0;k<4;k++){
            int e=abs((int)p[i*4+k]-want[k]);error|=e>2;if(e>max_error)max_error=e;
            sep|=abs(want[k]-base[k])>4;hit|=abs((int)p[i*4+k]-base[k])>2;
        }
        bad+=error;stable+=sep;detected+=sep&&hit;
        alpha_bad+=abs((int)p[i*4+3]-want[3])>1;
        alpha_changed+=abs((int)p[i*4+3]-base[3])>2;
        if(mode==6)restore_bad+=memcmp(p+i*4,baseline+i*4,4)!=0;
    }
    if(mode==0)memcpy(baseline,p,4*PIXELS);
    for(int i=4*PIXELS;i<READ_BYTES;i++)guards+=p[i]!=0xa5;
    const int expected[]={0,64,61,63,48,64,0};
    printf("VBO_CASE source=%s target=%s name=%s pixels=64 expected_bad=%d separated=%d detected=%d alpha_bad=%d alpha_changed=%d guard_bad=%d restoration_bad=%d max_error=%d\n",
        src,dst,name,bad,stable,detected,alpha_bad,alpha_changed,guards,restore_bad,max_error);
    REQUIRE(bad==0&&stable==expected[mode]&&detected==stable&&alpha_bad==0&&alpha_changed==(mode==4?48:0)&&guards==0&&restore_bad==0&&max_error<=2);
    return 0;
}
static int run(VkPhysicalDevice physical,VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,const char *name,const uint32_t *code,size_t size){
    Image im[3]={0};Buffer read={0};
    for(int k=0;k<3;k++)REQUIRE(make_image_usage(d,mp,fmt,usage,N>>k,N>>k,&im[k])==0);
    REQUIRE(make_buffer(d,mp,READ_BYTES,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&read)==0);
    Stages s={0};REQUIRE(stages_create(d,&s,code,size,im)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);produce(cb,&s,im,0);REQUIRE(finish_cb(d,q,cp,cb)==0);
    printf("VBO_PRODUCER source=%s dispatches=3 images=3 reused=1\n",name);
    Reference ref;reference(0,&ref);
    const VkFormat targets[]={VK_FORMAT_R8G8B8A8_UNORM,VK_FORMAT_R8G8B8A8_SRGB};
    const char *names[]={"UNORM","SRGB"};
    const char *cases[]={"normal","wrong_transfer","clamp_hdr","bloom_disabled","gamma_alpha","wrong_exposure","restored"};
    uint8_t baseline[2][256]={{0}};
    for(int t=0;t<2;t++){
        Raster r={0};REQUIRE(make_raster(physical,d,mp,&s,targets[t],&r,name,names[t])==0);
        for(int k=0;k<7;k++)REQUIRE(render(d,q,cp,&s,&r,&read,&ref,name,names[t],cases[k],t,k,baseline[t])==0);
        destroy_raster(d,&r);
    }
    int parity_bad=0,alpha_bad=0,max_error=0;
    for(int i=0;i<PIXELS;i++){
        int bad=0;for(int k=0;k<4;k++){int e=abs((int)baseline[0][4*i+k]-baseline[1][4*i+k]);bad|=e>2;if(e>max_error)max_error=e;}
        parity_bad+=bad;alpha_bad+=baseline[0][4*i+3]!=baseline[1][4*i+3];
    }
    printf("VBO_PARITY source=%s pixels=64 bad=%d alpha_bad=%d max_error=%d\n",name,parity_bad,alpha_bad,max_error);
    REQUIRE(parity_bad==0&&alpha_bad==0&&max_error<=2);
    stages_free(d,&s);free_buffer(d,&read);
    for(int k=0;k<3;k++){vkDestroyImageView(d,im[k].view,NULL);vkDestroyImage(d,im[k].image,NULL);vkFreeMemory(d,im[k].memory,NULL);}
    printf("VBO_FORMAT_PASS source=%s targets=2 cases=14 pixels=896 draws=14 dispatches=3 restored=128\n",name);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored HDR bloom raster output",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties qp[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,qp);
        for(uint32_t j=0;j<count;j++)if(qp[j].queueCount&&(qp[j].queueFlags&(VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT))==(VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    VkPhysicalDeviceFeatures features;vkGetPhysicalDeviceFeatures(physical,&features);
    printf("VBO_BACKEND device=%s api=%u.%u.%u max_invocations=%u max_shared=%u extended=%d\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations,props.limits.maxComputeSharedMemorySize,!!features.shaderStorageImageExtendedFormats);
    REQUIRE(features.shaderStorageImageExtendedFormats&&props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);
    const VkFormat formats[]={VK_FORMAT_R16G16B16A16_SFLOAT,VK_FORMAT_R32G32B32A32_SFLOAT};
    const char *names[]={"rgba16f","rgba32f"};
    const uint32_t *codes[]={bloom_rgba16f_spv,bloom_rgba32f_spv};
    const size_t sizes[]={sizeof(bloom_rgba16f_spv),sizeof(bloom_rgba32f_spv)};
    for(int i=0;i<2;i++)REQUIRE(admit(physical,formats[i],names[i]));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures enabled={.shaderStorageImageExtendedFormats=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    for(int i=0;i<2;i++)REQUIRE(run(physical,d,q,cp,&mp,formats[i],names[i],codes[i],sizes[i])==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("VBO_PASS source_formats=2 target_formats=2 cases=28 pixels=1792 draws=28 producer_dispatches=6 parity_pixels=128 restored=256 graphics=true");return 0;
}
