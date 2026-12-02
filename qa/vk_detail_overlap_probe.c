/* Authored overlapping detail cutout raster and D32 readback. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_detail_overlap_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t extent,uint32_t layers,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={extent,extent,1},.mipLevels=1,.arrayLayers=layers,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .subresourceRange={.aspectMask=format==VK_FORMAT_D32_SFLOAT?VK_IMAGE_ASPECT_DEPTH_BIT:VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=layers}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to,uint32_t layers) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=layers}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}
static void depth_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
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


#include <stddef.h>
typedef struct {uint16_t x,y;} Vertex;
typedef struct {uint32_t rect[4],healthy[4],dry[4],meta[4];} Instance;
_Static_assert(sizeof(Vertex)==4&&sizeof(Instance)==64&&offsetof(Instance,healthy)==16&&offsetof(Instance,dry)==32&&offsetof(Instance,meta)==48,"instance ABI");
typedef struct {VkRenderPass pass;VkPipelineLayout layout;VkPipeline pipe[3];VkShaderModule vs,fs;} ColorStage;
static int make_color(VkDevice d,VkFormat fmt,VkDescriptorSetLayout ds,ColorStage *s){
    VkAttachmentDescription a[2]={{.format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL},
        {.format=VK_FORMAT_D32_SFLOAT,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL}};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference dr={.attachment=1,.layout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ref,.pDepthStencilAttachment=&dr};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=2,.pAttachments=a,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,.size=4};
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
    VkPipelineDepthStencilStateCreateInfo depth={.sType=VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO,.depthTestEnable=VK_TRUE,.depthWriteEnable=VK_TRUE,.depthCompareOp=VK_COMPARE_OP_LESS};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,.pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,.pDepthStencilState=&depth,.pColorBlendState=&bs,.pDynamicState=&dy,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipe[0]));
    depth.depthTestEnable=VK_FALSE;depth.depthWriteEnable=VK_FALSE;
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipe[1]));
    depth.depthTestEnable=VK_TRUE;
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipe[2]));return 0;
}
enum {W=8,H=8,PIXELS=64,VERTICES=4,INSTANCES=4,GUARD=16,BYTES=1024,TOTAL=1056,CASES=8,VB=48,IB=44,SB=288,RAW=224,DEPTH_BYTES=256,DEPTH_TOTAL=288};
static const VkFormat fmt=VK_FORMAT_R32G32B32A32_UINT;
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const VkImageUsageFlags tex_usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const char *names[CASES]={"normal","reverse_order","no_depth_test","no_depth_write","ignore_discard","strict_cutoff","swap_depth","restored"};
static const unsigned counts[CASES][6]={{32,17,15,0,0,0},{32,17,15,0,0,0},{32,0,32,17,32,32},{32,0,32,17,32,32},{32,32,0,15,15,15},{32,14,18,3,3,3},{32,0,32,17,15,32},{32,17,15,0,0,0}};
static const uint32_t clear[4]={9,13,17,21};
static const Vertex quad[4]={{0,0},{1,0},{0,1},{1,1}};
static const uint16_t indices[6]={0,1,3,0,3,2};
static const Instance authored[INSTANCES]={{{0,0,4,4},{200,44,80,255},{40,220,150,255},{1,2,19,128}},{{0,0,4,4},{24,180,64,128},{180,92,32,128},{3,0,7,0}},{{4,4,4,4},{40,160,208,192},{224,48,64,192},{1,1,9,96}},{{4,4,4,4},{96,200,24,255},{216,80,40,255},{3,2,11,0}}};
_Static_assert(VB==sizeof(quad)+2*GUARD&&IB==sizeof(indices)+2*GUARD&&SB==sizeof(authored)+2*GUARD&&RAW==3*64+2*GUARD,"guarded sizes");
static uint8_t sample_tex(unsigned l,unsigned x,unsigned y,unsigned k){
    const unsigned alphas[16]={0,63,64,127,128,129,191,255,32,96,160,224,1,126,130,254};
    const unsigned v[4]={17+53*l+11*x+7*y,23+37*l+5*x+13*y,31+29*l+17*x+3*y,alphas[(4*y+x+5*l)%16]};
    return (uint8_t)v[k];
}
static const uint32_t depth_bits[5]={0,UINT32_C(0x3e800000),0,UINT32_C(0x3f400000),UINT32_C(0x3f800000)};
static void reference(int m,unsigned i,uint32_t v[5]){
    unsigned x=i%8,y=i/8,z=4;
    memcpy(v,clear,sizeof(clear));
    for(unsigned k=0;k<INSTANCES;k++){
        unsigned j=m==1?(k^1u):k;const Instance *a=&authored[j];
        if(x<a->rect[0]||y<a->rect[1]||x>=a->rect[0]+4||y>=a->rect[1]+4)continue;
        unsigned f=a->meta[0],l=a->meta[1],t[4],p[4];
        for(unsigned q=0;q<4;q++){t[q]=(a->healthy[q]*(4-f)+a->dry[q]*f+2)/4;p[q]=sample_tex(l,x-a->rect[0],y-a->rect[1],q);}
        unsigned eff=(p[3]*t[3]+127)/255,cut=a->meta[3];
        if(m!=4&&(m==5?eff<=cut:eff<cut))continue;
        unsigned dep=((j%2)^(m==6?1u:0u))?3:1;
        if(m!=2&&dep>=z)continue;
        for(unsigned q=0;q<3;q++)v[q]=(p[q]*t[q]+127)/255;
        v[3]=UINT32_C(0x80000000)|(j<<24)|(l<<16)|(a->meta[2]<<8)|eff;
        if(m!=2&&m!=3)z=dep;
    }
    v[4]=depth_bits[z];
}
static const VkImageUsageFlags depth_usage=VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const VkPipelineStageFlags depth_stages=VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT|VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT;
static int admit(VkPhysicalDevice pd){
    VkFormatProperties fp,xy,tp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R16G16_UINT,&xy);vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R8G8B8A8_UINT,&tp);
    VkImageFormatProperties ip={0},it={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkResult rt=vkGetPhysicalDeviceImageFormatProperties(pd,VK_FORMAT_R8G8B8A8_UINT,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,tex_usage,0,&it);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT,tn=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=W&&ip.maxExtent.height>=H&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT)&&!!(xy.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&!!(fp.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT);
    int tok=rt==VK_SUCCESS&&(tp.optimalTilingFeatures&tn)==tn&&it.maxExtent.width>=4&&it.maxExtent.height>=4&&it.maxArrayLayers>=3&&!!(it.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VDO_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=%d admitted=%d\n",(int)r,ok);
    printf("VDO_TEX format=RGBA8_UINT layers=3 query=%d admitted=%d\n",(int)rt,tok);
    VkFormatProperties dp;VkImageFormatProperties dip={0};vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_D32_SFLOAT,&dp);
    VkResult rd=vkGetPhysicalDeviceImageFormatProperties(pd,VK_FORMAT_D32_SFLOAT,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,depth_usage,0,&dip);
    VkFormatFeatureFlags dn=VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
    int dok=rd==VK_SUCCESS&&(dp.optimalTilingFeatures&dn)==dn&&dip.maxExtent.width>=W&&dip.maxExtent.height>=H&&!!(dip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VDO_DEPTH format=D32_SFLOAT query=%d admitted=%d\n",(int)rd,dok);return ok&&tok&&dok;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    ColorStage s={0};Image im={0},tex={0},depth={0};Buffer vertex={0},index={0},inst={0},out={0},depthout={0},src={0},raw={0};
    VkDescriptorSetLayoutBinding bind={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&bind};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    REQUIRE(make_color(d,fmt,ds,&s)==0&&make_image_usage(d,mp,fmt,usage,8,1,&im)==0);
    REQUIRE(make_image_usage(d,mp,VK_FORMAT_R8G8B8A8_UINT,tex_usage,4,3,&tex)==0);
    REQUIRE(make_image_usage(d,mp,VK_FORMAT_D32_SFLOAT,depth_usage,8,1,&depth)==0&&make_buffer(d,mp,DEPTH_TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&depthout)==0);
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    uint8_t payload[RAW];memset(payload,0xa5,RAW);
    for(unsigned l=0;l<3;l++)for(unsigned i=0;i<16;i++)for(unsigned k=0;k<4;k++)payload[GUARD+64*l+4*i+k]=sample_tex(l,i%4,i/4,k);
    memcpy(src.mapped,payload,RAW);memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkCommandBuffer up;REQUIRE(begin_cb(d,cp,&up)==0);
    barrier(up,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(up,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy tr={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=3},.imageExtent={4,4,1}};
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3);
    vkCmdCopyBufferToImage(up,src.buffer,tex.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&tr);
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3);
    vkCmdCopyImageToBuffer(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,1,&tr);
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,3);
    barrier(up,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,up)==0&&sync_host(d,&raw,1)==0&&memcmp(payload,raw.mapped,RAW)==0);
    puts("VDO_RAW texture_bytes=192 guard_bytes=32 bad=0");
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkDescriptorImageInfo ii={.sampler=sampler,.imageView=tex.view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
    vkUpdateDescriptorSets(d,1,&wr,0,NULL);
    REQUIRE(make_buffer(d,mp,VB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vertex)==0&&make_buffer(d,mp,IB,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&index)==0);
    REQUIRE(make_buffer(d,mp,SB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&inst)==0&&make_buffer(d,mp,TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&out)==0);
    uint8_t vb[VB],ib[IB],sb[SB];memset(vb,0xa5,VB);memset(ib,0xa5,IB);memset(sb,0xa5,SB);
    memcpy(vb+GUARD,quad,sizeof(quad));memcpy(ib+GUARD,indices,sizeof(indices));memcpy(sb+GUARD,authored,sizeof(authored));
    memcpy(vertex.mapped,vb,VB);memcpy(index.mapped,ib,IB);memcpy(inst.mapped,sb,SB);
    REQUIRE(sync_host(d,&vertex,0)==0&&sync_host(d,&index,0)==0&&sync_host(d,&inst,0)==0);
    puts("VDO_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96");
    VkImageView views[2]={im.view,depth.view};
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=2,.pAttachments=views,.width=W,.height=H,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    uint32_t baseline[PIXELS*4]={0},baseline_depth[PIXELS]={0};
    for(int mode=0;mode<CASES;mode++){
        memset(out.mapped,0xa5,TOTAL);memset(depthout.mapped,0xa5,DEPTH_TOTAL);REQUIRE(sync_host(d,&out,0)==0&&sync_host(d,&depthout,0)==0);
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        barrier(cb,vertex.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,inst.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,index.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_INDEX_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,out.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im.image,mode?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,mode?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,mode?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,1);
        barrier(cb,depthout.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        depth_barrier(cb,depth.image,mode?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,mode?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_READ_BIT|VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,mode?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,depth_stages);
        VkClearValue bg[2]={{.color={.uint32={9,13,17,21}}},{.depthStencil={1.f,0}}};
        VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s.pass,.framebuffer=fb,.renderArea={.extent={W,H}},.clearValueCount=2,.pClearValues=bg};
        vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.pipe[mode==2?1:mode==3?2:0]);
        VkRect2D rect={.extent={W,H}};vkCmdSetScissor(cb,0,1,&rect);
        VkBuffer buffers[2]={vertex.buffer,inst.buffer};VkDeviceSize offsets[2]={GUARD,GUARD};vkCmdBindVertexBuffers(cb,0,2,buffers,offsets);vkCmdBindIndexBuffer(cb,index.buffer,GUARD,VK_INDEX_TYPE_UINT16);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.layout,0,1,&set,0,NULL);uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,s.layout,VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,0,4,&push);
        for(unsigned k=0;k<INSTANCES;k++)vkCmdDrawIndexed(cb,6,1,0,0,mode==1?(k^1u):k);
        vkCmdEndRenderPass(cb);
        image_barrier(cb,im.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1);
        VkBufferImageCopy region={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={W,H,1}};
        vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.buffer,1,&region);
        depth_barrier(cb,depth.image,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,depth_stages,VK_PIPELINE_STAGE_TRANSFER_BIT);
        region.imageSubresource.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT;
        vkCmdCopyImageToBuffer(cb,depth.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,depthout.buffer,1,&region);
        barrier(cb,depthout.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        barrier(cb,out.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0&&sync_host(d,&depthout,1)==0);
        const uint8_t *raw=out.mapped,*dr=depthout.mapped;const uint32_t *got=(const uint32_t *)(raw+GUARD),*dg=(const uint32_t *)(dr+GUARD);
        unsigned bad=0,depth_bad=0,visible=0,near=0,far=0,color_delta=0,depth_delta=0,delta=0,guards=0,restored=0;
        for(unsigned i=0;i<PIXELS;i++){
            uint32_t want[5],base[5];reference(mode,i,want);reference(0,i,base);const uint32_t *p=got+4*i;
            int pv=!!(p[3]&UINT32_C(0x80000000)),cd=memcmp(p,base,4*sizeof(uint32_t))!=0,dd=dg[i]!=base[4];
            bad+=memcmp(p,want,4*sizeof(uint32_t))!=0;depth_bad+=dg[i]!=want[4];visible+=pv;
            near+=pv&&!(p[3]&UINT32_C(0x01000000));far+=pv&&!!(p[3]&UINT32_C(0x01000000));
            color_delta+=cd;depth_delta+=dd;delta+=cd||dd;
            if(mode==CASES-1||mode==1)restored+=memcmp(p,baseline+4*i,4*sizeof(uint32_t))!=0||dg[i]!=baseline_depth[i];
        }
        for(unsigned i=0;i<TOTAL;i++)if(i<GUARD||i>=GUARD+BYTES)guards+=raw[i]!=0xa5;
        for(unsigned i=0;i<DEPTH_TOTAL;i++)if(i<GUARD||i>=GUARD+DEPTH_BYTES)guards+=dr[i]!=0xa5;
        unsigned input_bad=memcmp(vertex.mapped,vb,VB)!=0||memcmp(index.mapped,ib,IB)!=0||memcmp(inst.mapped,sb,SB)!=0;
        if(mode==0){memcpy(baseline,got,BYTES);memcpy(baseline_depth,dg,DEPTH_BYTES);}
        printf("VDO_CASE name=%s pixels=64 visible=%u near=%u far=%u color_delta=%u depth_delta=%u delta=%u bad=%u depth_bad=%u guard_bad=%u input_bad=%u restored_bad=%u\n",names[mode],visible,near,far,color_delta,depth_delta,delta,bad,depth_bad,guards,input_bad,restored);
        REQUIRE(visible==counts[mode][0]&&near==counts[mode][1]&&far==counts[mode][2]&&color_delta==counts[mode][3]&&depth_delta==counts[mode][4]&&delta==counts[mode][5]&&bad==0&&depth_bad==0&&guards==0&&input_bad==0&&restored==0);
    }
    vkDestroyFramebuffer(d,fb,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyImageView(d,tex.view,NULL);vkDestroyImage(d,tex.image,NULL);vkFreeMemory(d,tex.memory,NULL);free_buffer(d,&src);free_buffer(d,&raw);free_buffer(d,&out);free_buffer(d,&inst);free_buffer(d,&index);free_buffer(d,&vertex);
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    free_buffer(d,&depthout);vkDestroyImageView(d,depth.view,NULL);vkDestroyImage(d,depth.image,NULL);vkFreeMemory(d,depth.memory,NULL);
    for(unsigned k=0;k<3;k++){vkDestroyPipeline(d,s.pipe[k],NULL);}vkDestroyShaderModule(d,s.vs,NULL);vkDestroyShaderModule(d,s.fs,NULL);vkDestroyPipelineLayout(d,s.layout,NULL);vkDestroyRenderPass(d,s.pass,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    puts("VDO_PASS cases=8 draws=32 submitted_instances=32 submitted_triangles=64 pixels=512 exact_words=2560 restored=64 order_invariant=64 texture_bytes=192");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored detail cutout overlap depth",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VDO_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxFramebufferWidth>=W&&props.limits.maxFramebufferHeight>=H&&props.limits.maxVertexInputBindings>=2&&props.limits.maxVertexInputAttributes>=5&&props.limits.maxVertexInputBindingStride>=sizeof(Instance)&&props.limits.maxVertexInputAttributeOffset>=offsetof(Instance,meta)&&props.limits.maxPushConstantsSize>=4);



    REQUIRE(admit(physical));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    REQUIRE(run(d,q,cp,&mp)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
