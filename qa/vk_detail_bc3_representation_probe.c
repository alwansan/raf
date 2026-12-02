/* Diagnostic only: compare BC3 and ideal CPU-decoded RGBA8 representations. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_detail_bc3_representation_spirv.h"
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
enum {W=8,H=8,PIXELS=64,VERTICES=4,INSTANCES=4,GUARD=16,BYTES=1024,TOTAL=1056,CASES=12,VB=48,IB=44,SB=288,RAW=284};
static const VkFormat fmt=VK_FORMAT_R32G32B32A32_UINT;
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const VkImageUsageFlags tex_usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const uint32_t clear[4]={9,13,17,21};
static const Vertex quad[4]={{0,0},{1,0},{0,1},{1,1}};
static const uint16_t indices[6]={0,1,3,0,3,2};
static const Instance authored[INSTANCES]={{{0,0,4,4},{200,44,80,255},{40,220,150,255},{1,2,19,128}},{{4,0,4,4},{24,180,64,128},{180,92,32,128},{3,0,7,64}},{{0,4,4,4},{40,160,208,192},{224,48,64,192},{1,1,9,96}},{{4,4,4,4},{96,200,24,255},{216,80,40,255},{3,2,11,128}}};
_Static_assert(VB==sizeof(quad)+2*GUARD&&IB==sizeof(indices)+2*GUARD&&SB==sizeof(authored)+2*GUARD&&RAW==3*(64+16+4)+2*GUARD,"guarded sizes");
/* One block per layer and level, including 2x2/1x1 mip tails.
 * Authored RGB565 endpoints have only zero/full components. All palette
 * interpolation and the six-alpha BC3 mode have integral byte values.
 * The independently generated byte manifest fixes the exact block ordering. */
static const uint8_t manifest[144]={
    0x00,0xff,0x88,0x36,0xd6,0x3e,0x12,0x8d,0x00,0xf8,0xff,0x07,0xe4,0x4e,0xe4,0x4e,
    0x00,0xff,0x63,0xed,0x23,0xd1,0xc8,0xfa,0xe0,0x07,0x1f,0xf8,0x39,0x93,0x39,0x93,
    0x00,0xff,0x3e,0x12,0x8d,0xac,0x7f,0x44,0x1f,0x00,0xe0,0xff,0x4e,0xe4,0x4e,0xe4,
    0x00,0xff,0x1a,0x5b,0x1f,0x88,0x36,0xd6,0x1f,0x00,0xe0,0xff,0x4e,0xe4,0x4e,0xe4,
    0x00,0xff,0xf5,0x81,0x68,0x63,0xed,0x23,0xff,0x07,0xff,0xff,0x93,0x39,0x93,0x39,
    0x00,0xff,0x88,0x36,0xd6,0x3e,0x12,0x8d,0x1f,0xf8,0x00,0x00,0xe4,0x4e,0xe4,0x4e,
    0x00,0xff,0xac,0x7f,0x44,0x1a,0x5b,0x1f,0x1f,0xf8,0x00,0x00,0xe4,0x4e,0xe4,0x4e,
    0x00,0xff,0x47,0xa4,0xb1,0xf5,0x81,0x68,0xe0,0xff,0x00,0xf8,0x39,0x93,0x39,0x93,
    0x00,0xff,0x1a,0x5b,0x1f,0x88,0x36,0xd6,0xff,0xff,0xe0,0x07,0x4e,0xe4,0x4e,0xe4,
};
static void make_block(unsigned l,unsigned mip,uint8_t block[16]){
    const unsigned rgb[8]={0xf800,0x07e0,0x001f,0x07ff,0xf81f,0xffe0,0xffff,0};
    unsigned c0=rgb[(l+2*mip)%8],c1=rgb[(l+2*mip+3)%8];
    uint64_t ap=0;uint32_t cp=0;
    block[0]=0;block[1]=255;
    for(unsigned y=0;y<4;y++)for(unsigned x=0;x<4;x++){
        unsigned i=4*y+x;
        ap|=(uint64_t)((x+3*y+3*l+2*mip)%8)<<(3*i);
        cp|=(uint32_t)((x+2*y+l+2*mip)%4)<<(2*i);
    }
    for(unsigned i=0;i<6;i++)block[2+i]=(uint8_t)(ap>>(8*i));
    block[8]=(uint8_t)c0;block[9]=(uint8_t)(c0>>8);block[10]=(uint8_t)c1;block[11]=(uint8_t)(c1>>8);
    for(unsigned i=0;i<4;i++)block[12+i]=(uint8_t)(cp>>(8*i));
}
static uint8_t sample_tex(unsigned l,unsigned mip,unsigned x,unsigned y,unsigned k,int srgb){
    const uint8_t *b=manifest+16*(3*mip+l);
    const unsigned alphas[8]={0,255,51,102,153,204,0,255};
    const unsigned masks[3]={0xf800,0x07e0,0x001f},linearized[4]={0,23,103,255};
    unsigned i=4*y+x;
    if(k==3){
        uint64_t a=0;for(unsigned n=0;n<6;n++)a|=(uint64_t)b[n+2]<<(8*n);
        return (uint8_t)alphas[(a>>(3*i))&7u];
    }
    uint32_t c=0;for(unsigned n=0;n<4;n++)c|=(uint32_t)b[n+12]<<(8*n);
    unsigned c0=(unsigned)b[8]+256u*b[9],c1=(unsigned)b[10]+256u*b[11];
    unsigned p0=(c0&masks[k])?255:0,p1=(c1&masks[k])?255:0;
    unsigned palette[4]={p0,p1,(2*p0+p1)/3,(p0+2*p1)/3};
    unsigned p=palette[(c>>(2*i))&3u];
    return (uint8_t)(srgb?linearized[p/85]:p);
}
static void reference(int m,unsigned i,uint32_t v[4]){
    unsigned x=i%8,y=i/8,j=x/4+2*(y/4);
    const Instance *a=&authored[j];unsigned f=a->meta[0],l=m==4?(a->meta[1]+1)%3:a->meta[1];
    unsigned mip=m==1?0:m==2?2:m==3?(j%3+1)%3:j%3;
    unsigned t[4],p[4];
    for(unsigned k=0;k<4;k++){t[k]=(a->healthy[k]*(4-f)+a->dry[k]*f+2)/4;p[k]=sample_tex(l,mip,(x%4)>>mip,(m==5?3-y%4:y%4)>>mip,k,m!=7);}
    unsigned eff=m==6?p[3]:(p[3]*t[3]+127)/255,cut=a->meta[3];
    const unsigned boundary[4]={153,102,192,204};
    if(m>=9)cut=boundary[j];
    if(m==10?eff<=cut:eff<cut){memcpy(v,clear,sizeof(clear));return;}
    for(unsigned k=0;k<3;k++)v[k]=(p[k]*t[k]+127)/255;
    v[3]=UINT32_C(0x80000000)|(j<<24)|(mip<<20)|(l<<16)|(a->meta[2]<<8)|eff;
}
static const VkFormat formats[4]={VK_FORMAT_BC3_SRGB_BLOCK,VK_FORMAT_BC3_UNORM_BLOCK,VK_FORMAT_R8G8B8A8_SRGB,VK_FORMAT_R8G8B8A8_UNORM};
static const char *encodings[4]={"BC3_SRGB","BC3_UNORM","RGBA8_SRGB","RGBA8_UNORM"};
static const unsigned format_for_mode[CASES]={0,1,2,3,0,2,0,2,0,2,0,2};
static const uint8_t decoded_manifest[252]={
    0xff,0x00,0x00,0x00,0x00,0xff,0xff,0xff,0xaa,0x55,0x55,0x33,
    0x55,0xaa,0xaa,0x66,0xaa,0x55,0x55,0x66,0x55,0xaa,0xaa,0x99,
    0xff,0x00,0x00,0xcc,0x00,0xff,0xff,0x00,0xff,0x00,0x00,0x00,
    0x00,0xff,0xff,0xff,0xaa,0x55,0x55,0x00,0x55,0xaa,0xaa,0xff,
    0xaa,0x55,0x55,0xff,0x55,0xaa,0xaa,0x33,0xff,0x00,0x00,0x66,
    0x00,0xff,0xff,0x99,0xff,0x00,0xff,0x66,0x55,0xaa,0x55,0x99,
    0xaa,0x55,0xaa,0xcc,0x00,0xff,0x00,0x00,0xaa,0x55,0xaa,0x00,
    0x00,0xff,0x00,0xff,0xff,0x00,0xff,0x00,0x55,0xaa,0x55,0xff,
    0xff,0x00,0xff,0xff,0x55,0xaa,0x55,0x33,0xaa,0x55,0xaa,0x66,
    0x00,0xff,0x00,0x99,0xaa,0x55,0xaa,0x99,0x00,0xff,0x00,0xcc,
    0xff,0x00,0xff,0x00,0x55,0xaa,0x55,0xff,0x55,0x55,0xaa,0x00,
    0xaa,0xaa,0x55,0xff,0x00,0x00,0xff,0x00,0xff,0xff,0x00,0xff,
    0x00,0x00,0xff,0xff,0xff,0xff,0x00,0x33,0x55,0x55,0xaa,0x66,
    0xaa,0xaa,0x55,0x99,0x55,0x55,0xaa,0x99,0xaa,0xaa,0x55,0xcc,
    0x00,0x00,0xff,0x00,0xff,0xff,0x00,0xff,0x00,0x00,0xff,0xff,
    0xff,0xff,0x00,0x00,0x55,0x55,0xaa,0xff,0xaa,0xaa,0x55,0x33,
    0x55,0x55,0xaa,0x33,0xaa,0xaa,0x55,0x66,0x00,0x00,0xff,0xcc,
    0xff,0xff,0x00,0x00,0xaa,0xff,0xff,0xcc,0x00,0xff,0xff,0x00,
    0xff,0xff,0xff,0x00,0x55,0xff,0xff,0xff,0xff,0x00,0xff,0x00,
    0x00,0x00,0x00,0xff,0xaa,0x00,0xaa,0x66,0x55,0x00,0x55,0x99,
    0xff,0x00,0xff,0x99,0xff,0x00,0x00,0xff,0xaa,0xff,0xaa,0x33,
};
_Static_assert(sizeof(manifest)==144&&sizeof(decoded_manifest)==252,"manifest sizes");
static int admit(VkPhysicalDevice pd){
    VkFormatProperties fp,xy;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R16G16_UINT,&xy);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=W&&ip.maxExtent.height>=H&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT)&&!!(xy.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&!!(fp.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT);
    printf("VDY_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=%d admitted=%d\n",(int)r,ok);
    for(unsigned k=0;k<4;k++){
        VkFormatProperties tp;VkImageFormatProperties it={0};
        vkGetPhysicalDeviceFormatProperties(pd,formats[k],&tp);
        VkResult rt=vkGetPhysicalDeviceImageFormatProperties(pd,formats[k],VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,tex_usage,0,&it);
        VkFormatFeatureFlags tn=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        int tok=rt==VK_SUCCESS&&(tp.optimalTilingFeatures&tn)==tn&&it.maxExtent.width>=4&&it.maxExtent.height>=4&&it.maxArrayLayers>=3&&it.maxMipLevels>=3&&!!(it.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
        printf("VDY_TEX format=%s layers=3 mips=3 query=%d admitted=%d\n",encodings[k],(int)rt,tok);ok=ok&&tok;
    }
    return ok;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    ColorStage s={0};Image im={0},tex[4]={0};Buffer vertex={0},index={0},inst={0},out={0},src={0},raw={0};
    VkDescriptorSetLayoutBinding bind={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&bind};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    REQUIRE(make_color(d,fmt,ds,&s)==0&&make_image_usage(d,mp,fmt,usage,8,1,1,&im)==0);
    for(unsigned k=0;k<4;k++){REQUIRE(make_image_usage(d,mp,formats[k],tex_usage,4,3,3,&tex[k])==0);}
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    uint8_t compressed[144],decoded[252];
    for(unsigned mip=0;mip<3;mip++)for(unsigned l=0;l<3;l++)
        make_block(l,mip,compressed+48*mip+16*l);
    REQUIRE(memcmp(compressed,manifest,sizeof(manifest))==0);
    puts("VDY_MANIFEST blocks=9 bytes=144 bad=0");
    unsigned cursor=0;
    for(unsigned mip=0;mip<3;mip++)for(unsigned l=0;l<3;l++)
        for(unsigned y=0;y<(4u>>mip);y++)for(unsigned x=0;x<(4u>>mip);x++)
            for(unsigned k=0;k<4;k++)decoded[cursor++]=sample_tex(l,mip,x,y,k,0);
    REQUIRE(cursor==sizeof(decoded)&&memcmp(decoded,decoded_manifest,sizeof(decoded))==0);
    printf("VDY_DECODED bytes=252 manifest=");
    for(unsigned i=0;i<sizeof(decoded);i++)printf("%02x",(unsigned)decoded[i]);
    puts(" bad=0");
    for(unsigned k=0;k<4;k++){
        uint8_t payload[RAW];memset(payload,0xa5,RAW);
        unsigned n=k<2?144u:252u;
        memcpy(payload+GUARD,k<2?compressed:decoded,n);
        VkBufferImageCopy tr[3]={0};
        const unsigned offsets[3]={0,192,240};
        for(unsigned mip=0;mip<3;mip++){
            unsigned side=4u>>mip;
            tr[mip]=(VkBufferImageCopy){.bufferOffset=GUARD+(k<2?48*mip:offsets[mip]),.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=mip,.layerCount=3},.imageExtent={side,side,1}};
        }
        memcpy(src.mapped,payload,RAW);REQUIRE(sync_host(d,&src,0)==0);
        memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&raw,0)==0);
        VkCommandBuffer up;REQUIRE(begin_cb(d,cp,&up)==0);
        barrier(up,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        barrier(up,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(up,tex[k].image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
        vkCmdCopyBufferToImage(up,src.buffer,tex[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,3,tr);
        image_barrier(up,tex[k].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
        vkCmdCopyImageToBuffer(up,tex[k].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,3,tr);
        image_barrier(up,tex[k].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,3,3);
        barrier(up,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,up)==0&&sync_host(d,&raw,1)==0&&memcmp(payload,raw.mapped,RAW)==0&&memcmp(payload,src.mapped,RAW)==0);
        printf("VDY_RAW format=%s texture_bytes=%u mip_bytes=%s guard_bytes=%u bad=0\n",encodings[k],n,k<2?"48,48,48":"192,48,12",RAW-n);
    }
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=4};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=4,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[4]={ds,ds,ds,ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=4,.pSetLayouts=layouts};
    VkDescriptorSet sets[4];VK(vkAllocateDescriptorSets(d,&da,sets));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    for(unsigned k=0;k<4;k++){
        VkDescriptorImageInfo ii={.sampler=sampler,.imageView=tex[k].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[k],.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
        vkUpdateDescriptorSets(d,1,&wr,0,NULL);
    }
    REQUIRE(make_buffer(d,mp,VB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vertex)==0&&make_buffer(d,mp,IB,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&index)==0);
    REQUIRE(make_buffer(d,mp,SB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&inst)==0&&make_buffer(d,mp,TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&out)==0);
    uint8_t vb[VB],ib[IB],sb[SB];memset(vb,0xa5,VB);memset(ib,0xa5,IB);memset(sb,0xa5,SB);
    memcpy(vb+GUARD,quad,sizeof(quad));memcpy(ib+GUARD,indices,sizeof(indices));memcpy(sb+GUARD,authored,sizeof(authored));
    memcpy(vertex.mapped,vb,VB);memcpy(index.mapped,ib,IB);memcpy(inst.mapped,sb,SB);
    REQUIRE(sync_host(d,&vertex,0)==0&&sync_host(d,&index,0)==0&&sync_host(d,&inst,0)==0);
    puts("VDY_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96");
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=1,.pAttachments=&im.view,.width=W,.height=H,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    uint32_t raw_baseline[2][PIXELS*4]={0};
    uint32_t boundary_pixels[2][PIXELS*4]={0};
    for(int mode=0;mode<CASES;mode++){
        const unsigned n=INSTANCES,first=0;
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
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.layout,0,1,&sets[format_for_mode[mode]],0,NULL);uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,s.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,4,&push);
        vkCmdDrawIndexed(cb,6,n,0,0,first);vkCmdEndRenderPass(cb);
        image_barrier(cb,im.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
        VkBufferImageCopy region={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={W,H,1}};
        vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.buffer,1,&region);
        barrier(cb,out.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0);
        const uint8_t *raw=out.mapped;const uint32_t *got=(const uint32_t *)(raw+GUARD);
        unsigned guards=0,input_bad=memcmp(vertex.mapped,vb,VB)!=0||memcmp(index.mapped,ib,IB)!=0||memcmp(inst.mapped,sb,SB)!=0;
        for(unsigned i=0;i<TOTAL;i++)if(i<GUARD||i>=GUARD+BYTES)guards+=raw[i]!=0xa5;
        REQUIRE(!guards&&!input_bad);
        if(mode<6){
            unsigned rgb_bad=0,alpha_bad=0,texel_bad=0,max_rgb=0,max_alpha=0;
            for(unsigned i=0;i<63;i++){
                unsigned mip=i<48?0:i<60?1:2,offset=mip==0?0:mip==1?48:60,side=4u>>mip;
                unsigned rel=i-offset,l=rel/(side*side),j=rel%(side*side),x=j%side,y=j/side;
                const uint32_t *p=got+4*i;unsigned v[4],want[4],rb=0,ab=0;
                for(unsigned k=0;k<4;k++){
                    float z;memcpy(&z,&p[k],sizeof(z));REQUIRE(isfinite(z)&&z>=0.f&&z<=1.f);
                    v[k]=(unsigned)floor((double)z*255.0+0.5);want[k]=sample_tex(l,mip,x,y,k,(format_for_mode[mode]%2)==0);
                    unsigned err=v[k]>want[k]?v[k]-want[k]:want[k]-v[k];
                    if(k<3){rb|=err!=0;if(err>max_rgb)max_rgb=err;}else{ab=err!=0;if(err>max_alpha)max_alpha=err;}
                }
                rgb_bad+=rb;alpha_bad+=ab;texel_bad+=rb||ab;
                printf("VDY_SAMPLE mode=%d i=%u mip=%u layer=%u x=%u y=%u bits=%08x,%08x,%08x,%08x rounded=%u,%u,%u,%u ideal=%u,%u,%u,%u\n",mode,i,mip,l,x,y,p[0],p[1],p[2],p[3],v[0],v[1],v[2],v[3],want[0],want[1],want[2],want[3]);
            }
            const uint32_t sentinel[4]={UINT32_C(0x11223344),UINT32_C(0x55667788),UINT32_C(0x99aabbcc),UINT32_C(0xddeeff00)};
            REQUIRE(memcmp(got+4*63,sentinel,sizeof(sentinel))==0);
            unsigned repeat_bad=0;if(mode==0||mode==2)memcpy(raw_baseline[mode/2],got,BYTES);
            if(mode>=4){for(unsigned i=0;i<PIXELS;i++)repeat_bad+=memcmp(got+4*i,raw_baseline[mode-4]+4*i,4*sizeof(uint32_t))!=0;}
            printf("VDY_REPORT mode=%d samples=63 rgb_bad=%u alpha_bad=%u texel_bad=%u max_rgb=%u max_alpha=%u repeat_bad=%u sentinel_bad=0 guard_bad=0 input_bad=0\n",mode,rgb_bad,alpha_bad,texel_bad,max_rgb,max_alpha,repeat_bad);
            REQUIRE(repeat_bad==0);
        }else{
            const int m=mode-6,variant=m<2?0:9;
            unsigned bad=0,rgb=0,tag=0,coverage=0,lost=0,gained=0,iv=0,gv=0,restore_bad=0;
            for(unsigned i=0;i<PIXELS;i++){
                uint32_t want[4];reference(variant,i,want);const uint32_t *p=got+4*i;
                unsigned pv=!!(p[3]&UINT32_C(0x80000000)),wv=!!(want[3]&UINT32_C(0x80000000));
                bad+=memcmp(p,want,sizeof(want))!=0;coverage+=pv!=wv;iv+=wv;gv+=pv;
                lost+=wv&&!pv;gained+=pv&&!wv;
                if(pv&&wv){rgb+=memcmp(p,want,3*sizeof(uint32_t))!=0;tag+=p[3]!=want[3];}
                if(m>=4)restore_bad+=memcmp(p,boundary_pixels[m-4]+4*i,4*sizeof(uint32_t))!=0;
                printf("VDY_PIXEL case=%d i=%u got=%u,%u,%u,%u ideal=%u,%u,%u,%u\n",m,i,p[0],p[1],p[2],p[3],want[0],want[1],want[2],want[3]);
            }
            if(m==2||m==3)memcpy(boundary_pixels[m-2],got,BYTES);
            printf("VDY_CASE case=%d pixels=64 ideal_visible=%u actual_visible=%u strict_bad=%u rgb_bad=%u tag_bad=%u coverage_bad=%u lost=%u gained=%u restored_bad=%u guard_bad=0 input_bad=0\n",m,iv,gv,bad,rgb,tag,coverage,lost,gained,restore_bad);
            REQUIRE(restore_bad==0);
        }
    }
    vkDestroyFramebuffer(d,fb,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroySampler(d,sampler,NULL);for(unsigned k=0;k<4;k++){vkDestroyImageView(d,tex[k].view,NULL);vkDestroyImage(d,tex[k].image,NULL);vkFreeMemory(d,tex[k].memory,NULL);}free_buffer(d,&src);free_buffer(d,&raw);free_buffer(d,&out);free_buffer(d,&inst);free_buffer(d,&index);free_buffer(d,&vertex);
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    vkDestroyPipeline(d,s.pipe,NULL);vkDestroyShaderModule(d,s.vs,NULL);vkDestroyShaderModule(d,s.fs,NULL);vkDestroyPipelineLayout(d,s.layout,NULL);vkDestroyRenderPass(d,s.pass,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    puts("VDY_MEASURED draws=12 raw_samples=378 composition_cases=6 composition_pixels=384 raw_words=1512 sentinel_pixels=6 strict_acceptance=false");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored detail BC3 raw sample diagnostic",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VDY_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxFramebufferWidth>=W&&props.limits.maxFramebufferHeight>=H&&props.limits.maxVertexInputBindings>=2&&props.limits.maxVertexInputAttributes>=5&&props.limits.maxVertexInputBindingStride>=sizeof(Instance)&&props.limits.maxVertexInputAttributeOffset>=offsetof(Instance,meta)&&props.limits.maxPushConstantsSize>=4);



    VkPhysicalDeviceFeatures features={0};vkGetPhysicalDeviceFeatures(physical,&features);
    printf("VDY_FEATURE textureCompressionBC=%u\n",features.textureCompressionBC);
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
