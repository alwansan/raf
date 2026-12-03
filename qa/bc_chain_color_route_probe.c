/* One immutable BC3 payload, sRGB decode and image-view vs shader red/alpha swap. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "bc_chain_color_route_spirv.h"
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
static int make_image_usage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,VkFormat format,VkImageUsageFlags usage,VkImageCreateFlags flags,Image *im) {
    VkImageCreateInfo ci={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.flags=flags,
        .format=format,.extent={4,4,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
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


enum {WORDS=68,FORMATS=2,MODES=2};
static const VkImageUsageFlags usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
static const uint16_t rgb565[]={0x3186,0xce79};
static void pixel(int x,int y,uint8_t p[4]){
    unsigned c=rgb565[x%2],r=(c>>11)&31,g=(c>>5)&63,b=c&31;
    p[0]=(uint8_t)((r<<3)|(r>>2));p[1]=(uint8_t)((g<<2)|(g>>4));p[2]=(uint8_t)((b<<3)|(b>>2));p[3]=y%2?64:192;
}
static void compressed_block(uint8_t p[16]){
    p[0]=192;p[1]=64;uint64_t a=0;uint32_t selectors=0;
    for(int i=0;i<16;i++){a|=(uint64_t)((i/4)%2)<<(3*i);selectors|=(uint32_t)(i%2)<<(2*i);}
    for(int i=0;i<6;i++)p[2+i]=(uint8_t)(a>>(8*i));
    for(int i=0;i<2;i++){p[8+2*i]=(uint8_t)rgb565[i];p[9+2*i]=(uint8_t)(rgb565[i]>>8);}
    for(int i=0;i<4;i++)p[12+i]=(uint8_t)(selectors>>(8*i));
}
static double decode(double x){return x<=0.04045?x/12.92:pow((x+0.055)/1.055,2.4);}
static void reference(int srgb,int mode,int x,int y,uint8_t out[4]){
    double v[4]={0};int taps=mode==0?1:2;
    for(int dy=0;dy<taps;dy++)for(int dx=0;dx<taps;dx++){
        uint8_t p[4];pixel(x+dx>3?3:x+dx,y+dy>3?3:y+dy,p);
        for(int k=0;k<4;k++){
            double a=p[k]/255.0;if(srgb&&k<3)a=decode(a);
            v[k]+=a/(taps*taps);
        }
    }
    for(int k=0;k<4;k++){
        if(mode==2&&k<3)v[k]=decode(v[k]);
        out[k]=(uint8_t)floor(v[k]*255.0+0.5);
    }
}
static int admit(VkPhysicalDevice pd,VkFormat fmt,const char *name,int feature,VkImageCreateFlags flags){
    VkFormatProperties fp;vkGetPhysicalDeviceFormatProperties(pd,fmt,&fp);
    VkImageFormatProperties ip={0};
    VkResult r=vkGetPhysicalDeviceImageFormatProperties(pd,fmt,VK_IMAGE_TYPE_2D,VK_IMAGE_TILING_OPTIMAL,usage,flags,&ip);
    const VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    int ok=feature&&r==VK_SUCCESS&&(fp.optimalTilingFeatures&need)==need&&ip.maxExtent.width>=4&&ip.maxExtent.height>=4&&ip.maxMipLevels>=1&&ip.maxArrayLayers>=1&&!!(ip.sampleCounts&VK_SAMPLE_COUNT_1_BIT);
    printf("BCZ_CAP format=%s mutable=%u feature=%d query=%d admitted=%d\n",name,!!(flags&VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT),feature,(int)r,ok);return ok;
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

static const VkFormat formats[2]={VK_FORMAT_BC3_UNORM_BLOCK,VK_FORMAT_BC3_SRGB_BLOCK};
static const char *format_names[2]={"BC3_UNORM","BC3_SRGB"};
/* Both views are in the same BC3 format compatibility class. No storage or
 * attachment views. Exact-format admission precedes all object creation. */
static int snapshot(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,Image *im,const char *name,int final){
    Buffer src={0},raw={0};uint8_t bytes[48];memset(bytes,0xa5,sizeof(bytes));compressed_block(bytes+16);
    REQUIRE(make_buffer(d,mp,sizeof(bytes),VK_BUFFER_USAGE_TRANSFER_DST_BIT,&raw)==0);
    memset(raw.mapped,0xa5,sizeof(bytes));REQUIRE(sync_host(d,&raw,0)==0);
    if(!final){REQUIRE(make_buffer(d,mp,sizeof(bytes),VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&src)==0);memcpy(src.mapped,bytes,sizeof(bytes));REQUIRE(sync_host(d,&src,0)==0);}
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,raw.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.bufferOffset=16,.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={4,4,1}};
    if(!final){
        barrier(cb,src.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        vkCmdCopyBufferToImage(cb,src.buffer,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
        image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    }else image_barrier(cb,im->image,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    vkCmdCopyImageToBuffer(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,raw.buffer,1,&copy);
    image_barrier(cb,im->image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,raw.buffer,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&raw,1)==0);
    unsigned bad=0,guard=0,input=0;const uint8_t *got=raw.mapped;
    for(unsigned i=0;i<48;i++)if(got[i]!=bytes[i]){if(i>=16&&i<32)bad++;else guard++;}
    if(!final)input=memcmp(src.mapped,bytes,48)!=0;
    printf("BCZ_RAW image=%s phase=%s bytes=16 guard_bytes=32 bad=%u guard_bad=%u input_bad=%u payload=",name,final?"final":"initial",bad,guard,input);
    for(unsigned i=16;i<32;i++)printf("%02x",(unsigned)got[i]);
    puts("");REQUIRE(!bad&&!guard&&!input);
    if(!final)free_buffer(d,&src);free_buffer(d,&raw);return 0;
}
static const char *phases[8]={"u_identity","u_view_swap","u_shader_swap","s_identity","s_view_swap","s_shader_swap","s_double_swap","u_restored"};
static const unsigned routes[8][3]={{0,0,0},{0,1,0},{0,0,1},{1,0,0},{1,1,0},{1,0,1},{1,1,1},{0,0,0}};
static void swap_ra(uint8_t p[4]){uint8_t tmp=p[0];p[0]=p[3];p[3]=tmp;}
/* Independent wrong-order discriminator for nearest samples only:
 * gamma conversion after channel swap would transform original linear alpha.
 * Linear filtering is measured separately; no assumption of decode-after-filter. */
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,VkSampler sampler){
    Image im={0};Buffer out={0};VkImageView views[2][2]={0};
    REQUIRE(make_image_usage(d,mp,formats[0],usage,VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT,&im)==0);
    views[0][0]=im.view;
    for(unsigned fmt=0;fmt<2;fmt++)for(unsigned sw=0;sw<2;sw++){
        if(fmt||sw){
            VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=im.image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=formats[fmt],
                .components={sw?VK_COMPONENT_SWIZZLE_A:VK_COMPONENT_SWIZZLE_R,VK_COMPONENT_SWIZZLE_G,VK_COMPONENT_SWIZZLE_B,sw?VK_COMPONENT_SWIZZLE_R:VK_COMPONENT_SWIZZLE_A},
                .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
            VK(vkCreateImageView(d,&vi,NULL,&views[fmt][sw]));
        }
        for(unsigned j=0;j<2*fmt+sw;j++)REQUIRE(views[j/2][j%2]!=views[fmt][sw]);
        printf("BCZ_VIEW format=%s swap=%u\n",format_names[fmt],sw);
    }
    REQUIRE(snapshot(d,q,cp,mp,&im,"shared",0)==0);
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    VkDescriptorBufferInfo bi={.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)};
    VkWriteDescriptorSet storage={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi};
    vkUpdateDescriptorSets(d,1,&storage,0,NULL);
    puts("BCZ_LAYOUT images=1 mutable_images=1 views=4");
    uint8_t measured[8][2][64]={0};
    unsigned bound=4,writes=0;
    for(unsigned ph=0;ph<8;ph++){
        unsigned fmt=routes[ph][0],vs=routes[ph][1],ss=routes[ph][2],index=2*fmt+vs,n=0;
        if(bound!=index){
            VkDescriptorImageInfo ii={.sampler=sampler,.imageView=views[fmt][vs],.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
            VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&ii};
            vkUpdateDescriptorSets(d,1,&wr,0,NULL);bound=index;n=1;writes++;
        }
        printf("BCZ_BIND phase=%s format=%s view_swap=%u shader_swap=%u writes=%u total_writes=%u\n",phases[ph],format_names[fmt],vs,ss,n,writes);
        for(unsigned mode=0;mode<2;mode++){
            uint32_t *v=out.mapped;for(int i=0;i<WORDS;i++)v[i]=0xabcd0000u+(uint32_t)i;
            REQUIRE(sync_host(d,&out,0)==0);
            VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
            barrier(cb,out.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
            vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
            uint32_t push[2]={mode,ss};vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),push);vkCmdDispatch(cb,1,1,1);
            barrier(cb,out.buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
            REQUIRE(finish_cb(d,q,cp,cb)==0&&sync_host(d,&out,1)==0);
            unsigned ideal_bad=0,exact_bad=0,alpha_route_bad=0,wrong_order=0,guard=0,max_error=0;
            for(unsigned i=0;i<16;i++){
                uint8_t want[4];reference((int)fmt,(int)mode,(int)(i%4),(int)(i/4),want);
                if(vs^ss)swap_ra(want);
                unsigned mismatch=0;
                for(unsigned k=0;k<4;k++){
                    unsigned at=4*i+k;REQUIRE(v[at]<=255);measured[ph][mode][at]=(uint8_t)v[at];
                    unsigned e=(unsigned)abs((int)v[at]-want[k]);mismatch|=e>2;if(e>max_error)max_error=e;
                }
                ideal_bad+=mismatch;
                /* The original alpha is never color-decoded, even when routed to R. */
                unsigned ac=(vs^ss)?0:3;alpha_route_bad+=v[4*i+ac]!=want[ac];
                if(fmt&&(vs^ss)&&mode==0){
                    uint8_t raw[4];reference(0,0,(int)(i%4),(int)(i/4),raw);
                    unsigned wrong=(unsigned)floor(decode(raw[3]/255.0)*255.0+0.5);
                    wrong_order+=abs((int)v[4*i]-(int)wrong)>2;
                }
                if(ph!=0&&ph!=3){
                    unsigned identity=fmt?3:0;
                    uint8_t expected[4];memcpy(expected,measured[identity][mode]+4*i,4);
                    if(vs^ss)swap_ra(expected);
                    exact_bad+=memcmp(expected,measured[ph][mode]+4*i,4)!=0;
                }
            }
            for(int i=64;i<WORDS;i++)guard+=v[i]!=0xabcd0000u+(uint32_t)i;
            printf("BCZ_CASE phase=%s mode=%u pixels=16 ideal_bad=%u exact_bad=%u alpha_route_bad=%u wrong_order=%u guard_bad=%u max_error=%u values=",phases[ph],mode,ideal_bad,exact_bad,alpha_route_bad,wrong_order,guard,max_error);
            for(unsigned i=0;i<64;i++)printf("%02x",(unsigned)measured[ph][mode][i]);puts("");
            REQUIRE(!ideal_bad&&!exact_bad&&!alpha_route_bad&&!guard&&wrong_order==(fmt&&(vs^ss)&&mode==0?16u:0u));
        }
    }
    REQUIRE(writes==8&&snapshot(d,q,cp,mp,&im,"shared",1)==0);
    for(unsigned fmt=0;fmt<2;fmt++)for(unsigned sw=0;sw<2;sw++)vkDestroyImageView(d,views[fmt][sw],NULL);
    vkDestroyImage(d,im.image,NULL);vkFreeMemory(d,im.memory,NULL);free_buffer(d,&out);
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored BC3 color channel ordering",.apiVersion=VK_API_VERSION_1_0};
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
    printf("BCZ_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=16&&props.limits.maxComputeWorkGroupSize[0]>=4&&props.limits.maxComputeWorkGroupSize[1]>=4);


    VkPhysicalDeviceFeatures f={0};vkGetPhysicalDeviceFeatures(physical,&f);
    for(int i=0;i<FORMATS;i++)for(int m=0;m<2;m++)
        REQUIRE(admit(physical,formats[i],format_names[i],!!f.textureCompressionBC,m?VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT:0));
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
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=8};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,array_sample,sizeof(array_sample),&mod,&pipe)==0);
    VkSamplerCreateInfo sc={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=VK_FILTER_LINEAR,.minFilter=VK_FILTER_LINEAR,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    VkSampler sampler;VK(vkCreateSampler(d,&sc,NULL,&sampler));
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));

    REQUIRE(run(d,q,cp,&mp,layout,set,pipe,sampler)==0);
    vkDestroyCommandPool(d,cp,NULL);vkDestroySampler(d,sampler,NULL);vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
    puts("BCZ_PASS images=1 views=4 cases=16 pixels=256 words=1024 exact_route_pixels=192 restored=32 wrong_order_rejected=32 raw_bytes=32 guard_bytes=64 image_writes=8 ideal_tolerance=2");
    return 0;
}
