/* Authored dual alpha hardware filtering and eight texture layers. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_terrain_alpha_filter_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t layers,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={4,4,1},.mipLevels=1,.arrayLayers=layers,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=layers}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to,uint32_t layers) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=layers}};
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

enum {PIXELS=64,PER=48,WORDS=3076,CASES=10,RAW=704};
static const char *names[CASES]={"normal","nearest_both","repeat_both","swap_maps","flip_second_y","half_texel_offset","nearest_second_only","reverse_second_channels","fixed_denominator","restored"};
static const unsigned counts[CASES][5]={{0,0,0,0,0},{0,60,60,52,60},{0,28,28,26,28},{0,62,62,62,62},{0,62,62,62,62},{0,63,63,61,63},{0,60,60,58,60},{0,61,0,61,61},{0,0,0,62,62},{0,0,0,0,0}};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static uint8_t color(unsigned l,unsigned x,unsigned y,unsigned k){
    unsigned a[4]={13+25*l+7*x+3*y,19+19*l+5*x+9*y,31+13*l+11*x+7*y,255};return (uint8_t)a[k];
}
static uint8_t weight(unsigned x,unsigned y,unsigned l){
    unsigned m=l/4,k=l%4;
    if((x==0&&y==0)||(x==3&&y==3)||(m==0&&x==0&&y==3)||(m==1&&x==3&&y==0))return 0;
    return (uint8_t)(16*(1+(43*x+29*y+37*k+61*m+7*x*y+17*m*k)%15));
}
static uint32_t rounded(uint64_t v,unsigned den){return (uint32_t)((v+den/2)/den);}
static int floor4(int v){return v>=0?v/4:-((-v+3)/4);}
static unsigned address(int v,int repeat){return (unsigned)(repeat?(v%4+4)%4:v<0?0:v>3?3:v);}
static unsigned filtered(int mode,unsigned x,unsigned y,unsigned l){
    if(mode==4&&l>=4)y=7-y;
    unsigned idx=mode==3?(l+4)%8:mode==7&&l>=4?11-l:l;
    int sx=(int)(2*x)-1+(mode==5?2:0),sy=(int)(2*y)-1+(mode==5?2:0);
    if(mode==1||(mode==6&&l>=4))return weight(address(floor4(sx+2),0),address(floor4(sy+2),0),idx);
    int bx=floor4(sx),by=floor4(sy),fx=sx-4*bx,fy=sy-4*by;
    unsigned acc=0;
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++)acc+=(unsigned)((dx?fx:4-fx)*(dy?fy:4-fy))*weight(address(bx+dx,mode==2),address(by+dy,mode==2),idx);
    return acc/16;
}
static void reference(int mode,unsigned i,uint32_t v[PER]){
    const unsigned scale[8]={1,2,3,1,2,1,3,2},ox[8]={0,1,2,3,1,3,0,2},oy[8]={1,3,0,2,2,0,3,1};
    unsigned x=i%8,y=i/8,sum[2]={0};uint64_t acc[3]={0};
    for(unsigned l=0;l<8;l++){
        unsigned sx=(x*scale[l]+ox[l])%4,sy=(y*scale[l]+oy[l])%4;
        for(unsigned k=0;k<4;k++)v[4*l+k]=color(l,sx,sy,k);
        unsigned wt=filtered(mode,x,y,l);v[32+l]=wt;sum[l/4]+=wt;
        for(unsigned k=0;k<3;k++)acc[k]+=(uint64_t)wt*v[4*l+k];
    }
    unsigned total=sum[0]+sum[1];
    v[40]=sum[0];v[41]=sum[1];v[42]=total;v[43]=(sum[0]!=0)+(sum[1]!=0);
    for(unsigned k=0;k<3;k++)v[44+k]=total?rounded(acc[k],mode==8?255:total):v[k];
    v[47]=255;
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,unsigned layers,int linear){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    if(linear)need|=VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxArrayLayers>=layers&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VAF_CAP format=%s layers=%u linear=%d query=%d admitted=%d\n",name,layers,linear,(int)r,ok);return ok;
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,int mode,uint32_t baseline[PIXELS*PER]){
    uint32_t *v=out->mapped;for(unsigned i=0;i<WORDS;i++)v[i]=0xabcd0000u+i;
    REQUIRE(sync_host(d,out,0)==0);VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&push);vkCmdDispatch(cb,8,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,out,1)==0);
    unsigned bad=0,hd=0,wd=0,sd=0,md=0,delta=0,guard=0,restored=0;
    for(unsigned i=0;i<PIXELS;i++){
        uint32_t want[PER],base[PER];reference(mode,i,want);reference(0,i,base);
        const uint32_t *p=v+i*PER;
        bad+=memcmp(p,want,sizeof(want))!=0;
        hd+=memcmp(p,base,32*sizeof(uint32_t))!=0;wd+=memcmp(p+32,base+32,8*sizeof(uint32_t))!=0;sd+=memcmp(p+40,base+40,4*sizeof(uint32_t))!=0;md+=memcmp(p+44,base+44,4*sizeof(uint32_t))!=0;delta+=memcmp(p,base,sizeof(base))!=0;
        if(mode==CASES-1)restored+=memcmp(p,baseline+i*PER,sizeof(want))!=0;
    }
    if(mode==0)memcpy(baseline,v,PIXELS*PER*sizeof(uint32_t));
    for(unsigned i=PIXELS*PER;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+i;
    printf("VAF_CASE name=%s pixels=64 sample_delta=%u weight_delta=%u sum_delta=%u material_delta=%u delta=%u bad=%u guard_bad=%u restored_bad=%u\n",names[mode],hd,wd,sd,md,delta,bad,guard,restored);
    REQUIRE(bad==0&&hd==counts[mode][0]&&wd==counts[mode][1]&&sd==counts[mode][2]&&md==counts[mode][3]&&delta==counts[mode][4]&&guard==0&&restored==0);return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    Image im[3]={0};Buffer src={0},raw={0},out={0};
    for(unsigned j=0;j<3;j++)REQUIRE(make_image_usage(d,mp,j==0?VK_FORMAT_R8G8B8A8_UINT:VK_FORMAT_R8G8B8A8_UNORM,usage,j==0?8:1,&im[j])==0);
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0&&make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    uint8_t authored[RAW];memset(authored,0xa5,RAW);
    for(unsigned i=0;i<16;i++)for(unsigned k=0;k<4;k++){for(unsigned l=0;l<8;l++)authored[16+64*l+4*i+k]=color(l,i%4,i/4,k);authored[544+4*i+k]=weight(i%4,i/4,k);authored[624+4*i+k]=weight(i%4,i/4,k+4);}
    memcpy(src.mapped,authored,RAW);memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkBufferImageCopy reg[3]={
        {.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=8},.imageExtent={4,4,1}},
        {.bufferOffset=544,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}},
        {.bufferOffset=624,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}}};
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    for(unsigned j=0;j<3;j++){
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1);
        vkCmdCopyBufferToImage(cb,src.buffer,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1);
        vkCmdCopyImageToBuffer(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,1,&reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,j==0?8:1);
    }
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    REQUIRE(memcmp(raw.mapped,authored,RAW)==0);
    puts("VAF_RAW layer_bytes=512 alpha_first_bytes=64 alpha_second_bytes=64 guard_bytes=64 bad=0");
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=3,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=4,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=3},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0.f};
    VkSampler sampler,linearClamp,linearRepeat;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    sc.magFilter=VK_FILTER_LINEAR;sc.minFilter=VK_FILTER_LINEAR;VK(vkCreateSampler(d,&sc,NULL,&linearClamp));
    sc.addressModeU=VK_SAMPLER_ADDRESS_MODE_REPEAT;sc.addressModeV=VK_SAMPLER_ADDRESS_MODE_REPEAT;VK(vkCreateSampler(d,&sc,NULL,&linearRepeat));
    VkDescriptorImageInfo ii[3]={0};VkWriteDescriptorSet wr[4]={0};
    for(unsigned j=0;j<3;j++){
        ii[j]=(VkDescriptorImageInfo){.sampler=j==0?sampler:linearClamp,.imageView=im[j].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=j,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[j]};
    }
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    wr[3]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=3,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
    vkUpdateDescriptorSets(d,4,wr,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,hdr_sample,sizeof(hdr_sample),&mod,&pipe)==0);
    uint32_t baseline[PIXELS*PER]={0};
    for(int mode=0;mode<CASES;mode++){
        ii[1].sampler=mode==1?sampler:mode==2?linearRepeat:linearClamp;
        ii[2].sampler=(mode==1||mode==6)?sampler:mode==2?linearRepeat:linearClamp;
        vkUpdateDescriptorSets(d,2,wr+1,0,NULL);
        printf("VAF_SAMPLERS mode=%s first=%s second=%s\n",names[mode],mode==1?"nearest_clamp":mode==2?"linear_repeat":"linear_clamp",(mode==1||mode==6)?"nearest_clamp":mode==2?"linear_repeat":"linear_clamp");
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,mode,baseline)==0);
    }
    vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroySampler(d,sampler,NULL);vkDestroySampler(d,linearClamp,NULL);vkDestroySampler(d,linearRepeat,NULL);
    for(unsigned j=0;j<3;j++){vkDestroyImageView(d,im[j].view,NULL);vkDestroyImage(d,im[j].image,NULL);vkFreeMemory(d,im[j].memory,NULL);}
    free_buffer(d,&out);free_buffer(d,&raw);free_buffer(d,&src);
    puts("VAF_PASS cases=10 positions=640 exact_words=30720 restored=64 texture_bytes=640");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored terrain alpha filtering",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties props[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,props);
        for(uint32_t j=0;j<count;j++)if(props[j].queueCount&&(props[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    printf("VAF_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=8&&props.limits.maxStorageBufferRange>=WORDS*sizeof(uint32_t));



    REQUIRE(props.limits.subTexelPrecisionBits>=2);
    REQUIRE(admit(physical,VK_FORMAT_R8G8B8A8_UINT,"RGBA8_UINT",8,0)&&admit(physical,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8_UNORM",1,1));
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
