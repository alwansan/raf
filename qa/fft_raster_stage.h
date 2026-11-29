/* Actual offscreen graphics consumer of the same GPU-generated FFT image. */
#include "fft_raster_spirv.h"
typedef struct {
    Image out;
    VkRenderPass pass;
    VkFramebuffer framebuffer;
    VkDescriptorSetLayout ds;
    VkDescriptorPool pool;
    VkDescriptorSet set;
    VkShaderModule vertex,fragment;
    VkPipelineLayout layout;
    VkPipeline pipeline;
#ifdef QA_FFT_BLEND
    VkPipeline no_blend;
#endif
} RasterStage;

#define RASTER_FORMAT VK_FORMAT_R32G32B32A32_SFLOAT
#define RASTER_USAGE (VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT)

static int make_raster(VkPhysicalDevice physical,VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,
                       const Image *source,VkSampler sampler,RasterStage *s) {
    VkFormatProperties fp;
    vkGetPhysicalDeviceFormatProperties(physical,RASTER_FORMAT,&fp);
    REQUIRE(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT);
#ifdef QA_FFT_BLEND
    printf("FFT_BLEND_CAP attachment=rgba32f blend=%u\n",
           !!(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BLEND_BIT));
    REQUIRE(fp.optimalTilingFeatures&VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BLEND_BIT);
#endif
    VkImageFormatProperties ip;
    VK(vkGetPhysicalDeviceImageFormatProperties(physical,RASTER_FORMAT,VK_IMAGE_TYPE_2D,
        VK_IMAGE_TILING_OPTIMAL,RASTER_USAGE,0,&ip));
    REQUIRE(ip.maxExtent.width>=4&&ip.maxExtent.height>=4);
    printf("FFT_RASTER_CAP format=rgba32f color_attachment=1\n");
    REQUIRE(make_image_usage(d,mp,RASTER_FORMAT,RASTER_USAGE,&s->out)==0);
    VkAttachmentDescription att={
        .format=RASTER_FORMAT,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&att,.subpassCount=1,.pSubpasses=&sub};
    VK(vkCreateRenderPass(d,&ri,NULL,&s->pass));
    VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=s->pass,
        .attachmentCount=1,.pAttachments=&s->out.view,.width=4,.height=4,.layers=1};
    VK(vkCreateFramebuffer(d,&fi,NULL,&s->framebuffer));
    VkDescriptorSetLayoutBinding binding={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,
        .descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount=1,.pBindings=&binding};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->ds));
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool=s->pool,.descriptorSetCount=1,.pSetLayouts=&s->ds};
    VK(vkAllocateDescriptorSets(d,&da,&s->set));
    VkDescriptorImageInfo info={.sampler=sampler,.imageView=source->view,
        .imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet write={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=s->set,.dstBinding=0,
        .descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&info};
    vkUpdateDescriptorSets(d,1,&write,0,NULL);
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount=1,.pSetLayouts=&s->ds};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(probe_vertex_spv),.pCode=probe_vertex_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&s->vertex));
    mi.codeSize=sizeof(probe_fragment_spv);mi.pCode=probe_fragment_spv;
    VK(vkCreateShaderModule(d,&mi,NULL,&s->fragment));
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,
         .module=s->vertex,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,
         .module=s->fragment,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.width=4,.height=4,.maxDepth=1};
    VkRect2D scissor={.extent={4,4}};
    VkPipelineViewportStateCreateInfo vs={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
        .viewportCount=1,.pViewports=&viewport,.scissorCount=1,.pScissors=&scissor};
    VkPipelineRasterizationStateCreateInfo rs={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
        .polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,
        .frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
        .rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend={.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|
        VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT};
#ifdef QA_FFT_BLEND
    blend.blendEnable=VK_TRUE;
    blend.srcColorBlendFactor=VK_BLEND_FACTOR_SRC_ALPHA;
    blend.dstColorBlendFactor=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
    blend.colorBlendOp=VK_BLEND_OP_ADD;
    blend.srcAlphaBlendFactor=VK_BLEND_FACTOR_ONE;
    blend.dstAlphaBlendFactor=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
    blend.alphaBlendOp=VK_BLEND_OP_ADD;
#endif
    VkPipelineColorBlendStateCreateInfo bs={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&blend};
    VkGraphicsPipelineCreateInfo gp={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,
        .pViewportState=&vs,.pRasterizationState=&rs,.pMultisampleState=&ms,
        .pColorBlendState=&bs,.layout=s->layout,.renderPass=s->pass,.basePipelineIndex=-1};
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->pipeline));
#ifdef QA_FFT_BLEND
    // Identical shader, attachment, sampler and geometry; only blendEnable changes.
    blend.blendEnable=VK_FALSE;
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gp,NULL,&s->no_blend));
#endif
    return 0;
}

static void record_raster(VkCommandBuffer cb,const RasterStage *s,VkImage source,VkBuffer buf,uint32_t frame) {
    int draw=frame<2;
#ifdef QA_FFT_BLEND
    draw=frame!=2;
#endif
    if(draw){
        barrier(cb,source,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
            VK_ACCESS_SHADER_WRITE_BIT|VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_SHADER_READ_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
    }
    barrier(cb,s->out.image,frame?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,
        VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,frame?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT|VK_ACCESS_COLOR_ATTACHMENT_READ_BIT,
        frame?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
#ifdef QA_FFT_BLEND
    VkClearValue clear={.color={.float32={0.125f,0.25f,0.5f,0.5f}}};
#else
    VkClearValue clear={.color={.float32={-123,-123,-123,-123}}};
#endif
    VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
        .renderPass=s->pass,.framebuffer=s->framebuffer,.renderArea={.extent={4,4}},
        .clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(cb,&bi,VK_SUBPASS_CONTENTS_INLINE);
    if(draw){
#ifdef QA_FFT_BLEND
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,frame==3?s->no_blend:s->pipeline);
#else
        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->pipeline);
#endif
        vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,s->layout,0,1,&s->set,0,NULL);
        vkCmdDraw(cb,3,1,0,0);
    }
    vkCmdEndRenderPass(cb);
    barrier(cb,s->out.image,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
        VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
        VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    copy(cb,s->out.image,buf,1280+256*frame);
}

/* The attachment is float32. The source half-float fixture values are exact;
 * use the float32 bilinear reference, not a rounded half-float output. */
static int raster_bad(const unsigned char *p,int mode) {
    int bad=0;
    for(int i=0;i<16;i++){
#ifdef QA_FFT_BLEND
        const float opacity[4]={0,0.25f,0.5f,1};
        const float background[4]={0.125f,0.25f,0.5f,0.5f};
        const float *v=sample_expected[0][mode==1||mode==3][i];
        float a=opacity[i%4];
        float expected[4]={v[0]/256.f+0.5f,v[1]/256.f+0.5f,(float)(i+1)/32.f,a};
        if(mode==2){
            memcpy(expected,background,sizeof(expected));
        }else if(mode!=3){
            for(int k=0;k<3;k++)expected[k]=a*expected[k]+(1-a)*background[k];
            expected[3]=a+(1-a)*background[3];
        }
#else
        float expected[4]={sample_expected[0][mode==1][i][0],
                           sample_expected[0][mode==1][i][1],(float)i,1};
        if(mode==2)for(int k=0;k<4;k++)expected[k]=-123.f;
#endif
        int mismatch=0;
        for(int k=0;k<4;k++){
            float value=scalar(p,4*i+k,0);
            if(!isfinite(value)||value!=expected[k])mismatch=1;
        }
        bad+=mismatch;
    }
    return bad;
}

static void destroy_raster(VkDevice d,RasterStage *s) {
    vkDestroyPipeline(d,s->pipeline,NULL);
#ifdef QA_FFT_BLEND
    vkDestroyPipeline(d,s->no_blend,NULL);
#endif
    vkDestroyShaderModule(d,s->fragment,NULL);vkDestroyShaderModule(d,s->vertex,NULL);
    vkDestroyPipelineLayout(d,s->layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);vkDestroyDescriptorSetLayout(d,s->ds,NULL);
    vkDestroyFramebuffer(d,s->framebuffer,NULL);vkDestroyRenderPass(d,s->pass,NULL);
    vkDestroyImageView(d,s->out.view,NULL);vkDestroyImage(d,s->out.image,NULL);vkFreeMemory(d,s->out.memory,NULL);
}
