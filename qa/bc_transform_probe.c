/* Authored reflected nonuniform model transform and direct BC3 normals. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <math.h>
#include "bc_transform_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t w,uint32_t h,uint32_t mips,uint32_t layers,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={w,h,1},.mipLevels=mips,.arrayLayers=layers,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .viewType=layers>1?VK_IMAGE_VIEW_TYPE_2D_ARRAY:VK_IMAGE_VIEW_TYPE_2D,.format=format,
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=mips,.layerCount=layers}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to,uint32_t mips,uint32_t layers) {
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


static const uint8_t bc3[]={192,64,8,130,32,8,130,32,0,122,224,125,0,85,0,85};
static void pixel(int x,int y,uint8_t p[4]){
    p[0]=123;p[1]=(uint8_t)(y%2?190:65);p[2]=0;p[3]=(uint8_t)(x%2?64:192);
}
static void compressed_block(uint8_t p[16]){memcpy(p,bc3,16);}
static uint8_t quantize(double v){return (uint8_t)floor(fmin(1.0,fmax(0.0,v))*255.0+0.5);}
static const VkImageUsageFlags source_usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,source_usage,0,&ip);
    VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&needed)==needed&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxMipLevels>=1&&ip.maxArrayLayers>=1&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("BTF_CAP format=%s admitted=%d\n",name,ok);return ok;
}
static int upload(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *im,VkFormat fmt,const char *name,int compressed){
    REQUIRE(make_image_usage(d,mp,fmt,source_usage,4,4,1,1,im)==0);
    uint8_t bytes[64];size_t len=compressed?16:64;
    if(compressed)compressed_block(bytes);else for(int i=0;i<16;i++)pixel(i%4,i/4,bytes+4*i);
    Buffer src={0};REQUIRE(make_buffer(d,mp,len,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);
    memcpy(src.mapped,bytes,len);REQUIRE(sync_host(d,&src,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
    VkBufferImageCopy copy={.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,1,1);
    REQUIRE(finish_cb(d,q,cp,cb)==0);free_buffer(d,&src);
    printf("BTF_UPLOAD format=%s bytes=%zu\n",name,len);return 0;
}
typedef struct {float pos[2],uv[2],normal[3],tangent[4];} Vertex;
_Static_assert(sizeof(Vertex)==44,"vertex stride");
_Static_assert(offsetof(Vertex,uv)==8&&offsetof(Vertex,normal)==16&&offsetof(Vertex,tangent)==28,"vertex offsets");
/* Both panels are reflected in X and compressed in Y by the model scale.
 * Object positions are authored to cover the same 4x4 target after transformation. */
static const Vertex vertices[]={
    {{-1,-2},{0,0},{0,0.6f,0.8f},{1,0,0,1}},
    {{0,-2},{0.5,0},{0,0.6f,0.8f},{1,0,0,1}},
    {{-1,2},{0,1},{0,0.6f,0.8f},{1,0,0,1}},
    {{0,2},{0.5,1},{0,0.6f,0.8f},{1,0,0,1}},
    {{0,-2},{0.5,0},{0,0.6f,0.8f},{0,0.8f,-0.6f,-1}},
    {{1,-2},{1,0},{0,0.6f,0.8f},{0,0.8f,-0.6f,-1}},
    {{0,2},{0.5,1},{0,0.6f,0.8f},{0,0.8f,-0.6f,-1}},
    {{1,2},{1,1},{0,0.6f,0.8f},{0,0.8f,-0.6f,-1}}};
typedef struct {float scale[4];uint32_t mode;} Push;
_Static_assert(sizeof(Push)==20&&offsetof(Push,mode)==16,"push constant ABI");
static const uint16_t indices[]={0,1,2,2,1,3,4,5,6,6,5,7};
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
    printf("BTF_RASTER_CAP format=rgba8 color_attachment=1\n");
    REQUIRE(make_image_usage(d,mp,RASTER_FORMAT,RASTER_USAGE,4,4,1,1,&s->out)==0);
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
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_VERTEX_BIT,.size=sizeof(Push)};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount=1,.pSetLayouts=&s->ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(transform_vertex_spv),.pCode=transform_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vertex));
    mi.codeSize=sizeof(transform_fragment_spv);mi.pCode=transform_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fragment));
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,
         .module=s->vertex,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,
         .module=s->fragment,.pName="main"}};
    VkVertexInputBindingDescription vb={.binding=0,.stride=sizeof(Vertex),.inputRate=VK_VERTEX_INPUT_RATE_VERTEX};
    VkVertexInputAttributeDescription va[]={
        {.location=0,.binding=0,.format=VK_FORMAT_R32G32_SFLOAT,.offset=offsetof(Vertex,pos)},
        {.location=1,.binding=0,.format=VK_FORMAT_R32G32_SFLOAT,.offset=offsetof(Vertex,uv)},
        {.location=2,.binding=0,.format=VK_FORMAT_R32G32B32_SFLOAT,.offset=offsetof(Vertex,normal)},
        {.location=3,.binding=0,.format=VK_FORMAT_R32G32B32A32_SFLOAT,.offset=offsetof(Vertex,tangent)}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,.vertexBindingDescriptionCount=1,.pVertexBindingDescriptions=&vb,.vertexAttributeDescriptionCount=4,.pVertexAttributeDescriptions=va};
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


    VkPipelineColorBlendStateCreateInfo bs={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&blend};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,
        .pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,
        .pColorBlendState=&bs,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipeline));


    return 0;
}



static double dot3(const double a[3],const double b[3]){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static void unit(double a[3]){double len=sqrt(dot3(a,a));for(int k=0;k<3;k++)a[k]/=len;}
/* Independent CPU calculation: diagonal inverse transpose and reflection
 * sign, using screen pixel -> reflected object UV mapping. */
static void reference(int mode,int x,int y,uint8_t out[4]){
    if(mode==4){out[0]=17;out[1]=23;out[2]=31;out[3]=0;return;}
    int u=3-x,left=u<2;
    const double scale[]={-1,0.5,2};
    double N[]={0,0.6,0.8},T[]={left?1.0:0.0,left?0.0:0.8,left?0.0:-0.6};
    for(int k=0;k<3;k++){N[k]=mode==1?N[k]*scale[k]:N[k]/scale[k];if(mode!=3)T[k]*=scale[k];}
    unit(N);double proj=dot3(T,N);for(int k=0;k<3;k++)T[k]-=proj*N[k];unit(T);
    double B[]={N[1]*T[2]-N[2]*T[1],N[2]*T[0]-N[0]*T[2],N[0]*T[1]-N[1]*T[0]};
    double sign=(left?1.0:-1.0)*(mode==2?1.0:-1.0);
    uint8_t p[4];pixel(u,y,p);
    double nx=2.0*p[3]/255.0-1.0,ny=2.0*p[1]/255.0-1.0,nz=sqrt(fmax(0.0,1.0-nx*nx-ny*ny));
    double world[3];for(int k=0;k<3;k++){world[k]=nx*T[k]+ny*B[k]*sign+nz*N[k];out[k]=quantize(world[k]*0.5+0.5);}
    const double light[]={0.36,0.8,0.48};out[3]=quantize(dot3(world,light));
}
static int render(VkDevice d,VkQueue q,VkCommandPool cp,RasterStage *s,Buffer *read,const Buffer *vb,const Buffer *ib,const char *fmt,const char *name,int mode,int first,int rejected,uint8_t result[64]){
    memset(read->mapped,0xa5,80);REQUIRE(sync_host(d,read,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,vb->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
    barrier(cb,ib->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_INDEX_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
    image_barrier(cb,s->out.image,first?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,first?0:VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_READ_BIT|VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,first?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,1,1);
    VkClearValue clear={.color={.float32={17.f/255.f,23.f/255.f,31.f/255.f,0.f}}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s->pass,.framebuffer=s->framebuffer,.renderArea={.extent={4,4}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);
    if(mode!=4){
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->pipeline);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->layout,0,1,&s->set,0,NULL);
        VkDeviceSize offset=0;vkCmdBindVertexBuffers(cb,0,1,&vb->buffer,&offset);
        vkCmdBindIndexBuffer(cb,ib->buffer,0,VK_INDEX_TYPE_UINT16);
        Push push={{-1.f,0.5f,2.f,0.f},(uint32_t)mode};vkCmdPushConstants(cb,s->layout,VK_SHADER_STAGE_VERTEX_BIT,0,sizeof(push),&push);
        vkCmdDrawIndexed(cb,12,1,0,0,0);
    }
    vkCmdEndRenderPass(cb);
    image_barrier(cb,s->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
    barrier(cb,read->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    vkCmdCopyImageToBuffer(cb,s->out.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read->buffer,1,&copy);
    barrier(cb,read->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,read,1)==0);
    const uint8_t *p=read->mapped;int bad=0,rej=0,light=0,guards=0,max_error=0;
    memcpy(result,p,64);
    for(int i=0;i<16;i++){
        uint8_t want[4],base[4];reference(mode,i%4,i/4,want);reference(0,i%4,i/4,base);
        int a=0,b=0;
        for(int j=0;j<4;j++){int e=abs((int)p[i*4+j]-want[j]);a|=e>2;if(e>max_error)max_error=e;b|=abs((int)p[i*4+j]-base[j])>2;}
        bad+=a;rej+=b;light+=abs((int)p[i*4+3]-base[3])>2;
        if(a)printf("BTF_PIXEL format=%s name=%s index=%d got=%u,%u,%u,%u want=%u,%u,%u,%u\n",fmt,name,i,(unsigned)p[i*4],(unsigned)p[i*4+1],(unsigned)p[i*4+2],(unsigned)p[i*4+3],(unsigned)want[0],(unsigned)want[1],(unsigned)want[2],(unsigned)want[3]);
    }
    for(int i=64;i<80;i++)guards+=p[i]!=0xa5;
    printf("BTF_CASE format=%s name=%s pixels=16 expected_bad=%d baseline_bad=%d light_bad=%d guard_bad=%d max_error=%d\n",fmt,name,bad,rej,light,guards,max_error);
    REQUIRE(bad==0&&rej==rejected&&light==rejected&&guards==0);return 0;
}
static void destroy_raster(VkDevice d,RasterStage *s) {
    vkDestroyPipeline(d,s->pipeline,NULL);



    vkDestroyShaderModule(d,s->fragment,NULL);vkDestroyShaderModule(d,s->vertex,NULL);
    vkDestroyPipelineLayout(d,s->layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->ds,NULL);
    vkDestroyFramebuffer(d,s->framebuffer,NULL);vkDestroyRenderPass(d,s->pass,NULL);
    vkDestroyImageView(d,s->out.view,NULL);vkDestroyImage(d,s->out.image,NULL);vkFreeMemory(d,s->out.memory,NULL);
}


static const char *cases[]={"normal","wrong_normal_matrix","ignored_reflection","untransformed_tangent","no_draw","restored"};
static int run(VkPhysicalDevice pd,VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkSampler sampler,VkFormat fmt,const char *name,int compressed,uint8_t result[6][64]){
    Image src={0};REQUIRE(upload(d,q,cp,mp,&src,fmt,name,compressed)==0);
    RasterStage r={0};REQUIRE(make_raster(pd,d,mp,&src,sampler,&r)==0);
    Buffer read={0},vb={0},ib={0};REQUIRE(make_buffer(d,mp,80,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&read)==0);
    REQUIRE(make_buffer(d,mp,sizeof(vertices),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vb)==0);
    REQUIRE(make_buffer(d,mp,sizeof(indices),VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&ib)==0);
    memcpy(vb.mapped,vertices,sizeof(vertices));memcpy(ib.mapped,indices,sizeof(indices));
    REQUIRE(sync_host(d,&vb,0)==0&&sync_host(d,&ib,0)==0);
    printf("BTF_MESH format=%s vertices=8 indices=12 stride=44 offsets=0,8,16,28 vertex_bytes=%zu index_bytes=%zu\n",name,sizeof(vertices),sizeof(indices));
    printf("BTF_TRANSFORM format=%s scale=-1,0.5,2 determinant=-1 push_bytes=%zu mode_offset=%zu\n",name,sizeof(Push),offsetof(Push,mode));
    const int rejected[]={0,16,16,8,16,0};
    for(int k=0;k<6;k++)REQUIRE(render(d,q,cp,&r,&read,&vb,&ib,name,cases[k],k==5?0:k,k==0,rejected[k],result[k])==0);
    free_buffer(d,&read);free_buffer(d,&vb);free_buffer(d,&ib);destroy_raster(d,&r);vkDestroyImageView(d,src.view,NULL);vkDestroyImage(d,src.image,NULL);vkFreeMemory(d,src.memory,NULL);
    printf("BTF_FORMAT_PASS format=%s cases=6 pixels=96\n",name);return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored BC3 reflected nonuniform transform",.apiVersion=VK_API_VERSION_1_0};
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
    printf("BTF_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    



    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    REQUIRE(admit(physical,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8",1));
    REQUIRE(admit(physical,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",!!f.textureCompressionBC));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionBC=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);

    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    uint8_t rgba[6][64],bc[6][64];
    REQUIRE(run(physical,d,q,cp,&mp,sampler,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8",0,rgba)==0);
    REQUIRE(run(physical,d,q,cp,&mp,sampler,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",1,bc)==0);
    for(int m=0;m<6;m++){
        int bad=0,light=0,max_error=0;
        for(int i=0;i<16;i++){int diff=0;for(int k=0;k<4;k++){int e=abs((int)rgba[m][4*i+k]-bc[m][4*i+k]);diff|=e>2;if(e>max_error)max_error=e;if(k==3)light+=e>2;}bad+=diff;}
        printf("BTF_PAIR name=%s pixels=16 bad=%d light_bad=%d max_error=%d\n",cases[m],bad,light,max_error);
        REQUIRE(bad==0&&light==0);
    }
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("BTF_PASS formats=2 cases=12 pixels=192 indexed=true pairs=6");
    return 0;
}
