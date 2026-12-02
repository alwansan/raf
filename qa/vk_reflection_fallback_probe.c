/* Authored local HDR probe and explicit fallback routing. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_reflection_fallback_spirv.h"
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
        .flags=VK_IMAGE_CREATE_CUBE_COMPATIBLE_BIT,.format=format,.extent={4,4,1},.mipLevels=3,.arrayLayers=6,.samples=VK_SAMPLE_COUNT_1_BIT,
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
        .viewType=VK_IMAGE_VIEW_TYPE_CUBE,.format=format,
        .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=3,.layerCount=6}};
    VK(vkCreateImageView(d,&vi,NULL,&im->view)); return 0;
}
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,
                    VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to) {
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,
        .oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=3,.layerCount=6}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}


enum {LAYERS=6,MIPS=3,REGIONS=18,PIXELS=48,WORDS=16*PIXELS+4,CAP=4096};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static int width(int mip){return 4>>mip;}
static int height(int mip){return 4>>mip;}
static void pixel(int face,int mip,int x,int y,int probe,float p[4]){
    p[0]=(float)(2+4*face+2*x+mip)/8.f;
    p[1]=(float)(4+3*y+2*mip+face)/8.f;
    p[2]=(float)(12+2*face+x+2*y+4*mip)/8.f;
    p[0]+=2.5f*probe;p[1]+=1.25f*probe;p[2]+=0.75f*probe;p[3]=1.f-0.5f*probe;
}
/* All authored values are positive normal binary fractions and exactly
 * representable as binary16; reject any accidental change to that domain. */
static int encode_pixel(int face,int mip,int x,int y,int probe,int half,uint8_t *dst){
    float p[4];pixel(face,mip,x,y,probe,p);
    for(int k=0;k<4;k++){
        if(half){
            uint32_t bits;memcpy(&bits,&p[k],4);
            unsigned e=(bits>>23)&255u;
            REQUIRE(!(bits&0x80000000u)&&e>=113u&&e<=142u&&!(bits&0x1fffu));
            uint16_t h=(uint16_t)(((e-112u)<<10)|((bits>>13)&0x3ffu));
            memcpy(dst+2*k,&h,2);
        }else memcpy(dst+4*k,&p[k],4);
    }
    return 0;
}
/* Independent CPU direction -> dominant face -> normalized texel. */
static void project(const double d[3],int mip,int probe,float out[4]){
    double x=d[0],y=d[1],z=d[2],ax=fabs(x),ay=fabs(y),az=fabs(z),a,s,t;
    int f;
    if(ax>ay&&ax>az){f=x>0?0:1;a=ax;s=x>0?-z:z;t=-y;}
    else if(ay>az){f=y>0?2:3;a=ay;s=x;t=y>0?z:-z;}
    else{f=z>0?4:5;a=az;s=z>0?x:-x;t=-y;}
    int n=width(mip);
    pixel(f,mip,(int)floor((s/a+1.0)*n*0.5),(int)floor((t/a+1.0)*n*0.5),probe,out);
}
static void direction(int index,int probe,double d[3]){
    int f=index%6,row=index/6;
    double s=row&1?0.625:-0.625,t=row&2?0.625:-0.625;
    const double directions[6][3]={{1,-t,-s},{-1,-t,s},{s,1,t},{s,-1,-t},{s,-t,1},{-s,-t,-1}};
    const double *v=directions[f];
    if(probe<0){for(int k=0;k<3;k++)d[k]=v[k];return;}
    const double position[3]={0.3125,-0.4375,0.1875};
    const double origin[2][3]={{-0.3125,0.125,0.0625},{0,0,0}};
    const double lo[2][3]={{-2,-1.5,-2.5},{-1.75,-1.75,-1.75}},hi[2][3]={{2.5,2,1.5},{1.75,1.75,1.75}};
    double travel=INFINITY;
    for(int k=0;k<3;k++){
        double boundary=v[k]>0?hi[probe][k]:lo[probe][k];
        double distance=(boundary-position[k])/v[k];
        if(distance<travel)travel=distance;
    }
    for(int k=0;k<3;k++)d[k]=position[k]+travel*v[k]-origin[probe][k];
}
static void sample_ref(const double d[3],int mip,int probe,double out[4]){
    float a[4],b[4];project(d,mip,probe,a);project(d,mip+1,probe,b);
    for(int k=0;k<4;k++)out[k]=(3.0*a[k]+b[k])*0.25;
}
static double tone(double v,int channel){return channel==3?v:1.0-1.0/(1.0+1.5*v);}
static void reference(int index,int mode,double want[16]){
    double da[3],db[3];direction(index,0,da);direction(index,mode==4?0:-1,db);
    int row=index/6,mip=row>=4?1:0;
    sample_ref(da,mip,0,want);sample_ref(db,mip,mode==5?0:1,want+4);
    double weight=(row<5||mode==1)?fmin(row*0.25,1.0):0.0;
    if(mode==2&&row<5)weight=1.0;
    if(mode==3)weight=0.0;
    for(int k=0;k<4;k++){
        want[8+k]=weight*want[k]+(1.0-weight)*want[4+k];
        want[12+k]=tone(want[8+k],k);
    }
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,VK_IMAGE_CREATE_CUBE_COMPATIBLE_BIT,&ip);
    const VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=r==VK_SUCCESS&&(fp.optimalTilingFeatures&needed)==needed&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxMipLevels>=3&&ip.maxArrayLayers>=6&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("VFB_CAP format=%s cube=1 query=%d admitted=%d\n",name,(int)r,ok);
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

static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,const char *fmt,const char *name,int mode,uint32_t baseline[16*PIXELS]){
    uint32_t *v=out->mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),&push);
    vkCmdDispatch(cb,6,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,out,1)==0);
    unsigned raw_bad=0,mixed_bad=0,mapped_bad=0,stable=0,detected=0,guard=0,restoration_bad=0,raw_changed=0;
    double max_error=0;
    for(int i=0;i<PIXELS;i++){
        double want[16],base[16];reference(i,mode,want);reference(i,0,base);
        int rb=0,mb=0,ob=0,sep=0,hit=0,changed=0;
        for(int k=0;k<16;k++){
            float got;memcpy(&got,v+16*i+k,4);REQUIRE(isfinite(got));
            double e=fabs((double)got-want[k]);max_error=fmax(max_error,e);
            if(k<8){rb|=e>0.002;changed|=fabs((double)got-base[k])>0.002;}
            else if(k<12){mb|=e>0.002;}
            else{ob|=e>0.002;sep|=fabs(want[k]-base[k])>0.02;hit|=fabs((double)got-base[k])>0.01;}
        }
        raw_bad+=rb;mixed_bad+=mb;mapped_bad+=ob;stable+=sep;detected+=sep&&hit;raw_changed+=changed;
        if(mode==6)restoration_bad+=memcmp(v+16*i,baseline+16*i,16*sizeof(uint32_t))!=0;
    }
    if(mode==0)memcpy(baseline,v,16*PIXELS*sizeof(uint32_t));
    for(int i=16*PIXELS;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+(uint32_t)i;
    const unsigned counts[]={0,18,24,24,19,42,0},raw_counts[]={0,0,0,0,29,48,0};
    printf("VFB_CASE format=%s name=%s pixels=48 raw_bad=%u mixed_bad=%u mapped_bad=%u separated=%u detected=%u raw_changed=%u guard_bad=%u restoration_bad=%u max_micro=%u\n",fmt,name,raw_bad,mixed_bad,mapped_bad,stable,detected,raw_changed,guard,restoration_bad,(unsigned)ceil(max_error*1000000.0));
    REQUIRE(raw_bad==0&&mixed_bad==0&&mapped_bad==0&&stable==counts[mode]&&detected==stable&&raw_changed==raw_counts[mode]&&guard==0&&restoration_bad==0&&max_error<=0.002);
    return 0;
}
static int upload_cube(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkFormat fmt,const char *name,int probe,int half,Image *im){
    Buffer src={0},raw={0};
    REQUIRE(make_image_usage(d,mp,fmt,usage,im)==0);
    uint8_t authored[CAP],want[CAP];memset(authored,0xa5,sizeof(authored));memset(want,0xa5,sizeof(want));
    VkBufferImageCopy regions[REGIONS]={0};size_t lens[REGIONS],end=0,total=0,bpp=half?8:16;
    for(int l=0;l<LAYERS;l++)for(int m=0;m<MIPS;m++){
        int i=l*MIPS+m,w=width(m),h=height(m);
        size_t len=(size_t)w*h*bpp;
        end=(end+15u)&~(size_t)15u;size_t offset=end;end+=len+16;
        REQUIRE(end<=CAP&&offset%16==0);
        for(int y=0;y<h;y++)for(int x=0;x<w;x++)REQUIRE(encode_pixel(l,m,x,y,probe,half,authored+offset+bpp*(y*w+x))==0);
        memcpy(want+offset,authored+offset,len);
        regions[i]=(VkBufferImageCopy){.bufferOffset=offset,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=(uint32_t)m,.baseArrayLayer=(uint32_t)l,.layerCount=1},.imageExtent={(uint32_t)w,(uint32_t)h,1}};
        lens[i]=len;total+=len;
        printf("VFB_UPLOAD format=%s probe=%d layer=%d mip=%d size=%dx%d bytes=%zu offset=%zu\n",name,probe,l,m,w,h,len,offset);
    }
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    memcpy(src.mapped,authored,end);memset(raw.mapped,0xa5,end);
    REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,REGIONS,regions);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImageToBuffer(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,REGIONS,regions);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,&raw,1)==0);
    const uint8_t *got=raw.mapped;int bad=0,guards=0;
    for(size_t k=0;k<end;k++){
        int payload=0;for(int i=0;i<REGIONS;i++){size_t off=(size_t)regions[i].bufferOffset;payload|=k>=off&&k<off+lens[i];}
        if(got[k]!=want[k]){if(payload)bad++;else guards++;}
    }
    printf("VFB_RAW format=%s probe=%d bytes=%zu guard_bytes=%zu bad=%d guard_bad=%d\n",name,probe,total,end-total,bad,guards);
    REQUIRE(bad==0&&guards==0);
    free_buffer(d,&src);free_buffer(d,&raw);
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,VkSampler sampler,VkFormat fmt,const char *name,int half){
    Image im[2]={0};Buffer out={0};
    for(int probe=0;probe<2;probe++)REQUIRE(upload_cube(d,q,cp,mp,fmt,name,probe,half,&im[probe])==0);
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    const char *cases[]={"normal","ignore_availability","ignore_influence","force_fallback","projected_fallback","wrong_fallback_binding","restored"};
    uint32_t baseline[16*PIXELS]={0};
    for(int mode=0;mode<7;mode++){
        VkDescriptorImageInfo ii[2]={
            {.sampler=sampler,.imageView=im[0].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL},
            {.sampler=sampler,.imageView=im[mode==5?0:1].view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL}};
        VkWriteDescriptorSet wr[]={
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[0]},
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi},
            {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=2,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii[1]}};
        vkUpdateDescriptorSets(d,3,wr,0,NULL);
        printf("VFB_BIND format=%s name=%s a=%d b=%d\n",name,cases[mode],0,mode==5?0:1);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,name,cases[mode],mode,baseline)==0);
    }
    for(int probe=0;probe<2;probe++){vkDestroyImageView(d,im[probe].view,NULL);vkDestroyImage(d,im[probe].image,NULL);vkFreeMemory(d,im[probe].memory,NULL);}
    free_buffer(d,&out);
    printf("VFB_FORMAT_PASS format=%s probes=2 uploads=36 cases=7 pixels=336 restored=48\n",name);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored reflection fallback",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VFB_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);


    REQUIRE(admit(physical,VK_FORMAT_R16G16B16A16_SFLOAT,"RGBA16F"));
    REQUIRE(admit(physical,VK_FORMAT_R32G32B32A32_SFLOAT,"RGBA32F"));
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=3,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=2},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,hdr_sample,sizeof(hdr_sample),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_NEAREST,.minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_LINEAR,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,sampler,VK_FORMAT_R16G16B16A16_SFLOAT,"RGBA16F",1)==0);
    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,sampler,VK_FORMAT_R32G32B32A32_SFLOAT,"RGBA32F",0)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("VFB_PASS formats=2 probes=2 faces=6 mips=3 uploads=72 raw_bytes=6048 cases=14 pixels=672 sampled_vec4=1344 mixed_vec4=672 mapped_vec4=672 restored=96");
    return 0;
}
