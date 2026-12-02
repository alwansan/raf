/* Authored tetrahedral interpolation of degree-2 directional light coefficients. No game assets. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "vk_light_probe_spirv.h"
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

enum { PROBES=4,TERMS=9,COEFFS=36,PIXELS=64,PER=44,WORDS=2820,CASES=9 };
static const char *names[CASES]={"normal","nearest_probe","swapped_probes","drop_quadratic","reverse_normal","term_major_stride","swap_red_blue","unnormalized","restored"};
static const unsigned stable_counts[CASES]={0,32,40,64,64,64,63,64,0};
static const unsigned coef_counts[CASES]={0,32,40,0,0,64,64,64,0};
static const unsigned weight_counts[CASES]={0,32,0,0,0,0,0,64,0};
static const double points[8][3]={{0,0,0},{1,0,0},{0,1,0},{0,0,1},{0.25,0.25,0.25},{0.125,0.25,0.5},{0.5,0.125,0.125},{0.125,0.125,0.125}};
static const double normals[8][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1},{1.0/3,2.0/3,2.0/3},{-2.0/3,2.0/3,-1.0/3}};
static double coefficient(unsigned slot,unsigned k){
    unsigned p=slot/TERMS,t=slot%TERMS;
    if(k==3)return (double)(1u+slot)/8.0;
    if(t==0)return (double)(16u+5u*p+3u*k)/16.0;
    return ((int)((p*11u+t*7u+k*5u)%19u)-9)/32.0;
}
static void reference(int mode,unsigned i,double want[PER]){
    const double *q=points[i/8],*n=normals[i%8];
    double w[4]={1-q[0]-q[1]-q[2],q[0],q[1],q[2]};
    if(mode==1){unsigned best=0;for(unsigned p=1;p<4;p++)if(w[p]>w[best])best=p;for(unsigned p=0;p<4;p++)w[p]=p==best?1:0;}
    if(mode==7)for(unsigned p=0;p<4;p++)w[p]*=2.0;
    double sign=mode==4?-1:1,x=n[0]*sign,y=n[1]*sign,z=n[2]*sign;
    double b[9]={1,x,y,z,x*y,y*z,z*x,x*x-y*y,3*z*z-1};
    memset(want,0,PER*sizeof(double));
    for(unsigned t=0;t<TERMS;t++)for(unsigned k=0;k<4;k++){
        for(unsigned p=0;p<PROBES;p++){
            unsigned probe=mode==2?(p==0?3:p==3?0:p):p;
            unsigned slot=mode==5?t*PROBES+p:probe*TERMS+t;
            want[4*t+k]+=w[p]*coefficient(slot,mode==6&&k<3?2-k:k);
        }
        if(k<3&&(mode!=3||t<4))want[40+k]+=b[t]*want[4*t+k];
    }
    for(unsigned p=0;p<4;p++)want[36+p]=w[p];
    want[43]=1.0;
}
static int sample(VkDevice d,VkQueue q,VkCommandPool cp,VkPipelineLayout layout,VkDescriptorSet set,VkPipeline pipe,Buffer *input,Buffer *out,int mode,uint32_t baseline[PIXELS*PER]){
    uint32_t *v=out->mapped;for(unsigned i=0;i<WORDS;i++)v[i]=0xabcd0000u+i;
    REQUIRE(sync_host(d,out,0)==0);
    VkCommandBuffer cb;REQUIRE(begin_cb(d,cp,&cb)==0);
    barrier(cb,input->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_UNIFORM_READ_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,out->buffer,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    uint32_t push=(uint32_t)mode;vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(push),&push);vkCmdDispatch(cb,8,1,1);
    barrier(cb,out->buffer,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT);
    REQUIRE(finish_cb(d,q,cp,cb)==0);REQUIRE(sync_host(d,out,1)==0);
    unsigned coef_bad=0,weight_bad=0,lit_bad=0,stable=0,detected=0,coef_delta=0,weight_delta=0,guard_bad=0,restored_bad=0;double max_error=0;
    for(unsigned i=0;i<PIXELS;i++){
        double want[PER],base[PER];reference(mode,i,want);reference(0,i,base);
        int cbad=0,wbad=0,lbad=0,sep=0,hit=0,cd=0,wd=0;
        for(unsigned k=0;k<PER;k++){
            float got;memcpy(&got,v+i*PER+k,4);REQUIRE(isfinite(got));
            double e=fabs((double)got-want[k]);max_error=fmax(max_error,e);
            if(k<36){cbad|=e>0.002;if(k%4!=3)cd|=fabs(want[k]-base[k])>0.002;}
            else if(k<40){wbad|=e>0.002;wd|=fabs(want[k]-base[k])>0.002;}
            else{lbad|=e>0.002;sep|=fabs(want[k]-base[k])>0.02;hit|=fabs((double)got-base[k])>0.01;}
        }
        coef_bad+=cbad;weight_bad+=wbad;lit_bad+=lbad;stable+=sep;detected+=sep&&hit;coef_delta+=cd;weight_delta+=wd;
        if(mode==CASES-1)restored_bad+=memcmp(v+i*PER,baseline+i*PER,PER*sizeof(uint32_t))!=0;
    }
    if(mode==0)memcpy(baseline,v,PIXELS*PER*sizeof(uint32_t));
    for(unsigned i=PIXELS*PER;i<WORDS;i++)guard_bad+=v[i]!=0xabcd0000u+i;
    printf("VLP_CASE name=%s pixels=64 coeff_bad=%u weight_bad=%u lit_bad=%u separated=%u detected=%u coeff_delta=%u weight_delta=%u guard_bad=%u restored_bad=%u max_micro=%u\n",names[mode],coef_bad,weight_bad,lit_bad,stable,detected,coef_delta,weight_delta,guard_bad,restored_bad,(unsigned)ceil(max_error*1000000.0));
    REQUIRE(coef_bad==0&&weight_bad==0&&lit_bad==0&&stable==stable_counts[mode]&&detected==stable&&coef_delta==coef_counts[mode]&&weight_delta==weight_counts[mode]&&guard_bad==0&&restored_bad==0&&max_error<=0.002);
    return 0;
}
static int run(VkDevice d,VkQueue q,VkCommandPool cp,const VkPhysicalDeviceMemoryProperties *mp){
    Buffer input={0},out={0};
    REQUIRE(make_buffer(d,mp,COEFFS*4*sizeof(float),VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&input)==0);
    REQUIRE(make_buffer(d,mp,WORDS*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out)==0);
    float authored[COEFFS*4];
    for(unsigned i=0;i<COEFFS;i++)for(unsigned k=0;k<4;k++){double v=coefficient(i,k);authored[4*i+k]=(float)v;REQUIRE((double)authored[4*i+k]==v);}
    memcpy(input.mapped,authored,sizeof(authored));REQUIRE(sync_host(d,&input,0)==0);
    VkDescriptorSetLayoutBinding binds[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=2,.pBindings=binds};
    VkDescriptorSetLayout ds;VK(vkCreateDescriptorSetLayout(d,&di,NULL,&ds));
    VkDescriptorPoolSize sizes[]={{.type=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.descriptorCount=1},{.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool pool;VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&ds};
    VkDescriptorSet set;VK(vkAllocateDescriptorSets(d,&da,&set));
    VkDescriptorBufferInfo bi[]={{.buffer=input.buffer,.range=sizeof(authored)},{.buffer=out.buffer,.range=WORDS*sizeof(uint32_t)}};
    VkWriteDescriptorSet wr[]={
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,.pBufferInfo=&bi[0]},
        {.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&bi[1]}};
    vkUpdateDescriptorSets(d,2,wr,0,NULL);
    VkPushConstantRange pr={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=4};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&ds,.pushConstantRangeCount=1,.pPushConstantRanges=&pr};
    VkPipelineLayout layout;VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkShaderModule mod;VkPipeline pipe;REQUIRE(pipeline(d,layout,hdr_sample,sizeof(hdr_sample),&mod,&pipe)==0);
    printf("VLP_UBO probes=4 terms=9 vec4=36 bytes=%zu std140_stride=16 exact_authored=144\n",sizeof(authored));
    uint32_t baseline[PIXELS*PER]={0};
    for(int mode=0;mode<CASES;mode++)REQUIRE(sample(d,q,cp,layout,set,pipe,&input,&out,mode,baseline)==0);
    REQUIRE(memcmp(input.mapped,authored,sizeof(authored))==0);
    vkDestroyPipeline(d,pipe,NULL);vkDestroyShaderModule(d,mod,NULL);vkDestroyPipelineLayout(d,layout,NULL);vkDestroyDescriptorPool(d,pool,NULL);vkDestroyDescriptorSetLayout(d,ds,NULL);
    free_buffer(d,&input);free_buffer(d,&out);
    puts("VLP_PASS cases=9 positions=576 mixed_coeff_vec4=5184 weight_vec4=576 lighting_vec4=576 restored=64 input_unchanged=1");
    return 0;
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored light probe interpolation",.apiVersion=VK_API_VERSION_1_0};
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
    printf("VLP_BACKEND device=%s api=%u.%u.%u max_invocations=%u\n",props.deviceName,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),props.limits.maxComputeWorkGroupInvocations);
    REQUIRE(props.limits.maxComputeWorkGroupInvocations>=8&&props.limits.maxComputeWorkGroupSize[0]>=8&&props.limits.maxComputeWorkGroupCount[0]>=8&&props.limits.maxUniformBufferRange>=576&&props.limits.maxStorageBufferRange>=WORDS*sizeof(uint32_t));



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
