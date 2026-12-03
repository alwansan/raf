/* Immutable BC3 chains, separate image/sampler bindings and selective rollback. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bc_chain_sampler_spirv.h"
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
    printf("BCK_CAP format=%s feature=%d query=%d admitted=%d\n",name,feature,(int)r,ok);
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
static const char *phases[]={"baseline","image_only","sampler_fault","sampler_restored","restored"};
static const int routes[5][4]={{0,0,0,0},{1,0,1,0},{1,0,1,0},{1,0,1,0},{0,0,0,0}};
static const int sampler_routes[5][4]={{0,1,2,3},{0,1,2,3},{1,1,0,3},{0,1,2,3},{0,1,2,3}};
/* Integer reference for u=1+(x+0.5)/w, v=(y+0.5)/h.
 * All nearest sample centers avoid integer texel boundaries. */
static void expected_pixel(int kind,int sid,int l,int m,int x,int y,uint8_t p[4]){
    int em=(sid&2)?0:m,ew=width(em),eh=height(em);
    int sx=(sid&1)?ew-1:((2*x+1)*ew)/(2*width(m));
    int sy=((2*y+1)*eh)/(2*height(m));
    pixel(kind,l,em,sx,sy,p);
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,
                  int phase,int slot,int kind,int sid,int l,int m,uint32_t baseline[4][6][140]){
    int w=width(m),h=height(m),n=w*h;
    uint32_t *v=out->mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push[]={(uint32_t)w,(uint32_t)h,(uint32_t)l,(uint32_t)m,(uint32_t)slot};
    vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);
    vkCmdDispatch(cb,(uint32_t)(w+3)/4,(uint32_t)(h+3)/4,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,out,1)==0);
    int bad=0,delta=0,guard=0,expected_delta=0;
    uint32_t *base=baseline[slot][l*3+m];
    for(int i=0;i<n;i++){
        uint8_t want[4],original[4];expected_pixel(kind,sid,l,m,i%w,i/w,want);expected_pixel(0,slot,l,m,i%w,i/w,original);int a=0;
        expected_delta+=memcmp(want,original,4)!=0;
        for(int j=0;j<4;j++)a|=v[i*4+j]!=want[j];
        bad+=a;
        if(phase==0)memcpy(base+i*4,v+i*4,16);
        delta+=memcmp(base+i*4,v+i*4,16)!=0;
        if(a)printf("BCK_DIFF phase=%s slot=%d layer=%d mip=%d index=%d\n",phases[phase],slot,l,m,i);
    }
    for(int i=4*n;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+(uint32_t)i;
    printf("BCK_CASE phase=%s slot=%d chain=%d sampler=%d layer=%d mip=%d effective_mip=%d pixels=%d delta=%d bad=%d guard_bad=%d\n",phases[phase],slot,kind,sid,l,m,(sid&2)?0:m,n,delta,bad,guard);
    REQUIRE(!bad&&!guard&&delta==expected_delta);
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
    printf("BCK_RAW chain=%d phase=%s bytes=192 guard_bytes=112 bad=%u guard_bad=%u input_bad=%u\n",kind,final?"final":"initial",bad,guards,input_bad);
    REQUIRE(!bad&&!guards&&!input_bad);
    if(!final)free_buffer(d,&src);
    free_buffer(d,&raw);return 0;
}
/* Binding 0 = sampled images, binding 2 = independent samplers.
 * Every dispatch finishes before any descriptor write. */
static int write_images(VkDevice d,VkDescriptorSet set,const Image *im,unsigned first,unsigned count){
    REQUIRE(first<4&&count>0&&count<=4-first);
    VkDescriptorImageInfo ii[4]={0};
    for(unsigned j=0;j<count;j++)ii[j]=(VkDescriptorImageInfo){.imageView=im->view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.dstArrayElement=first,
        .descriptorCount=count,.descriptorType=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,.pImageInfo=ii};
    vkUpdateDescriptorSets(d,1,&wr,0,NULL);return 0;
}
static int write_samplers(VkDevice d,VkDescriptorSet set,const VkSampler *samplers,unsigned first,unsigned count){
    REQUIRE(first<4&&count>0&&count<=4-first);
    VkDescriptorImageInfo ii[4]={0};
    for(unsigned j=0;j<count;j++)ii[j].sampler=samplers[j];
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=2,.dstArrayElement=first,
        .descriptorCount=count,.descriptorType=VK_DESCRIPTOR_TYPE_SAMPLER,.pImageInfo=ii};
    vkUpdateDescriptorSets(d,1,&wr,0,NULL);return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,const VkSampler samplers[4]){
    Image im[2]={0};Buffer out={0};
    REQUIRE(memcmp(manifest[0],manifest[1],64)==0&&memcmp(manifest[0]+96,manifest[1]+96,64)==0);
    puts("BCK_MANIFEST chains=2 bytes_per_chain=192 shared_top_bytes=128 lower_bytes_per_chain=64");
    for(int k=0;k<2;k++){
        REQUIRE(make_image_usage(d,mp,VK_FORMAT_BC3_UNORM_BLOCK,usage,&im[k])==0);
        REQUIRE(snapshot(d,q,cp,mp,&im[k],k,0)==0);
    }
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
    vkUpdateDescriptorSets(d,1,&wr,0,NULL);
    uint32_t baseline[4][6][140]={0};
    int image_state[4]={-1,-1,-1,-1},sampler_state[4]={-1,-1,-1,-1};
    unsigned image_writes=0,sampler_writes=0,image_touched=0,sampler_touched=0;
    puts("BCK_LAYOUT sets=1 sampled_images=4 samplers=4 storage_count=1 static_shader_indices=4 selected_mask=5");
    for(int ph=0;ph<5;ph++){
        unsigned imask=0,smask=0,iw=0,sw=0,it=0,st=0;
        if(ph==0){
            REQUIRE(write_images(d,set,&im[0],0,4)==0);
            REQUIRE(write_samplers(d,set,samplers,0,4)==0);
            for(int s=0;s<4;s++){image_state[s]=0;sampler_state[s]=s;}
            iw=sw=1;it=st=4;imask=smask=15;
        }else if(ph==1||ph==4){
            int k=ph==1?1:0;
            for(unsigned s=0;s<4;s+=2){
                REQUIRE(write_images(d,set,&im[k],s,1)==0);
                image_state[s]=k;imask|=1u<<s;iw++;it++;
            }
        }else{
            for(unsigned s=0;s<4;s+=2){
                unsigned sid=(unsigned)sampler_routes[ph][s];
                REQUIRE(write_samplers(d,set,&samplers[sid],s,1)==0);
                sampler_state[s]=(int)sid;smask|=1u<<s;sw++;st++;
            }
        }
        REQUIRE(memcmp(image_state,routes[ph],sizeof(image_state))==0&&memcmp(sampler_state,sampler_routes[ph],sizeof(sampler_state))==0);
        REQUIRE(imask==(ph==0?15u:(ph==1||ph==4)?5u:0u)&&smask==(ph==0?15u:(ph==2||ph==3)?5u:0u));
        image_writes+=iw;sampler_writes+=sw;image_touched+=it;sampler_touched+=st;
        printf("BCK_BIND phase=%s images=%d,%d,%d,%d samplers=%d,%d,%d,%d image_mask=%u sampler_mask=%u image_writes=%u sampler_writes=%u\n",
            phases[ph],image_state[0],image_state[1],image_state[2],image_state[3],sampler_state[0],sampler_state[1],sampler_state[2],sampler_state[3],imask,smask,iw,sw);
        for(int slot=0;slot<4;slot++)for(int l=0;l<LAYERS;l++)for(int m=0;m<MIPS;m++)
            REQUIRE(sample(d,q,cp,layout,set,pipe,&out,ph,slot,image_state[slot],sampler_state[slot],l,m,baseline)==0);
    }
    for(int k=0;k<2;k++){
        REQUIRE(snapshot(d,q,cp,mp,&im[k],k,1)==0);
        vkDestroyImageView(d,im[k].view,NULL);vkDestroyImage(d,im[k].image,NULL);vkFreeMemory(d,im[k].memory,NULL);
    }
    free_buffer(d,&out);
    REQUIRE(image_writes==5&&sampler_writes==5&&image_touched==8&&sampler_touched==8);
    puts("BCK_PASS phases=5 slots=4 dispatches=120 samples=1680 words=6720 delta=106 restored=336 raw_bytes=768 guard_bytes=448 image_writes=5 sampler_writes=5 image_touched=8 sampler_touched=8");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored BC3 separate image sampler transaction",.apiVersion=VK_API_VERSION_1_0};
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
    printf("BCK_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);


    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    REQUIRE(admit(physical,VK_FORMAT_BC3_UNORM_BLOCK,"BC3",!!f.textureCompressionBC));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionBC=VK_TRUE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    REQUIRE(props.limits.maxPerStageDescriptorSamplers>=4&&props.limits.maxPerStageDescriptorSampledImages>=4&&props.limits.maxDescriptorSetSamplers>=4&&props.limits.maxDescriptorSetSampledImages>=4&&props.limits.maxPushConstantsSize>=20&&props.limits.maxPerStageResources>=9);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,.descriptorCount=4,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_SAMPLER,.descriptorCount=4,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=3,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,.descriptorCount=4},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_SAMPLER,.descriptorCount=4}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=3,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=20};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,array_sample,sizeof(array_sample),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler samplers[4];
    for(unsigned sid=0;sid<4;sid++){
        sc.addressModeU=(sid&1)?VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE:VK_SAMPLER_ADDRESS_MODE_REPEAT;
        sc.maxLod=(sid&2)?0.f:2.f;
        VK(vkCreateSampler(d,&sc,NULL,&samplers[sid]));
        printf("BCK_SAMPLER id=%u wrap=%s max_lod=%u nearest=1\n",sid,(sid&1)?"clamp":"repeat",(sid&2)?0u:2u);
    }
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,samplers)==0);
    vkDestroyCommandPool(d,cp,NULL);for(unsigned sid=0;sid<4;sid++)vkDestroySampler(d,samplers[sid],NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    return 0;
}
