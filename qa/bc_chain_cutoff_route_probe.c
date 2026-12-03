/* Authored BC3 actual fragment discard diagnostic; no game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "bc_chain_cutoff_route_probe_spirv.h"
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
typedef struct { VkImage image; VkDeviceMemory memory; VkImageView view; } Image;
static uint32_t mt(const VkPhysicalDeviceMemoryProperties *mp,uint32_t mask,VkMemoryPropertyFlags flags) {
    for(uint32_t i=0;i<mp->memoryTypeCount;i++)
        if((mask&(1u<<i)) && (mp->memoryTypes[i].propertyFlags&flags)==flags) return i;
    return UINT32_MAX;
}
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,VkImageCreateFlags flags,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.flags=flags,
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
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}


enum {WORDS=68,FORMATS=2,MODES=2};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const uint16_t rgb565[]={0x3186,0xce79};
static void pixel(int x,int y,uint8_t p[4]){
    unsigned c=rgb565[x%2],r=(c>>11)&31,g=(c>>5)&63,b=c&31;
    p[0]=(uint8_t)((r<<3)|(r>>2));p[1]=(uint8_t)((g<<2)|(g>>4));p[2]=(uint8_t)((b<<3)|(b>>2));p[3]=y%2?64:192;
}
static void compressed_block(uint8_t p[16]){
    p[0]=192;p[1]=64;uint64_t a=0;uint32_t selectors=0;
    for(int i=0;i<16;i++){a|=(uint64_t)((i/4)%2)<<(3*i);selectors|=(uint32_t)(i%2)<<(2*i);}
    for(int i=0;i<6;i++)p[2+i]=(uint8_t)(a>>(8*i));
    for(int i=0;i<2;i++){p[8+2*i]=(uint8_t)rgb565[i];p[9+2*i]=(uint8_t)(rgb565[i]>>8);}
    for(int i=0;i<4;i++)p[12+i]=(uint8_t)(selectors>>(8*i));
}
static double decode(double x){return x<=0.04045?x/12.92:pow((x+0.055)/1.055,2.4);}
static void reference(int srgb,int mode,int x,int y,uint8_t out[4]){
    double v[4]={0};int taps=mode==0?1:2;
    for(int dy=0;dy<taps;dy++)for(int dx=0;dx<taps;dx++){
        uint8_t p[4];pixel(x+dx>3?3:x+dx,y+dy>3?3:y+dy,p);
        for(int k=0;k<4;k++){
            double a=p[k]/255.0;if(srgb&&k<3)a=decode(a);
            v[k]+=a/(taps*taps);
        }
    }
    for(int k=0;k<4;k++){
        if(mode==2&&k<3)v[k]=decode(v[k]);
        out[k]=(uint8_t)floor(v[k]*255.0+0.5);
    }
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature,VkImageCreateFlags flags){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,flags,&ip);
    const VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxMipLevels>=1&&ip.maxArrayLayers>=1&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("BCT_CAP format=%s mutable=%u feature=%d query=%d admitted=%d\n",name,!!(flags&VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT),feature,(int)r,ok);return ok;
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

static const VkFormat formats[2]={VK_FORMAT_BC3_UNORM_BLOCK,VK_FORMAT_BC3_SRGB_BLOCK};
static const char *format_names[2]={"BC3_UNORM","BC3_SRGB"};
/* Both views are in the same BC3 format compatibility class. No storage or
 * attachment views. Exact-format admission precedes all object creation. */
static int snapshot(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *im,const char *name,int final){
    Buffer src={0},raw={0};uint8_t bytes[48];memset(bytes,0xa5,sizeof(bytes));compressed_block(bytes+16);
    REQUIRE(make_buffer(d,mp,sizeof(bytes),VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    memset(raw.mapped,0xa5,sizeof(bytes));REQUIRE(sync_host(d,&raw,0)==0);
    if(!final){REQUIRE(make_buffer(d,mp,sizeof(bytes),VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);memcpy(src.mapped,bytes,sizeof(bytes));REQUIRE(sync_host(d,&src,0)==0);}
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    if(!final){
        barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    }else image_barrier(cb,im->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImageToBuffer(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,1,&copy);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    unsigned bad=0,guard=0,input=0;const uint8_t *got=raw.mapped;
    for(unsigned i=0;i<48;i++)if(got[i]!=bytes[i]){if(i>=16&&i<32)bad++;else guard++;}
    if(!final)input=memcmp(src.mapped,bytes,48)!=0;
    printf("BCT_RAW image=%s phase=%s bytes=16 guard_bytes=32 bad=%u guard_bad=%u input_bad=%u payload=",name,final?"final":"initial",bad,guard,input);
    for(unsigned i=16;i<32;i++)printf("%02x",(unsigned)got[i]);
    puts("");REQUIRE(!bad&&!guard&&!input);
    if(!final)free_buffer(d,&src);free_buffer(d,&raw);return 0;
}
static const char *phases[8]={"u_identity","u_view_swap","u_shader_swap","s_identity","s_view_swap","s_shader_swap","s_double_swap","u_restored"};
static const unsigned routes[8][3]={{0,0,0},{0,1,0},{0,0,1},{1,0,0},{1,1,0},{1,0,1},{1,1,1},{0,0,0}};
static void swap_ra(uint8_t p[4]){uint8_t tmp=p[0];p[0]=p[3];p[3]=tmp;}
typedef struct {
    Image out;
    VkRenderPass pass;
    VkFramebuffer framebuffer;
    VkDescriptorSetLayout ds;
    VkDescriptorPool pool;
    VkDescriptorSet set;
    VkShaderModule vertex,fragment;
    VkPipelineLayout layout;
    VkPipeline pipeline;

} RasterStage;

#define RASTER_FORMAT VK_FORMAT_R8G8B8A8_UNORM
#define RASTER_USAGE (VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT)

static int make_raster(VkPhysicalDevice physical,VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,
                       const Image *source,VkSampler sampler,RasterStage *s) {
    VkFormatProperties fp;
    vkGetPhysicalDeviceFormatProperties(physical,RASTER_FORMAT,&fp);
    REQUIRE((fp.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT));


    VkImageFormatProperties ip;
    VK(vkGetPhysicalDeviceImageFormatProperties(physical,RASTER_FORMAT,VK_IMAGE_TYPE_2D,
        VK_IMAGE_TILING_OPTIMAL,RASTER_USAGE,0,&ip));
    REQUIRE(ip.maxExtent.width>=4&&ip.maxExtent.height>=4);
    printf("BCT_RASTER_CAP format=rgba8 color_attachment=1\n");
    REQUIRE(make_image_usage(d,mp,RASTER_FORMAT,RASTER_USAGE,0,&s->out)==0);
    VkAttachmentDescription att={
        .format=RASTER_FORMAT,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&att,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s->pass,
        .attachmentCount=1,.pAttachments=&s->out.view,.width=4,.height=4,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&s->framebuffer));
    VkDescriptorSetLayoutBinding binding={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,
        .descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount=1,.pBindings=&binding};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->ds));
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool=s->pool,.descriptorSetCount=1,.pSetLayouts=&s->ds};
    VK(vkAllocateDescriptorSets(d,&da,&s->set));
    VkDescriptorImageInfo info={.sampler=sampler,.imageView=source->view,
        .imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet write={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->set,.dstBinding=0,
        .descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&info};
    vkUpdateDescriptorSets(d,1,&write,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT,.size=16};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount=1,.pSetLayouts=&s->ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(particle_vertex_spv),.pCode=particle_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vertex));
    mi.codeSize=sizeof(particle_fragment_spv);mi.pCode=particle_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fragment));
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,
         .module=s->vertex,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,
         .module=s->fragment,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.width=4,.height=4,.maxDepth=1};
    VkRect2D scissor={.extent={4,4}};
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
        .pColorBlendState=&bs,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipeline));



    return 0;
}


static void destroy_raster(VkDevice d,RasterStage *s) {
    vkDestroyPipeline(d,s->pipeline,NULL);


    vkDestroyShaderModule(d,s->fragment,NULL);vkDestroyShaderModule(d,s->vertex,NULL);
    vkDestroyPipelineLayout(d,s->layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->ds,NULL);
    vkDestroyFramebuffer(d,s->framebuffer,NULL);vkDestroyRenderPass(d,s->pass,NULL);
    vkDestroyImageView(d,s->out.view,NULL);vkDestroyImage(d,s->out.image,NULL);vkFreeMemory(d,s->out.memory,NULL);
}


/* Marker and clear color are disjoint; only actual fragment discard decides
 * which survives. Explicit integer quantization is a diagnostic, not RAFT's cutoff. */
static const uint8_t bg[4]={30,60,90,255}, marker[4]={17,231,91,255};
static const unsigned cutoffs[]={0,32,64,96,140,160,192,224,256,64,192};
static int draw(VkDevice d,VkQueue q,VkCommandPool cp,RasterStage *s,Buffer *read,unsigned ph,unsigned mode,unsigned test,int first,unsigned *result){
    unsigned cutoff=cutoffs[test],strict=test>=9,fmt=routes[ph][0],vs=routes[ph][1],ss=routes[ph][2];
    memset(read->mapped,0xa5,96);REQUIRE(sync_host(d,read,0)==0);
    VkCommandBuffer cmd;REQUIRE(begin_cb(d,cp,&cmd)==0);
    image_barrier(cmd,s->out.image,first?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,first?0:VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,first?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
    VkClearValue clear={.color={.float32={30.f/255.f,60.f/255.f,90.f/255.f,1.f}}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s->pass,.framebuffer=s->framebuffer,.renderArea={.extent={4,4}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cmd,&bi,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,s->pipeline);
    vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,s->layout,0,1,&s->set,0,NULL);
    uint32_t push[]={mode,ss,cutoff,strict};
    vkCmdPushConstants(cmd,s->layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(push),push);
    vkCmdDraw(cmd,3,1,0,0);
    vkCmdEndRenderPass(cmd);
    image_barrier(cmd,s->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cmd,read->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    vkCmdCopyImageToBuffer(cmd,s->out.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read->buffer,1,&copy);
    barrier(cmd,read->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cmd)==0&&sync_host(d,read,1)==0);
    const uint8_t *p=read->mapped;
    unsigned mask=0,wantmask=0,bad=0,guard=0;
    for(unsigned i=0;i<16;i++){
        uint8_t ideal[4];reference((int)fmt,(int)mode,(int)(i%4),(int)(i/4),ideal);
        if(vs^ss)swap_ra(ideal);
        int keep=strict?ideal[3]>cutoff:ideal[3]>=cutoff;
        wantmask|=(unsigned)keep<<i;
        int actual=memcmp(p+16+4*i,marker,4)==0;
        mask|=(unsigned)actual<<i;
        bad+=memcmp(p+16+4*i,keep?marker:bg,4)!=0;
    }
    for(unsigned i=0;i<96;i++)if(i<16||i>=80)guard+=p[i]!=0xa5;
    printf("BCT_DRAW phase=%s mode=%u test=%u cutoff=%u strict=%u mask=%04x expected=%04x bad=%u guard_bad=%u pixels=",phases[ph],mode,test,cutoff,strict,mask,wantmask,bad,guard);
    for(unsigned i=16;i<80;i++)printf("%02x",(unsigned)p[i]);
    puts("");
    REQUIRE(!bad&&!guard&&mask==wantmask);
    *result=mask;
    return 0;
}
static int run(VkPhysicalDevice physical,VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkSampler sampler){
    Image im={0};VkImageView views[2][2]={0};RasterStage s={0};Buffer read={0};
    REQUIRE(make_image_usage(d,mp,formats[0],usage,VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT,&im)==0);
    views[0][0]=im.view;
    for(unsigned fmt=0;fmt<2;fmt++)for(unsigned sw=0;sw<2;sw++){
        if(fmt||sw){
            VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=im.image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=formats[fmt],
                .components={sw?VK_COMPONENT_SWIZZLE_A:VK_COMPONENT_SWIZZLE_R,VK_COMPONENT_SWIZZLE_G,VK_COMPONENT_SWIZZLE_B,sw?VK_COMPONENT_SWIZZLE_R:VK_COMPONENT_SWIZZLE_A},
                .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
            VK(vkCreateImageView(d,&vi,NULL,&views[fmt][sw]));
        }
        for(unsigned j=0;j<2*fmt+sw;j++)REQUIRE(views[j/2][j%2]!=views[fmt][sw]);
        printf("BCT_VIEW format=%s swap=%u\n",format_names[fmt],sw);
    }
    REQUIRE(snapshot(d,q,cp,mp,&im,"shared",0)==0);
    REQUIRE(make_raster(physical,d,mp,&im,sampler,&s)==0);
    REQUIRE(make_buffer(d,mp,96,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&read)==0);
    unsigned masks[8][2][11]={0},draws=0,writes=1,bound=0;
    for(unsigned ph=0;ph<8;ph++){
        unsigned fmt=routes[ph][0],vs=routes[ph][1],ss=routes[ph][2],index=2*fmt+vs,changed=0;
        if(bound!=index){
            VkDescriptorImageInfo info={.sampler=sampler,.imageView=views[fmt][vs],.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
            VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s.set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&info};
            vkUpdateDescriptorSets(d,1,&wr,0,NULL);bound=index;writes++;changed=1;
        }
        printf("BCT_BIND phase=%s format=%s view_swap=%u shader_swap=%u changed=%u total_writes=%u\n",phases[ph],format_names[fmt],vs,ss,changed,writes);
        for(unsigned mode=0;mode<2;mode++)for(unsigned test=0;test<11;test++){
            REQUIRE(draw(d,q,cp,&s,&read,ph,mode,test,draws==0,&masks[ph][mode][test])==0);
            draws++;
        }
    }
    unsigned exact=0,restored=0;
    for(unsigned m=0;m<2;m++)for(unsigned t=0;t<11;t++){
        REQUIRE(masks[0][m][t]==masks[3][m][t]);
        REQUIRE(masks[1][m][t]==masks[2][m][t]);
        REQUIRE(masks[4][m][t]==masks[5][m][t]);
        REQUIRE(masks[3][m][t]==masks[6][m][t]);
        REQUIRE(masks[0][m][t]==masks[7][m][t]);
        exact+=5*16;restored+=16;
    }
    REQUIRE(draws==176&&writes==8&&exact==1760&&restored==352);
    REQUIRE(snapshot(d,q,cp,mp,&im,"shared",1)==0);
    free_buffer(d,&read);destroy_raster(d,&s);
    for(unsigned f=0;f<2;f++)for(unsigned sw=0;sw<2;sw++)vkDestroyImageView(d,views[f][sw],NULL);
    vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored BC3 fragment cutoff route",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties props[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,props);
        for(uint32_t j=0;j<count;j++)if(props[j].queueCount&&(props[j].queueFlags&VK_QUEUE_GRAPHICS_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    printf("BCT_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);



    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    for(int i=0;i<FORMATS;i++)for(int m=0;m<2;m++)
        REQUIRE(admit(physical,formats[i],format_names[i],!!f.textureCompressionBC,m?VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT:0));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionBC=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_LINEAR,.minFilter=VK_FILTER_LINEAR,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    REQUIRE(run(physical,d,q,cp,&mp,sampler)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("BCT_PASS images=1 views=4 draws=176 pixels=2816 exact_pair_pixels=1760 restored=352 raw_bytes=32 raw_guard_bytes=64 raster_guard_bytes=5632 image_writes=8 graphics=true");
    return 0;
}
