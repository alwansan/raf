/* Authored dual alpha single-subresource update and rollback. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_terrain_alpha_update_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,uint32_t layers,uint32_t mips,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=format,.extent={4,4,1},.mipLevels=mips,.arrayLayers=layers,.samples=VK_SAMPLE_COUNT_1_BIT,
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
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to,uint32_t layers,uint32_t mips,uint32_t base) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.baseMipLevel=base,.levelCount=mips,.layerCount=layers}};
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

enum {PIXELS=64,PER=48,WORDS=3076,CASES=12,RAW=744};
static const char *names[CASES]={"normal","first_excluded_before","second_excluded_before","first_changed","first_excluded_after","first_tail_after","both_changed","second_changed","second_excluded_after","second_tail_after","second_only1","restored"};
static const unsigned view_routes[CASES][2]={{0,0},{3,0},{0,3},{0,0},{3,0},{2,0},{0,0},{0,0},{0,3},{0,2},{0,4},{0,0}};
static const unsigned states[CASES]={0,0,0,1,1,1,3,2,2,2,2,0};
static const unsigned view_ranges[6][2]={{0,3},{1,2},{2,1},{0,1},{1,1},{0,2}};
static const unsigned counts[CASES][7]={{0,0,0,0,0,0,0},{0,64,64,63,64,64,0},{0,64,64,63,64,0,64},{0,64,60,64,64,64,0},{0,64,64,63,64,64,0},{0,64,64,64,64,64,0},{0,64,64,64,64,64,64},{0,64,60,64,64,0,64},{0,64,64,63,64,0,64},{0,64,64,64,64,0,64},{0,64,64,64,64,0,64},{0,0,0,0,0,0,0}};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static uint8_t color(unsigned l,unsigned x,unsigned y,unsigned k){
    unsigned a[4]={13+25*l+7*x+3*y,19+19*l+5*x+9*y,31+13*l+11*x+7*y,255};return (uint8_t)a[k];
}
static uint8_t weight(unsigned mip,unsigned x,unsigned y,unsigned l){
    if(mip==0&&x==0&&y==0)return 0;
    return (uint8_t)(128u*((((x+1)*(l+3)+(y+2)*(mip+1)+x*y+3*mip+(l/4)*5)%11)<5));
}
static uint32_t rounded(uint64_t v,unsigned den){return (uint32_t)((v+den/2)/den);}
static int floor16(int v){return v>=0?v/16:-((-v+15)/16);}
static unsigned clamp_coord(int v,unsigned side){return (unsigned)(v<0?0:v>=(int)side?(int)side-1:v);}
static unsigned spatial(unsigned mip,unsigned x,unsigned y,unsigned l,unsigned state){
    unsigned side=4u>>mip;
    int sx=(int)((2*x+1)*side)-8,sy=(int)((2*y+1)*side)-8,bx=floor16(sx),by=floor16(sy),fx=sx-16*bx,fy=sy-16*by;
    unsigned n=0;
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++)
        n+=(unsigned)((dx?fx:16-fx)*(dy?fy:16-fy))*weight(mip,clamp_coord(bx+dx,side),clamp_coord(by+dy,side),l);
    unsigned v=n/256;
    return mip==1&&(state&(1u<<(l/4)))?128u-v:v;
}
static unsigned filtered(int mode,unsigned x,unsigned y,unsigned l){
    unsigned vid=view_routes[mode][l/4],mip=view_ranges[vid][0],a=spatial(mip,x,y,l,states[mode]);
    unsigned d=view_ranges[vid][1]>1?1u:0u;
    return d%2?(a+spatial(mip+1,x,y,l,states[mode]))/2:a;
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
    for(unsigned k=0;k<3;k++)v[44+k]=total?rounded(acc[k],total):v[k];
    v[47]=255;
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,unsigned layers,int linear){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    if(linear)need|=VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxArrayLayers>=layers&&ip.maxMipLevels>=(linear?3u:1u)&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VAU_CAP format=%s layers=%u mips=%u linear=%d query=%d admitted=%d\n",name,layers,linear?3u:1u,linear,(int)r,ok);return ok;
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,int mode,uint32_t baseline[PIXELS*PER]){
    uint32_t *v=out->mapped;for(unsigned i=0;i<WORDS;i++)v[i]=0xabcd0000u+i;
    REQUIRE(sync_host(d,out,0)==0);VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    vkCmdDispatch(cb,8,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,out,1)==0);
    unsigned bad=0,hd=0,wd=0,sd=0,md=0,delta=0,guard=0,restored=0,first_delta=0,second_delta=0;
    for(unsigned i=0;i<PIXELS;i++){
        uint32_t want[PER],base[PER];reference(mode,i,want);reference(0,i,base);
        const uint32_t *p=v+i*PER;
        bad+=memcmp(p,want,sizeof(want))!=0;
        hd+=memcmp(p,base,32*sizeof(uint32_t))!=0;wd+=memcmp(p+32,base+32,8*sizeof(uint32_t))!=0;sd+=memcmp(p+40,base+40,4*sizeof(uint32_t))!=0;md+=memcmp(p+44,base+44,4*sizeof(uint32_t))!=0;delta+=memcmp(p,base,sizeof(base))!=0;
        first_delta+=memcmp(p+32,base+32,4*sizeof(uint32_t))!=0;
        second_delta+=memcmp(p+36,base+36,4*sizeof(uint32_t))!=0;
        if(mode==CASES-1)restored+=memcmp(p,baseline+i*PER,sizeof(want))!=0;
        printf("VAU_ROW mode=%s i=%u words=",names[mode],i);
        for(unsigned j=0;j<PER;j++)printf("%08x",(unsigned)p[j]);
        puts("");
    }
    if(mode==0)memcpy(baseline,v,PIXELS*PER*sizeof(uint32_t));
    for(unsigned i=PIXELS*PER;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+i;
    printf("VAU_CASE name=%s pixels=64 sample_delta=%u weight_delta=%u sum_delta=%u material_delta=%u delta=%u first_delta=%u second_delta=%u bad=%u guard_bad=%u restored_bad=%u\n",names[mode],hd,wd,sd,md,delta,first_delta,second_delta,bad,guard,restored);
    REQUIRE(bad==0&&hd==counts[mode][0]&&wd==counts[mode][1]&&sd==counts[mode][2]&&md==counts[mode][3]&&delta==counts[mode][4]&&first_delta==counts[mode][5]&&second_delta==counts[mode][6]&&guard==0&&restored==0);return 0;
}
/* Update only one map's physical mip1. Re-read every subresource before
 * dispatch; compare the entire guarded buffer, including untouched mips. */
static int update_mip(VkDevice d,VkQueue q,VkCommandPool cp,Image im[3],Buffer *patch,Buffer *raw,
    VkBufferImageCopy reg[3][3],const uint8_t authored[RAW],uint8_t expected[RAW],
    unsigned map,unsigned changed,unsigned state,const char *phase){
    REQUIRE(map<2&&changed<2);
    unsigned off=map?708u:608u;
    uint8_t bytes[48];memset(bytes,0xa5,sizeof(bytes));
    for(unsigned k=0;k<16;k++)bytes[16+k]=changed?(uint8_t)(128u-authored[off+k]):authored[off+k];
    memcpy(expected+off,bytes+16,16);
    memcpy(patch->mapped,bytes,sizeof(bytes));memset(raw->mapped,0xa5,RAW);
    REQUIRE(sync_host(d,patch,0)==0&&sync_host(d,raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,patch->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkImage image=im[map+1].image;
    image_barrier(cb,image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,1,1,1);
    VkBufferImageCopy copy=reg[map+1][1];copy.bufferOffset=16;
    vkCmdCopyBufferToImage(cb,patch->buffer,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
    image_barrier(cb,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,1,1,1);
    for(unsigned j=0;j<3;j++){
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1,j==0?1:3,0);
        vkCmdCopyImageToBuffer(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw->buffer,j==0?1:3,reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,j==0?8:1,j==0?1:3,0);
    }
    barrier(cb,raw->buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,raw,1)==0);
    REQUIRE(memcmp(raw->mapped,expected,RAW)==0&&memcmp(patch->mapped,bytes,sizeof(bytes))==0);
    printf("VAU_UPDATE phase=%s map=%u mip=1 changed=%u state=%u bytes=16 patch_guard=32 raw_bytes=680 raw_guard=64 bad=0\n",phase,map,changed,state);
    printf("VAU_SNAPSHOT phase=%s hex=",phase);
    const uint8_t *p=raw->mapped;for(unsigned k=0;k<RAW;k++)printf("%02x",(unsigned)p[k]);puts("");
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    Image im[3]={0};Buffer src={0},raw={0},out={0},patch={0};
    for(unsigned j=0;j<3;j++)REQUIRE(make_image_usage(d,mp,j==0?VK_FORMAT_R8G8B8A8_UINT:VK_FORMAT_R8G8B8A8_UNORM,usage,j==0?8:1,j==0?1:3,&im[j])==0);
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0&&make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0&&make_buffer(d,mp,48,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&patch)==0);
    uint8_t authored[RAW];memset(authored,0xa5,RAW);
    for(unsigned i=0;i<16;i++)for(unsigned k=0;k<4;k++)for(unsigned l=0;l<8;l++)authored[16+64*l+4*i+k]=color(l,i%4,i/4,k);
    const unsigned offsets[2][3]={{544,608,624},{644,708,724}};
    VkBufferImageCopy reg[3][3]={0};
    reg[0][0]=(VkBufferImageCopy){.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=8},.imageExtent={4,4,1}};
    for(unsigned map=0;map<2;map++)for(unsigned mip=0;mip<3;mip++){
        unsigned side=4u>>mip;
        reg[map+1][mip]=(VkBufferImageCopy){.bufferOffset=offsets[map][mip],.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=mip,.layerCount=1},.imageExtent={side,side,1}};
        for(unsigned i=0;i<side*side;i++)for(unsigned k=0;k<4;k++)authored[offsets[map][mip]+4*i+k]=weight(mip,i%side,i/side,4*map+k);
    }
    memcpy(src.mapped,authored,RAW);memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    for(unsigned j=0;j<3;j++){
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1,j==0?1:3,0);
        vkCmdCopyBufferToImage(cb,src.buffer,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,j==0?1:3,reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1,j==0?1:3,0);
        vkCmdCopyImageToBuffer(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,j==0?1:3,reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,j==0?8:1,j==0?1:3,0);
    }
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    REQUIRE(memcmp(raw.mapped,authored,RAW)==0&&memcmp(src.mapped,authored,RAW)==0);
    puts("VAU_RAW layer_bytes=512 alpha_first_bytes=84 alpha_second_bytes=84 guard_bytes=64 bad=0");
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
    VkSampler sampler,alpha_sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    sc.magFilter=VK_FILTER_LINEAR;sc.minFilter=VK_FILTER_LINEAR;
    sc.mipmapMode=VK_SAMPLER_MIPMAP_MODE_LINEAR;sc.maxLod=2.f;
    VK(vkCreateSampler(d,&sc,NULL,&alpha_sampler));
    puts("VAU_SAMPLER alpha=1 min2=0 max2=4 linear=1 mip_linear=1");
    VkImageView views[2][6]={0};
    for(unsigned map=0;map<2;map++)for(unsigned k=0;k<6;k++){
        unsigned base=view_ranges[k][0],count=view_ranges[k][1];
        REQUIRE(count>0&&base+count<=3);
        if(k==0)views[map][k]=im[map+1].view;
        else{
            VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=im[map+1].image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.baseMipLevel=base,.levelCount=count,.layerCount=1}};
            VK(vkCreateImageView(d,&vi,NULL,&views[map][k]));
        }
        printf("VAU_VIEW map=%u id=%u base=%u levels=%u\n",map,k,base,count);
    }
    VkDescriptorImageInfo ii[3]={0};VkWriteDescriptorSet wr[4]={0};
    for(unsigned j=0;j<3;j++){
        ii[j]=(VkDescriptorImageInfo){.sampler=j==0?sampler:alpha_sampler,.imageView=im[j].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=j,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[j]};
    }
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    wr[3]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=3,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
    vkUpdateDescriptorSets(d,4,wr,0,NULL);
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,hdr_sample,sizeof(hdr_sample),&mod,&pipe)==0);
    uint32_t baseline[PIXELS*PER]={0};
    uint8_t expected[RAW];memcpy(expected,authored,RAW);
    unsigned state=0;
    for(int mode=0;mode<CASES;mode++){
        unsigned target=states[mode],diff=state^target;
        if(diff){
            REQUIRE(diff==1||diff==2);
            unsigned map=diff==1?0u:1u;
            REQUIRE(update_mip(d,q,cp,im,&patch,&raw,reg,authored,expected,map,(target>>map)&1u,target,names[mode])==0);
            state=target;
        }
        REQUIRE(state==target);
        unsigned a=view_routes[mode][0],b=view_routes[mode][1];
        ii[1].imageView=views[0][a];ii[2].imageView=views[1][b];
        vkUpdateDescriptorSets(d,2,wr+1,0,NULL);
        printf("VAU_BIND mode=%s first=%u second=%u state=%u\n",names[mode],a,b,state);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,mode,baseline)==0);
    }
    REQUIRE(state==0&&memcmp(expected,authored,RAW)==0);
    /* Final whole-image readback after the complete rollback. */
    memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&raw,0)==0);
    REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    for(unsigned j=0;j<3;j++){
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?8:1,j==0?1:3,0);
        vkCmdCopyImageToBuffer(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,j==0?1:3,reg[j]);
    }
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    REQUIRE(memcmp(raw.mapped,authored,RAW)==0&&memcmp(src.mapped,authored,RAW)==0);
    puts("VAU_RAW_FINAL layer_bytes=512 alpha_first_bytes=84 alpha_second_bytes=84 guard_bytes=64 bad=0");
    vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroySampler(d,sampler,NULL);vkDestroySampler(d,alpha_sampler,NULL);
    for(unsigned map=0;map<2;map++)for(unsigned k=1;k<6;k++)vkDestroyImageView(d,views[map][k],NULL);
    for(unsigned j=0;j<3;j++){vkDestroyImageView(d,im[j].view,NULL);vkDestroyImage(d,im[j].image,NULL);vkFreeMemory(d,im[j].memory,NULL);}
    free_buffer(d,&patch);free_buffer(d,&out);free_buffer(d,&raw);free_buffer(d,&src);
    puts("VAU_PASS cases=12 positions=768 exact_words=36864 updates=4 restored=64 raw_bytes=4080 raw_guard_bytes=384 patch_guard_bytes=128 samplers=2 alpha_views=12");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored terrain alpha single-subresource update",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VAU_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=8&&props.limits.maxStorageBufferRange>=WORDS*sizeof(uint32_t));



    REQUIRE(props.limits.subTexelPrecisionBits>=3&&props.limits.mipmapPrecisionBits>=1);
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
