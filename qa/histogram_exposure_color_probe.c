/* Authored temporal exposure-to-8-bit color attachment comparison; separate fenced submissions.
 * Existing histogram/reduction shaders and exposure oracle retained unchanged.
 * Current GPU state, previous record and constant unity routes; no host read/update between frames. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "histogram_exposure_spirv.h"
#include "histogram_exposure_consumer_spirv.h"
#include "histogram_exposure_color_spirv.h"
#define VK(call) do {VkResult vk_call_status_=(call);if(vk_call_status_!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)vk_call_status_);return 1;}}while(0)
#define REQUIRE(t) do{if(!(t)){fprintf(stderr,"Failed: %s\n",#t);return 1;}}while(0)
enum {W=19,H=17,BINS=64,GUARDS=4,WORDS=68,N=W*H,FRAMES=3,CASES=6,RECORD=72,STATE_WORDS=224,TONES=8,ROUTES=3,OUT_WORDS=FRAMES*ROUTES*TONES*4+4,COLOR_TARGETS=4,COLOR_BYTES=FRAMES*ROUTES*TONES*4+16};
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
static uint32_t authored(uint32_t x,uint32_t y){
    uint32_t i=y*W+x;
    return i<27u?40u:i<41u?0u:4u+((x*3u+y*5u+(x*y)%7u)%41u)%16u;
}
static uint32_t bits(float v){uint32_t u;memcpy(&u,&v,4);return u;}
static float unpack(uint32_t u){float v;memcpy(&v,&u,4);return v;}
static int compare_u32(const void *a,const void *b){
    uint32_t x=*(const uint32_t*)a,y=*(const uint32_t*)b;return (x>y)-(x<y);
}
typedef struct {uint32_t bins[BINS],retained,weighted,first,last;double previous,target,next;} Ref;
/* Reference sorts individual authored samples and slices rank intervals;
 * GPU instead intersects each histogram bucket with the accepted interval. */
static void reference(int mode,Ref out[FRAMES]){
    double last=1.0;
    for(int frame=0;frame<FRAMES;frame++){
        Ref *v=&out[frame];memset(v,0,sizeof(*v));
        uint32_t values[N],shift=frame==1&&mode!=4?20u:0u;
        for(uint32_t y=0;y<H;y++)for(uint32_t x=0;x<W;x++){
            uint32_t bin=(authored(x,y)+shift)&63u;values[y*W+x]=bin;v->bins[bin]++;
        }
        qsort(values,N,sizeof(values[0]),compare_u32);
        uint32_t trim=mode==1?0u:N/10u;
        v->retained=N-2u*trim;v->first=values[trim];v->last=values[N-1u-trim];
        for(uint32_t i=trim;i<N-trim;i++)v->weighted+=values[i]+1u;
        v->previous=mode==2?1.0:last;
        v->target=fmax(0.25,fmin(4.0,16.0*v->retained/v->weighted));
        double rate=v->target>v->previous?0.25:0.5;
        if(mode==3)rate=0.75-rate;
        v->next=v->previous+(v->target-v->previous)*rate;last=v->next;
    }
}
static double tone(double h,double e){return 1.0-1.0/(1.0+h*e);}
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


typedef struct {
    Image out;
    VkRenderPass pass;
    VkFramebuffer framebuffer;
    VkShaderModule vertex,fragment;
    VkPipeline pipeline;
} Raster;
static const VkImageUsageFlags raster_usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static double gamma_encode(double x){return x<=0.0031308?12.92*x:1.055*pow(x,1.0/2.4)-0.055;}
static int quantize(double x){return (int)floor(fmax(0.0,fmin(1.0,x))*255.0+0.5);}
static int make_raster(VkPhysicalDevice physical,VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkFormat fmt,uint32_t manual,const char *name,Raster *r){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(physical,fmt,&fp);
    REQUIRE((fp.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT));
    VkImageFormatProperties ip;VK(vkGetPhysicalDeviceImageFormatProperties(physical,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,raster_usage,0,&ip));
    REQUIRE(ip.maxExtent.width>=TONES&&ip.maxExtent.height>=ROUTES&&(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT));
    REQUIRE(make_image_usage(d,mp,fmt,raster_usage,TONES,ROUTES,&r->out)==0);
    printf("HEX_COLOR_TARGET name=%s format=%s manual_encode=%u width=8 height=3 color_attachment=1 transfer_src=1\n",name,fmt==VK_FORMAT_R8G8B8A8_SRGB?"SRGB":"UNORM",manual);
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
        .attachmentCount=1,.pAttachments=&r->out.view,.width=TONES,.height=ROUTES,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&r->framebuffer));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(hist_color_vert),.pCode=hist_color_vert};
    VK(vkCreateShaderModule(d,&mi,NULL,&r->vertex));
    mi.codeSize=sizeof(hist_color_frag);mi.pCode=hist_color_frag;
    VK(vkCreateShaderModule(d,&mi,NULL,&r->fragment));
    VkSpecializationMapEntry entry={.constantID=0,.offset=0,.size=sizeof(manual)};
    VkSpecializationInfo spec={.mapEntryCount=1,.pMapEntries=&entry,.dataSize=sizeof(manual),.pData=&manual};
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,
         .module=r->vertex,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,
         .module=r->fragment,.pName="main",.pSpecializationInfo=&spec}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.width=TONES,.height=ROUTES,.maxDepth=1};
    VkRect2D scissor={.extent={TONES,ROUTES}};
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
        .pColorBlendState=&bs,.layout=layout,.renderPass=r->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&r->pipeline));

    return 0;
}


static void destroy_raster(VkDevice d,Raster *r){
    vkDestroyPipeline(d,r->pipeline,NULL);vkDestroyShaderModule(d,r->fragment,NULL);vkDestroyShaderModule(d,r->vertex,NULL);
    vkDestroyFramebuffer(d,r->framebuffer,NULL);vkDestroyRenderPass(d,r->pass,NULL);
    vkDestroyImageView(d,r->out.view,NULL);vkDestroyImage(d,r->out.image,NULL);vkFreeMemory(d,r->out.memory,NULL);
}
static void draw_raster(VkCommandBuffer cb,VkPipelineLayout layout,VkDescriptorSet set,Raster *r,Buffer *read,uint32_t frame,int initial){
    image_barrier(cb,r->out.image,initial?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
        initial?0:VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
        initial?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
    VkClearValue clear={.color={.float32={-1,-1,-1,-1}}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=r->pass,.framebuffer=r->framebuffer,.renderArea={.extent={TONES,ROUTES}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,r->pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&set,0,NULL);
    vkCmdDraw(cb,3,1,0,0);
    vkCmdEndRenderPass(cb);
    image_barrier(cb,r->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
        VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.bufferOffset=(VkDeviceSize)frame*ROUTES*TONES*4u,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={TONES,ROUTES,1}};
    vkCmdCopyImageToBuffer(cb,r->out.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read->buffer,1,&copy);
}

static int execute(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,
                   VkPipeline clearp,VkPipeline gatherp,VkPipeline reducep,VkPipeline consumerp,Buffer *hist,Buffer *input,Buffer *state,Buffer *output,
                   const char *name,int mode,uint32_t baseline[STATE_WORDS],uint32_t output_baseline[OUT_WORDS],Raster raster[COLOR_TARGETS],Buffer raster_read[COLOR_TARGETS],uint8_t color_baseline[COLOR_TARGETS][COLOR_BYTES]){
    uint32_t *h=hist->mapped,*s=state->mapped,*out=output->mapped;
    uint8_t *pixels[COLOR_TARGETS];
    for(uint32_t t=0;t<COLOR_TARGETS;t++){pixels[t]=raster_read[t].mapped;memset(pixels[t],0xa5,COLOR_BYTES);REQUIRE(sync_host(d,&raster_read[t],0)==0);}
    for(uint32_t i=0;i<OUT_WORDS;i++)out[i]=0xface0000u+i;
    for(uint32_t i=0;i<BINS;i++)h[i]=3;
    for(uint32_t i=BINS;i<WORDS;i++)h[i]=0x1234abcdu+i-BINS;
    for(uint32_t i=0;i<STATE_WORDS;i++)s[i]=0xdead0000u+i;
    s[0]=bits(1.f);
    REQUIRE(sync_host(d,hist,0)==0&&sync_host(d,state,0)==0&&sync_host(d,output,0)==0);
    uint32_t submissions=0;
    for(uint32_t frame=0;frame<FRAMES;frame++){
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VkCommandBuffer cb;VK(vkAllocateCommandBuffers(d,&ca,&cb));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK(vkBeginCommandBuffer(cb,&begin));
    if(frame==0u){
    for(uint32_t t=0;t<COLOR_TARGETS;t++)barrier(cb,raster_read[t].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,output->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,hist->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,input->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,state->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
        if(frame){
            barrier(cb,hist->buffer,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
            barrier(cb,state->buffer,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        }
        uint32_t push[]={W,H,frame==1u?20u:0u,(uint32_t)mode,frame};
        vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(push),push);
        if(!(mode==4&&frame==1u)){
            vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,clearp);vkCmdDispatch(cb,1,1,1);
            barrier(cb,hist->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
            vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,gatherp);vkCmdDispatch(cb,2,2,1);
            barrier(cb,hist->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        }
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,reducep);vkCmdDispatch(cb,1,1,1);
        barrier(cb,state->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,consumerp);vkCmdDispatch(cb,1,1,1);
        for(uint32_t t=0;t<COLOR_TARGETS;t++)draw_raster(cb,layout,set,&raster[t],&raster_read[t],frame,mode==0&&frame==0u);
        if(frame+1u==FRAMES){
            for(uint32_t t=0;t<COLOR_TARGETS;t++)barrier(cb,raster_read[t].buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
            barrier(cb,output->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
            barrier(cb,hist->buffer,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
            barrier(cb,state->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        }
        VK(vkEndCommandBuffer(cb));
        VkFence fence;VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VK(vkCreateFence(d,&fi,NULL,&fence));
        VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
        VK(vkQueueSubmit(q,1,&si,fence));VK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(20000000000)));
        submissions++;
        vkDestroyFence(d,fence,NULL);vkFreeCommandBuffers(d,cp,1,&cb);
    }
    REQUIRE(submissions==FRAMES);
    REQUIRE(sync_host(d,hist,1)==0&&sync_host(d,state,1)==0&&sync_host(d,output,1)==0);
    for(uint32_t t=0;t<COLOR_TARGETS;t++)REQUIRE(sync_host(d,&raster_read[t],1)==0);
    Ref want[FRAMES],base[FRAMES];reference(mode,want);reference(0,base);
    uint32_t separated=0,detected=0,history_bad=0,guards=0,restoration_bad=0;
    for(uint32_t frame=0;frame<FRAMES;frame++){
        uint32_t *rec=s+4+RECORD*frame;
        const Ref *v=&want[frame],*normal=&base[frame];
        uint32_t bad=0;for(uint32_t k=0;k<BINS;k++)bad+=rec[k]!=v->bins[k];
        uint32_t meta_bad=(rec[64]!=N)+(rec[65]!=v->retained)+(rec[66]!=v->weighted)+(rec[67]!=v->first)+(rec[68]!=v->last);
        const uint32_t expected_previous=frame==0u||mode==2?bits(1.f):s[4+RECORD*(frame-1u)+71u];
        uint32_t history=rec[69]!=expected_previous;history_bad+=history;
        double prev=unpack(rec[69]),target=unpack(rec[70]),next=unpack(rec[71]);
        REQUIRE(isfinite(prev)&&isfinite(target)&&isfinite(next));
        double error=fmax(fabs(prev-v->previous),fmax(fabs(target-v->target),fabs(next-v->next)));
        uint32_t sep=fabs(v->next-normal->next)>0.001,hit=sep&&fabs(next-normal->next)>0.0005;
        separated+=sep;detected+=hit;
        printf("HEX_FRAME name=%s frame=%u gathered=%d bins_bad=%u total=%u retained=%u weighted=%u first=%u last=%u meta_bad=%u history_bad=%u separated=%u detected=%u max_micro=%u next_micro=%u\n",
            name,frame,!(mode==4&&frame==1u),bad,rec[64],rec[65],rec[66],rec[67],rec[68],meta_bad,history,sep,hit,(unsigned)ceil(error*1000000.0),(unsigned)floor(next*1000000.0+0.5));
        REQUIRE(bad==0&&meta_bad==0&&history==0&&error<=0.000002&&hit==sep);
    }
    uint32_t tone_bad=0,alpha_bad=0,tone_guard_bad=0,tone_restored_bad=0;
    uint32_t stable[2]={0},seen[2]={0};double tone_max=0.0;
    for(uint32_t f=0;f<FRAMES;f++){
        double e[ROUTES]={want[f].next,want[f].previous,1.0};
        for(uint32_t x=0;x<TONES;x++){
            double rgb[3]={0.125*(x+1u),0.5+0.25*x,2.0+0.5*x};
            uint32_t base_offset=f*ROUTES*TONES*4u+x*4u;
            for(uint32_t r=0;r<ROUTES;r++){
                uint32_t offset=base_offset+r*TONES*4u;
                double predicted_delta=0.0,actual_delta=0.0;
                for(uint32_t k=0;k<3;k++){
                    double v=unpack(out[offset+k]),ref=tone(rgb[k],e[r]);
                    REQUIRE(isfinite(v));
                    double error=fabs(v-ref);tone_max=fmax(tone_max,error);
                    tone_bad+=error>0.000003;
                    predicted_delta=fmax(predicted_delta,fabs(ref-tone(rgb[k],e[0])));
                    actual_delta=fmax(actual_delta,fabs(v-unpack(out[base_offset+k])));
                }
                alpha_bad+=out[offset+3]!=bits(0.125f*x);
                if(r>0u&&predicted_delta>0.001){stable[r-1u]++;seen[r-1u]+=actual_delta>0.0005;}
            }
        }
    }
    for(uint32_t i=OUT_WORDS-4;i<OUT_WORDS;i++)tone_guard_bad+=out[i]!=0xface0000u+i;
    if(mode==0)memcpy(output_baseline,out,OUT_WORDS*sizeof(uint32_t));
    if(mode==5)for(uint32_t i=0;i<OUT_WORDS;i++)tone_restored_bad+=out[i]!=output_baseline[i];
    printf("HEX_TONE_CASE name=%s samples=72 previous_stable=%u previous_detected=%u unity_stable=%u unity_detected=%u rgb_bad=%u alpha_bad=%u guard_bad=%u restoration_bad=%u max_micro=%u\n",
      name,stable[0],seen[0],stable[1],seen[1],tone_bad,alpha_bad,tone_guard_bad,tone_restored_bad,(unsigned)ceil(tone_max*1000000.0));
    REQUIRE(stable[0]==24u&&stable[1]==(mode==3?16u:24u)&&seen[0]==stable[0]&&seen[1]==stable[1]&&tone_bad==0&&alpha_bad==0&&tone_guard_bad==0&&tone_restored_bad==0&&tone_max<=0.000003);
    uint32_t color_bad=0,parity_bad=0,color_alpha_bad=0,color_guard_bad=0,color_restore_bad=0;
    uint32_t missing_seen=0,double_seen=0,missing_stable=0,double_stable=0,max_error=0;
    for(uint32_t f=0;f<FRAMES;f++){
        double e[ROUTES]={want[f].next,want[f].previous,1.0};
        for(uint32_t x=0;x<TONES;x++){
            double rgb[3]={0.125*(x+1u),0.5+0.25*x,2.0+0.5*x};
            for(uint32_t route=0;route<ROUTES;route++){
                uint32_t offset=((f*ROUTES+route)*TONES+x)*4u;
                int expected_missing_sep=0,expected_double_sep=0,actual_missing_sep=0,actual_double_sep=0;
                for(uint32_t k=0;k<3;k++){
                    double linear=tone(rgb[k],e[route]),encoded=gamma_encode(linear);
                    int normal=quantize(encoded),missing=quantize(linear),twice=quantize(gamma_encode(encoded));
                    int expected[COLOR_TARGETS]={normal,normal,missing,twice};
                    for(uint32_t target=0;target<COLOR_TARGETS;target++){
                        int error=abs((int)pixels[target][offset+k]-expected[target]);
                        color_bad+=error>2;
                        if((uint32_t)error>max_error)max_error=(uint32_t)error;
                    }
                    parity_bad+=abs((int)pixels[0][offset+k]-(int)pixels[1][offset+k])>2;
                    expected_missing_sep|=abs(normal-missing)>4;
                    expected_double_sep|=abs(normal-twice)>4;
                    actual_missing_sep|=abs((int)pixels[0][offset+k]-(int)pixels[2][offset+k])>2;
                    actual_double_sep|=abs((int)pixels[1][offset+k]-(int)pixels[3][offset+k])>2;
                }
                missing_stable+=expected_missing_sep;double_stable+=expected_double_sep;
                missing_seen+=expected_missing_sep&&actual_missing_sep;double_seen+=expected_double_sep&&actual_double_sep;
                int alpha=quantize(0.125*x);
                for(uint32_t target=0;target<COLOR_TARGETS;target++)
                    color_alpha_bad+=abs((int)pixels[target][offset+3]-alpha)>1||pixels[target][offset+3]!=pixels[0][offset+3];
            }
        }
    }
    for(uint32_t target=0;target<COLOR_TARGETS;target++){
        for(uint32_t i=COLOR_BYTES-16;i<COLOR_BYTES;i++)color_guard_bad+=pixels[target][i]!=0xa5;
        if(mode==0)memcpy(color_baseline[target],pixels[target],COLOR_BYTES);
        if(mode==5)for(uint32_t i=0;i<COLOR_BYTES;i++)color_restore_bad+=pixels[target][i]!=color_baseline[target][i];
    }
    printf("HEX_COLOR_CASE name=%s pixels=288 parity_bad=%u rgb_bad=%u alpha_bad=%u guard_bad=%u restoration_bad=%u missing_stable=%u missing_detected=%u double_stable=%u double_detected=%u max_error=%u\n",
       name,parity_bad,color_bad,color_alpha_bad,color_guard_bad,color_restore_bad,missing_stable,missing_seen,double_stable,double_seen,max_error);
    REQUIRE(color_bad==0&&parity_bad==0&&color_alpha_bad==0&&color_guard_bad==0&&color_restore_bad==0&&missing_stable==72u&&double_stable==72u&&missing_seen==missing_stable&&double_seen==double_stable&&max_error<=2);
    for(uint32_t k=0;k<BINS;k++)REQUIRE(h[k]==want[FRAMES-1].bins[k]);
    for(uint32_t k=BINS;k<WORDS;k++)guards+=h[k]!=0x1234abcdu+k-BINS;
    for(uint32_t k=1;k<4;k++)guards+=s[k]!=0xdead0000u+k;
    for(uint32_t k=4+RECORD*FRAMES;k<STATE_WORDS;k++)guards+=s[k]!=0xdead0000u+k;
    REQUIRE(s[0]==s[4+RECORD*(FRAMES-1)+71]);
    if(mode==0)memcpy(baseline,s,STATE_WORDS*sizeof(uint32_t));
    if(mode==5)for(uint32_t k=0;k<STATE_WORDS;k++)restoration_bad+=s[k]!=baseline[k];
    const uint32_t rejects[]={0,3,2,3,2,0};
    printf("HEX_CASE name=%s frames=3 bins=192 separated=%u detected=%u history_bad=%u guard_bad=%u restoration_bad=%u gather_dispatches=%d reduce_dispatches=3\n",
        name,separated,detected,history_bad,guards,restoration_bad,mode==4?2:3);
    REQUIRE(separated==rejects[mode]&&detected==separated&&history_bad==0&&guards==0&&restoration_bad==0);
    printf("HEX_SUBMISSION_CASE name=%s fenced_submissions=%u\n",name,submissions);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored temporal histogram exposure",.apiVersion=VK_API_VERSION_1_0};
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
    printf("HEX_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=256&&props.limits.maxComputeWorkGroupSize[0]>=64&&props.limits.maxComputeWorkGroupSize[1]>=16);
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    Buffer hist={0},input={0},state={0},output={0},raster_read[COLOR_TARGETS]={0};
    for(uint32_t t=0;t<COLOR_TARGETS;t++)REQUIRE(make_buffer(d,&mp,COLOR_BYTES,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raster_read[t])==0);
    REQUIRE(make_buffer(d,&mp,WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&hist)==0);
    REQUIRE(make_buffer(d,&mp,N*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&input)==0);
    REQUIRE(make_buffer(d,&mp,STATE_WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&state)==0);
    REQUIRE(make_buffer(d,&mp,OUT_WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&output)==0);
    uint32_t *values=input.mapped;
    for(uint32_t y=0;y<H;y++)for(uint32_t x=0;x<W;x++)values[y*W+x]=authored(x,y);
    REQUIRE(sync_host(d,&input,0)==0);
    VkDescriptorSetLayoutBinding bindings[4]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT|VK_SHADER_STAGE_FRAGMENT_BIT},
        {.binding=3,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=4,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=4};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkDescriptorBufferInfo infos[4]={{.buffer=hist.buffer,.range=WORDS*4},{.buffer=input.buffer,.range=N*4},{.buffer=state.buffer,.range=STATE_WORDS*4},{.buffer=output.buffer,.range=OUT_WORDS*4}};
    VkWriteDescriptorSet writes[4]={0};
    for(uint32_t i=0;i<4;i++)writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=i,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&infos[i]};
    vkUpdateDescriptorSets(d,4,writes,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,.offset=0,.size=20};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    Raster raster[COLOR_TARGETS]={0};
    const VkFormat formats[COLOR_TARGETS]={VK_FORMAT_R8G8B8A8_UNORM,VK_FORMAT_R8G8B8A8_SRGB,VK_FORMAT_R8G8B8A8_UNORM,VK_FORMAT_R8G8B8A8_SRGB};
    const uint32_t manuals[COLOR_TARGETS]={1,0,0,1};
    const char *targets[COLOR_TARGETS]={"manual_unorm","hardware_srgb","missing_encode","double_encode"};
    for(uint32_t t=0;t<COLOR_TARGETS;t++)REQUIRE(make_raster(physical,d,&mp,layout,formats[t],manuals[t],targets[t],&raster[t])==0);
    VkShaderModule m1,m2,m3,m4;VkPipeline p1,p2,p3,p4;
    REQUIRE(pipeline(d,layout,hist_clear,sizeof(hist_clear),&m1,&p1)==0);
    REQUIRE(pipeline(d,layout,hist_gather,sizeof(hist_gather),&m2,&p2)==0);
    REQUIRE(pipeline(d,layout,hist_reduce,sizeof(hist_reduce),&m3,&p3)==0);
    REQUIRE(pipeline(d,layout,hist_consumer,sizeof(hist_consumer),&m4,&p4)==0);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    const char *cases[]={"normal","no_trim","reset_history","swapped_rates","stale_histogram","restored"};
    uint32_t baseline[STATE_WORDS]={0},output_baseline[OUT_WORDS]={0};uint8_t color_baseline[COLOR_TARGETS][COLOR_BYTES]={0};
    for(int k=0;k<CASES;k++)REQUIRE(execute(d,q,cp,layout,set,p1,p2,p3,p4,&hist,&input,&state,&output,cases[k],k,baseline,output_baseline,raster,raster_read,color_baseline)==0);
    vkDestroyCommandPool(d,cp,NULL);for(uint32_t t=0;t<COLOR_TARGETS;t++){destroy_raster(d,&raster[t]);}vkDestroyPipeline(d,p4,NULL);vkDestroyPipeline(d,p3,NULL);vkDestroyPipeline(d,p2,NULL);vkDestroyPipeline(d,p1,NULL);
    vkDestroyShaderModule(d,m4,NULL);vkDestroyShaderModule(d,m3,NULL);vkDestroyShaderModule(d,m2,NULL);vkDestroyShaderModule(d,m1,NULL);vkDestroyPipelineLayout(d,layout,NULL);
    vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    for(uint32_t t=0;t<COLOR_TARGETS;t++){free_buffer(d,&raster_read[t]);}free_buffer(d,&output);free_buffer(d,&state);free_buffer(d,&input);free_buffer(d,&hist);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("HEX_COLOR_PASS cases=6 frames=18 pixels=1728 draws=72 gamma_controls=864 restored_bytes=1216 targets=4");
    puts("HEX_TONE_PASS cases=6 frames=18 samples=432 consumer_dispatches=18 stable_controls=280 restored_words=292 gpu_state_direct=true");
    puts("HEX_PASS cases=6 frames=18 bins=1152 gathered_samples=5491 clear_dispatches=17 gather_dispatches=17 reduce_dispatches=18 restored_words=224 gpu_history=true");
    return 0;
}
