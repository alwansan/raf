/* Authored multi-entry compute routing diagnostic. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "compute_entry_spirv.h"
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




enum {WORDS=20, ACTIVE=13, CASES=8};
typedef struct {unsigned kernel,groups,swapped,epoch;} Trial;
static const Trial trials[CASES]={{0,3,0,0},{1,2,0,0},{0,4,0,1},{1,1,0,1},{0,4,1,2},{1,2,1,2},{0,4,0,3},{1,2,0,3}};
static void dump(unsigned c,const char *name,const uint32_t *p){
    printf("MEC_ROW case=%u buffer=%s bits=",c,name);
    for(unsigned i=0;i<WORDS;i++)printf("%08x",p[i]);
    putchar('\n');
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored compute entry routing",.apiVersion=VK_API_VERSION_1_0};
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
    printf("MEC_BACKEND device=%s api=%u.%u.%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion));
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=4&&props.limits.maxStorageBufferRange>=WORDS*4&&props.limits.maxPerStageDescriptorStorageBuffers>=3&&props.limits.maxDescriptorSetStorageBuffers>=3);
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    Buffer buffers[3]={{0}};
    for(unsigned k=0;k<3;k++)REQUIRE(make_buffer(d,&mp,WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&buffers[k])==0);
    uint32_t *in=buffers[0].mapped,*out[2]={buffers[1].mapped,buffers[2].mapped};
    uint32_t expected[2][WORDS];
    for(unsigned k=0;k<2;k++){
        for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;
        REQUIRE(sync_host(d,&buffers[k+1],0)==0);
    }
    VkDescriptorSetLayoutBinding bindings[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=3,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=3,.pBindings=bindings};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(entry_spv),.pCode=entry_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&mod));
    VkPipeline pipes[2];const char *entry[2]={"KernelA","KernelB"};
    for(unsigned k=0;k<2;k++){
        VkComputePipelineCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=mod,.pName=entry[k]},.layout=layout};
        VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&ci,NULL,&pipes[k]));
    }
    REQUIRE(pipes[0]!=pipes[1]);
    printf("MEC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3\n");
    VkDescriptorPoolSize size={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=3};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkDescriptorBufferInfo infos[3];VkWriteDescriptorSet wr[3];
    const unsigned slots[3]={0,1,3};
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    unsigned previous_swap=2,writes=0,total_changed=0;
    for(unsigned c=0;c<CASES;c++){
        Trial t=trials[c];
        if(t.swapped!=previous_swap){
            for(unsigned k=0;k<3;k++){
                unsigned physical_buffer=k==0?0:1+((k-1)^t.swapped);
                infos[k]=(VkDescriptorBufferInfo){.buffer=buffers[physical_buffer].buffer,.range=WORDS*4};
                wr[k]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=slots[k],.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&infos[k]};
            }
            unsigned start=c==0?0:1;
            vkUpdateDescriptorSets(d,3-start,wr+start,0,NULL);writes+=3-start;previous_swap=t.swapped;
        }
        uint32_t snapshot[WORDS],before[2][WORDS];
        for(unsigned i=0;i<WORDS;i++)snapshot[i]=in[i]=i<ACTIVE?7+3*i+41*t.epoch:0xccc00000u+i;
        memcpy(before,expected,sizeof(before));
        REQUIRE(sync_host(d,&buffers[0],0)==0);
        unsigned target=t.kernel^t.swapped,count=t.groups*(t.kernel?8u:4u);
        if(count>ACTIVE)count=ACTIVE;
        for(unsigned i=0;i<count;i++)expected[target][i]=t.kernel?5*snapshot[i]+200+2*i:3*snapshot[i]+100+i;
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        barrier(cb,buffers[0].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        for(unsigned k=1;k<3;k++)barrier(cb,buffers[k].buffer,VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
        vkCmdDispatch(cb,t.groups,1,1);
        for(unsigned k=1;k<3;k++)barrier(cb,buffers[k].buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0);
        for(unsigned k=0;k<3;k++)REQUIRE(sync_host(d,&buffers[k],1)==0);
        REQUIRE(memcmp(snapshot,in,sizeof(snapshot))==0);
        unsigned changed=0;
        for(unsigned k=0;k<2;k++)for(unsigned i=0;i<WORDS;i++){
            REQUIRE(out[k][i]==expected[k][i]);
            changed+=out[k][i]!=before[k][i];
        }
        REQUIRE(changed==count);total_changed+=changed;
        printf("MEC_CASE id=%u kernel=%s groups=%u swapped=%u epoch=%u target=%u changed=%u writes=%u\n",c,entry[t.kernel],t.groups,t.swapped,t.epoch,target,changed,writes);
        dump(c,"input",in);dump(c,"physical0",out[0]);dump(c,"physical1",out[1]);
    }
    REQUIRE(writes==7&&total_changed==98);
    printf("MEC_PASS cases=8 dispatches=8 descriptor_writes=7 changed=98 measured_words=480 output_guard_words=112 input_unchanged=1\n");
    vkDestroyCommandPool(d,cp,NULL);
    for(unsigned k=0;k<2;k++)vkDestroyPipeline(d,pipes[k],NULL);
    vkDestroyShaderModule(d,mod,NULL);vkDestroyDescriptorPool(d,pool,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    for(unsigned k=0;k<3;k++)free_buffer(d,&buffers[k]);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
