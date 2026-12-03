/* Authored Android Vulkan WSI fixture. No game assets. */
#define VK_USE_PLATFORM_ANDROID_KHR
#include <vulkan/vulkan.h>
#include <android/native_window_jni.h>
#include <android/log.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include "present_spirv.h"

#define LOG(...) __android_log_print(ANDROID_LOG_INFO,"RaftQaPresent",__VA_ARGS__)
#define CHECK(x) do { VkResult rr=(x); if(rr!=VK_SUCCESS){LOG("VWP_FAIL line=%d result=%d",__LINE__,(int)rr);return 1;} } while(0)
#define NEED(x) do { if(!(x)){LOG("VWP_FAIL line=%d predicate",__LINE__);return 2;} } while(0)
enum {MAX_IMAGES=16, FRAMES=3};
static struct {
    ANativeWindow *window;
    VkInstance instance;
    VkSurfaceKHR surface;
    VkPhysicalDevice physical;
    VkDevice device;
    VkQueue queue;
    VkSwapchainKHR swap;
    VkExtent2D extent;
    VkRenderPass pass;
    VkPipelineLayout layout;
    VkPipeline pipeline;
    VkShaderModule vs,fs;
    VkCommandPool pool;
    uint32_t image_count, family, next;
    VkImage images[MAX_IMAGES];
    VkImageView views[MAX_IMAGES];
    VkFramebuffer fb[MAX_IMAGES];
    VkSemaphore available[FRAMES],done[FRAMES];
    VkFence fences[FRAMES];
    VkCommandBuffer commands[FRAMES];
} s;

static void release_all(void) {
    if(s.device) {
        (void)vkDeviceWaitIdle(s.device);
        for(unsigned i=0;i<FRAMES;i++){
            if(s.fences[i])vkDestroyFence(s.device,s.fences[i],NULL);
            if(s.available[i])vkDestroySemaphore(s.device,s.available[i],NULL);
            if(s.done[i])vkDestroySemaphore(s.device,s.done[i],NULL);
        }
        if(s.pool)vkDestroyCommandPool(s.device,s.pool,NULL);
        if(s.pipeline)vkDestroyPipeline(s.device,s.pipeline,NULL);
        if(s.layout)vkDestroyPipelineLayout(s.device,s.layout,NULL);
        if(s.vs)vkDestroyShaderModule(s.device,s.vs,NULL);
        if(s.fs)vkDestroyShaderModule(s.device,s.fs,NULL);
        for(unsigned i=0;i<MAX_IMAGES;i++){
            if(s.fb[i])vkDestroyFramebuffer(s.device,s.fb[i],NULL);
            if(s.views[i])vkDestroyImageView(s.device,s.views[i],NULL);
        }
        if(s.pass)vkDestroyRenderPass(s.device,s.pass,NULL);
        if(s.swap)vkDestroySwapchainKHR(s.device,s.swap,NULL);
        vkDestroyDevice(s.device,NULL);
    }
    if(s.surface)vkDestroySurfaceKHR(s.instance,s.surface,NULL);
    if(s.instance)vkDestroyInstance(s.instance,NULL);
    if(s.window)ANativeWindow_release(s.window);
    memset(&s,0,sizeof(s));
}
static uint32_t clamp_u(uint32_t x,uint32_t lo,uint32_t hi){return x<lo?lo:x>hi?hi:x;}
static int create(JNIEnv *env,jobject surface) {
    NEED(!s.instance&&!s.window);
    s.window=ANativeWindow_fromSurface(env,surface);NEED(s.window);
    const char *ie[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_KHR_ANDROID_SURFACE_EXTENSION_NAME};
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="RAFT authored WSI",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ii={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app,.enabledExtensionCount=2,.ppEnabledExtensionNames=ie};
    CHECK(vkCreateInstance(&ii,NULL,&s.instance));
    VkAndroidSurfaceCreateInfoKHR si={.sType=VK_STRUCTURE_TYPE_ANDROID_SURFACE_CREATE_INFO_KHR,.window=s.window};
    CHECK(vkCreateAndroidSurfaceKHR(s.instance,&si,NULL,&s.surface));
    uint32_t n=0;CHECK(vkEnumeratePhysicalDevices(s.instance,&n,NULL));NEED(n&&n<=32);
    VkPhysicalDevice pd[32];CHECK(vkEnumeratePhysicalDevices(s.instance,&n,pd));
    s.family=UINT32_MAX;
    for(uint32_t i=0;i<n&&s.family==UINT32_MAX;i++){
        uint32_t qn=0;vkGetPhysicalDeviceQueueFamilyProperties(pd[i],&qn,NULL);NEED(qn<=128);
        VkQueueFamilyProperties qp[128];vkGetPhysicalDeviceQueueFamilyProperties(pd[i],&qn,qp);
        for(uint32_t q=0;q<qn;q++){
            VkBool32 present=VK_FALSE;CHECK(vkGetPhysicalDeviceSurfaceSupportKHR(pd[i],q,s.surface,&present));
            if(present&&qp[q].queueCount&&(qp[q].queueFlags&VK_QUEUE_GRAPHICS_BIT)){s.physical=pd[i];s.family=q;break;}
        }
    }
    NEED(s.physical&&s.family!=UINT32_MAX);
    VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(s.physical,&props);
    LOG("VWP_BACKEND device=%s api=%u.%u.%u graphics_present_family=%u abi=x86_64",props.deviceName,
        VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),VK_VERSION_PATCH(props.apiVersion),s.family);
    const float priority=1.f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=s.family,.queueCount=1,.pQueuePriorities=&priority};
    const char *de[]={VK_KHR_SWAPCHAIN_EXTENSION_NAME};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=1,.ppEnabledExtensionNames=de};
    CHECK(vkCreateDevice(s.physical,&di,NULL,&s.device));vkGetDeviceQueue(s.device,s.family,0,&s.queue);
    VkSurfaceCapabilitiesKHR cap;CHECK(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(s.physical,s.surface,&cap));
    NEED((cap.supportedUsageFlags&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT)!=0);
    uint32_t fn=0;CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(s.physical,s.surface,&fn,NULL));NEED(fn&&fn<=128);
    VkSurfaceFormatKHR formats[128];CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(s.physical,s.surface,&fn,formats));
    VkSurfaceFormatKHR chosen={.format=VK_FORMAT_UNDEFINED};
    if(fn==1&&formats[0].format==VK_FORMAT_UNDEFINED&&formats[0].colorSpace==VK_COLOR_SPACE_SRGB_NONLINEAR_KHR)
        chosen=(VkSurfaceFormatKHR){VK_FORMAT_R8G8B8A8_UNORM,VK_COLOR_SPACE_SRGB_NONLINEAR_KHR};
    for(uint32_t i=0;i<fn&&chosen.format==VK_FORMAT_UNDEFINED;i++){
        VkFormat f=formats[i].format;
        if(formats[i].colorSpace==VK_COLOR_SPACE_SRGB_NONLINEAR_KHR&&
           (f==VK_FORMAT_R8G8B8A8_UNORM||f==VK_FORMAT_B8G8R8A8_UNORM||f==VK_FORMAT_R8G8B8A8_SRGB||f==VK_FORMAT_B8G8R8A8_SRGB))
            chosen=formats[i];
    }
    NEED(chosen.format!=VK_FORMAT_UNDEFINED);
    uint32_t pn=0;CHECK(vkGetPhysicalDeviceSurfacePresentModesKHR(s.physical,s.surface,&pn,NULL));NEED(pn&&pn<=128);
    VkPresentModeKHR modes[128];CHECK(vkGetPhysicalDeviceSurfacePresentModesKHR(s.physical,s.surface,&pn,modes));
    VkBool32 fifo=VK_FALSE;for(uint32_t i=0;i<pn;i++)if(modes[i]==VK_PRESENT_MODE_FIFO_KHR)fifo=VK_TRUE;NEED(fifo);
    s.extent=cap.currentExtent;
    if(s.extent.width==UINT32_MAX){
        int width=ANativeWindow_getWidth(s.window),height=ANativeWindow_getHeight(s.window);NEED(width>0&&height>0);
        s.extent.width=clamp_u((uint32_t)width,cap.minImageExtent.width,cap.maxImageExtent.width);
        s.extent.height=clamp_u((uint32_t)height,cap.minImageExtent.height,cap.maxImageExtent.height);
    }
    NEED(s.extent.width>=64&&s.extent.height>=64&&s.extent.width<=4096&&s.extent.height<=4096);
    uint32_t count=cap.minImageCount+1;
    if(cap.maxImageCount&&count>cap.maxImageCount)count=cap.maxImageCount;
    NEED(count&&count<=MAX_IMAGES);
    VkCompositeAlphaFlagBitsKHR alpha=VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR;
    if(!(cap.supportedCompositeAlpha&alpha)){
        const VkCompositeAlphaFlagBitsKHR alternatives[]={VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR};
        for(unsigned i=0;i<3;i++)if(cap.supportedCompositeAlpha&alternatives[i]){alpha=alternatives[i];break;}
    }
    NEED(cap.supportedCompositeAlpha&alpha);
    VkSwapchainCreateInfoKHR sc={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,.surface=s.surface,.minImageCount=count,
        .imageFormat=chosen.format,.imageColorSpace=chosen.colorSpace,.imageExtent=s.extent,.imageArrayLayers=1,
        .imageUsage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,.imageSharingMode=VK_SHARING_MODE_EXCLUSIVE,.preTransform=cap.currentTransform,
        .compositeAlpha=alpha,.presentMode=VK_PRESENT_MODE_FIFO_KHR,.clipped=VK_TRUE};
    CHECK(vkCreateSwapchainKHR(s.device,&sc,NULL,&s.swap));
    CHECK(vkGetSwapchainImagesKHR(s.device,s.swap,&s.image_count,NULL));NEED(s.image_count&&s.image_count<=MAX_IMAGES);
    CHECK(vkGetSwapchainImagesKHR(s.device,s.swap,&s.image_count,s.images));
    LOG("VWP_SWAPCHAIN width=%u height=%u images=%u format=%d colorspace=%d present=FIFO transform=%u alpha=%u",
        s.extent.width,s.extent.height,s.image_count,(int)chosen.format,(int)chosen.colorSpace,(unsigned)cap.currentTransform,(unsigned)alpha);
    VkAttachmentDescription attachment={.format=chosen.format,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,
        .storeOp=VK_ATTACHMENT_STORE_OP_STORE,.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_PRESENT_SRC_KHR};
    VkAttachmentReference color={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&color};
    VkSubpassDependency dep={.srcSubpass=VK_SUBPASS_EXTERNAL,.dstSubpass=0,.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,
        .dstStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT};
    VkRenderPassCreateInfo rp={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&attachment,.subpassCount=1,.pSubpasses=&sub,.dependencyCount=1,.pDependencies=&dep};
    CHECK(vkCreateRenderPass(s.device,&rp,NULL,&s.pass));
    for(uint32_t i=0;i<s.image_count;i++){
        VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=s.images[i],.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=chosen.format,
            .subresourceRange={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1}};
        CHECK(vkCreateImageView(s.device,&vi,NULL,&s.views[i]));
        VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s.pass,.attachmentCount=1,
            .pAttachments=&s.views[i],.width=s.extent.width,.height=s.extent.height,.layers=1};
        CHECK(vkCreateFramebuffer(s.device,&fi,NULL,&s.fb[i]));
    }
    VkShaderModuleCreateInfo sm={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(present_vert_spv),.pCode=present_vert_spv};
    CHECK(vkCreateShaderModule(s.device,&sm,NULL,&s.vs));sm.codeSize=sizeof(present_frag_spv);sm.pCode=present_frag_spv;
    CHECK(vkCreateShaderModule(s.device,&sm,NULL,&s.fs));
    VkPushConstantRange pc={.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT,.size=8};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.pushConstantRangeCount=1,.pPushConstantRanges=&pc};
    CHECK(vkCreatePipelineLayout(s.device,&li,NULL,&s.layout));
    VkPipelineShaderStageCreateInfo stages[2]={{.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=s.vs,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=s.fs,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vertex={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.width=(float)s.extent.width,.height=(float)s.extent.height,.maxDepth=1.f};
    VkRect2D rect={.extent=s.extent};
    VkPipelineViewportStateCreateInfo vp={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,.viewportCount=1,.pViewports=&viewport,.scissorCount=1,.pScissors=&rect};
    VkPipelineRasterizationStateCreateInfo rast={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,.polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1.f};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState ba={.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT};
    VkPipelineColorBlendStateCreateInfo blend={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,.attachmentCount=1,.pAttachments=&ba};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=stages,.pVertexInputState=&vertex,
        .pInputAssemblyState=&ia,.pViewportState=&vp,.pRasterizationState=&rast,.pMultisampleState=&ms,.pColorBlendState=&blend,.layout=s.layout,.renderPass=s.pass};
    CHECK(vkCreateGraphicsPipelines(s.device,VK_NULL_HANDLE,1,&gp,NULL,&s.pipeline));
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=s.family};
    CHECK(vkCreateCommandPool(s.device,&pi,NULL,&s.pool));
    VkCommandBufferAllocateInfo ci={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=s.pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=FRAMES};
    CHECK(vkAllocateCommandBuffers(s.device,&ci,s.commands));
    VkSemaphoreCreateInfo sem={.sType=VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
    VkFenceCreateInfo fence={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    for(unsigned i=0;i<FRAMES;i++){
        CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.available[i]));CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.done[i]));
        CHECK(vkCreateFence(s.device,&fence,NULL,&s.fences[i]));
    }
    return 0;
}
static int draw(uint32_t frame) {
    NEED(s.swap&&frame==s.next&&frame<FRAMES);
    uint32_t index=UINT32_MAX;
    CHECK(vkAcquireNextImageKHR(s.device,s.swap,UINT64_C(5000000000),s.available[frame],VK_NULL_HANDLE,&index));NEED(index<s.image_count);
    VkCommandBuffer cb=s.commands[frame];
    VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    CHECK(vkBeginCommandBuffer(cb,&bi));
    VkClearValue clear={.color={.float32={0.f,0.f,1.f,1.f}}};
    VkRenderPassBeginInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=s.pass,.framebuffer=s.fb[index],
        .renderArea={.extent=s.extent},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&ri,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s.pipeline);
    uint32_t push[2]={s.extent.width,frame&1u};
    vkCmdPushConstants(cb,s.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,8,push);vkCmdDraw(cb,3,1,0,0);vkCmdEndRenderPass(cb);
    CHECK(vkEndCommandBuffer(cb));
    VkPipelineStageFlags stage=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&s.available[frame],
        .pWaitDstStageMask=&stage,.commandBufferCount=1,.pCommandBuffers=&cb,.signalSemaphoreCount=1,.pSignalSemaphores=&s.done[frame]};
    CHECK(vkQueueSubmit(s.queue,1,&submit,s.fences[frame]));
    VkPresentInfoKHR p={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&s.done[frame],
        .swapchainCount=1,.pSwapchains=&s.swap,.pImageIndices=&index};
    CHECK(vkQueuePresentKHR(s.queue,&p));CHECK(vkWaitForFences(s.device,1,&s.fences[frame],VK_TRUE,UINT64_C(5000000000)));
    s.next++;
    LOG("VWP_FRAME frame=%u image=%u draw=3 present=0 fence=0 phase=%u",frame,index,frame&1u);
    return 0;
}
JNIEXPORT jint JNICALL Java_org_raft_qa_present_PresentProbe_nativeCreate(JNIEnv *e,jclass cls,jobject surface){
    (void)cls;int rc=create(e,surface);if(rc)release_all();return rc;
}
JNIEXPORT jint JNICALL Java_org_raft_qa_present_PresentProbe_nativeFrame(JNIEnv *e,jclass cls,jint frame){
    (void)e;(void)cls;if(frame<0)return 2;return draw((uint32_t)frame);
}
JNIEXPORT void JNICALL Java_org_raft_qa_present_PresentProbe_nativeRelease(JNIEnv *e,jclass cls){
    (void)e;(void)cls;release_all();LOG("VWP_RELEASED");
}
