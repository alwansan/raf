/* Immutable BC3 endpoint chains, selected two-draw consumer rebind and cutout rollback. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_detail_chain_raster_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t extent,uint32_t layers,uint32_t mips,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={extent,extent,1},.mipLevels=mips,.arrayLayers=layers,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .viewType=layers==1?VK_IMAGE_VIEW_TYPE_2D:VK_IMAGE_VIEW_TYPE_2D_ARRAY,.format=format,
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=mips,.layerCount=layers}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to,uint32_t layers,uint32_t mips) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=mips,.layerCount=layers}};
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


#include <stddef.h>
typedef struct {uint16_t x,y;} Vertex;
typedef struct {uint32_t rect[4],healthy[4],dry[4],meta[4];} Instance;
_Static_assert(sizeof(Vertex)==4&&sizeof(Instance)==64&&offsetof(Instance,healthy)==16&&offsetof(Instance,dry)==32&&offsetof(Instance,meta)==48,"instance ABI");
typedef struct {VkRenderPass pass;VkPipelineLayout layout;VkPipeline pipe;VkShaderModule vs,fs;} ColorStage;
static int make_color(VkDevice d,VkFormat fmt,VkDescriptorSetLayout ds,ColorStage *s){
    VkAttachmentDescription a={.format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&a,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(grid_vertex_spv),.pCode=grid_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vs));mi.codeSize=sizeof(grid_fragment_spv);mi.pCode=grid_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fs));
    VkPipelineShaderStageCreateInfo stages[]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=s->vs,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=s->fs,.pName="main"}};
    VkVertexInputBindingDescription binding[]={{.binding=0,.stride=sizeof(Vertex),.inputRate=VK_VERTEX_INPUT_RATE_VERTEX},{.binding=1,.stride=sizeof(Instance),.inputRate=VK_VERTEX_INPUT_RATE_INSTANCE}};
    VkVertexInputAttributeDescription attrs[]={
        {.location=0,.binding=0,.format=VK_FORMAT_R16G16_UINT,.offset=0},
        {.location=1,.binding=1,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Instance,rect)},
        {.location=2,.binding=1,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Instance,healthy)},
        {.location=3,.binding=1,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Instance,dry)},
        {.location=4,.binding=1,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Instance,meta)}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,.vertexBindingDescriptionCount=2,.pVertexBindingDescriptions=binding,.vertexAttributeDescriptionCount=5,.pVertexAttributeDescriptions=attrs};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport vp={.width=8,.height=8,.maxDepth=1};
    VkPipelineViewportStateCreateInfo vs={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,.viewportCount=1,.pViewports=&vp,.scissorCount=1};
    VkDynamicState dyn=VK_DYNAMIC_STATE_SCISSOR;
    VkPipelineDynamicStateCreateInfo dy={.sType=VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,.dynamicStateCount=1,.pDynamicStates=&dyn};
    VkPipelineRasterizationStateCreateInfo rs={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,.polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState ba={.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT};
    VkPipelineColorBlendStateCreateInfo bs={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,.attachmentCount=1,.pAttachments=&ba};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,.pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,.pColorBlendState=&bs,.pDynamicState=&dy,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipe));return 0;
}
enum {W=8,H=8,PIXELS=64,VERTICES=4,INSTANCES=4,GUARD=16,BYTES=1024,TOTAL=1056,CASES=8,VB=48,IB=44,SB=288,RAW=176};
static const VkFormat fmt=VK_FORMAT_R32G32B32A32_UINT;
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const VkImageUsageFlags tex_usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const char *names[CASES]={"baseline","baseline_mip0","selected","selected_mip0","broad_control","selected_inverse","restored","restored_mip0"};
static const unsigned routes[CASES][3]={{0,0,0},{0,0,1},{1,0,0},{1,0,1},{1,1,0},{0,1,0},{0,0,0},{0,0,1}};
static const unsigned counts[CASES][10]={{24,0,0,0,0,16,8,0,0,0},{32,0,0,0,0,32,0,0,0,0},{24,16,16,0,0,16,8,0,16,0},{32,0,0,0,0,32,0,0,0,0},{40,32,32,0,0,16,8,16,16,16},{40,16,16,0,0,16,8,16,0,16},{24,0,0,0,0,16,8,0,0,0},{32,0,0,0,0,32,0,0,0,0}};
static const uint32_t clear[4]={9,13,17,21};
static const Vertex quad[4]={{0,0},{1,0},{0,1},{1,1}};
static const uint16_t indices[6]={0,1,3,0,3,2};
static const Instance authored[INSTANCES]={{{0,0,4,4},{200,44,80,255},{40,220,150,255},{1,2,19,128}},{{4,0,4,4},{24,180,64,128},{180,92,32,128},{3,0,7,64}},{{0,4,4,4},{40,160,208,192},{224,48,64,192},{1,1,9,96}},{{4,4,4,4},{96,200,24,255},{216,80,40,255},{3,2,11,128}}};
_Static_assert(VB==sizeof(quad)+2*GUARD&&IB==sizeof(indices)+2*GUARD&&SB==sizeof(authored)+2*GUARD&&RAW==3*3*16+2*GUARD,"guarded sizes");
/* Two independently packed endpoint-only BC3_UNORM chains.
 * Same 48 base bytes, deliberately inverted lower endpoint indices. */
static const uint8_t manifest[2][144]={
    {0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44},
    {0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xff,0x00,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xff,0x00,0x41,0x80,0x20,0x41,0x80,0x20,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11}
};
static void make_block(unsigned kind,unsigned l,unsigned mip,uint8_t block[16]){
    uint64_t ap=0;uint32_t cp=0;
    block[0]=255;block[1]=0;
    for(unsigned y=0;y<4;y++)for(unsigned x=0;x<4;x++){
        unsigned i=4*y+x,a=(x+y+l+mip)&1u,r=(x+2*y+l+mip)&1u;
        if(kind&&mip){a^=1u;r^=1u;}
        ap|=(uint64_t)a<<(3*i);cp|=r<<(2*i);
    }
    for(unsigned i=0;i<6;i++)block[2+i]=(uint8_t)(ap>>(8*i));
    block[8]=0;block[9]=248;block[10]=224;block[11]=7;
    for(unsigned i=0;i<4;i++)block[12+i]=(uint8_t)(cp>>(8*i));
}
static void reference(int mode,unsigned i,uint32_t v[4]){
    unsigned x=i%8,y=i/8,j=x/4+2*(y/4),kind=routes[mode][j/2];
    const Instance *a=&authored[j];unsigned f=a->meta[0],l=a->meta[1],mip=routes[mode][2]?0:j%3;
    unsigned sx=(x%4)>>mip,sy=(y%4)>>mip,ap=(sx+sy+l+mip)&1u,r=(sx+2*sy+l+mip)&1u;
    if(kind&&mip){ap^=1u;r^=1u;}
    unsigned t[4],p[4]={r?0u:255u,r?255u:0u,0u,ap?0u:255u};
    for(unsigned k=0;k<4;k++)t[k]=(a->healthy[k]*(4-f)+a->dry[k]*f+2)/4;
    unsigned eff=(p[3]*t[3]+127)/255;
    if(eff<a->meta[3]){memcpy(v,clear,sizeof(clear));return;}
    for(unsigned k=0;k<3;k++)v[k]=(p[k]*t[k]+127)/255;
    v[3]=UINT32_C(0x80000000)|(j<<24)|(mip<<20)|(l<<16)|(a->meta[2]<<8)|eff;
}
static int admit(VkPhysicalDevice pd){
    VkFormatProperties fp,xy;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R16G16_UINT,&xy);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=W&&ip.maxExtent.height>=H&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT)&&!!(xy.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&!!(fp.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT);
    printf("VDC_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=%d admitted=%d\n",(int)r,ok);
    {
        VkFormatProperties tp;VkImageFormatProperties it={0};
        vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_BC3_UNORM_BLOCK,&tp);
        VkResult rt=vkGetPhysicalDeviceImageFormatProperties(pd,VK_FORMAT_BC3_UNORM_BLOCK,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,tex_usage,0,&it);
        VkFormatFeatureFlags tn=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        int tok=rt==VK_SUCCESS&&(tp.optimalTilingFeatures&tn)==tn&&it.maxExtent.width>=4&&it.maxExtent.height>=4&&it.maxArrayLayers>=3&&it.maxMipLevels>=3&&!!(it.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
        printf("VDC_TEX format=BC3_UNORM layers=3 mips=3 query=%d admitted=%d\n",(int)rt,tok);ok=ok&&tok;
    }
    return ok;
}
static int snapshot_chain(VkDevice d,VkQueue q,VkCommandPool cp,Image *tex,Buffer *src,Buffer *raw,unsigned kind,int final){
    uint8_t payload[RAW];memset(payload,0xa5,RAW);
    for(unsigned mip=0;mip<3;mip++)for(unsigned l=0;l<3;l++)make_block(kind,l,mip,payload+GUARD+48*mip+16*l);
    REQUIRE(memcmp(payload+GUARD,manifest[kind],144)==0);
    VkBufferImageCopy tr[3]={0};
    for(unsigned mip=0;mip<3;mip++){
        unsigned side=4u>>mip;
        tr[mip]=(VkBufferImageCopy){.bufferOffset=GUARD+48*mip,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=mip,.layerCount=3},.imageExtent={side,side,1}};
    }
    memset(raw->mapped,0xa5,RAW);REQUIRE(sync_host(d,raw,0)==0);
    if(!final){memcpy(src->mapped,payload,RAW);REQUIRE(sync_host(d,src,0)==0);}
    VkCommandBuffer up;REQUIRE(begin_cb(d,cp,&up)==0);
    barrier(up,raw->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    if(!final){
        barrier(up,src->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(up,tex->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
        vkCmdCopyBufferToImage(up,src->buffer,tex->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,3,tr);
        image_barrier(up,tex->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
    }else{
        image_barrier(up,tex->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
    }
    vkCmdCopyImageToBuffer(up,tex->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw->buffer,3,tr);
    image_barrier(up,tex->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,3,3);
    barrier(up,raw->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,up)==0&&sync_host(d,raw,1)==0&&memcmp(payload,raw->mapped,RAW)==0&& (final||memcmp(payload,src->mapped,RAW)==0));
    printf("VDC_RAW chain=%u phase=%s bytes=144 guard_bytes=32 bad=0\n",kind,final?"final":"initial");
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    ColorStage s={0};Image im={0},tex[2]={0};Buffer vertex={0},index={0},inst={0},out={0},src={0},raw={0};
    VkDescriptorSetLayoutBinding bind={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&bind};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    REQUIRE(make_color(d,fmt,ds,&s)==0&&make_image_usage(d,mp,fmt,usage,8,1,1,&im)==0);
    for(unsigned k=0;k<2;k++){REQUIRE(make_image_usage(d,mp,VK_FORMAT_BC3_UNORM_BLOCK,tex_usage,4,3,3,&tex[k])==0);}
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    REQUIRE(memcmp(manifest[0],manifest[1],48)==0);
    puts("VDC_MANIFEST chains=2 blocks_each=9 bytes_each=144 shared_base=48 lower_diff=30,30");
    for(unsigned k=0;k<2;k++)REQUIRE(snapshot_chain(d,q,cp,&tex[k],&src,&raw,k,0)==0);
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=2};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=2,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[2]={ds,ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=2,.pSetLayouts=layouts};
    VkDescriptorSet sets[2];VK(vkAllocateDescriptorSets(d,&da,sets));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    REQUIRE(make_buffer(d,mp,VB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vertex)==0&&make_buffer(d,mp,IB,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&index)==0);
    REQUIRE(make_buffer(d,mp,SB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&inst)==0&&make_buffer(d,mp,TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&out)==0);
    uint8_t vb[VB],ib[IB],sb[SB];memset(vb,0xa5,VB);memset(ib,0xa5,IB);memset(sb,0xa5,SB);
    memcpy(vb+GUARD,quad,sizeof(quad));memcpy(ib+GUARD,indices,sizeof(indices));memcpy(sb+GUARD,authored,sizeof(authored));
    memcpy(vertex.mapped,vb,VB);memcpy(index.mapped,ib,IB);memcpy(inst.mapped,sb,SB);
    REQUIRE(sync_host(d,&vertex,0)==0&&sync_host(d,&index,0)==0&&sync_host(d,&inst,0)==0);
    puts("VDC_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96");
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=1,.pAttachments=&im.view,.width=W,.height=H,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    uint32_t baseline[2][PIXELS*4]={0};
    unsigned bound[2]={2,2},updates=0;
    for(int mode=0;mode<CASES;mode++){
        unsigned changed=0;
        for(unsigned slot=0;slot<2;slot++)if(bound[slot]!=routes[mode][slot]){
            bound[slot]=routes[mode][slot];
            VkDescriptorImageInfo ii={.sampler=sampler,.imageView=tex[bound[slot]].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
            VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[slot],.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
            vkUpdateDescriptorSets(d,1,&wr,0,NULL);changed++;
        }
        updates+=changed;
        printf("VDC_BIND name=%s slot0=%u slot1=%u force0=%u writes=%u total_writes=%u\n",names[mode],bound[0],bound[1],routes[mode][2],changed,updates);
        memset(out.mapped,0xa5,TOTAL);REQUIRE(sync_host(d,&out,0)==0);
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        barrier(cb,vertex.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,inst.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,index.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_INDEX_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,out.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im.image,mode?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,mode?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,mode?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,1,1);
        VkClearValue bg={.color={.uint32={9,13,17,21}}};
        VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s.pass,.framebuffer=fb,.renderArea={.extent={W,H}},.clearValueCount=1,.pClearValues=&bg};
        vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.pipe);
        VkRect2D rect={.extent={W,H}};vkCmdSetScissor(cb,0,1,&rect);
        VkBuffer buffers[2]={vertex.buffer,inst.buffer};VkDeviceSize offsets[2]={GUARD,GUARD};vkCmdBindVertexBuffers(cb,0,2,buffers,offsets);vkCmdBindIndexBuffer(cb,index.buffer,GUARD,VK_INDEX_TYPE_UINT16);
        uint32_t push=routes[mode][2];vkCmdPushConstants(cb,s.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,4,&push);
        for(unsigned slot=0;slot<2;slot++){
            vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.layout,0,1,&sets[slot],0,NULL);
            vkCmdDrawIndexed(cb,6,2,0,0,2*slot);
        }
        vkCmdEndRenderPass(cb);
        image_barrier(cb,im.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
        VkBufferImageCopy region={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={W,H,1}};
        vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.buffer,1,&region);
        barrier(cb,out.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0);
        const uint8_t *raw=out.mapped;const uint32_t *got=(const uint32_t *)(raw+GUARD);
        unsigned bad=0,visible=0,delta=0,coverage=0,tint=0,tag=0,guards=0,restored=0,mip_vis[3]={0},slot_delta[2]={0};
        for(unsigned i=0;i<PIXELS;i++){
            uint32_t want[4],base[4];reference(mode,i,want);reference((int)routes[mode][2],i,base);const uint32_t *p=got+4*i;
            int pv=!!(p[3]&UINT32_C(0x80000000)),qv=!!(base[3]&UINT32_C(0x80000000));
            bad+=memcmp(p,want,sizeof(want))!=0;visible+=pv;
            if(pv){unsigned selected=(p[3]>>20)&3u;if(selected<3)mip_vis[selected]++;else bad++;}
            delta+=memcmp(p,base,sizeof(base))!=0;slot_delta[i>=32]+=memcmp(p,base,sizeof(base))!=0;coverage+=pv!=qv;
            if(pv&&qv){tint+=memcmp(p,base,3*sizeof(uint32_t))!=0;tag+=p[3]!=base[3];}
            if(mode>=6)restored+=memcmp(p,baseline[routes[mode][2]]+4*i,sizeof(want))!=0;
        }
        for(unsigned i=0;i<TOTAL;i++)if(i<GUARD||i>=GUARD+BYTES)guards+=raw[i]!=0xa5;
        unsigned input_bad=memcmp(vertex.mapped,vb,VB)!=0||memcmp(index.mapped,ib,IB)!=0||memcmp(inst.mapped,sb,SB)!=0;
        if(mode<2)memcpy(baseline[mode],got,BYTES);
        printf("VDC_CASE name=%s pixels=64 visible=%u delta=%u coverage_delta=%u rgb_delta=%u tag_delta=%u mip0=%u mip1=%u mip2=%u slot0_delta=%u slot1_delta=%u bad=%u guard_bad=%u input_bad=%u restored_bad=%u\n",names[mode],visible,delta,coverage,tint,tag,mip_vis[0],mip_vis[1],mip_vis[2],slot_delta[0],slot_delta[1],bad,guards,input_bad,restored);
        REQUIRE(visible==counts[mode][0]&&delta==counts[mode][1]&&coverage==counts[mode][2]&&tint==counts[mode][3]&&tag==counts[mode][4]&&mip_vis[0]==counts[mode][5]&&mip_vis[1]==counts[mode][6]&&mip_vis[2]==counts[mode][7]&&slot_delta[0]==counts[mode][8]&&slot_delta[1]==counts[mode][9]&&bad==0&&guards==0&&input_bad==0&&restored==0);
    }
    REQUIRE(updates==6);
    for(unsigned k=0;k<2;k++)REQUIRE(snapshot_chain(d,q,cp,&tex[k],&src,&raw,k,1)==0);
    vkDestroyFramebuffer(d,fb,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroySampler(d,sampler,NULL);for(unsigned k=0;k<2;k++){vkDestroyImageView(d,tex[k].view,NULL);vkDestroyImage(d,tex[k].image,NULL);vkFreeMemory(d,tex[k].memory,NULL);}free_buffer(d,&src);free_buffer(d,&raw);free_buffer(d,&out);free_buffer(d,&inst);free_buffer(d,&index);free_buffer(d,&vertex);
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    vkDestroyPipeline(d,s.pipe,NULL);vkDestroyShaderModule(d,s.vs,NULL);vkDestroyShaderModule(d,s.fs,NULL);vkDestroyPipelineLayout(d,s.layout,NULL);vkDestroyRenderPass(d,s.pass,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    puts("VDC_PASS cases=8 draws=16 submitted_instances=32 submitted_triangles=64 pixels=512 exact_words=2048 delta=64 restored=128 raw_bytes=576 guard_bytes=128 image_writes=6");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored detail BC3 chain raster",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VDC_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxFramebufferWidth>=W&&props.limits.maxFramebufferHeight>=H&&props.limits.maxVertexInputBindings>=2&&props.limits.maxVertexInputAttributes>=5&&props.limits.maxVertexInputBindingStride>=sizeof(Instance)&&props.limits.maxVertexInputAttributeOffset>=offsetof(Instance,meta)&&props.limits.maxPushConstantsSize>=4);



    VkPhysicalDeviceFeatures features={0};vkGetPhysicalDeviceFeatures(physical,&features);
    printf("VDC_FEATURE textureCompressionBC=%u\n",features.textureCompressionBC);
    REQUIRE(features.textureCompressionBC&&admit(physical));
    VkPhysicalDeviceFeatures enabled={.textureCompressionBC=VK_TRUE};
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&enabled};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    REQUIRE(run(d,q,cp,&mp)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
