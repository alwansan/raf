/* Authored independent vertex/fragment live-input factorial; no original game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_terrain_hlsl_combined_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={8,8,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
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


#include <stddef.h>
typedef struct {uint16_t x,y; uint32_t decoy[4],fragment_decoy[4];} Vertex;
_Static_assert(sizeof(Vertex)==36&&offsetof(Vertex,decoy)==4&&offsetof(Vertex,fragment_decoy)==20,"position/attribute ABI");
static const char *variants[]={"folded","aa","ba","ab","bb","repeat_aa"};
static const unsigned vertex_choice[6]={0,0,1,0,1,0};
static const unsigned fragment_choice[6]={0,0,0,1,1,0};
static const uint32_t decoys[2][4]={{1000,2000,3000,4000},{5000,6000,7000,8000}};

typedef struct {VkRenderPass pass;VkPipelineLayout layout;VkPipeline pipe;VkShaderModule vs,fs;} ColorStage;
static int make_color(VkDevice d,VkFormat fmt,VkDescriptorSetLayout ds,ColorStage *s,unsigned variant){
    VkAttachmentDescription a={.format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&a,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    const uint32_t *vertex_code=variant==0?hlsl_interface_vertex_spv:hlsl_combined_vertex_spv;
    size_t vertex_size=variant==0?sizeof(hlsl_interface_vertex_spv):sizeof(hlsl_combined_vertex_spv);
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=vertex_size,.pCode=vertex_code};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vs));
    mi.codeSize=variant==0?sizeof(hlsl_interface_fragment_spv):sizeof(hlsl_live_fragment_spv);
    mi.pCode=variant==0?hlsl_interface_fragment_spv:hlsl_live_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fs));
    VkPipelineShaderStageCreateInfo stages[]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=s->vs,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=s->fs,.pName="main"}};
    VkVertexInputBindingDescription binding={.binding=0,.stride=sizeof(Vertex),.inputRate=VK_VERTEX_INPUT_RATE_VERTEX};
    VkVertexInputAttributeDescription attrs[]={{.location=0,.binding=0,.format=VK_FORMAT_R16G16_UINT,.offset=0},{.location=3,.binding=0,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Vertex,decoy)},{.location=5,.binding=0,.format=VK_FORMAT_R32G32B32A32_UINT,.offset=offsetof(Vertex,fragment_decoy)}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,.vertexBindingDescriptionCount=1,.pVertexBindingDescriptions=&binding,.vertexAttributeDescriptionCount=variant==0?1u:3u,.pVertexAttributeDescriptions=attrs};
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
enum {W=8,H=8,PIXELS=64,VERTICES=3,MAX_INDEX=3,GUARD=16,BYTES=1024,TOTAL=1056,CASES=8,CB=80,CB_TOTAL=112};
static const VkFormat fmt=VK_FORMAT_R32G32B32A32_UINT;
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
static const char *names[CASES]={"normal","vertex_first","vertex_second","fragment_first","fragment_second","both_second","all_alias","restored"};
static const unsigned routes[CASES][4]={{0,0,0,0},{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1},{0,1,0,1},{2,2,2,2},{0,0,0,0}};
static const uint32_t registers[4]={2,5,3,7};
static const uint32_t clear[4]={9,13,17,21};
static unsigned value(unsigned r,unsigned k){return r==1?31-k:k+1;}
static void put_uint(uint8_t *buf,unsigned off,unsigned v){uint32_t n=v;memcpy(buf+off,&n,4);}
static void populate(uint8_t *buf,unsigned r){
    memset(buf,0xa5,CB_TOTAL);
    for(unsigned stage=0;stage<2;stage++)for(unsigned k=0;k<4;k++){
        put_uint(buf,16+16*stage+4*k,value(r,8*stage+k));
        put_uint(buf,48+16*stage+4*k,value(r,8*stage+4+k));
    }
}
static int covered(unsigned i){return 7*(2*(i%8)+1)+8*(2*(i/8)+1)<112;}
static void reference(unsigned variant,int mode,unsigned i,uint32_t v[4]){
    if(!covered(i)){memcpy(v,clear,sizeof(clear));return;}
    unsigned stage=i%2,a=routes[mode][2*stage],b=routes[mode][2*stage+1];
    for(unsigned k=0;k<4;k++)v[k]=value(a,8*stage+k)+32*value(b,8*stage+4+k)+(variant==0?0:decoys[stage?fragment_choice[variant]:vertex_choice[variant]][k]);
}
static int admit(VkPhysicalDevice pd){
    VkFormatProperties fp,xy,attr;vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R32G32B32A32_UINT,&attr);vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);vkGetPhysicalDeviceFormatProperties(pd,VK_FORMAT_R16G16_UINT,&xy);
    VkImageFormatProperties ip={0};VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
    VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(pd,&p);
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=W&&ip.maxExtent.height>=H&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT)&&!!(xy.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&!!(attr.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT)&&p.limits.maxVertexInputAttributes>=6&&p.limits.maxVertexInputBindingStride>=sizeof(Vertex)&&p.limits.maxVertexInputAttributeOffset>=offsetof(Vertex,fragment_decoy)&&p.limits.maxUniformBufferRange>=CB&&p.limits.maxDescriptorSetUniformBuffers>=4&&p.limits.maxPerStageDescriptorUniformBuffers>=2;
    printf("VFC_CAP color=RGBA32_UINT vertex=R16G16_UINT decoy=RGBA32_UINT attributes=0,3,5 stride=36 cb_range=80 registers=4 query=%d admitted=%d\n",(int)r,ok);return ok;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,unsigned variant){
    ColorStage s={0};Image im={0};Buffer vertex={0},index={0},out={0};
    VkDescriptorSetLayoutBinding bindings[4];
    for(unsigned j=0;j<4;j++)bindings[j]=(VkDescriptorSetLayoutBinding){.binding=registers[j],.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=1,.stageFlags=j<2?VK_SHADER_STAGE_VERTEX_BIT:VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=4,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize size={.type=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=4};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    Buffer uniform[3]={{0}};uint8_t snapshots[3][CB_TOTAL];
    for(unsigned r=0;r<3;r++){
        REQUIRE(make_buffer(d,mp,CB_TOTAL,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&uniform[r])==0);
        populate(uniform[r].mapped,r);memcpy(snapshots[r],uniform[r].mapped,CB_TOTAL);
        REQUIRE(sync_host(d,&uniform[r],0)==0);
    }
    REQUIRE(memcmp(snapshots[0],snapshots[2],CB_TOTAL)==0&&memcmp(snapshots[0],snapshots[1],CB)!=0);
    REQUIRE(make_color(d,fmt,ds,&s,variant)==0&&make_image_usage(d,mp,fmt,usage,&im)==0);
    REQUIRE(make_buffer(d,mp,GUARD+VERTICES*sizeof(Vertex)+GUARD,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,&vertex)==0);
    REQUIRE(make_buffer(d,mp,GUARD+MAX_INDEX*sizeof(uint16_t)+GUARD,VK_BUFFER_USAGE_INDEX_BUFFER_BIT,&index)==0);
    REQUIRE(make_buffer(d,mp,TOTAL,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&out)==0);
    VkFramebuffer fb;VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=1,.pAttachments=&im.view,.width=W,.height=H,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    uint32_t baseline[PIXELS*4]={0};
    for(int mode=0;mode<CASES;mode++){
        memset(vertex.mapped,0xa5,GUARD+VERTICES*sizeof(Vertex)+GUARD);memset(index.mapped,0xa5,GUARD+MAX_INDEX*sizeof(uint16_t)+GUARD);
        Vertex *vs=(Vertex *)((uint8_t *)vertex.mapped+GUARD);uint16_t *ix=(uint16_t *)((uint8_t *)index.mapped+GUARD);
        const Vertex xy[3]={{.x=0,.y=0},{.x=8,.y=0},{.x=0,.y=7}};
        memcpy(vs,xy,sizeof(xy));
        for(unsigned j=0;j<3;j++){
            memcpy(vs[j].decoy,decoys[vertex_choice[variant]],sizeof(vs[j].decoy));
            memcpy(vs[j].fragment_decoy,decoys[fragment_choice[variant]],sizeof(vs[j].fragment_decoy));
        }const uint16_t order[3]={0,1,2};memcpy(ix,order,sizeof(order));
        uint8_t vb[GUARD+VERTICES*sizeof(Vertex)+GUARD],ib[GUARD+MAX_INDEX*sizeof(uint16_t)+GUARD];
        memcpy(vb,vertex.mapped,sizeof(vb));memcpy(ib,index.mapped,sizeof(ib));
        VkDescriptorBufferInfo info[4];VkWriteDescriptorSet wr[4];
        for(unsigned j=0;j<4;j++){
            info[j]=(VkDescriptorBufferInfo){.buffer=uniform[routes[mode][j]].buffer,.offset=0,.range=CB};
            wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=registers[j],.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.pBufferInfo=&info[j]};
        }
        vkUpdateDescriptorSets(d,4,wr,0,NULL);
        memset(out.mapped,0xa5,TOTAL);REQUIRE(sync_host(d,&vertex,0)==0&&sync_host(d,&index,0)==0&&sync_host(d,&out,0)==0);
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        for(unsigned r=0;r<3;r++)barrier(cb,uniform[r].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
        barrier(cb,vertex.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,index.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_INDEX_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_VERTEX_INPUT_BIT);
        barrier(cb,out.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im.image,mode?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,mode?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,mode?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
        VkClearValue bg={.color={.uint32={9,13,17,21}}};
        VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s.pass,.framebuffer=fb,.renderArea={.extent={W,H}},.clearValueCount=1,.pClearValues=&bg};
        vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.layout,0,1,&set,0,NULL);
        VkRect2D rect={.extent={W,H}};vkCmdSetScissor(cb,0,1,&rect);
        VkDeviceSize offset=GUARD;vkCmdBindVertexBuffers(cb,0,1,&vertex.buffer,&offset);vkCmdBindIndexBuffer(cb,index.buffer,GUARD,VK_INDEX_TYPE_UINT16);
        vkCmdDrawIndexed(cb,3,1,0,0,0);
        vkCmdEndRenderPass(cb);
        image_barrier(cb,im.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        VkBufferImageCopy region={.bufferOffset=GUARD,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={W,H,1}};
        vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,out.buffer,1,&region);
        barrier(cb,out.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0);
        const uint8_t *raw=out.mapped;const uint32_t *got=(const uint32_t *)(raw+GUARD);
        unsigned bad=0,visible=0,guards=0,restored=0,delta[2]={0},stage_count[2]={0};
        for(unsigned i=0;i<PIXELS;i++){
            uint32_t want[4],base[4];reference(variant,mode,i,want);reference(variant,0,i,base);const uint32_t *p=got+4*i;
            bad+=memcmp(p,want,sizeof(want))!=0;visible+=memcmp(p,clear,sizeof(clear))!=0;
            if(covered(i))stage_count[i%2]++;
            delta[i%2]+=memcmp(p,base,sizeof(base))!=0;
            if(mode==CASES-1)restored+=memcmp(p,baseline+4*i,sizeof(want))!=0;
            printf("VFC_ROW variant=%s mode=%s i=%u words=%08x%08x%08x%08x\n",variants[variant],names[mode],i,p[0],p[1],p[2],p[3]);
        }
        for(unsigned i=0;i<TOTAL;i++)if(i<GUARD||i>=GUARD+BYTES)guards+=raw[i]!=0xa5;
        unsigned input_bad=(memcmp(vb,vertex.mapped,sizeof(vb))!=0)+(memcmp(ib,index.mapped,sizeof(ib))!=0);
        for(unsigned r=0;r<3;r++)input_bad+=memcmp(snapshots[r],uniform[r].mapped,CB_TOTAL)!=0;
        if(mode==0)memcpy(baseline,got,BYTES);
        printf("VFC_CASE variant=%s name=%s routes=%u,%u,%u,%u pixels=64 visible=%u vertex_delta=%u fragment_delta=%u bad=%u guard_bad=%u input_bad=%u restored_bad=%u\n",variants[variant],names[mode],routes[mode][0],routes[mode][1],routes[mode][2],routes[mode][3],visible,delta[0],delta[1],bad,guards,input_bad,restored);
        REQUIRE(visible==28&&stage_count[0]==16&&stage_count[1]==12&&delta[0]==((routes[mode][0]==1||routes[mode][1]==1)?16u:0u)&&delta[1]==((routes[mode][2]==1||routes[mode][3]==1)?12u:0u)&&bad==0&&guards==0&&input_bad==0&&restored==0);
    }
    vkDestroyFramebuffer(d,fb,NULL);free_buffer(d,&out);free_buffer(d,&index);free_buffer(d,&vertex);
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    vkDestroyPipeline(d,s.pipe,NULL);vkDestroyShaderModule(d,s.vs,NULL);vkDestroyShaderModule(d,s.fs,NULL);vkDestroyPipelineLayout(d,s.layout,NULL);vkDestroyRenderPass(d,s.pass,NULL);
    vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);for(unsigned r=0;r<3;r++)free_buffer(d,&uniform[r]);
    printf("VFC_VARIANT_PASS variant=%s cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4\n",variants[variant]);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored HLSL independent vertex fragment factorial",.apiVersion=VK_API_VERSION_1_1};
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
    printf("VFC_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.apiVersion>=VK_API_VERSION_1_1&&props.limits.maxFramebufferWidth>=W&&props.limits.maxFramebufferHeight>=H);



    REQUIRE(admit(physical));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    for(unsigned v=0;v<6;v++)REQUIRE(run(d,q,cp,&mp,v)==0);
    puts("VFC_PASS variants=6 draws=48 pixels=3072 exact_words=12288");
    vkDestroyCommandPool(d,cp,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
