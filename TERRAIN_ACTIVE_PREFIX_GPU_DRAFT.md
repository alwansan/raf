# Terrain active prefix GPU draft — NOT PUBLISHED AS EXECUTABLE FILES

2026-12-02. Parent `58b93679d4f8eb1b18bd6a754ae7d154cf538c8c`. **HOST_C_UBSAN_PASS / GPU_DRAFT_ONLY**. Prior exact-binary SwiftShader suite126964661017 still queued; no duplicate dispatch. This document holds inert source blocks only, not workflow or test path changes. The previously accepted Lavapipe indirection result is unchanged. GT [46937112841](https://github.com/alwansan/raf/actions/runs/46937112841/job/143661513288) reports 206/206 ordered layer links,33 TerrainData and25 distinct native TerrainLayer docs; next public detail schema gate prepared. No assumption about original active counts/padding semantics.

## Actual host-only test

On local container, cc -std=c11 -Wall -Wextra -Werror -O2 -fsanitize=undefined compiled the standalone oracle and harness below; all 1536 position/case records and 49152 words of authored reference output checked against invariants and expected differential counters. Exact counters matched prior JS receipt (856 aggregate,120 nonzero padded raw weight positions,24 zero-active sums,8 zero-active with nonzero padding). C typed validator independently rejects nine malformed rows, distinct from JS shape tests (typed C cannot encode fractional counts or string IDs). Tested core local SHA256 `92815c13eef59966aad93a25be8d42a5fbda01868e660997fbadb8b9b40a23d0`; check the exact core block against that pin before promoting. No full Vulkan build here (no headers/glslangValidator); no SPIR-V compilation or guest execution. Static template/layout/bounds checks {"core":true,"abi":true,"raw":true,"output":true,"arrays":true,"bounded":true,"validator":true,"scope":true,"header":true,"fresh":true}. Full C runner and shader still uncompiled. Retain previous host oracle unchanged.

The draft uses actual 12-layer RGBA8_UINT and two 3-layer 4x4 RGBA8_UINT alpha arrays, separate alpha data per terrain. 1152 payload bytes+64 guards with offsets16/800/1008. std140 routing112 bytes, six uvec4 identity records and one uvec4 count record at96. 192 invocations per case. Output 32 words per position (8 identities,8 active weights,8 raw weights,count,sum,terrain,error,RGBA). No sentinel is ever sampled: active gate precedes lookup; deliberate padding exposure maps to valid layer11, invalid active ID guarded and error counted. Exact output, raw invariance, restored baseline, UBO host unchanged and four storage guard words required. Eight cases,1536 positions,49152 expected words. Controls and expectations from previous [oracle](TERRAIN_ACTIVE_PREFIX_ORACLE.md). No Unity parity or game inputs.

## Standalone tested core: oracle.c

```c
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
enum {PIXELS=192,PER=32,WORDS=6148,CASES=8,RAW=1216};
static const char *names[CASES]={"normal","all_slots","round_down_group","wrong_count","nonzero_count","drop_last","wrong_fallback","restored"};
static const unsigned counts[CASES][6]={{0,0,0,0,0,0},{128,128,120,120,120,128},{128,128,100,100,100,128},{192,192,176,176,176,192},{192,192,172,172,172,192},{192,192,140,140,140,192},{0,0,0,0,24,24},{0,0,0,0,0,0}};
#define PAD UINT32_MAX
typedef struct {uint32_t ids[3][8];uint32_t active[4];} Routing;
static const Routing routes={{{7,2,9,PAD,PAD,PAD,PAD,PAD},{3,9,6,2,11,PAD,PAD,PAD},{4,1,10,0,5,7,8,3}},{3,5,8,0}};
_Static_assert(sizeof(Routing)==112&&offsetof(Routing,active)==96,"std140 routing layout");
static int valid_row(uint32_t n,const uint32_t *ids,size_t length){
    if(n<1||n>8||length!=8||!ids)return 0;
    for(unsigned j=0;j<8;j++)if(j<n?ids[j]>=12:ids[j]!=PAD)return 0;
    return 1;
}
static int validate_routes(void){
    unsigned rejected=0;
    for(unsigned t=0;t<3;t++)if(!valid_row(routes.active[t],routes.ids[t],8))return 0;
    uint32_t r[8];memcpy(r,routes.ids[0],sizeof(r));
    rejected+=!valid_row(0,r,8);rejected+=!valid_row(9,r,8);rejected+=!valid_row(PAD,r,8);
    r[2]=PAD;rejected+=!valid_row(3,r,8);r[2]=12;rejected+=!valid_row(3,r,8);
    r[2]=9;r[3]=0;rejected+=!valid_row(3,r,8);r[3]=PAD;
    rejected+=!valid_row(3,r,7);rejected+=!valid_row(3,NULL,8);r[7]=1;rejected+=!valid_row(3,r,8);r[7]=PAD;
    r[1]=r[0];return rejected==9&&valid_row(3,r,8)&&routes.active[3]==0;
}
static uint8_t color(unsigned l,unsigned x,unsigned y,unsigned k){
    const unsigned a[4]={9+17*l+7*x+3*y,17+13*l+5*x+9*y,21+15*l+11*x+7*y,255};return (uint8_t)a[k];
}
static uint8_t weight(unsigned t,unsigned x,unsigned y,unsigned j){
    if((x==0&&y==0&&j<routes.active[t])||(x==3&&y==3)||(x+y+j+t)%7==0)return 0;
    return (uint8_t)(7+(43*x+29*y+37*j+61*t+7*x*y)%181);
}
static void reference(int mode,unsigned i,uint32_t v[PER]){
    unsigned x=i%8,y=(i/8)%8,t=i/64,n=routes.active[t],nonzero=0;
    for(unsigned j=0;j<8;j++){v[16+j]=weight(t,x/2,y/2,j);nonzero+=v[16+j]!=0;}
    if(mode==1)n=8;
    if(mode==2)n=n<4?1:(n/4)*4;
    if(mode==3)n=routes.active[(t+1)%3];
    if(mode==4)n=nonzero?nonzero:1;
    if(mode==5)n=n>1?n-1:1;
    unsigned den=0;uint64_t acc[3]={0};
    for(unsigned j=0;j<8;j++){
        v[j]=j<n?(j<routes.active[t]?routes.ids[t][j]:11):PAD;
        v[8+j]=j<n?v[16+j]:0;den+=v[8+j];
        if(j<n)for(unsigned k=0;k<3;k++)acc[k]+=(uint64_t)v[8+j]*color(v[j],x%4,y%4,k);
    }
    v[24]=n;v[25]=den;v[26]=t;v[27]=0;
    for(unsigned k=0;k<3;k++)v[28+k]=den?(uint32_t)((acc[k]+den/2)/den):color(v[mode==6?n-1:0],x%4,y%4,k);
    v[31]=255;
}
```

## Standalone harness: test.c

```c
#include "oracle.c"
int main(void){
    assert(validate_routes());unsigned total=0,leak=0,zero=0,zero_pad=0;
    for(int m=0;m<CASES;m++){
        unsigned d[6]={0};
        for(unsigned i=0;i<PIXELS;i++){
            uint32_t a[PER],b[PER];reference(m,i,a);reference(0,i,b);
            d[0]+=a[24]!=b[24];d[1]+=memcmp(a,b,8*sizeof(uint32_t))!=0;
            d[2]+=memcmp(a+8,b+8,8*sizeof(uint32_t))!=0;d[3]+=a[25]!=b[25];
            d[4]+=memcmp(a+28,b+28,4*sizeof(uint32_t))!=0;d[5]+=memcmp(a,b,sizeof(a))!=0;
            assert(a[24]>=1&&a[24]<=8&&a[27]==0);assert(memcmp(a+16,b+16,8*sizeof(uint32_t))==0);
            for(unsigned j=0;j<8;j++)assert(j<a[24]?a[j]<12:a[j]==PAD&&a[8+j]==0);
            if(m==0){int padded=0;for(unsigned j=a[24];j<8;j++)padded|=a[16+j]!=0;leak+=padded;zero+=a[25]==0;zero_pad+=(a[25]==0&&padded);}
        }
        assert(memcmp(d,counts[m],sizeof(d))==0);total+=d[5];
        printf("%s %u %u %u %u %u %u\n",names[m],d[0],d[1],d[2],d[3],d[4],d[5]);
    }
    assert(total==856&&leak==120&&zero==24&&zero_pad==8);
    printf("PASS positions=%d words=%d aggregate=%u padding=%u zero=%u zero_with_padding=%u\n",PIXELS*CASES,PIXELS*CASES*PER,total,leak,zero,zero_pad);return 0;
}
```

## Draft path: qa/vk_terrain_active_prefix_probe.c

```c
/* Authored terrain active prefix and padded weights. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_terrain_active_prefix_spirv.h"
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

#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
enum {PIXELS=192,PER=32,WORDS=6148,CASES=8,RAW=1216};
static const char *names[CASES]={"normal","all_slots","round_down_group","wrong_count","nonzero_count","drop_last","wrong_fallback","restored"};
static const unsigned counts[CASES][6]={{0,0,0,0,0,0},{128,128,120,120,120,128},{128,128,100,100,100,128},{192,192,176,176,176,192},{192,192,172,172,172,192},{192,192,140,140,140,192},{0,0,0,0,24,24},{0,0,0,0,0,0}};
#define PAD UINT32_MAX
typedef struct {uint32_t ids[3][8];uint32_t active[4];} Routing;
static const Routing routes={{{7,2,9,PAD,PAD,PAD,PAD,PAD},{3,9,6,2,11,PAD,PAD,PAD},{4,1,10,0,5,7,8,3}},{3,5,8,0}};
_Static_assert(sizeof(Routing)==112&&offsetof(Routing,active)==96,"std140 routing layout");
static int valid_row(uint32_t n,const uint32_t *ids,size_t length){
    if(n<1||n>8||length!=8||!ids)return 0;
    for(unsigned j=0;j<8;j++)if(j<n?ids[j]>=12:ids[j]!=PAD)return 0;
    return 1;
}
static int validate_routes(void){
    unsigned rejected=0;
    for(unsigned t=0;t<3;t++)if(!valid_row(routes.active[t],routes.ids[t],8))return 0;
    uint32_t r[8];memcpy(r,routes.ids[0],sizeof(r));
    rejected+=!valid_row(0,r,8);rejected+=!valid_row(9,r,8);rejected+=!valid_row(PAD,r,8);
    r[2]=PAD;rejected+=!valid_row(3,r,8);r[2]=12;rejected+=!valid_row(3,r,8);
    r[2]=9;r[3]=0;rejected+=!valid_row(3,r,8);r[3]=PAD;
    rejected+=!valid_row(3,r,7);rejected+=!valid_row(3,NULL,8);r[7]=1;rejected+=!valid_row(3,r,8);r[7]=PAD;
    r[1]=r[0];return rejected==9&&valid_row(3,r,8)&&routes.active[3]==0;
}
static uint8_t color(unsigned l,unsigned x,unsigned y,unsigned k){
    const unsigned a[4]={9+17*l+7*x+3*y,17+13*l+5*x+9*y,21+15*l+11*x+7*y,255};return (uint8_t)a[k];
}
static uint8_t weight(unsigned t,unsigned x,unsigned y,unsigned j){
    if((x==0&&y==0&&j<routes.active[t])||(x==3&&y==3)||(x+y+j+t)%7==0)return 0;
    return (uint8_t)(7+(43*x+29*y+37*j+61*t+7*x*y)%181);
}
static void reference(int mode,unsigned i,uint32_t v[PER]){
    unsigned x=i%8,y=(i/8)%8,t=i/64,n=routes.active[t],nonzero=0;
    for(unsigned j=0;j<8;j++){v[16+j]=weight(t,x/2,y/2,j);nonzero+=v[16+j]!=0;}
    if(mode==1)n=8;
    if(mode==2)n=n<4?1:(n/4)*4;
    if(mode==3)n=routes.active[(t+1)%3];
    if(mode==4)n=nonzero?nonzero:1;
    if(mode==5)n=n>1?n-1:1;
    unsigned den=0;uint64_t acc[3]={0};
    for(unsigned j=0;j<8;j++){
        v[j]=j<n?(j<routes.active[t]?routes.ids[t][j]:11):PAD;
        v[8+j]=j<n?v[16+j]:0;den+=v[8+j];
        if(j<n)for(unsigned k=0;k<3;k++)acc[k]+=(uint64_t)v[8+j]*color(v[j],x%4,y%4,k);
    }
    v[24]=n;v[25]=den;v[26]=t;v[27]=0;
    for(unsigned k=0;k<3;k++)v[28+k]=den?(uint32_t)((acc[k]+den/2)/den):color(v[mode==6?n-1:0],x%4,y%4,k);
    v[31]=255;
}
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxArrayLayers>=12&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VAP_CAP format=%s layers=12 query=%d admitted=%d\n",name,(int)r,ok);return ok;
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,Buffer *ubo,int mode,uint32_t baseline[PIXELS*PER]){
    uint32_t *v=out->mapped;for(unsigned i=0;i<WORDS;i++)v[i]=0xabcd0000u+i;
    REQUIRE(sync_host(d,out,0)==0);VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,ubo->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&push);vkCmdDispatch(cb,24,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,out,1)==0);
    unsigned bad=0,cd=0,id=0,wd=0,sd=0,md=0,delta=0,raw_bad=0,guard=0,restored=0;
    for(unsigned i=0;i<PIXELS;i++){
        uint32_t want[PER],base[PER];reference(mode,i,want);reference(0,i,base);
        const uint32_t *p=v+i*PER;
        bad+=memcmp(p,want,sizeof(want))!=0;
        cd+=p[24]!=base[24];id+=memcmp(p,base,8*sizeof(uint32_t))!=0;wd+=memcmp(p+8,base+8,8*sizeof(uint32_t))!=0;sd+=p[25]!=base[25];md+=memcmp(p+28,base+28,4*sizeof(uint32_t))!=0;delta+=memcmp(p,base,sizeof(base))!=0;raw_bad+=memcmp(p+16,base+16,8*sizeof(uint32_t))!=0;
        if(mode==CASES-1)restored+=memcmp(p,baseline+i*PER,sizeof(want))!=0;
    }
    if(mode==0)memcpy(baseline,v,PIXELS*PER*sizeof(uint32_t));
    for(unsigned i=PIXELS*PER;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+i;
    printf("VAP_CASE name=%s positions=192 count_delta=%u identity_delta=%u weight_delta=%u sum_delta=%u material_delta=%u delta=%u bad=%u raw_bad=%u guard_bad=%u restored_bad=%u\n",names[mode],cd,id,wd,sd,md,delta,bad,raw_bad,guard,restored);
    REQUIRE(bad==0&&raw_bad==0&&cd==counts[mode][0]&&id==counts[mode][1]&&wd==counts[mode][2]&&sd==counts[mode][3]&&md==counts[mode][4]&&delta==counts[mode][5]&&guard==0&&restored==0);return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    Image im[3]={0};Buffer src={0},raw={0},out={0},ubo={0};
    for(unsigned j=0;j<3;j++)REQUIRE(make_image_usage(d,mp,VK_FORMAT_R8G8B8A8_UINT,usage,j==0?12:3,&im[j])==0);
    REQUIRE(make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0&&make_buffer(d,mp,RAW,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0&&make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    REQUIRE(sizeof(routes)==112&&make_buffer(d,mp,sizeof(routes),VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&ubo)==0);
    memcpy(ubo.mapped,&routes,sizeof(routes));REQUIRE(sync_host(d,&ubo,0)==0);
    puts("VAP_UBO terrain_records=3 slots_per_terrain=8 active_counts=3_5_8 unique_layers=12 bytes=112 count_offset=96");
    uint8_t authored[RAW];memset(authored,0xa5,RAW);
    for(unsigned i=0;i<16;i++)for(unsigned k=0;k<4;k++){for(unsigned l=0;l<12;l++)authored[16+64*l+4*i+k]=color(l,i%4,i/4,k);for(unsigned t=0;t<3;t++){authored[800+64*t+4*i+k]=weight(t,i%4,i/4,k);authored[1008+64*t+4*i+k]=weight(t,i%4,i/4,k+4);}}
    memcpy(src.mapped,authored,RAW);memset(raw.mapped,0xa5,RAW);REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkBufferImageCopy reg[3]={
        {.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=12},.imageExtent={4,4,1}},
        {.bufferOffset=800,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=3},.imageExtent={4,4,1}},
        {.bufferOffset=1008,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=3},.imageExtent={4,4,1}}};
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    for(unsigned j=0;j<3;j++){
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?12:3);
        vkCmdCopyBufferToImage(cb,src.buffer,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,j==0?12:3);
        vkCmdCopyImageToBuffer(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,1,&reg[j]);
        image_barrier(cb,im[j].image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,j==0?12:3);
    }
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    REQUIRE(memcmp(raw.mapped,authored,RAW)==0);
    puts("VAP_RAW layer_bytes=768 alpha_first_bytes=192 alpha_second_bytes=192 guard_bytes=64 bad=0");
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=3,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=4,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=5,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=3},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=3,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkDescriptorImageInfo ii[3]={0};VkWriteDescriptorSet wr[5]={0};
    for(unsigned j=0;j<3;j++){
        ii[j]=(VkDescriptorImageInfo){.sampler=sampler,.imageView=im[j].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
        wr[j]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=j,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[j]};
    }
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    wr[3]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=3,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
    VkDescriptorBufferInfo ui={.buffer=ubo.buffer,.range=sizeof(routes)};
    wr[4]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=4,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.pBufferInfo=&ui};
    vkUpdateDescriptorSets(d,5,wr,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,hdr_sample,sizeof(hdr_sample),&mod,&pipe)==0);
    uint32_t baseline[PIXELS*PER]={0};for(int mode=0;mode<CASES;mode++)REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&ubo,mode,baseline)==0);
    vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroySampler(d,sampler,NULL);
    for(unsigned j=0;j<3;j++){vkDestroyImageView(d,im[j].view,NULL);vkDestroyImage(d,im[j].image,NULL);vkFreeMemory(d,im[j].memory,NULL);}
    REQUIRE(memcmp(ubo.mapped,&routes,sizeof(routes))==0);free_buffer(d,&ubo);
    free_buffer(d,&out);free_buffer(d,&raw);free_buffer(d,&src);
    puts("VAP_PASS cases=8 terrains=3 positions=1536 exact_words=49152 restored=192 texture_bytes=1152 ubo_host_unchanged=1");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    REQUIRE(validate_routes());
    puts("VAP_ADMISSION valid=3 rejected=9 duplicate_valid=1");
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored terrain active layer prefix",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VAP_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=24&&props.limits.maxStorageBufferRange>=WORDS*sizeof(uint32_t));



    REQUIRE(admit(physical,VK_FORMAT_R8G8B8A8_UINT,"RGBA8_UINT"));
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
```

## Draft path: qa/vk_terrain_active_prefix_probe.comp

```glsl
#version 450
layout(local_size_x=8) in;
layout(set=0,binding=0) uniform usampler2DArray layerTex;
layout(set=0,binding=1) uniform usampler2DArray alphaFirst;
layout(set=0,binding=2) uniform usampler2DArray alphaSecond;
layout(std430,set=0,binding=3) buffer Result {uvec4 values[1536];uint guards[4];} o;
layout(std140,set=0,binding=4) uniform Routing {uvec4 refs[6];uvec4 countsVec;} route;
layout(push_constant) uniform Params {uint mode;} p;
const uint PAD=0xffffffffu;
void main(){
    uint i=gl_GlobalInvocationID.x,t=i/64u;
    uvec2 q=uvec2(i%8u,(i/8u)%8u);
    uint original=route.countsVec[t],err=uint(original<1u||original>8u||route.countsVec.w!=0u);
    uint orig=clamp(original,1u,8u),n=orig,nonzero=0u;
    uvec4 a=texelFetch(alphaFirst,ivec3(q/2u,t),0),b=texelFetch(alphaSecond,ivec3(q/2u,t),0);
    uint ids[8],used[8],raw[8];
    for(uint j=0u;j<8u;j++){
        raw[j]=j<4u?a[j]:b[j-4u];nonzero+=uint(raw[j]!=0u);
        uint refId=route.refs[2u*t+j/4u][j%4u];
        if(j<orig?refId>=12u:refId!=PAD)err++;
    }
    if(p.mode==1u)n=8u;
    if(p.mode==2u)n=max(1u,(orig/4u)*4u);
    if(p.mode==3u)n=clamp(route.countsVec[(t+1u)%3u],1u,8u);
    if(p.mode==4u)n=max(1u,nonzero);
    if(p.mode==5u)n=max(1u,orig-1u);
    uvec3 acc=uvec3(0),fallback=uvec3(0);uint den=0u;
    for(uint j=0u;j<8u;j++){
        ids[j]=PAD;used[j]=0u;
        if(j<n){
            uint id=j<orig?route.refs[2u*t+j/4u][j%4u]:11u;
            if(id>=12u){id=11u;err++;}
            ids[j]=id;used[j]=raw[j];
            uvec3 sv=texelFetch(layerTex,ivec3(q%4u,id),0).rgb;
            acc+=used[j]*sv;den+=used[j];
            if(j==(p.mode==6u?n-1u:0u))fallback=sv;
        }
    }
    o.values[8u*i]=uvec4(ids[0],ids[1],ids[2],ids[3]);
    o.values[8u*i+1u]=uvec4(ids[4],ids[5],ids[6],ids[7]);
    o.values[8u*i+2u]=uvec4(used[0],used[1],used[2],used[3]);
    o.values[8u*i+3u]=uvec4(used[4],used[5],used[6],used[7]);
    o.values[8u*i+4u]=a;o.values[8u*i+5u]=b;
    o.values[8u*i+6u]=uvec4(n,den,t,err);
    o.values[8u*i+7u]=uvec4(den==0u?fallback:(acc+den/2u)/max(den,1u),255u);
}
```

## Draft path: qa/vk_terrain_active_prefix_probe.sh

```bash
#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "VAP_JOB_EXIT phase=$phase rc=$rc"
  if [[ -n "${emu_pid:-}" ]]; then kill "$emu_pid" 2>/dev/null || true; wait "$emu_pid" 2>/dev/null || true; fi
  if [[ -n "${avd_root:-}" ]]; then rm -rf "$avd_root"; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
phase=sdk-discovery
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
if [[ ! -d "$root" ]]; then
  echo "Android SDK unavailable for $(uname -m) at $root"
  ls -l /dev/kvm || true
  exit 2
fi
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
phase=sdk
image="system-images;android-35;google_apis;$abi"
sdkmanager "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
phase=host-dependencies
if [[ "$abi" == x86_64 ]]; then
  qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
  test -x "$qemu"
  ldd "$qemu" > evidence/qemu-dependencies-before.txt
  if grep -Fq 'libpulse.so.0 => not found' evidence/qemu-dependencies-before.txt; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > evidence/qemu-dependencies-after.txt
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' evidence/qemu-dependencies-after.txt; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1 | tee evidence/emulator-version.txt
phase=gpu-mode
emulator -help-gpu > evidence/emulator-gpu-help.txt 2>&1
grep -iw lavapipe evidence/emulator-gpu-help.txt
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1 | tee evidence/kvm-check.txt
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1 | tee evidence/avd-create.txt
ls -la "$ANDROID_AVD_HOME" | tee evidence/avd-directory.txt
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds | tee evidence/avd-list.txt
grep -Fx raft-qa evidence/avd-list.txt
phase=boot
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu lavapipe -accel on > evidence/emulator.log 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS + 420))
booted=0
while (( SECONDS < deadline )); do
  if ! kill -0 "$emu_pid" 2>/dev/null; then
    echo 'Emulator process exited before Android booted'
    exit 2
  fi
  if [[ $(timeout -k 2s 8s adb get-state 2>/dev/null || true) == device ]]; then
    if [[ $(timeout -k 2s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true) == 1 ]]; then
      booted=1
      break
    fi
  fi
  sleep 2
done
if (( booted != 1 )); then
  echo 'Android boot deadline exceeded'
  exit 2
fi
echo 'Android reported sys.boot_completed=1'
guest=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
[[ "$guest" == "$abi" ]]
{ uname -m; adb shell getprop ro.build.fingerprint; adb shell getprop ro.build.version.sdk; adb shell getprop ro.product.cpu.abilist; adb shell wm size; adb shell pm list features | grep -i vulkan || true; } > evidence/device.txt
timeout 15 adb shell cmd gpu vkjson > evidence/vulkan-reported.json 2>&1 || true


phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vk_terrain_active_prefix_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vk_terrain_active_prefix_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hdr_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vk_terrain_active_prefix_probe.comp "$tmp/bc.spv" "$tmp/vk_terrain_active_prefix_spirv.h" | tee evidence/vap-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vk_terrain_active_prefix_probe.c -lvulkan -lm -o "$tmp/vap"
readelf -h "$tmp/vap" | tee evidence/vap-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/vap-elf.txt
sha256sum qa/vk_terrain_active_prefix_probe.c "$tmp/vap" | tee evidence/vap-host-sha256.txt
remote=/data/local/tmp/raft-qa-vap
phase=guest
adb push "$tmp/vap" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/vap" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/vap-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/vap-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/vap-runtime.txt").read_text().splitlines()
backend=[x for x in lines if x.startswith("VAP_BACKEND device=")]
assert len(backend)==1 and re.search(r"llvmpipe|lavapipe",backend[0],re.I) and not re.search(r"SwiftShader",backend[0],re.I)
def exact(s):assert lines.count(s)==1,s
exact("VAP_ADMISSION valid=3 rejected=9 duplicate_valid=1")
exact("VAP_CAP format=RGBA8_UINT layers=12 query=0 admitted=1")
exact("VAP_UBO terrain_records=3 slots_per_terrain=8 active_counts=3_5_8 unique_layers=12 bytes=112 count_offset=96")
exact("VAP_RAW layer_bytes=768 alpha_first_bytes=192 alpha_second_bytes=192 guard_bytes=64 bad=0")
cases=[
    ("normal",0,0,0,0,0,0),
    ("all_slots",128,128,120,120,120,128),
    ("round_down_group",128,128,100,100,100,128),
    ("wrong_count",192,192,176,176,176,192),
    ("nonzero_count",192,192,172,172,172,192),
    ("drop_last",192,192,140,140,140,192),
    ("wrong_fallback",0,0,0,0,24,24),
    ("restored",0,0,0,0,0,0),
]
for name,c,i,w,s,m,t in cases:
    exact(f"VAP_CASE name={name} positions=192 count_delta={c} identity_delta={i} weight_delta={w} sum_delta={s} material_delta={m} delta={t} bad=0 raw_bad=0 guard_bad=0 restored_bad=0")
assert sum(x.startswith("VAP_CASE ") for x in lines)==8
exact("VAP_PASS cases=8 terrains=3 positions=1536 exact_words=49152 restored=192 texture_bytes=1152 ubo_host_unchanged=1")
print("VAP_JOB_PASS host=x86_64 guest=x86_64 backend=lavapipe game=false phone=false")
PY
phase=passed
```

## Draft path: .github/workflows/android-vulkan-terrain-active-prefix.yml

```yaml
name: RAFT isolated Android Vulkan terrain active layer prefix and padded weights
on:
  push:
    branches: ['qa/android-emulator']
    paths:
      - '.github/workflows/android-vulkan-terrain-active-prefix.yml'
      - 'qa/vk_terrain_active_prefix_probe.c'
      - 'qa/vk_terrain_active_prefix_probe.comp'
      - 'qa/vk_terrain_active_prefix_probe.sh'
permissions:
  contents: read
jobs:
  vk-terrain-active-prefix:
    if: github.repository == 'alwansan/raf' && github.ref == 'refs/heads/qa/android-emulator'
    runs-on: ubuntu-24.04
    timeout-minutes: 25
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          persist-credentials: false
      - name: Compare explicit active layer count and inactive weight exclusion
        run: bash qa/vk_terrain_active_prefix_probe.sh
      - name: Upload authored diagnostics
        if: always()
        uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: raft-vulkan-terrain-active-prefix-lavapipe-x86_64
          path: evidence/
          retention-days: 7
          if-no-files-found: error
```

## Promotion gates

Verify latest branch HEAD, prior comparator status, no duplicate work and runner admission. Extract exact blocks without extra whitespace, compare standalone core SHA256 and embedded core, compile/test local host C, validate shell syntax and workflow scope before writing actual paths. Publish only when no existing queued duplicate or outstanding infrastructure blocker; run once, record actual results rather than predicting pass. Do not change protected paths, GT, or existing accepted comparator. If failure measured, diagnose rather than relax numerical acceptance. No native ARM64 search, no game assets, no XAPK.
