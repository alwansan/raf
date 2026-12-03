/* Authored same-module chained compute diagnostic. No game assets. */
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





enum {WORDS=20,ACTIVE=13,CASES=5};
typedef struct {unsigned reverse,first_groups,second_groups,decoy;} Trial;
static const Trial trials[CASES]={{0,4,2,0},{0,3,2,0},{0,4,2,1},{1,1,4,0},{0,4,2,0}};
static unsigned result(unsigned k,unsigned v,unsigned i){return k?5*v+200+2*i:3*v+100+i;}
static void dump(unsigned c,unsigned b,const uint32_t *p){
    printf("MCC_ROW case=%u buffer=%u bits=",c,b);
    for(unsigned i=0;i<WORDS;i++)printf("%08x",p[i]);
    putchar('\n');
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored compute entry chain",.apiVersion=VK_API_VERSION_1_0};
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
    printf("MCC_BACKEND device=%s api=%u.%u.%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion));
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=4&&props.limits.maxStorageBufferRange>=WORDS*4&&props.limits.maxPerStageDescriptorStorageBuffers>=3&&props.limits.maxDescriptorSetStorageBuffers>=3);
    float priority=1.f;
    VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
    VkDevice d;VK(vkCreateDevice(physical,&dc,NULL,&d));VkQueue q;vkGetDeviceQueue(d,family,0,&q);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    Buffer buffers[4]={{0}};
    for(unsigned k=0;k<4;k++)REQUIRE(make_buffer(d,&mp,WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&buffers[k])==0);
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
    printf("MCC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3\n");

    VkDescriptorPoolSize size={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=6};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=2,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[]={ds,ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=2,.pSetLayouts=layouts};
    VkDescriptorSet sets[2];VK(vkAllocateDescriptorSets(d,&da,sets));
    REQUIRE(sets[0]!=sets[1]);
    const unsigned slots[3]={0,1,3};
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    unsigned total=0;
    for(unsigned c=0;c<CASES;c++){
        Trial t=trials[c];
        unsigned first=t.reverse,second=1-first,mid=first+1,dst=second+1;
        uint32_t expected[4][WORDS],initial[4][WORDS];
        for(unsigned b=0;b<4;b++){
            uint32_t *p=buffers[b].mapped;
            for(unsigned i=0;i<WORDS;i++)p[i]=expected[b][i]=initial[b][i]=i<ACTIVE?7+3*i+41*c+97*b:0xaac00000u+(b<<12)+i;
            REQUIRE(sync_host(d,&buffers[b],0)==0);
        }
        unsigned routes[2][3];
        for(unsigned k=0;k<2;k++){
            routes[k][0]=k==first||t.decoy?0:mid;
            routes[k][1]=k==0?1:3;
            routes[k][2]=k==1?2:3;
            REQUIRE(routes[k][0]!=routes[k][1]&&routes[k][0]!=routes[k][2]&&routes[k][1]!=routes[k][2]);
        }
        VkDescriptorBufferInfo infos[6];
        VkWriteDescriptorSet wr[6];
        for(unsigned k=0;k<2;k++)for(unsigned j=0;j<3;j++){
            unsigned n=k*3+j;
            infos[n]=(VkDescriptorBufferInfo){.buffer=buffers[routes[k][j]].buffer,.range=WORDS*4};
            wr[n]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[k],.dstBinding=slots[j],.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&infos[n]};
        }
        vkUpdateDescriptorSets(d,6,wr,0,NULL);
        unsigned n1=t.first_groups*(first?8u:4u),n2=t.second_groups*(second?8u:4u);
        if(n1>ACTIVE)n1=ACTIVE;
        if(n2>ACTIVE)n2=ACTIVE;
        for(unsigned i=0;i<n1;i++)expected[mid][i]=result(first,expected[0][i],i);
        for(unsigned i=0;i<n2;i++)expected[dst][i]=result(second,expected[t.decoy?0:mid][i],i);
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        for(unsigned b=0;b<4;b++)barrier(cb,buffers[b].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[first]);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&sets[first],0,NULL);
        vkCmdDispatch(cb,t.first_groups,1,1);
        barrier(cb,buffers[mid].buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[second]);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&sets[second],0,NULL);
        vkCmdDispatch(cb,t.second_groups,1,1);
        for(unsigned b=1;b<=2;b++)barrier(cb,buffers[b].buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0);
        unsigned changed=0;
        for(unsigned b=0;b<4;b++){
            REQUIRE(sync_host(d,&buffers[b],1)==0);
            const uint32_t *p=buffers[b].mapped;
            for(unsigned i=0;i<WORDS;i++){REQUIRE(p[i]==expected[b][i]);changed+=p[i]!=initial[b][i];}
        }
        REQUIRE(changed==n1+n2);total+=changed;
        printf("MCC_CASE id=%u reverse=%u first_groups=%u second_groups=%u decoy=%u middle=%u destination=%u first_words=%u second_words=%u changed=%u\n",c,t.reverse,t.first_groups,t.second_groups,t.decoy,mid,dst,n1,n2,changed);
        for(unsigned b=0;b<4;b++)dump(c,b,buffers[b].mapped);
    }
    REQUIRE(total==124);
    printf("MCC_PASS cases=5 dispatches=10 submissions=5 interstage_barriers=5 descriptor_writes=30 changed=124 measured_words=400 guard_words=140 input_decoy_unchanged=1\n");
    vkDestroyCommandPool(d,cp,NULL);
    for(unsigned k=0;k<2;k++)vkDestroyPipeline(d,pipes[k],NULL);
    vkDestroyShaderModule(d,mod,NULL);vkDestroyDescriptorPool(d,pool,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    for(unsigned k=0;k<4;k++)free_buffer(d,&buffers[k]);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
