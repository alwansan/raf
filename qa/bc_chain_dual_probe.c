/* Two ordered consumer caches, preflight all edits, deliberate stale control and rollback. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bc_chain_dual_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={7,5,1},.mipLevels=3,.arrayLayers=2,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .viewType=VK_IMAGE_VIEW_TYPE_2D_ARRAY,.format=format,
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=3,.layerCount=2}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=3,.layerCount=2}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}


enum {LAYERS=2,MIPS=3,REGIONS=6,WORDS=144,CAP=1024};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static int width(int mip){return 7>>mip;}
static int height(int mip){return 5>>mip;}
static int block(int mip,int x,int y){return (y/4)*((width(mip)+3)/4)+x/4;}
static void pixel(int kind,int layer,int mip,int x,int y,uint8_t p[4]){
    int b=block(mip,x,y),red=((x+layer+mip)&1)==0;
    p[0]=red?255:0;p[1]=red?0:255;p[2]=0;
    p[3]=(uint8_t)(((x+y)&1)?20+50*layer+10*mip+2*b:200-30*layer-20*mip-3*b);
    if(kind&&mip){uint8_t v=p[0];p[0]=p[1];p[1]=v;p[3]=(uint8_t)(255-p[3]);}
}
static void encode_block(int kind,int l,int m,int b,uint8_t p[16]){
    p[0]=(uint8_t)(200-30*l-20*m-3*b);p[1]=(uint8_t)(20+50*l+10*m+2*b);
    if(kind&&m){p[0]=(uint8_t)(255-p[0]);p[1]=(uint8_t)(255-p[1]);}
    uint64_t a=0;uint32_t c=0;
    for(int i=0;i<16;i++){
        a|=(uint64_t)((i%4+i/4)&1)<<(3*i);
        c|=(uint32_t)(((i%4+l+m)&1)^(kind&&m))<<(2*i);
    }
    for(int i=0;i<6;i++)p[2+i]=(uint8_t)(a>>(8*i));
    p[8]=0;p[9]=248;p[10]=224;p[11]=7;
    for(int i=0;i<4;i++)p[12+i]=(uint8_t)(c>>(8*i));
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    const VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&needed)==needed&&ip.maxExtent.width>=7&&ip.maxExtent.height>=5&&ip.maxMipLevels>=3&&ip.maxArrayLayers>=2&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("BCD_CAP format=%s feature=%d query=%d admitted=%d\n",name,feature,(int)r,ok);
    return ok;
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

static const uint8_t manifest[2][192]={
    {0xc8,0x14,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xc5,0x16,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xc2,0x18,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xbf,0x1a,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xb4,0x1e,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa0,0x28,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xaa,0x46,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa7,0x48,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa4,0x4a,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa1,0x4c,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0x96,0x50,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0x82,0x5a,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11},
    {0xc8,0x14,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xc5,0x16,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xc2,0x18,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0xbf,0x1a,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0x4b,0xe1,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44,0x5f,0xd7,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xaa,0x46,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa7,0x48,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa4,0x4a,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0xa1,0x4c,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0x69,0xaf,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x11,0x11,0x11,0x11,0x7d,0xa5,0x08,0x12,0x04,0x08,0x12,0x04,0x00,0xf8,0xe0,0x07,0x44,0x44,0x44,0x44}
};
static const char *phases[]={"baseline","rejected","linked","stale_control","relinked","restored"};
/* Identity = 2*source_image + source_layer. Destination order is independent. */
static const int routes[6][2]={{0,0},{0,0},{2,2},{0,2},{2,2},{0,0}}; /* source identity for selected layer0, per cache */
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,
                  int phase,int slot,int id,int l,int m,uint32_t baseline[2][6][140],uint32_t direct[6][140],int expected_cross){
    int w=width(m),h=height(m),n=w*h;
    uint32_t *v=out->mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push[]={(uint32_t)w,(uint32_t)h,(uint32_t)l,(uint32_t)m};
    vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);
    vkCmdDispatch(cb,(uint32_t)(w+3)/4,(uint32_t)(h+3)/4,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,out,1)==0);
    int bad=0,delta=0,guard=0,cross=0,expected_delta=0;
    uint32_t *base=baseline[slot][l*3+m];
    for(int i=0;i<n;i++){
        uint8_t want[4],base_pixel[4];pixel(id/2,id%2,m,i%w,i/w,want);pixel(0,l,m,i%w,i/w,base_pixel);int a=0;
        expected_delta+=memcmp(want,base_pixel,4)!=0;
        for(int j=0;j<4;j++)a|=v[i*4+j]!=want[j];
        bad+=a;
        if(phase==0)memcpy(base+i*4,v+i*4,16);
        delta+=memcmp(base+i*4,v+i*4,16)!=0;
        if(slot==0)memcpy(direct[l*3+m]+4*i,v+4*i,16);
        else cross+=memcmp(direct[l*3+m]+4*i,v+4*i,16)!=0;
        if(a)printf("BCD_DIFF phase=%s slot=%d layer=%d mip=%d index=%d\n",phases[phase],slot,l,m,i);
    }
    for(int i=4*n;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+(uint32_t)i;
    printf("BCD_CASE phase=%s slot=%d source=%d dest=%d mip=%d pixels=%d delta=%d cross_delta=%d bad=%d guard_bad=%d\n",phases[phase],slot,id,l,m,n,delta,cross,bad,guard);
    REQUIRE(!bad&&!guard&&delta==expected_delta&&cross==expected_cross);
    return 0;
}
static int snapshot(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *im,int kind,int final){
    Buffer src={0},raw={0};uint8_t authored[CAP],packed[192];memset(authored,0xa5,CAP);
    VkBufferImageCopy regions[REGIONS]={0};size_t end=16,cursor=0;
    for(int l=0;l<LAYERS;l++)for(int m=0;m<MIPS;m++){
        int i=l*MIPS+m,w=width(m),h=height(m),blocks=((w+3)/4)*((h+3)/4);
        size_t len=(size_t)blocks*16,off=end;end+=len+16;
        REQUIRE(end<=CAP&&cursor+len<=192&&off%16==0);
        for(int j=0;j<blocks;j++)encode_block(kind,l,m,j,authored+off+16*j);
        memcpy(packed+cursor,authored+off,len);cursor+=len;
        regions[i]=(VkBufferImageCopy){.bufferOffset=off,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=(uint32_t)m,.baseArrayLayer=(uint32_t)l,.layerCount=1},.imageExtent={(uint32_t)w,(uint32_t)h,1}};
    }
    REQUIRE(cursor==192&&end==304&&memcmp(packed,manifest[kind],192)==0);
    if(!final){REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);memcpy(src.mapped,authored,end);REQUIRE(sync_host(d,&src,0)==0);}
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);memset(raw.mapped,0xa5,end);
    REQUIRE(sync_host(d,&raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    if(!final){
        barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,REGIONS,regions);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    }else{
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    }
    vkCmdCopyImageToBuffer(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,REGIONS,regions);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    const uint8_t *got=raw.mapped;unsigned bad=0,guards=0;
    for(size_t k=0;k<end;k++){
        int payload=0;for(int i=0;i<REGIONS;i++){unsigned m=(unsigned)i%3;size_t off=(size_t)regions[i].bufferOffset,len=m==0?64:16;payload|=k>=off&&k<off+len;}
        if(got[k]!=authored[k]){if(payload)bad++;else guards++;}
    }
    unsigned input_bad=final?0:memcmp(src.mapped,authored,end)!=0;
    printf("BCD_RAW chain=%d phase=%s bytes=192 guard_bytes=112 bad=%u guard_bad=%u input_bad=%u\n",kind,final?"final":"initial",bad,guards,input_bad);
    REQUIRE(!bad&&!guards&&!input_bad);
    if(!final)free_buffer(d,&src);
    free_buffer(d,&raw);return 0;
}
static void bind_image(VkDevice d,VkDescriptorSet set,VkSampler sampler,const Image *im){
    VkDescriptorImageInfo ii={.sampler=sampler,.imageView=im->view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
    vkUpdateDescriptorSets(d,1,&wr,0,NULL);
}
/* Copy complete compressed subresources at matching dimensions. The cache owns
 * separate storage; copying source bytes never aliases either source image. */
static int refresh_cache(VkDevice d,VkQueue q,VkCommandPool cp,Image *source,Image *cache,
                         unsigned first_layer,unsigned dest_layer,unsigned layers,unsigned first_mip,unsigned mips,int initial){
    REQUIRE(first_layer<2&&dest_layer<2&&layers>0&&layers<=2-first_layer&&layers<=2-dest_layer&&first_mip<3&&mips>0&&mips<=3-first_mip);
    VkImageCopy regions[6]={0};unsigned n=0;
    for(unsigned l=first_layer;l<first_layer+layers;l++)for(unsigned m=first_mip;m<first_mip+mips;m++){
        VkImageSubresourceLayers sub={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=m,.baseArrayLayer=l,.layerCount=1};
        VkImageSubresourceLayers dst=sub;dst.baseArrayLayer=dest_layer+l-first_layer;
        regions[n++]=(VkImageCopy){.srcSubresource=sub,.dstSubresource=dst,.extent={(uint32_t)width((int)m),(uint32_t)height((int)m),1}};
    }
    REQUIRE(n==layers*mips);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    image_barrier(cb,source->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
        VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
        VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,cache->image,initial?VK_IMAGE_LAYOUT_UNDEFINED:VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
        initial?0:VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,
        initial?VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT:VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImage(cb,source->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,cache->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,n,regions);
    image_barrier(cb,source->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
        VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    image_barrier(cb,cache->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
        VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);return 0;
}
static int cache_snapshot(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *cache,int ph,int slot,int selected,uint8_t previous[192]){
    Buffer raw={0};VkBufferImageCopy regions[6]={0};uint8_t expected[304],packed[192];
    memset(expected,0xa5,sizeof(expected));size_t end=16,cursor=0;
    for(unsigned l=0;l<2;l++)for(unsigned m=0;m<3;m++){
        unsigned w=(unsigned)width((int)m),h=(unsigned)height((int)m),n=m==0?64:16,i=3*l+m;
        REQUIRE(cursor+n<=192&&end+n+16<=sizeof(expected));
        int id=l?1:selected;size_t mo=cursor%96+96u*(unsigned)(id&1);
        memcpy(expected+end,manifest[id/2]+mo,n);
        regions[i]=(VkBufferImageCopy){.bufferOffset=end,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=m,.baseArrayLayer=l,.layerCount=1},.imageExtent={w,h,1}};
        cursor+=n;end+=n+16;
    }
    REQUIRE(cursor==192&&end==sizeof(expected));
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    memset(raw.mapped,0xa5,end);REQUIRE(sync_host(d,&raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,cache->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
        VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_TRANSFER_READ_BIT,
        VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImageToBuffer(cb,cache->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,6,regions);
    image_barrier(cb,cache->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
        VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    const uint8_t *got=raw.mapped;unsigned bad=0,guards=0,delta[6]={0},previous_delta=0;cursor=0;
    for(unsigned i=0;i<6;i++){
        unsigned m=i%3,n=m==0?64:16;size_t off=(size_t)regions[i].bufferOffset;
        memcpy(packed+cursor,got+off,n);
        for(unsigned j=0;j<n;j++){
            bad+=got[off+j]!=expected[off+j];
            delta[i]+=got[off+j]!=manifest[0][cursor+j];
            previous_delta+=got[off+j]!=previous[cursor+j];
        }
        cursor+=n;
    }
    for(size_t j=0;j<end;j++){
        int payload=0;for(unsigned i=0;i<6;i++){size_t off=(size_t)regions[i].bufferOffset,n=i%3==0?64:16;payload|=j>=off&&j<off+n;}
        if(!payload)guards+=got[j]!=0xa5;
    }
    printf("BCD_CACHE phase=%s slot=%d source0=%d source1=1 bytes=192 guard_bytes=112 layer0_delta=%u,%u,%u layer1_delta=%u,%u,%u previous_delta=%u bad=%u guard_bad=%u\n",phases[ph],slot,selected,delta[0],delta[1],delta[2],delta[3],delta[4],delta[5],previous_delta,bad,guards);
    REQUIRE(!bad&&!guards);
    for(unsigned l=0;l<2;l++){int id=l?1:selected;REQUIRE(memcmp(packed+96*l,manifest[id/2]+96*(id%2),96)==0);}
    memcpy(previous,packed,192);
    free_buffer(d,&raw);return 0;
}
typedef struct {unsigned slot,layer,old_id,new_id;} Edit;
enum Gate {OK=0,COUNT,SCOPE,DUPLICATE,IDENTITY,STALE,TARGET};
/* Read-only gate over the complete ordered edit batch. No driver calls here.
 * Both consumer lists must be updated at layer0 and retain layer1. */
static enum Gate preflight(const int state[2],const Edit *edits,unsigned count,unsigned target){
    if(count!=2)return COUNT;
    unsigned seen=0;
    for(unsigned i=0;i<count;i++){
        const Edit *e=&edits[i];
        if(e->slot>=2||e->layer!=0)return SCOPE;
        unsigned bit=1u<<e->slot;if(seen&bit)return DUPLICATE;seen|=bit;
        if((e->old_id!=0&&e->old_id!=2)||(e->new_id!=0&&e->new_id!=2))return IDENTITY;
        if((int)e->old_id!=state[e->slot])return STALE;
        if(e->new_id!=target)return TARGET;
    }
    return seen==3?OK:COUNT;
}
static int gate_controls(void){
    const int state[2]={0,0};
    const Edit good[2]={{0,0,0,2},{1,0,0,2}};
    const Edit stale[2]={{0,0,0,2},{1,0,2,2}};
    const Edit duplicate[2]={{0,0,0,2},{0,0,0,2}};
    const Edit outside[2]={{0,0,0,2},{1,1,0,2}};
    const Edit unknown[2]={{0,0,0,2},{1,0,0,4}};
    const Edit target[2]={{0,0,0,2},{1,0,0,0}};
    const Edit reverse[2]={{1,0,0,2},{0,0,0,2}};
    REQUIRE(preflight(state,good,2,2)==OK&&preflight(state,reverse,2,2)==OK);
    REQUIRE(preflight(state,good,1,2)==COUNT&&preflight(state,stale,2,2)==STALE);
    REQUIRE(preflight(state,duplicate,2,2)==DUPLICATE&&preflight(state,outside,2,2)==SCOPE);
    REQUIRE(preflight(state,unknown,2,2)==IDENTITY&&preflight(state,target,2,2)==TARGET);
    REQUIRE(state[0]==0&&state[1]==0);
    puts("BCD_PREFLIGHT controls=8 accepted=2 rejected=6 mutation=0");
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet sets[2],VkPipeline pipe,VkSampler sampler){
    Image im[4]={0};Buffer out={0};
    REQUIRE(gate_controls()==0);
    REQUIRE(memcmp(manifest[0],manifest[1],64)==0&&memcmp(manifest[0]+96,manifest[1]+96,64)==0);
    puts("BCD_MANIFEST chains=2 bytes_per_chain=192 shared_top_bytes=128 lower_bytes_per_chain=64");
    for(int k=0;k<4;k++){
        REQUIRE(make_image_usage(d,mp,VK_FORMAT_BC3_UNORM_BLOCK,usage,&im[k])==0);
        if(k<2)REQUIRE(snapshot(d,q,cp,mp,&im[k],k,0)==0);
    }
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    for(int k=0;k<2;k++){
        VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
        VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[k],.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
        vkUpdateDescriptorSets(d,1,&wr,0,NULL);bind_image(d,sets[k],sampler,&im[k+2]);
    }
    puts("BCD_LAYOUT images=4 source_images=2 cache_images=2 sets=2 image_writes=2 selected_layer=0");
    uint32_t baseline[2][6][140]={0},direct[6][140]={0};
    uint8_t previous[2][192];memcpy(previous[0],manifest[0],192);memcpy(previous[1],manifest[0],192);
    int state[2]={0,0};unsigned total_regions=0,total_bytes=0;
    for(int ph=0;ph<6;ph++){
        unsigned regions=0,bytes=0,mask=0;
        if(ph==0){
            for(unsigned s=0;s<2;s++){
                REQUIRE(refresh_cache(d,q,cp,&im[0],&im[2+s],0,0,2,0,3,1)==0);
                regions+=6;bytes+=192;mask|=1u<<s;
            }
        }else if(ph==1){
            const Edit rejected[2]={{0,0,0,2},{1,0,2,2}};
            REQUIRE(preflight(state,rejected,2,2)==STALE);
            puts("BCD_GATE phase=rejected result=STALE writes=0");
        }else if(ph==2||ph==5){
            unsigned old=ph==2?0:2,target=ph==2?2:0;
            const Edit batch[2]={{0,0,old,target},{1,0,old,target}};
            REQUIRE(preflight(state,batch,2,target)==OK);
            printf("BCD_GATE phase=%s result=OK writes=2\n",phases[ph]);
            for(unsigned i=0;i<2;i++){
                const Edit *e=&batch[i];
                REQUIRE(refresh_cache(d,q,cp,&im[e->new_id/2],&im[2+e->slot],0,0,1,1,2,0)==0);
                state[e->slot]=(int)e->new_id;regions+=2;bytes+=32;mask|=1u<<e->slot;
            }
        }else{
            /* Authored diagnostic ONLY: deliberately create a stale secondary list
             * by changing the first cache independently, then repair it. */
            unsigned target=ph==3?0:2;
            REQUIRE(state[0]==(ph==3?2:0)&&state[1]==2);
            REQUIRE(refresh_cache(d,q,cp,&im[target/2],&im[2],0,0,1,1,2,0)==0);
            state[0]=(int)target;regions=2;bytes=32;mask=1;
            printf("BCD_CONTROL phase=%s selected_cache=0 source=%u\n",phases[ph],target);
        }
        REQUIRE(memcmp(state,routes[ph],sizeof(state))==0);
        REQUIRE(mask==(ph==1?0u:ph==3||ph==4?1u:3u));
        total_regions+=regions;total_bytes+=bytes;
        printf("BCD_ROUTE phase=%s source0=%d source1=%d regions=%u copied_bytes=%u cache_mask=%u total_regions=%u total_bytes=%u\n",phases[ph],state[0],state[1],regions,bytes,mask,total_regions,total_bytes);
        for(int s=0;s<2;s++)REQUIRE(cache_snapshot(d,q,cp,mp,&im[2+s],ph,s,state[s],previous[s])==0);
        for(int l=0;l<LAYERS;l++)for(int m=0;m<MIPS;m++)for(int s=0;s<2;s++){
            int id=l?1:state[s],cross=s&&l==0&&m&&state[0]!=state[1]?width(m)*height(m):0;
            REQUIRE(sample(d,q,cp,layout,sets[s],pipe,&out,ph,s,id,l,m,baseline,direct,cross)==0);
        }
    }
    for(int k=0;k<4;k++){
        if(k<2)REQUIRE(snapshot(d,q,cp,mp,&im[k],k,1)==0);
        vkDestroyImageView(d,im[k].view,NULL);vkDestroyImage(d,im[k].image,NULL);vkFreeMemory(d,im[k].memory,NULL);
    }
    free_buffer(d,&out);
    REQUIRE(total_regions==24&&total_bytes==576);
    puts("BCD_PASS phases=6 slots=2 dispatches=72 samples=1008 words=4032 delta=35 cross_delta=7 restored=168 source_raw=768 cache_raw=2304 guard_bytes=1792 copy_regions=24 copied_bytes=576 image_writes=2 rejected_writes=0");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored dual BC3 cache transaction",.apiVersion=VK_API_VERSION_1_0};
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
    printf("BCD_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);


    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    REQUIRE(admit(physical,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",!!f.textureCompressionBC));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionBC=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=2},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=2}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=2,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[2]={ds,ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=2,.pSetLayouts=layouts};
    VkDescriptorSet sets[2];VK(vkAllocateDescriptorSets(d,&da,sets));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=16};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,array_sample,sizeof(array_sample),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    REQUIRE(run(d,q,cp,&mp,layout,sets,pipe,sampler)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    return 0;
}
