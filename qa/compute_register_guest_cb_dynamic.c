/* Authored dual texture/sampler association probe. No game data.
 * Buffer, command and device setup adapted from accepted compute_entry_probe.c. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "namespace_spirv.h"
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





enum {WORDS=20, ACTIVE=13, CASES=15};
static void image_barrier(VkCommandBuffer cb,VkImage image,VkImageLayout old,VkImageLayout next,VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags from,VkPipelineStageFlags to){
    VkImageMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=src,.dstAccessMask=dst,.oldLayout=old,.newLayout=next,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=image,.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
    vkCmdPipelineBarrier(cb,from,to,0,0,NULL,0,NULL,1,&b);
}
static void dump(unsigned c,const char *label,const uint32_t *p,unsigned n){
    printf("DYN_ROW case=%u buffer=%s bits=",c,label);
    for(unsigned i=0;i<n;i++)printf("%08x",p[i]);
    putchar('\n');
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored dynamic constant buffer array",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
    uint32_t n=0;VK(vkEnumeratePhysicalDevices(inst,&n,NULL));REQUIRE(n>0&&n<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(inst,&n,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<n&&family==UINT32_MAX;i++){
        uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);REQUIRE(count<=128);
        VkQueueFamilyProperties qp[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,qp);
        for(uint32_t j=0;j<count;j++)if(qp[j].queueCount&&(qp[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);
    printf("DYN_BACKEND device=%s api=%u.%u.%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion));
    REQUIRE(props.apiVersion>=VK_API_VERSION_1_1);
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);

    VkFormatProperties format;vkGetPhysicalDeviceFormatProperties(physical,VK_FORMAT_R8G8B8A8_UNORM,&format);
    REQUIRE((format.optimalTilingFeatures&(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT))==(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT));
    Buffer ub[2]={{0}},in[2]={{0}},out[2]={{0}},staging={0};
    for(unsigned k=0;k<2;k++){
        REQUIRE(make_buffer(d,&mp,80,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&ub[k])==0);
        REQUIRE(make_buffer(d,&mp,WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&in[k])==0);
        REQUIRE(make_buffer(d,&mp,WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out[k])==0);
    }
    REQUIRE(make_buffer(d,&mp,36,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&staging)==0);
    const uint8_t red[9]={16,80,224,144,208,224,224,224,224};
    uint8_t *tex=staging.mapped;
    for(unsigned i=0;i<9;i++){tex[4*i]=red[i];tex[4*i+1]=(uint8_t)(red[i]+16);tex[4*i+2]=0;tex[4*i+3]=255;}
    REQUIRE(sync_host(d,&staging,0)==0);
    VkImage image;VkDeviceMemory imem;
    VkImageCreateInfo image_info={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,.extent={3,3,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
    VK(vkCreateImage(d,&image_info,NULL,&image));
    VkMemoryRequirements mr;vkGetImageMemoryRequirements(d,image,&mr);
    uint32_t mt=UINT32_MAX;
    for(uint32_t i=0;i<mp.memoryTypeCount;i++)if(mr.memoryTypeBits&(1u<<i)){mt=i;if(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)break;}
    REQUIRE(mt!=UINT32_MAX);
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=mt};
    VK(vkAllocateMemory(d,&ai,NULL,&imem));VK(vkBindImageMemory(d,image,imem,0));
    VkImageView views[2];VkSampler samplers[2];
    for(unsigned k=0;k<2;k++){
        VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,.components={.r=k?VK_COMPONENT_SWIZZLE_G:VK_COMPONENT_SWIZZLE_IDENTITY},.subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
        VK(vkCreateImageView(d,&vi,NULL,&views[k]));
        VkFilter filter=k?VK_FILTER_NEAREST:VK_FILTER_LINEAR;
        VkSamplerCreateInfo si={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,.magFilter=filter,.minFilter=filter,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0.f};
        VK(vkCreateSampler(d,&si,NULL,&samplers[k]));
    }
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    VkCommandBuffer upload;REQUIRE(begin_cb(d,cp,&upload)==0);
    barrier(upload,staging.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    image_barrier(upload,image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    VkBufferImageCopy copy={.imageSubresource={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.layerCount=1},.imageExtent={3,3,1}};
    vkCmdCopyBufferToImage(upload,staging.buffer,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
    image_barrier(upload,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    REQUIRE(finish_cb(d,q,cp,upload)==0);
    const unsigned slots[7]={2,7,8,11,13,9,14};
    const VkDescriptorType types[7]={VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLER};
    VkDescriptorSetLayoutBinding bindings[7];
    for(unsigned k=0;k<7;k++)bindings[k]=(VkDescriptorSetLayoutBinding){.binding=slots[k],.descriptorType=types[k],.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=7,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(namespace_spv),.pCode=namespace_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&mod));
    VkComputePipelineCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=mod,.pName="Kernel"},.layout=layout};
    VkPipeline pipe;VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&pci,NULL,&pipe));
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,2},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=4,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    const char *labels[]={"correct","cbv","correct","srv","correct","texture1","correct","uav","correct","sampler1","correct","texture2","correct","sampler2","correct"};
    unsigned writes=0,wrong_delta=0;
    for(unsigned c=0;c<CASES;c++){
        unsigned wrong=c%2?(c+1)/2:0;
        uint32_t *u[2]={ub[0].mapped,ub[1].mapped},*iv[2]={in[0].mapped,in[1].mapped},*ov[2]={out[0].mapped,out[1].mapped};
        for(unsigned k=0;k<2;k++){
            u[k][0]=ACTIVE;u[k][1]=10+100*k;u[k][2]=0xa0000000u+k;u[k][3]=0xb0000000u+k;
            for(unsigned j=0;j<4;j++){
                u[k][4+4*j]=31+17*j+200*k;
                for(unsigned m=1;m<4;m++)u[k][4+4*j+m]=0xc0000000u+100*k+4*j+m;
            }
            for(unsigned i=0;i<WORDS;i++){iv[k][i]=7+3*i+200*k;ov[k][i]=0xdead0000u+0x100*k+i;}
            REQUIRE(sync_host(d,&ub[k],0)==0&&sync_host(d,&in[k],0)==0&&sync_host(d,&out[k],0)==0);
        }
        VkDescriptorBufferInfo bi[3]={{.buffer=ub[wrong==1].buffer,.range=80},{.buffer=in[wrong==2].buffer,.range=WORDS*4},{.buffer=out[wrong==4].buffer,.range=WORDS*4}};
        VkDescriptorImageInfo ii[4]={{.imageView=views[wrong==3],.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL},{.sampler=samplers[wrong==5]},{.imageView=views[wrong!=6],.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL},{.sampler=samplers[wrong!=7]}};
        VkWriteDescriptorSet wr[7];
        for(unsigned k=0;k<7;k++)wr[k]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=slots[k],.descriptorCount=1,.descriptorType=types[k]};
        wr[0].pBufferInfo=&bi[0];wr[1].pBufferInfo=&bi[1];wr[2].pImageInfo=&ii[0];wr[3].pBufferInfo=&bi[2];wr[4].pImageInfo=&ii[1];wr[5].pImageInfo=&ii[2];wr[6].pImageInfo=&ii[3];
        unsigned change=c?((c+1)/2)-1:0;
        if(c){vkUpdateDescriptorSets(d,1,&wr[change],0,NULL);writes++;}
        else{vkUpdateDescriptorSets(d,7,wr,0,NULL);writes+=7;}
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        for(unsigned k=0;k<2;k++){
            barrier(cb,ub[k].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
            barrier(cb,in[k].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
            barrier(cb,out[k].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        }
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
        vkCmdDispatch(cb,4,1,1);
        for(unsigned k=0;k<2;k++)barrier(cb,out[k].buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0);
        unsigned delta=0;
        for(unsigned k=0;k<2;k++){
            REQUIRE(sync_host(d,&ub[k],1)==0&&sync_host(d,&in[k],1)==0&&sync_host(d,&out[k],1)==0);
            REQUIRE(u[k][0]==ACTIVE&&u[k][1]==10+100*k&&u[k][2]==0xa0000000u+k&&u[k][3]==0xb0000000u+k);
            for(unsigned j=0;j<4;j++){
                REQUIRE(u[k][4+4*j]==31+17*j+200*k);
                for(unsigned m=1;m<4;m++)REQUIRE(u[k][4+4*j+m]==0xc0000000u+100*k+4*j+m);
            }
            for(unsigned i=0;i<WORDS;i++){
                REQUIRE(iv[k][i]==7+3*i+200*k);
                uint32_t sentinel=0xdead0000u+0x100*k+i;
                uint32_t normal=k==0&&i<ACTIVE?7+3*i+10+31+17*(i%4)+160:sentinel;
                uint32_t expected=k==(unsigned)(wrong==4)&&i<ACTIVE?7+3*i+200*(wrong==2)+10+100*(wrong==1)+31+17*(i%4)+200*(wrong==1)+(wrong==3?80:wrong==5?16:64)+3*(wrong==6?16:wrong==7?80:32):sentinel;
                REQUIRE(ov[k][i]==expected);
                delta+=ov[k][i]!=normal;
            }
        }
        REQUIRE(delta==(wrong==4?26u:wrong?13u:0u));wrong_delta+=delta;
        printf("DYN_CASE id=%u route=%s delta=%u writes=%u\n",c,labels[c],delta,writes);
        dump(c,"ubo0",u[0],20);dump(c,"ubo1",u[1],20);dump(c,"in0",iv[0],WORDS);dump(c,"in1",iv[1],WORDS);dump(c,"out0",ov[0],WORDS);dump(c,"out1",ov[1],WORDS);
    }
    REQUIRE(writes==21&&wrong_delta==104);
    printf("DYN_PASS cases=15 dispatches=15 writes=21 wrong_delta=104 words=1800 restored_output_words=280\n");
    vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    vkDestroyCommandPool(d,cp,NULL);
    for(unsigned k=0;k<2;k++){vkDestroySampler(d,samplers[k],NULL);vkDestroyImageView(d,views[k],NULL);free_buffer(d,&ub[k]);free_buffer(d,&in[k]);free_buffer(d,&out[k]);}
    vkDestroyImage(d,image,NULL);vkFreeMemory(d,imem,NULL);free_buffer(d,&staging);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
