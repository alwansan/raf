/* Authored copied-depth fog with two independent dynamic uniform offsets. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_depth_linear_spirv.h"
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
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT,.levelCount=1,.layerCount=1}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT,.levelCount=1,.layerCount=1}};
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


enum {WORDS=68};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VDFO_CAP format=%s query=%d admitted=%d\n",name,(int)r,ok);return ok;
}
typedef struct {VkRenderPass pass;VkPipelineLayout layout;VkPipeline pipe;VkShaderModule vs,fs;} DepthStage;
static int make_depth(VkDevice d,VkFormat fmt,DepthStage *s,int reversed){
    VkAttachmentDescription a={.format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.pDepthStencilAttachment=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&a,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_VERTEX_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(linear_vertex_spv),.pCode=linear_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vs));mi.codeSize=sizeof(linear_fragment_spv);mi.pCode=linear_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fs));
    VkPipelineShaderStageCreateInfo stages[]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=s->vs,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=s->fs,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport vp={.width=4,.height=4,.maxDepth=1};
    VkPipelineViewportStateCreateInfo vs={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,.viewportCount=1,.pViewports=&vp,.scissorCount=1};
    VkDynamicState dyn=VK_DYNAMIC_STATE_SCISSOR;
    VkPipelineDynamicStateCreateInfo dy={.sType=VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,.dynamicStateCount=1,.pDynamicStates=&dyn};
    VkPipelineRasterizationStateCreateInfo rs={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,.polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineDepthStencilStateCreateInfo ds={.sType=VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO,.depthTestEnable=VK_TRUE,.depthWriteEnable=VK_TRUE,.depthCompareOp=reversed?VK_COMPARE_OP_GREATER:VK_COMPARE_OP_LESS};
    VkPipelineColorBlendStateCreateInfo bs={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,.pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,.pDepthStencilState=&ds,.pColorBlendState=&bs,.pDynamicState=&dy,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipe));return 0;
}
static int draw_depth(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,const DepthStage *s,Image *im,int reversed,const char *name){
    REQUIRE(make_image_usage(d,mp,fmt,usage,im)==0);
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s->pass,.attachmentCount=1,.pAttachments=&im->view,.width=4,.height=4,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    VkPipelineStageFlags depth_stages=VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT|VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT;
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,0,VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_READ_BIT|VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,depth_stages);
    VkClearValue clear={.depthStencil={reversed?0.f:1.f,0}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s->pass,.framebuffer=fb,.renderArea={.extent={4,4}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->pipe);
    /* Three closer columns, then an overlapping far draw. Both depth
     * conventions must retain the same physical surface ordering. */
    const float forward[]={0.25f,0.5f,0.75f,0.875f};
    for(int k=0;k<4;k++){
        VkRect2D rect={{k==3?0:k,0},{k==3?4u:1u,4}};
        float z=reversed?1.f-forward[k]:forward[k];
        vkCmdSetScissor(cb,0,1,&rect);vkCmdPushConstants(cb,s->layout,VK_SHADER_STAGE_VERTEX_BIT,0,4,&z);vkCmdDraw(cb,3,1,0,0);
    }
    vkCmdEndRenderPass(cb);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,depth_stages,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);vkDestroyFramebuffer(d,fb,NULL);
    printf("VDFO_DEPTH format=%s convention=%s draws=4 depth_test=%s clear=%d\n",name,reversed?"reversed":"forward",reversed?"GREATER":"LESS",reversed?0:1);
    return 0;
}
static void free_image(VkDevice d,Image *im){vkDestroyImageView(d,im->view,NULL);vkDestroyImage(d,im->image,NULL);vkFreeMemory(d,im->memory,NULL);}
static uint8_t quant(double x){return (uint8_t)floor(fmax(0.0,fmin(1.0,x))*255.0+0.5);}
enum {CASE_COUNT=10,UB_RANGE=64,RECORD_BYTES=96};
static const char *cases[]={"direct","decoy","partial","copied","params_b","tint_b","both_b","wrong_source","restored","source_after"};
static const unsigned params_route[CASE_COUNT]={0,0,0,0,1,0,1,0,0,0};
static const unsigned tint_route[CASE_COUNT]={0,0,0,0,0,1,1,0,0,0};
static const float ranges[2][4]={{1,5,19,23},{2,8,29,31}};
static const float tints[2][4]={{.125f,.75f,.25f,1},{.875f,.25f,.75f,1}};
static const double scene[3]={.375,.5,.625};
static void reference(int mode,int x,uint8_t out[4]){
    double d=(const double[]){.25,.5,.75,.875}[x];
    if(mode==1||(mode==2&&x>=2))d=.125;
    if(mode==7)d=1-d;
    unsigned p=params_route[mode],t=tint_route[mode];
    double eye=9.0/(9.0-8.0*d);
    double factor=fmax(0.0,fmin(1.0,(eye-ranges[p][0])/(ranges[p][1]-ranges[p][0])));
    out[0]=quant(factor);
    for(unsigned k=0;k<3;k++)out[k+1]=quant(scene[k]+(tints[t][k]-scene[k])*factor);
}
static void populate_uniform(void *ptr,unsigned route){
    uint8_t *bytes=ptr;
    memset(bytes,0xa5,RECORD_BYTES);
    memcpy(bytes+16,ranges[route],16);
    memcpy(bytes+48,tints[route],16);
}
static int init_copy(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,Image *dst,int reversed){
    REQUIRE(make_image_usage(d,mp,fmt,usage,dst)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    image_barrier(cb,dst->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkClearDepthStencilValue value={reversed?0.875f:0.125f,0};
    VkImageSubresourceRange range={.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT,.levelCount=1,.layerCount=1};
    vkCmdClearDepthStencilImage(cb,dst->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&value,1,&range);
    image_barrier(cb,dst->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);
    return 0;
}
static int copy_depth(VkDevice d,VkQueue q,VkCommandPool cp,const Image *src,const Image *dst,unsigned width,const char *fmt,int reversed,const char *name){
    REQUIRE(src->image!=dst->image&&(width==2||width==4));
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    // Prior attachment writes/transfer writes and shader reads are complete;
    // explicitly transition both distinct images, then restore sampled layout.
    image_barrier(cb,src->image,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT|VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,dst->image,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkImageCopy region={.srcSubresource={.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT,.layerCount=1},
        .dstSubresource={.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT,.layerCount=1},.extent={width,4,1}};
    vkCmdCopyImage(cb,src->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,dst->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&region);
    image_barrier(cb,src->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    image_barrier(cb,dst->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);
    printf("VDFO_COPY format=%s reversed=%d name=%s width=%u height=4\n",fmt,reversed,name,width);
    return 0;
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,const Buffer *ub,uint32_t stride,const Image *image,VkSampler raw,const char *fmt,int reversed,int mode,uint8_t result[64]){
    VkDescriptorImageInfo ii={.sampler=raw,.imageView=image->view,.imageLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL};
    VkDescriptorBufferInfo bi={.buffer=out->buffer,.range=WORDS*sizeof(uint32_t)};
    VkWriteDescriptorSet wr[]={
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii},
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi}};
    // Bindings 2 and 5 were written once, with a nonzero aligned base.
    vkUpdateDescriptorSets(d,2,wr,0,NULL);
    const uint32_t offsets[]={params_route[mode]*stride,tint_route[mode]*stride};
    printf("VDFO_OFFSETS format=%s reversed=%d name=%s params_offset=%u tint_offset=%u\n",fmt,reversed,cases[mode],offsets[0],offsets[1]);
    uint32_t *v=out->mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
    REQUIRE(sync_host(d,out,0)==0);VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,ub->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,2,offsets);
    uint32_t params[]={(uint32_t)reversed,0};vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(params),params);vkCmdDispatch(cb,1,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,out,1)==0);
    unsigned bad=0,guards=0,max_error=0;
    for(int i=0;i<16;i++){
        uint8_t want[4];reference(mode,i%4,want);unsigned failed=0;
        for(unsigned k=0;k<4;k++){
            REQUIRE(v[4*i+k]<=255);
            result[4*i+k]=(uint8_t)v[4*i+k];unsigned e=(unsigned)abs((int)v[4*i+k]-want[k]);failed|=e>1;if(e>max_error)max_error=e;
        }
        bad+=failed;
        printf("VDFO_ROW format=%s reversed=%d name=%s i=%d rgba=%02x%02x%02x%02x\n",fmt,reversed,cases[mode],i,(unsigned)result[4*i],(unsigned)result[4*i+1],(unsigned)result[4*i+2],(unsigned)result[4*i+3]);
    }
    for(int i=64;i<WORDS;i++)guards+=v[i]!=0xabcd0000u+(uint32_t)i;
    printf("VDFO_CASE format=%s reversed=%d name=%s params=%u tint=%u pixels=16 bad=%u guard_bad=%u max_error=%u\n",fmt,reversed,cases[mode],params_route[mode],tint_route[mode],bad,guards,max_error);
    REQUIRE(bad==0&&guards==0);return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,VkSampler sampler,VkFormat fmt,const char *name,uint32_t alignment){
    DepthStage s[2]={{0},{0}};Image images[2]={{0},{0}},dst[2]={{0},{0}};
    Buffer ub={0},out={0};
    REQUIRE(alignment>0&&alignment<=65536);
    const uint32_t stride=((RECORD_BYTES+alignment-1)/alignment)*alignment;
    const uint32_t total=3*stride+32;
    REQUIRE(stride>=RECORD_BYTES&&stride%alignment==0&&2*stride+UB_RANGE<=total);
    uint8_t *snapshot=malloc(total);REQUIRE(snapshot!=NULL);
    REQUIRE(make_buffer(d,mp,total,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&ub)==0);
    memset(ub.mapped,0xa5,total);
    populate_uniform((uint8_t *)ub.mapped+stride,0);
    populate_uniform((uint8_t *)ub.mapped+2*stride,1);
    REQUIRE(memcmp((uint8_t *)ub.mapped+stride,(uint8_t *)ub.mapped+2*stride,RECORD_BYTES)!=0);
    memcpy(snapshot,ub.mapped,total);REQUIRE(sync_host(d,&ub,0)==0);
    VkDescriptorBufferInfo ui={.buffer=ub.buffer,.offset=stride,.range=UB_RANGE};
    VkWriteDescriptorSet uniforms[]={
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=2,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.pBufferInfo=&ui},
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=5,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.pBufferInfo=&ui}};
    vkUpdateDescriptorSets(d,2,uniforms,0,NULL);
    printf("VDFO_UBO format=%s align=%u stride=%u base=%u range=%u bytes=%u guard_bytes=%u dynamic_writes=2\n",name,alignment,stride,stride,UB_RANGE,total,total-64);
    for(int k=0;k<2;k++){
        REQUIRE(make_depth(d,fmt,&s[k],k)==0);
        REQUIRE(draw_depth(d,q,cp,mp,fmt,&s[k],&images[k],k,name)==0);
        REQUIRE(init_copy(d,q,cp,mp,fmt,&dst[k],k)==0);
    }
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    uint8_t results[2][CASE_COUNT][64];
    for(int r=0;r<2;r++){
        for(int k=0;k<CASE_COUNT-1;k++){
            if(k==2||k==3||k==7||k==8)
                REQUIRE(copy_depth(d,q,cp,&images[k==7?1-r:r],&dst[r],k==2?2u:4u,name,r,cases[k])==0);
            REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&ub,stride,k==0?&images[r]:&dst[r],sampler,name,r,k,results[r][k])==0);
        }
    }
    for(int r=0;r<2;r++){
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&ub,stride,&images[r],sampler,name,r,9,results[r][9])==0);
        const int modes[]={1,2,4,5,6,7};unsigned neg[6]={0},tint_b_delta=0,zero_factor=0;
        for(int i=0;i<16;i++){
            const uint8_t *direct=&results[r][0][4*i];
            const int compare[]={3,8,9};
            for(unsigned j=0;j<3;j++)REQUIRE(memcmp(direct,&results[r][compare[j]][4*i],4)==0);
            REQUIRE(memcmp(&results[r][2][4*i],&results[r][i%4<2?0:1][4*i],4)==0);
            REQUIRE(results[r][0][4*i]==results[r][5][4*i]&&results[r][4][4*i]==results[r][6][4*i]);
            if(results[r][4][4*i]==0){REQUIRE(memcmp(&results[r][4][4*i],&results[r][6][4*i],4)==0);zero_factor++;}
            unsigned delta=0;
            for(unsigned k=1;k<4;k++)delta|=abs((int)results[r][4][4*i+k]-results[r][6][4*i+k])>1;
            tint_b_delta+=delta;
            for(unsigned j=0;j<6;j++){
                delta=0;for(unsigned k=0;k<4;k++)delta|=abs((int)direct[k]-results[r][modes[j]][4*i+k])>1;
                neg[j]+=delta;
            }
        }
        REQUIRE(neg[0]==16&&neg[1]==8&&neg[2]==16&&neg[3]==16&&neg[4]==16&&neg[5]==12&&tint_b_delta==8&&zero_factor==8);
        printf("VDFO_PARITY format=%s reversed=%d copied=16 restored=16 source_unchanged=16 partial_exact=16 factor_isolation=32 zero_factor=8 tint_b_delta=8 negatives=16,8,16,16,16,12\n",name,r);
    }
    REQUIRE(sync_host(d,&ub,1)==0);
    REQUIRE(memcmp(snapshot,ub.mapped,total)==0);
    printf("VDFO_UBO_PASS format=%s bytes=%u guard_bytes=%u unchanged=1\n",name,total,total-64);
    free(snapshot);free_buffer(d,&ub);
    free_buffer(d,&out);for(int k=0;k<2;k++){free_image(d,&dst[k]);free_image(d,&images[k]);vkDestroyPipeline(d,s[k].pipe,NULL);vkDestroyShaderModule(d,s[k].vs,NULL);vkDestroyShaderModule(d,s[k].fs,NULL);vkDestroyPipelineLayout(d,s[k].layout,NULL);vkDestroyRenderPass(d,s[k].pass,NULL);}
    printf("VDFO_FORMAT_PASS format=%s cases=20 pixels=320 depth_images=4 copies=8 descriptor_writes=42 dynamic_writes=2 offset_binds=20\n",name);return 0;
}

int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored Vulkan copied depth dynamic offsets",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties props[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,props);
        for(uint32_t j=0;j<count;j++)if(props[j].queueCount&&((props[j].queueFlags&(VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT))==(VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT))){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    printf("VDFO_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.apiVersion>=VK_API_VERSION_1_1&&props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4&&props.limits.maxUniformBufferRange>=UB_RANGE&&props.limits.maxPerStageDescriptorUniformBuffers>=2&&props.limits.maxDescriptorSetUniformBuffers>=2&&props.limits.maxDescriptorSetUniformBuffersDynamic>=2&&props.limits.minUniformBufferOffsetAlignment>0&&props.limits.minUniformBufferOffsetAlignment<=65536);



    REQUIRE(admit(physical,VK_FORMAT_D16_UNORM,"D16"));
    REQUIRE(admit(physical,VK_FORMAT_D32_SFLOAT,"D32"));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=5,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=4,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.descriptorCount=2}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=3,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=8};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,linear_compute_spv,sizeof(linear_compute_spv),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,sampler,VK_FORMAT_D16_UNORM,"D16",(uint32_t)props.limits.minUniformBufferOffsetAlignment)==0);
    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,sampler,VK_FORMAT_D32_SFLOAT,"D32",(uint32_t)props.limits.minUniformBufferOffsetAlignment)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("VDFO_PASS formats=2 cases=40 pixels=640 words=2560 depth_images=8 copies=16");return 0;
}
