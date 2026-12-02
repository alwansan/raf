/* Authored detail texture mip routing and alpha cutout raster. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_detail_filter_spirv.h"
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
enum {W=8,H=8,PIXELS=64,VERTICES=4,INSTANCES=4,GUARD=16,BYTES=1024,TOTAL=1056,CASES=9,VB=48,IB=44,SB=288,RAW=284};
static const VkFormat fmt=VK_FORMAT_R32G32B32A32_UINT;
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const VkImageUsageFlags tex_usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const char *names[CASES]={"normal","floor_lod","nearest_mip","nearest_spatial","wrong_layer","flip_uv_y","ignore_tint_alpha","strict_cutoff","restored"};
static const unsigned counts[CASES][13]={{27,0,0,0,0,0,10,0,7,0,10,0,0},{26,36,19,17,17,16,0,0,0,10,0,0,0},{23,28,6,22,21,0,10,0,8,0,5,0,0},{30,22,3,19,16,0,10,0,8,0,12,0,0},{23,43,36,7,7,0,6,0,5,0,4,0,8},{27,40,26,14,14,0,10,0,7,0,10,0,0},{36,26,9,0,17,0,10,0,12,0,14,0,0},{23,4,4,0,0,0,10,0,7,0,6,0,0},{27,0,0,0,0,0,10,0,7,0,10,0,0}};
static const uint32_t clear[4]={9,13,17,21};
static const Vertex quad[4]={{0,0},{1,0},{0,1},{1,1}};
static const uint16_t indices[6]={0,1,3,0,3,2};
static const Instance authored[INSTANCES]={{{0,0,4,4},{200,44,80,255},{40,220,150,255},{1,2,19,96}},{{4,0,4,4},{24,180,64,128},{180,92,32,128},{3,0,7,48}},{{0,4,4,4},{40,160,208,192},{224,48,64,192},{1,1,9,72}},{{4,4,4,4},{96,200,24,255},{216,80,40,255},{3,2,11,112}}};
_Static_assert(VB==sizeof(quad)+2*GUARD&&IB==sizeof(indices)+2*GUARD&&SB==sizeof(authored)+2*GUARD&&RAW==3*(64+16+4)+2*GUARD,"guarded sizes");
/* Authored multiples of 64 make quarter-spatial and quarter-LOD weights integral.
 * Exact rational reference: normalized UV=(2*q+1)/8, clamp-to-edge,
 * spatial coordinates in eighth-texel units. No GPU output feeds this oracle. */
static uint8_t sample_tex(unsigned l,unsigned mip,unsigned x,unsigned y,unsigned k){
    const unsigned v[4]={l+2*mip+x+2*y,2*l+mip+2*x+y,3*l+2*mip+x+3*y,l+3*mip+3*x+y+x*y};
    return (uint8_t)(64u*(v[k]%4u));
}
static int floor_eighth(int v){return v<0?(v-7)/8:v/8;}
static unsigned edge(int v,int side){return (unsigned)(v<0?0:v>=side?side-1:v);}
static unsigned sample_level(unsigned l,unsigned mip,unsigned x,unsigned y,unsigned k,int nearest){
    int side=4>>mip;
    if(nearest)return sample_tex(l,mip,((2*x+1)*(unsigned)side)/8,((2*y+1)*(unsigned)side)/8,k);
    int a=(2*(int)x+1)*side-4,b=(2*(int)y+1)*side-4;
    int ix=floor_eighth(a),iy=floor_eighth(b);
    unsigned fx=(unsigned)(a-8*ix),fy=(unsigned)(b-8*iy),sum=0;
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++)
        sum+=sample_tex(l,mip,edge(ix+dx,side),edge(iy+dy,side),k)*(dx?fx:8-fx)*(dy?fy:8-fy);
    return sum/64;
}
static void reference(int m,unsigned i,uint32_t v[4]){
    unsigned x=i%8,y=i/8,j=x/4+2*(y/4);
    const Instance *a=&authored[j];unsigned f=a->meta[0],l=m==4?(a->meta[1]+1)%3:a->meta[1];
    unsigned lodq=2*j+1;if(m==1)lodq=4*(lodq/4);
    unsigned lo=lodq/4,hi=lo+1,frac=lodq%4,t[4],p[4],qx=x%4,qy=m==5?3-y%4:y%4;
    for(unsigned k=0;k<4;k++){
        t[k]=(a->healthy[k]*(4-f)+a->dry[k]*f+2)/4;
        if(m==2)p[k]=sample_level(l,(lodq+2)/4,qx,qy,k,0);
        else p[k]=(sample_level(l,lo,qx,qy,k,m==3)*(4-frac)+sample_level(l,hi,qx,qy,k,m==3)*frac)/4;
    }
    unsigned eff=m==6?p[3]:(p[3]*t[3]+127)/255,cut=a->meta[3];
    if(m==7?eff<=cut:eff<cut){memcpy(v,clear,sizeof(clear));return;}
    for(unsigned k=0;k<3;k++)v[k]=(p[k]*t[k]+127)/255;
    v[3]=UINT32_C(0x80000000)|(j<<24)|(lodq<<20)|(l<<16)|(a->meta[2]<<8)|eff;
}
static int admit(VkPhysicalDevice pd){
    VkFormatProperties fp,xy,tp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R16G16_UINT,&xy);vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R8G8B8A8_UNORM,&tp);
    VkImageFormatProperties ip={0},it={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkResult rt=vkGetPhysicalDeviceImageFormatProperties(pd,VK_FORMAT_R8G8B8A8_UNORM,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,tex_usage,0,&it);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT,tn=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=W&&ip.maxExtent.height>=H&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT)&&!!(xy.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&!!(fp.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT);
    int tok=rt==VK_SUCCESS&&(tp.optimalTilingFeatures&tn)==tn&&it.maxExtent.width>=4&&it.maxExtent.height>=4&&it.maxArrayLayers>=3&&it.maxMipLevels>=3&&!!(it.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VDF_CAP color=RGBA32_UINT vertex=R16G16_UINT instance=RGBA32_UINT query=%d admitted=%d\n",(int)r,ok);
    printf("VDF_TEX format=RGBA8_UNORM layers=3 mips=3 linear=1 query=%d admitted=%d\n",(int)rt,tok);return ok&&tok;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    ColorStage s={0};Image im={0},tex={0};Buffer vertex={0},index={0},inst={0},out={0},src={0},raw={0};
    VkDescriptorSetLayoutBinding bind={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&bind};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    REQUIRE(make_color(d,fmt,ds,&s)==0&&make_image_usage(d,mp,fmt,usage,8,1,1,&im)==0);
    REQUIRE(make_image_usage(d,mp,VK_FORMAT_R8G8B8A8_UNORM,tex_usage,4,3,3,&tex)==0);
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    uint8_t payload[RAW];memset(payload,0xa5,RAW);
    const unsigned offsets_by_mip[3]={GUARD,GUARD+192,GUARD+240};
    for(unsigned mip=0;mip<3;mip++){
        unsigned side=4u>>mip;
        for(unsigned l=0;l<3;l++)for(unsigned i=0;i<side*side;i++)for(unsigned k=0;k<4;k++)
            payload[offsets_by_mip[mip]+4*(l*side*side+i)+k]=sample_tex(l,mip,i%side,i/side,k);
    }
    memcpy(src.mapped,payload,RAW);memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkCommandBuffer up;REQUIRE(begin_cb(d,cp,&up)==0);
    barrier(up,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(up,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy tr[3]={0};
    for(unsigned mip=0;mip<3;mip++){
        unsigned side=4u>>mip;
        tr[mip]=(VkBufferImageCopy){.bufferOffset=offsets_by_mip[mip],.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=mip,.layerCount=3},.imageExtent={side,side,1}};
    }
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
    vkCmdCopyBufferToImage(up,src.buffer,tex.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,3,tr);
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,3,3);
    vkCmdCopyImageToBuffer(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,3,tr);
    image_barrier(up,tex.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,3,3);
    barrier(up,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,up)==0&&sync_host(d,&raw,1)==0&&memcmp(payload,raw.mapped,RAW)==0);
    puts("VDF_RAW texture_bytes=252 mip_bytes=192,48,12 guard_bytes=32 bad=0");
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=3};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=3,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[3]={ds,ds,ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=3,.pSetLayouts=layouts};
    VkDescriptorSet sets[3];VK(vkAllocateDescriptorSets(d,&da,sets));
    VkSampler samplers[3];
    for(unsigned k=0;k<3;k++){
        VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=k==2?VK_FILTER_NEAREST:VK_FILTER_LINEAR,.minFilter=k==2?VK_FILTER_NEAREST:VK_FILTER_LINEAR,.mipmapMode=k==1?VK_SAMPLER_MIPMAP_MODE_NEAREST:VK_SAMPLER_MIPMAP_MODE_LINEAR,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.minLod=0.f,.maxLod=2.f};
        VK(vkCreateSampler(d,&sc,NULL,&samplers[k]));
        VkDescriptorImageInfo ii={.sampler=samplers[k],.imageView=tex.view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[k],.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
        vkUpdateDescriptorSets(d,1,&wr,0,NULL);
    }
    puts("VDF_SAMPLERS linear_linear=1 linear_nearest=1 nearest_linear=1 clamp=1");
    REQUIRE(make_buffer(d,mp,VB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vertex)==0&&make_buffer(d,mp,IB,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&index)==0);
    REQUIRE(make_buffer(d,mp,SB,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&inst)==0&&make_buffer(d,mp,TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&out)==0);
    uint8_t vb[VB],ib[IB],sb[SB];memset(vb,0xa5,VB);memset(ib,0xa5,IB);memset(sb,0xa5,SB);
    memcpy(vb+GUARD,quad,sizeof(quad));memcpy(ib+GUARD,indices,sizeof(indices));memcpy(sb+GUARD,authored,sizeof(authored));
    memcpy(vertex.mapped,vb,VB);memcpy(index.mapped,ib,IB);memcpy(inst.mapped,sb,SB);
    REQUIRE(sync_host(d,&vertex,0)==0&&sync_host(d,&index,0)==0&&sync_host(d,&inst,0)==0);
    puts("VDF_INPUT vertices=4 indices=6 instance_records=4 stride=64 vertex_bytes=16 index_bytes=12 instance_bytes=256 input_guard_bytes=96");
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=1,.pAttachments=&im.view,.width=W,.height=H,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    uint32_t baseline[PIXELS*4]={0};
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
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.layout,0,1,&sets[mode==2?1:mode==3?2:0],0,NULL);uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,s.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,4,&push);
        vkCmdDrawIndexed(cb,6,n,0,0,first);vkCmdEndRenderPass(cb);
        image_barrier(cb,im.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
        VkBufferImageCopy region={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={W,H,1}};
        vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.buffer,1,&region);
        barrier(cb,out.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0);
        const uint8_t *raw=out.mapped;const uint32_t *got=(const uint32_t *)(raw+GUARD);
        unsigned bad=0,visible=0,delta=0,coverage=0,tint=0,tag=0,guards=0,restored=0,lod_vis[8]={0};
        for(unsigned i=0;i<PIXELS;i++){
            uint32_t want[4],base[4];reference(mode,i,want);reference(0,i,base);const uint32_t *p=got+4*i;
            int pv=!!(p[3]&UINT32_C(0x80000000)),qv=!!(base[3]&UINT32_C(0x80000000));
            bad+=memcmp(p,want,sizeof(want))!=0;visible+=pv;
            if(pv)lod_vis[(p[3]>>20)&7u]++;
            delta+=memcmp(p,base,sizeof(base))!=0;coverage+=pv!=qv;
            if(pv&&qv){tint+=memcmp(p,base,3*sizeof(uint32_t))!=0;tag+=p[3]!=base[3];}
            if(mode==CASES-1)restored+=memcmp(p,baseline+4*i,sizeof(want))!=0;
        }
        for(unsigned i=0;i<TOTAL;i++)if(i<GUARD||i>=GUARD+BYTES)guards+=raw[i]!=0xa5;
        unsigned input_bad=memcmp(vertex.mapped,vb,VB)!=0||memcmp(index.mapped,ib,IB)!=0||memcmp(inst.mapped,sb,SB)!=0;
        if(mode==0)memcpy(baseline,got,BYTES);
        printf("VDF_CASE name=%s pixels=64 visible=%u delta=%u coverage_delta=%u rgb_delta=%u tag_delta=%u lodq0=%u lodq1=%u lodq2=%u lodq3=%u lodq4=%u lodq5=%u lodq6=%u lodq7=%u bad=%u guard_bad=%u input_bad=%u restored_bad=%u\n",names[mode],visible,delta,coverage,tint,tag,lod_vis[0],lod_vis[1],lod_vis[2],lod_vis[3],lod_vis[4],lod_vis[5],lod_vis[6],lod_vis[7],bad,guards,input_bad,restored);
        REQUIRE(visible==counts[mode][0]&&delta==counts[mode][1]&&coverage==counts[mode][2]&&tint==counts[mode][3]&&tag==counts[mode][4]&&lod_vis[0]==counts[mode][5]&&lod_vis[1]==counts[mode][6]&&lod_vis[2]==counts[mode][7]&&lod_vis[3]==counts[mode][8]&&lod_vis[4]==counts[mode][9]&&lod_vis[5]==counts[mode][10]&&lod_vis[6]==counts[mode][11]&&lod_vis[7]==counts[mode][12]&&bad==0&&guards==0&&input_bad==0&&restored==0);
    }
    vkDestroyFramebuffer(d,fb,NULL);vkDestroyDescriptorPool(d,pool,NULL);for(unsigned k=0;k<3;k++)vkDestroySampler(d,samplers[k],NULL);vkDestroyImageView(d,tex.view,NULL);vkDestroyImage(d,tex.image,NULL);vkFreeMemory(d,tex.memory,NULL);free_buffer(d,&src);free_buffer(d,&raw);free_buffer(d,&out);free_buffer(d,&inst);free_buffer(d,&index);free_buffer(d,&vertex);
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    vkDestroyPipeline(d,s.pipe,NULL);vkDestroyShaderModule(d,s.vs,NULL);vkDestroyShaderModule(d,s.fs,NULL);vkDestroyPipelineLayout(d,s.layout,NULL);vkDestroyRenderPass(d,s.pass,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    puts("VDF_PASS cases=9 draws=9 submitted_instances=36 submitted_triangles=72 pixels=576 exact_words=2304 restored=64 texture_bytes=252");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored detail fractional mip filter cutout",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VDF_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxFramebufferWidth>=W&&props.limits.maxFramebufferHeight>=H&&props.limits.maxVertexInputBindings>=2&&props.limits.maxVertexInputAttributes>=5&&props.limits.maxVertexInputBindingStride>=sizeof(Instance)&&props.limits.maxVertexInputAttributeOffset>=offsetof(Instance,meta)&&props.limits.maxPushConstantsSize>=4&&props.limits.subTexelPrecisionBits>=4&&props.limits.mipmapPrecisionBits>=4);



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
