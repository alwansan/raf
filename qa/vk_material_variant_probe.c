/* Authored same-module specialization variants and compatible pipeline binding retention. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_material_variant_spirv.h"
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


static const VkImageUsageFlags source_usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const uint8_t alphas[]={0,85,170,255};
static uint16_t rgb565(int l,int m){return m==0?(l?0xffe0:0x001f):(l?0x07e0:0xf800);}
static void pixel(int l,int m,int x,uint8_t p[4]){
    uint16_t c=rgb565(l,m);
    if(l==0&&m==1&&x==0)c=0;
    unsigned r=(c>>11)&31,g=(c>>5)&63,b=c&31;
    p[0]=(uint8_t)((r<<3)|(r>>2));p[1]=(uint8_t)((g<<2)|(g>>4));p[2]=(uint8_t)((b<<3)|(b>>2));
    p[3]=(l==0&&m==1)?alphas[x]:255;
}
static void encode(int l,int m,uint8_t p[16]){
    const unsigned sel[]={6,0,1,7};
    p[0]=85;p[1]=170;uint64_t a=0;uint32_t c=0;
    for(int i=0;i<16;i++){
        a|=(uint64_t)((l==0&&m==1)?sel[i%4]:7)<<(3*i);
        c|=(uint32_t)(l==0&&m==1&&i%4==0?1:0)<<(2*i);
    }
    for(int i=0;i<6;i++)p[i+2]=(uint8_t)(a>>(8*i));
    uint16_t rgb=rgb565(l,m);
    p[8]=(uint8_t)rgb;p[9]=(uint8_t)(rgb>>8);p[10]=0;p[11]=0;
    for(int i=0;i<4;i++)p[12+i]=(uint8_t)(c>>(8*i));
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,source_usage,0,&ip);
    VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&needed)==needed&&ip.maxExtent.width>=8&&ip.maxExtent.height>=8&&ip.maxMipLevels>=2&&ip.maxArrayLayers>=2&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VMV_CAP format=%s admitted=%d\n",name,ok);return ok;
}
static int upload(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *im,VkFormat fmt,const char *name,int compressed){
    REQUIRE(make_image_usage(d,mp,fmt,source_usage,8,8,2,2,im)==0);
    uint8_t bytes[640]={0};VkBufferImageCopy regions[4]={0};size_t offset=0;
    for(int l=0;l<2;l++)for(int m=0;m<2;m++){
        int w=8>>m,i=l*2+m;size_t len=compressed?(size_t)(w/4)*(w/4)*16:(size_t)w*w*4;
        REQUIRE(offset%16==0&&offset+len<=sizeof(bytes));
        if(compressed){for(int k=0;k<(w/4)*(w/4);k++)encode(l,m,bytes+offset+16*k);}
        else{for(int y=0;y<w;y++)for(int x=0;x<w;x++)pixel(l,m,x,bytes+offset+4*(y*w+x));}
        regions[i]=(VkBufferImageCopy){.bufferOffset=offset,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=(uint32_t)m,.baseArrayLayer=(uint32_t)l,.layerCount=1},.imageExtent={(uint32_t)w,(uint32_t)w,1}};
        printf("VMV_UPLOAD format=%s layer=%d mip=%d size=%dx%d bytes=%zu\n",name,l,m,w,w,len);offset+=len;
    }
    Buffer src={0};REQUIRE(make_buffer(d,mp,offset,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);
    memcpy(src.mapped,bytes,offset);REQUIRE(sync_host(d,&src,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,2,2);
    vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,4,regions);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,2,2);
    REQUIRE(finish_cb(d,q,cp,cb)==0);free_buffer(d,&src);return 0;
}
typedef struct {
    Image out;
    VkRenderPass pass;
    VkFramebuffer framebuffer;
    VkDescriptorSetLayout ds;
    VkDescriptorPool pool;
    VkDescriptorSet sets[2];
    VkImageView views[2];
    Buffer ubo;
    uint32_t stride;
    VkShaderModule vertex,fragment;
    VkPipelineLayout layout;
    VkPipeline pipelines[4];

} RasterStage;

#define RASTER_FORMAT VK_FORMAT_R8G8B8A8_UNORM
#define RASTER_USAGE (VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT)

static const float materials[3][8]={
    {0.5f,1.f,0.25f,1.f,0.125f,0.125f,0.f,0.f},
    {1.f,0.25f,0.5f,0.5f,0.f,0.125f,0.25f,0.f},
    {0.25f,0.5f,1.f,0.25f,0.25f,0.f,0.125f,0.f}
};
static int make_raster(VkPhysicalDevice physical,VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,
                       const Image *source,VkSampler sampler,RasterStage *s,VkFormat fmt,const char *name) {
    VkFormatProperties fp;
    vkGetPhysicalDeviceFormatProperties(physical,RASTER_FORMAT,&fp);
    REQUIRE((fp.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT));

    VkImageFormatProperties ip;
    VK(vkGetPhysicalDeviceImageFormatProperties(physical,RASTER_FORMAT,VK_IMAGE_TYPE_2D,
        VK_IMAGE_TILING_OPTIMAL,RASTER_USAGE,0,&ip));
    REQUIRE(ip.maxExtent.width>=4&&ip.maxExtent.height>=4);
    printf("VMV_RASTER_CAP format=rgba8 color_attachment=1\n");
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
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    VkDeviceSize align=props.limits.minUniformBufferOffsetAlignment;
    REQUIRE(align>0&&align<=65536&&props.limits.maxUniformBufferRange>=32&&props.limits.maxDescriptorSetUniformBuffersDynamic>=1);
    VkDeviceSize stride=((32+align-1)/align)*align;REQUIRE(stride>=32&&stride<=65536);
    s->stride=(uint32_t)stride;
    REQUIRE(make_buffer(d,mp,3*stride,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&s->ubo)==0);
    memset(s->ubo.mapped,0xa5,(size_t)(3*stride));
    for(int k=0;k<3;k++)memcpy((uint8_t*)s->ubo.mapped+k*stride,materials[k],32);
    REQUIRE(sync_host(d,&s->ubo,0)==0);
    printf("VMV_UBO format=%s align=%llu stride=%u range=32 records=3 tint_offset=0 bias_offset=16\n",name,(unsigned long long)align,s->stride);
    VkDescriptorSetLayoutBinding bindings[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount=2,.pBindings=bindings};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->ds));
    VkDescriptorPoolSize ps[]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,2},{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets=2,.poolSizeCount=2,.pPoolSizes=ps};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetLayout layouts[]={s->ds,s->ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool=s->pool,.descriptorSetCount=2,.pSetLayouts=layouts};
    VK(vkAllocateDescriptorSets(d,&da,s->sets));
    for(uint32_t k=0;k<2;k++){
        VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=source->image,
            .viewType=VK_IMAGE_VIEW_TYPE_2D,.format=fmt,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,
                .baseMipLevel=1,.levelCount=1,.baseArrayLayer=k,.layerCount=1}};
        VK(vkCreateImageView(d,&vi,NULL,&s->views[k]));
        VkDescriptorImageInfo ii={.sampler=sampler,.imageView=s->views[k],.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        VkDescriptorBufferInfo bi={.buffer=s->ubo.buffer,.offset=0,.range=32};
        VkWriteDescriptorSet wr[]={
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[k],.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii},
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->sets[k],.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,.pBufferInfo=&bi}};
        vkUpdateDescriptorSets(d,2,wr,0,NULL);
        printf("VMV_SET format=%s set=%u layer=%u mip=1 uniform_range=32\n",name,k,k);
    }
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount=1,.pSetLayouts=&s->ds};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(particle_vertex_spv),.pCode=particle_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vertex));
    mi.codeSize=sizeof(material_fragment_spv);mi.pCode=material_fragment_spv;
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
    VkDynamicState state=VK_DYNAMIC_STATE_SCISSOR;
    VkPipelineDynamicStateCreateInfo dynamic={.sType=VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,.dynamicStateCount=1,.pDynamicStates=&state};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,
        .pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,
        .pColorBlendState=&bs,.pDynamicState=&dynamic,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VkSpecializationMapEntry entries[]={
        {.constantID=3,.offset=0,.size=4},{.constantID=7,.offset=4,.size=4}};
    VkPipelineCacheCreateInfo pci={.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};
    VkPipelineCache cache;VK(vkCreatePipelineCache(d,&pci,NULL,&cache));
    for(uint32_t k=0;k<4;k++){
        uint32_t data[]={k&1u,(k&2u)?0u:1u};
        VkSpecializationInfo spec={.mapEntryCount=2,.pMapEntries=entries,.dataSize=sizeof(data),.pData=data};
        stages[1].pSpecializationInfo=&spec;
        VK(vkCreateGraphicsPipelines(d,cache,1,&gp,NULL,&s->pipelines[k]));
        printf("VMV_PIPELINE format=%s variant=%u spec3=%u spec7=%u same_module=1 same_layout=1\n",name,k,data[0],data[1]);
    }
    vkDestroyPipelineCache(d,cache,NULL);

    return 0;
}


static int variant_for(int mode,int x){
    int v=x==1||x==2;
    if(mode==1)return 0;
    if(mode==2)return v^1;
    if(mode==3)return v+2;
    return v;
}
static void reference(int mode,int x,uint8_t out[4]){
    int record=x/2,v=variant_for(mode,x);
    uint8_t p[4];pixel(record,1,x%2,p);
    double value[4];
    for(int k=0;k<4;k++)value[k]=(double)p[k]*materials[record][k]+((v&2)?0.0:255.0*materials[record][4+k]);
    const int rotated[]={1,2,0,3};
    for(int k=0;k<4;k++)out[k]=(uint8_t)floor(fmin(255.0,fmax(0.0,value[(v&1)?rotated[k]:k]))+0.5);
}
static int render(VkDevice d,VkQueue q,VkCommandPool cp,RasterStage *s,Buffer *read,const char *fmt,const char *name,int mode,int first,int rejected,uint8_t baseline[64]){
    memset(read->mapped,0xa5,80);REQUIRE(sync_host(d,read,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    image_barrier(cb,s->out.image,first?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,first?0:VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_READ_BIT|VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,first?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,1,1);
    barrier(cb,s->ubo.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
    VkClearValue clear={.color={.float32={0,0,0,0}}};
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s->pass,.framebuffer=s->framebuffer,.renderArea={.extent={4,4}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);
    int last_record=-1;
    for(int draw=0;draw<4;draw++){
        int x=mode==5?3-draw:draw,record=x/2,variant=variant_for(mode,x);
        uint32_t offset=(uint32_t)record*s->stride;
        VkRect2D scissor={.offset={x,0},.extent={1,4}};
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->pipelines[variant]);
        vkCmdSetScissor(cb,0,1,&scissor);
        int rebind=mode==4||last_record!=record;
        if(rebind)vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->layout,0,1,&s->sets[record],1,&offset);
        last_record=record;
        vkCmdDraw(cb,3,1,0,0);
        printf("VMV_DRAW format=%s name=%s draw=%d column=%d variant=%d set=%d record=%d offset=%u rebound=%d\n",
               fmt,name,draw,x,variant,record,record,offset,rebind);
    }
    vkCmdEndRenderPass(cb);
    image_barrier(cb,s->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1);
    barrier(cb,read->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    vkCmdCopyImageToBuffer(cb,s->out.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,read->buffer,1,&copy);
    barrier(cb,read->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,read,1)==0);
    const uint8_t *p=read->mapped;int bad=0,rej=0,guards=0,restore_bad=0,max_error=0;
    for(int i=0;i<16;i++){
        uint8_t want[4],base[4];reference(mode,i%4,want);reference(0,i%4,base);
        int a=0,b=0;
        for(int j=0;j<4;j++){int e=abs((int)p[i*4+j]-want[j]);a|=e>1;if(e>max_error)max_error=e;b|=abs((int)p[i*4+j]-base[j])>1;}
        bad+=a;rej+=b;if(mode>=4)restore_bad+=memcmp(p+i*4,baseline+i*4,4)!=0;
    }
    for(int i=64;i<80;i++)guards+=p[i]!=0xa5;
    if(mode==0)memcpy(baseline,p,64);
    printf("VMV_CASE format=%s name=%s pixels=16 expected_bad=%d baseline_bad=%d guard_bad=%d restoration_bad=%d max_error=%d\n",fmt,name,bad,rej,guards,restore_bad,max_error);
    REQUIRE(bad==0&&rej==rejected&&guards==0&&restore_bad==0);return 0;
}
static void destroy_raster(VkDevice d,RasterStage *s) {
    for(int k=0;k<4;k++)vkDestroyPipeline(d,s->pipelines[k],NULL);


    vkDestroyShaderModule(d,s->fragment,NULL);vkDestroyShaderModule(d,s->vertex,NULL);
    vkDestroyPipelineLayout(d,s->layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->ds,NULL);
    for(int k=0;k<2;k++)vkDestroyImageView(d,s->views[k],NULL);
    free_buffer(d,&s->ubo);
    vkDestroyFramebuffer(d,s->framebuffer,NULL);vkDestroyRenderPass(d,s->pass,NULL);
    vkDestroyImageView(d,s->out.view,NULL);vkDestroyImage(d,s->out.image,NULL);vkFreeMemory(d,s->out.memory,NULL);
}

static int run(VkPhysicalDevice pd,VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkSampler sampler,VkFormat fmt,const char *name,int compressed){
    Image src={0};REQUIRE(upload(d,q,cp,mp,&src,fmt,name,compressed)==0);
    RasterStage r={0};REQUIRE(make_raster(pd,d,mp,&src,sampler,&r,fmt,name)==0);
    Buffer read={0};REQUIRE(make_buffer(d,mp,80,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&read)==0);
    const char *cases[]={"normal","all_base","swapped_variants","bias_disabled","rebind_all","reverse_order","restored"};
    const int rejected[]={0,8,16,16,0,0,0};
    uint8_t baseline[64]={0};
    for(int k=0;k<7;k++)REQUIRE(render(d,q,cp,&r,&read,name,cases[k],k,k==0,rejected[k],baseline)==0);
    free_buffer(d,&read);destroy_raster(d,&r);vkDestroyImageView(d,src.view,NULL);vkDestroyImage(d,src.image,NULL);vkFreeMemory(d,src.memory,NULL);
    printf("VMV_FORMAT_PASS format=%s cases=7 pixels=112 draws=28 pipelines=4 same_module=1\n",name);return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored material specialization variants",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VMV_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    



    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    REQUIRE(admit(physical,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8",1));
    REQUIRE(admit(physical,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",!!f.textureCompressionBC));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionBC=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);

    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=1.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    REQUIRE(run(physical,d,q,cp,&mp,sampler,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8",0)==0);
    REQUIRE(run(physical,d,q,cp,&mp,sampler,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",1)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("VMV_PASS formats=2 cases=14 pixels=224 draws=56 pipelines=8 variant_keys=4 compatible_layout=true");
    return 0;
}
