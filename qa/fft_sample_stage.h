/* Synthetic downstream consumer for the FFT output. */
typedef struct {
    Image out;
    VkSampler sampler;
    VkDescriptorSetLayout ds;
    VkDescriptorPool pool;
    VkDescriptorSet set;
    VkPipelineLayout layout;
    VkShaderModule module;
    VkPipeline pipeline;
} SampleStage;

static int make_sample_stage(VkDevice d,const VkPhysicalDeviceMemoryProperties *mp,
                             VkFormat fmt,const Image *source,int fp16,SampleStage *s) {
    REQUIRE(make_image(d,mp,fmt,&s->out)==0);
    VkSamplerCreateInfo si={.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,
        .magFilter=VK_FILTER_LINEAR,.minFilter=VK_FILTER_LINEAR,
        .mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
        .addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,
        .addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,
        .addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.maxLod=0};
    VK(vkCreateSampler(d,&si,NULL,&s->sampler));
    VkDescriptorSetLayoutBinding b[2]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,
         .stageFlags=VK_SHADER_STAGE_COMPUTE_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1,
         .stageFlags=VK_SHADER_STAGE_COMPUTE_BIT}};
    VkDescriptorSetLayoutCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount=2,.pBindings=b};
    VK(vkCreateDescriptorSetLayout(d,&di,NULL,&s->ds));
    VkDescriptorPoolSize sizes[2]={
        {.type=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1},
        {.type=VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,.descriptorCount=1}};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VK(vkCreateDescriptorPool(d,&pi,NULL,&s->pool));
    VkDescriptorSetAllocateInfo da={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool=s->pool,.descriptorSetCount=1,.pSetLayouts=&s->ds};
    VK(vkAllocateDescriptorSets(d,&da,&s->set));
    VkDescriptorImageInfo infos[2]={
        {.sampler=s->sampler,.imageView=source->view,.imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL},
        {.imageView=s->out.view,.imageLayout=VK_IMAGE_LAYOUT_GENERAL}};
    VkWriteDescriptorSet writes[2]={0};
    for(uint32_t i=0;i<2;i++)writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,
        .dstSet=s->set,.dstBinding=i,.descriptorCount=1,.descriptorType=b[i].descriptorType,.pImageInfo=&infos[i]};
    vkUpdateDescriptorSets(d,2,writes,0,NULL);
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount=1,.pSetLayouts=&s->ds};
    VK(vkCreatePipelineLayout(d,&li,NULL,&s->layout));
    REQUIRE(pipeline(d,s->layout,fp16?sample16:sample32,fp16?sizeof(sample16):sizeof(sample32),
                     &s->module,&s->pipeline)==0);
    return 0;
}

static void record_sample(VkCommandBuffer cb,SampleStage *s,VkImage source,VkBuffer buf,uint32_t i) {
    barrier(cb,source,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
            VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    barrier(cb,s->out.image,i?VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:VK_IMAGE_LAYOUT_UNDEFINED,
            VK_IMAGE_LAYOUT_GENERAL,i?VK_ACCESS_TRANSFER_READ_BIT:0,VK_ACCESS_SHADER_WRITE_BIT,
            i?VK_PIPELINE_STAGE_TRANSFER_BIT:VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,s->layout,0,1,&s->set,0,NULL);
    vkCmdDispatch(cb,2,2,1);
    barrier(cb,s->out.image,VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
            VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
    copy(cb,s->out.image,buf,768+256*i);
}

static int sample_bad(const unsigned char *p,int fp16,int control) {
    int bad=0;
    for(int i=0;i<16;i++){
        int pixel_bad=0;
        for(int k=0;k<2;k++){
            float actual=scalar(p,i*2+k,fp16);
            if(!isfinite(actual)||actual!=sample_expected[fp16][control][i][k])pixel_bad=1;
        }
        bad+=pixel_bad;
    }
    return bad;
}

static void destroy_sample(VkDevice d,SampleStage *s) {
    vkDestroyPipeline(d,s->pipeline,NULL);
    vkDestroyShaderModule(d,s->module,NULL);
    vkDestroyPipelineLayout(d,s->layout,NULL);
    vkDestroyDescriptorPool(d,s->pool,NULL);
    vkDestroyDescriptorSetLayout(d,s->ds,NULL);
    vkDestroySampler(d,s->sampler,NULL);
    vkDestroyImageView(d,s->out.view,NULL);
    vkDestroyImage(d,s->out.image,NULL);
    vkFreeMemory(d,s->out.memory,NULL);
}
