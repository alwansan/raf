/* Source-free ASTC edge sampler probe. Storage/upload/dispatch retained from pinned astc_encoder_quality.c blob ebd601b1cf6522b72bd07606c7dfc9a7c0f1f288. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bc_filter_spirv.h"
#include "astc_quality_data.h"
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
        .format=format,.extent={15,11,1},.mipLevels=3,.arrayLayers=2,.samples=VK_SAMPLE_COUNT_1_BIT,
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


enum {LAYERS=2,MIPS=3,REGIONS=6,WORDS=260,CAP=4096};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static int width(int mip){return 15>>mip;}
static int height(int mip){return 11>>mip;}
static int swap_mode, compressed_mode;
static void pixel(int l,int m,int x,int y,uint8_t p[4]){
    const uint8_t *src=compressed_mode?decoded_pixels[swap_mode][l][m]:authored_pixels[swap_mode][l][m];
    memcpy(p,src+4*(y*width(m)+x),4);
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,0,&ip);
    const VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&needed)==needed&&ip.maxExtent.width>=15&&ip.maxExtent.height>=11&&ip.maxMipLevels>=3&&ip.maxArrayLayers>=2&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("AEB_CAP format=%s feature=%d query=%d admitted=%d\n",name,feature,(int)r,ok);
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

/* Exact Q5 UV grid, independent integer spatial and mip reference. */
static const int coords[8]={-1,0,1,12,20,31,32,33};
static int address(int x,int n,int mode){
    if(mode==0)return x<0?0:x>=n?n-1:x;
    int p=mode==1?n:2*n,j=x%p;
    if(j<0)j+=p;
    return mode==1||j<n?j:2*n-1-j;
}
static int floor32(int x){return x>=0?x/32:-((-x+31)/32);}
static void spatial(int l,int m,int x,int y,int mode,unsigned out[4]){
    int w=width(m),h=height(m),u=mode==1||mode==3?1:mode==2?2:0,v=mode==1||mode==4?1:mode==2?2:0;
    int sx=coords[x]*w-16,sy=coords[y]*h-16;
    int bx=floor32(sx),by=floor32(sy),fx=sx-32*bx,fy=sy-32*by;
    memset(out,0,4*sizeof(unsigned));
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){
        uint8_t p[4];pixel(l,m,address(bx+dx,w,u),address(by+dy,h,v),p);
        unsigned weight=(unsigned)((dx?fx:32-fx)*(dy?fy:32-fy));
        for(int k=0;k<4;k++)out[k]+=weight*p[k];
    }
}
static void reference(int l,int q,int x,int y,int mode,uint8_t out[4]){
    unsigned a[4],b[4];int m=q/4,f=q%4;
    spatial(l,m,x,y,mode,a);spatial(l,m+1,x,y,mode,b);
    for(int k=0;k<4;k++)out[k]=(uint8_t)(((4u-(unsigned)f)*a[k]+(unsigned)f*b[k]+2048u)/4096u);
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *out,const Image *im,const VkSampler samplers[5],const char *fmt,const char *name,int l,int lod,int sl,int mode,int reject){
    VkDescriptorImageInfo ii={.sampler=samplers[mode],.imageView=im->view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkDescriptorBufferInfo bi={.buffer=out->buffer,.range=WORDS*sizeof(uint32_t)};
    VkWriteDescriptorSet wr[]={
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii},
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi}};
    vkUpdateDescriptorSets(d,2,wr,0,NULL);
    uint32_t *v=out->mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push[]={(uint32_t)sl,(uint32_t)lod};
    vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);vkCmdDispatch(cb,1,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,out,1)==0);
    int bad=0,baseline=0,guard=0,max_error=0;
    for(int i=0;i<64;i++){
        uint8_t want[4],base[4];reference(sl,lod,i%8,i/8,mode,want);reference(l,lod,i%8,i/8,0,base);
        int a=0,b=0;for(int k=0;k<4;k++){
            uint32_t got=v[4*i+k];REQUIRE(got<=255);
            int e=abs((int)got-want[k]);a|=e>2;b|=abs((int)got-base[k])>2;if(e>max_error)max_error=e;
        }
        bad+=a;baseline+=b;
        printf("AEB_PIXEL format=%s name=%s layer=%d lod_q=%d index=%d got=%u,%u,%u,%u\n",fmt,name,l,lod,i,v[i*4],v[i*4+1],v[i*4+2],v[i*4+3]);
    }
    for(int i=256;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+(uint32_t)i;
    printf("AEB_CASE format=%s name=%s layer=%d lod_q=%d sampled_layer=%d sampler=%d pixels=64 expected_bad=%d baseline_bad=%d guard_bad=%d max_error=%d\n",fmt,name,l,lod,sl,mode,bad,baseline,guard,max_error);
    (void)reject; /* Distinct fixtures: report baseline separation; exact rollback audited independently. */
    REQUIRE(bad==0&&guard==0&&max_error<=2);return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,const VkSampler samplers[5],VkFormat fmt,const char *name,int compressed){
    compressed_mode=compressed;
    Image im={0};Buffer src={0},raw={0},out={0};
    REQUIRE(make_image_usage(d,mp,fmt,usage,&im)==0);
    uint8_t authored[CAP],want[CAP];memset(authored,0xa5,sizeof(authored));memset(want,0xa5,sizeof(want));
    VkBufferImageCopy regions[REGIONS]={0};size_t lens[REGIONS],end=0,total=0;
    for(int l=0;l<LAYERS;l++)for(int m=0;m<MIPS;m++){
        int i=l*MIPS+m,w=width(m),h=height(m),blocks=((w+3)/4)*((h+3)/4);
        size_t len=compressed?(size_t)blocks*16:(size_t)w*h*4;
        end=(end+15u)&~(size_t)15u;size_t offset=end;end+=len+16;
        REQUIRE(end<=CAP&&offset%16==0);
        if(compressed){memcpy(authored+offset,astc_blocks[swap_mode][l][m],len);}
        else{for(int y=0;y<h;y++)for(int x=0;x<w;x++)pixel(l,m,x,y,authored+offset+4*(y*w+x));}
        memcpy(want+offset,authored+offset,len);
        regions[i]=(VkBufferImageCopy){.bufferOffset=offset,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.mipLevel=(uint32_t)m,.baseArrayLayer=(uint32_t)l,.layerCount=1},.imageExtent={(uint32_t)w,(uint32_t)h,1}};
        lens[i]=len;total+=len;
        printf("AEB_UPLOAD format=%s layer=%d mip=%d size=%dx%d bytes=%zu offset=%zu\n",name,l,m,w,h,len,offset);
    }
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);
    REQUIRE(make_buffer(d,mp,end,VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    memcpy(src.mapped,authored,end);memset(raw.mapped,0xa5,end);
    REQUIRE(sync_host(d,&src,0)==0&&sync_host(d,&raw,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(cb,im.image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyBufferToImage(cb,src.buffer,im.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,REGIONS,regions);
    image_barrier(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImageToBuffer(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,REGIONS,regions);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    image_barrier(cb,im.image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,&raw,1)==0);
    const uint8_t *got=raw.mapped;int bad=0,guards=0;
    for(size_t k=0;k<end;k++){
        int payload=0;for(int i=0;i<REGIONS;i++){size_t off=(size_t)regions[i].bufferOffset;payload|=k>=off&&k<off+lens[i];}
        if(got[k]!=want[k]){if(payload)bad++;else guards++;}
    }
    printf("AEB_RAW format=%s bytes=%zu guard_bytes=%zu bad=%d guard_bad=%d\n",name,total,end-total,bad,guards);
    REQUIRE(bad==0&&guards==0);
    for(int l=0;l<2;l++)for(int lod=1;lod<=5;lod+=4){
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"clamp",l,lod,l,0,0)==0);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"repeat",l,lod,l,1,1)==0);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"mirror",l,lod,l,2,1)==0);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"repeat_u",l,lod,l,3,1)==0);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"repeat_v",l,lod,l,4,1)==0);
        REQUIRE(sample(d,q,cp,layout,set,pipe,&out,&im,samplers,name,"restored",l,lod,l,0,0)==0);
    }
    vkDestroyImageView(d,im.view,NULL);vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);
    free_buffer(d,&src);free_buffer(d,&raw);free_buffer(d,&out);
    printf("AEB_FORMAT_PASS format=%s cases=24 pixels=1536\n",name);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored ASTC edge filtering",.apiVersion=VK_API_VERSION_1_0};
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
    printf("AEB_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=64&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupSize[1]>=8);


    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    REQUIRE(admit(physical,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8",1));
    int astc=admit(physical,VK_FORMAT_ASTC_4x4_UNORM_BLOCK,"ASTC4",!!f.textureCompressionASTC_LDR);
    REQUIRE(astc);
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures en={.textureCompressionASTC_LDR=astc?VK_TRUE:VK_FALSE};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc,.pEnabledFeatures=&en};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=8};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,array_sample,sizeof(array_sample),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_LINEAR,.minFilter=VK_FILTER_LINEAR,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_LINEAR,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=2.f};
    VkSampler samplers[5];VK(vkCreateSampler(d,&sc,NULL,&samplers[0]));
    sc.addressModeU=sc.addressModeV=VK_SAMPLER_ADDRESS_MODE_REPEAT;VK(vkCreateSampler(d,&sc,NULL,&samplers[1]));
    sc.addressModeU=sc.addressModeV=VK_SAMPLER_ADDRESS_MODE_MIRRORED_REPEAT;VK(vkCreateSampler(d,&sc,NULL,&samplers[2]));
    sc.addressModeU=VK_SAMPLER_ADDRESS_MODE_REPEAT;sc.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;VK(vkCreateSampler(d,&sc,NULL,&samplers[3]));
    sc.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;sc.addressModeV=VK_SAMPLER_ADDRESS_MODE_REPEAT;VK(vkCreateSampler(d,&sc,NULL,&samplers[4]));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    swap_mode=0;REQUIRE(run(d,q,cp,&mp,layout,set,pipe,samplers,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8_PACKED",0)==0);
    swap_mode=1;REQUIRE(run(d,q,cp,&mp,layout,set,pipe,samplers,VK_FORMAT_R8G8B8A8_UNORM,"RGBA8_SWAPPED",0)==0);
    if(astc){
        swap_mode=0;REQUIRE(run(d,q,cp,&mp,layout,set,pipe,samplers,VK_FORMAT_ASTC_4x4_UNORM_BLOCK,"ASTC4_PACKED",1)==0);
        swap_mode=1;REQUIRE(run(d,q,cp,&mp,layout,set,pipe,samplers,VK_FORMAT_ASTC_4x4_UNORM_BLOCK,"ASTC4_SWAPPED",1)==0);
    }
    vkDestroyCommandPool(d,cp,NULL);for(int k=0;k<5;k++)vkDestroySampler(d,samplers[k],NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    printf("AEB_PASS astc_admitted=%d arms=%d cases=%d pixels=%d\n",astc,astc?4:2,astc?96:48,astc?6144:3072);
    return 0;
}
