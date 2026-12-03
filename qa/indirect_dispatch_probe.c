/* Authored GPU-generated indirect dispatch diagnostic. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "compute_entry_spirv.h"
#include "indirect_generator_spirv.h"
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





enum {WORDS=20,ACTIVE=13,CASES=7,ARG_WORDS=12};
typedef struct {unsigned kernel,x0,x1,selected;} Trial;
static const Trial trials[CASES]={{0,4,2,0},{0,3,1,0},{1,2,1,0},{1,2,1,1},{0,0,4,0},{1,2,0,1},{0,1,4,1}};
static unsigned result(unsigned k,unsigned v,unsigned i){return k?5*v+200+2*i:3*v+100+i;}
static void dump(unsigned c,unsigned b,const uint32_t *p,unsigned count){
    printf("MID_ROW case=%u buffer=%u bits=",c,b);
    for(unsigned i=0;i<count;i++)printf("%08x",p[i]);
    putchar('\n');
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored indirect dispatch",.apiVersion=VK_API_VERSION_1_0};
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
    printf("MID_BACKEND device=%s api=%u.%u.%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion));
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

    REQUIRE(props.limits.maxPushConstantsSize>=8);
    Buffer args={0};
    REQUIRE(make_buffer(d,&mp,ARG_WORDS*4,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_INDIRECT_BUFFER_BIT,&args)==0);
    VkDescriptorSetLayoutBinding gen_binding={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT};
    VkDescriptorSetLayoutCreateInfo gdi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&gen_binding};
    VkDescriptorSetLayout gen_ds;VK(vkCreateDescriptorSetLayout(d,&gdi,NULL,&gen_ds));
    VkPushConstantRange pc={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.offset=0,.size=8};
    VkPipelineLayoutCreateInfo gli={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&gen_ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pc};
    VkPipelineLayout gen_layout;VK(vkCreatePipelineLayout(d,&gli,NULL,&gen_layout));
    VkShaderModule gen_mod;VkShaderModuleCreateInfo gmi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(generator_spv),.pCode=generator_spv};
    VK(vkCreateShaderModule(d,&gmi,NULL,&gen_mod));
    VkComputePipelineCreateInfo gci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=gen_mod,.pName="main"},.layout=gen_layout};
    VkPipeline gen_pipe;VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&gci,NULL,&gen_pipe));
    VkDescriptorPoolSize size={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=4};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=2,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetLayout layouts[]={ds,gen_ds};
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=2,.pSetLayouts=layouts};
    VkDescriptorSet sets[2];VK(vkAllocateDescriptorSets(d,&da,sets));
    const unsigned slots[3]={0,1,3};
    VkDescriptorBufferInfo infos[4];VkWriteDescriptorSet wr[4];
    for(unsigned i=0;i<4;i++){
        infos[i]=(VkDescriptorBufferInfo){.buffer=i==3?args.buffer:buffers[i].buffer,.range=i==3?ARG_WORDS*4:WORDS*4};
        wr[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=sets[i==3],.dstBinding=i==3?0:slots[i],.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&infos[i]};
    }
    vkUpdateDescriptorSets(d,4,wr,0,NULL);
    VkCommandPoolCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VkCommandPool cp;VK(vkCreateCommandPool(d,&ci,NULL,&cp));
    unsigned total=0,zero=0;
    for(unsigned c=0;c<CASES;c++){
        Trial t=trials[c];unsigned groups=t.selected?t.x1:t.x0;
        unsigned count=groups*(t.kernel?8u:4u);if(count>ACTIVE)count=ACTIVE;
        uint32_t expected[4][WORDS],initial[4][WORDS];
        for(unsigned b=0;b<4;b++){
            uint32_t *v=buffers[b].mapped;
            for(unsigned i=0;i<WORDS;i++)v[i]=expected[b][i]=initial[b][i]=i<ACTIVE?7+3*i+41*c+97*b:0xaac00000u+(b<<12)+i;
            REQUIRE(sync_host(d,&buffers[b],0)==0);
        }
        uint32_t *a=args.mapped,expected_args[ARG_WORDS];
        for(unsigned i=0;i<ARG_WORDS;i++)a[i]=expected_args[i]=0xbadc0000u+i;
        a[2]=1;a[3]=1;a[4]=1;a[6]=2;a[7]=1;a[8]=1;
        expected_args[2]=t.x0;expected_args[3]=1;expected_args[4]=1;
        expected_args[6]=t.x1;expected_args[7]=1;expected_args[8]=1;
        REQUIRE(sync_host(d,&args,0)==0);
        for(unsigned i=0;i<count;i++)expected[t.kernel+1][i]=result(t.kernel,expected[0][i],i);
        uint32_t counts[2]={t.x0,t.x1};
        VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
        for(unsigned b=0;b<4;b++)barrier(cb,buffers[b].buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        barrier(cb,args.buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,gen_pipe);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,gen_layout,0,1,&sets[1],0,NULL);
        vkCmdPushConstants(cb,gen_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,counts);
        vkCmdDispatch(cb,1,1,1);
        barrier(cb,args.buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_INDIRECT_COMMAND_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_DRAW_INDIRECT_BIT);
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&sets[0],0,NULL);
        VkDeviceSize offset=(t.selected?6u:2u)*4u;
        vkCmdDispatchIndirect(cb,args.buffer,offset);
        for(unsigned b=1;b<=2;b++)barrier(cb,buffers[b].buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        barrier(cb,args.buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
        REQUIRE(finish_cb(d,q,cp,cb)==0);
        REQUIRE(sync_host(d,&args,1)==0);
        for(unsigned i=0;i<ARG_WORDS;i++)REQUIRE(a[i]==expected_args[i]);
        unsigned changed=0;
        for(unsigned b=0;b<4;b++){
            REQUIRE(sync_host(d,&buffers[b],1)==0);
            const uint32_t *v=buffers[b].mapped;
            for(unsigned i=0;i<WORDS;i++){REQUIRE(v[i]==expected[b][i]);changed+=v[i]!=initial[b][i];}
        }
        REQUIRE(changed==count);total+=changed;zero+=groups==0;
        printf("MID_CASE id=%u kernel=%u x0=%u x1=%u selected=%u offset=%u groups=%u changed=%u\n",c,t.kernel,t.x0,t.x1,t.selected,(unsigned)offset,groups,changed);
        for(unsigned b=0;b<4;b++)dump(c,b,buffers[b].mapped,WORDS);
        dump(c,4,a,ARG_WORDS);
    }
    REQUIRE(total==59&&zero==2);
    printf("MID_PASS cases=7 generator_dispatches=7 indirect_dispatches=7 submissions=7 compute_indirect_barriers=7 descriptor_writes=4 changed=59 measured_words=644 guard_words=238 zero_dispatches=2\n");
    vkDestroyCommandPool(d,cp,NULL);
    vkDestroyPipeline(d,gen_pipe,NULL);vkDestroyShaderModule(d,gen_mod,NULL);
    for(unsigned k=0;k<2;k++)vkDestroyPipeline(d,pipes[k],NULL);
    vkDestroyShaderModule(d,mod,NULL);vkDestroyDescriptorPool(d,pool,NULL);
    vkDestroyPipelineLayout(d,gen_layout,NULL);vkDestroyDescriptorSetLayout(d,gen_ds,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    free_buffer(d,&args);for(unsigned k=0;k<4;k++)free_buffer(d,&buffers[k]);
    vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);return 0;
}
