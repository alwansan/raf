/* Minimal authored Vulkan cache export control. No shader modules or pipelines. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define VK(call) do {VkResult r=(call);if(r!=VK_SUCCESS){fprintf(stderr,"%s failed: %d\n",#call,(int)r);return 1;}}while(0)
#define REQUIRE(t) do{if(!(t)){fprintf(stderr,"Failed: %s\n",#t);return 1;}}while(0)
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT empty cache control",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};
    VkInstance instance;VK(vkCreateInstance(&ici,NULL,&instance));
    uint32_t count=0;VK(vkEnumeratePhysicalDevices(instance,&count,NULL));REQUIRE(count>0&&count<=32);
    VkPhysicalDevice devices[32];VK(vkEnumeratePhysicalDevices(instance,&count,devices));
    VkPhysicalDevice physical=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<count&&family==UINT32_MAX;i++){
        uint32_t n=0;vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&n,NULL);REQUIRE(n<=128);
        VkQueueFamilyProperties q[128];vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&n,q);
        for(uint32_t j=0;j<n;j++)if(q[j].queueCount&&(q[j].queueFlags&VK_QUEUE_COMPUTE_BIT)){physical=devices[i];family=j;break;}
    }
    REQUIRE(physical!=VK_NULL_HANDLE&&family!=UINT32_MAX);
    VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(physical,&p);
    printf("DXCEMPTY_DEVICE vendor=%u device=%u uuid=",p.vendorID,p.deviceID);
    for(unsigned i=0;i<VK_UUID_SIZE;i++)printf("%02x",(unsigned)p.pipelineCacheUUID[i]);
    printf(" name=%s\n",p.deviceName);
    float priority=1.0f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VkDevice d;VK(vkCreateDevice(physical,&di,NULL,&d));
    VkPipelineCacheCreateInfo ci={.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};
    VkPipelineCache cache;VK(vkCreatePipelineCache(d,&ci,NULL,&cache));
    size_t n=0;
    printf("DXCEMPTY_SIZE_BEGIN\n");alarm(12);VK(vkGetPipelineCacheData(d,cache,&n,NULL));alarm(0);
    printf("DXCEMPTY_SIZE requested=%zu\n",n);
    REQUIRE(n>=32&&n<=4096);
    for(unsigned t=0;t<2;t++){
        unsigned fill=t?0x5au:0xa5u;uint8_t *raw=malloc(n+16);REQUIRE(raw!=NULL);
        memset(raw,(int)fill,n+16);size_t actual=n;
        printf("DXCEMPTY_BEGIN fill=%02x capacity=%zu\n",fill,n);
        alarm(12);VkResult rc=vkGetPipelineCacheData(d,cache,&actual,raw);alarm(0);
        REQUIRE(actual<=n);
        unsigned guard=0,tail=0;
        for(size_t i=n;i<n+16;i++)guard+=(raw[i]!=fill);
        for(size_t i=actual;i<n;i++)tail+=(raw[i]!=fill);
        printf("DXCEMPTY_SAMPLE fill=%02x result=%d returned=%zu guard=%u after_return=%u bits=",fill,(int)rc,actual,guard,tail);
        for(size_t i=0;i<32;i++)printf("%02x",(unsigned)raw[i]);
        putchar('\n');
        REQUIRE((rc==VK_SUCCESS||rc==VK_INCOMPLETE)&&guard==0);
        free(raw);
    }
    vkDestroyPipelineCache(d,cache,NULL);vkDestroyDevice(d,NULL);vkDestroyInstance(instance,NULL);
    puts("DXCEMPTY_PASS shader_modules=0 pipelines=0 dispatches=0 reloads=0");
    return 0;
}
