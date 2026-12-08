"""Pinned authored framebuffer extension: direct VkSampler options, non-affine basis."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("sampler_basis_anchor")
    s=s.replace(a,b,1)
once("VkCommandPool pool{};VkPipelineLayout layout{};VkShaderModule vs{},fs{};","VkCommandPool pool{};VkPipelineLayout layout{};VkDescriptorSetLayout dsl{};VkShaderModule vs{},fs{};")
once("        VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;","        VkPhysicalDeviceFeatures supported{};vkGetPhysicalDeviceFeatures(gpu,&supported);need(supported.samplerAnisotropy&&pr.limits.maxSamplerAnisotropy>=16.0f,\"anisotropy_capability\");\n        VkPhysicalDeviceFeatures enabled{};enabled.samplerAnisotropy=VK_TRUE;\n        VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;dc.pEnabledFeatures=&enabled;\n        std::cout<<\"GT_SH_SAMPLER_BASIS_DRIVER_VERSION=\"<<pr.driverVersion<<\"\\n\";")
once("        VkPushConstantRange range{VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color)};\n        VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.pushConstantRangeCount=1;lc.pPushConstantRanges=&range;","        constexpr VkShaderStageFlags both=VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT;\n        VkDescriptorSetLayoutBinding b{0,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,both,nullptr};\n        VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=1;sl.pBindings=&b;ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&dsl),\"sample_layout\");\n        VkPushConstantRange range{both,0,sizeof(Color)};\n        VkPipelineLayoutCreateInfo lc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};lc.pushConstantRangeCount=1;lc.pPushConstantRanges=&range;lc.setLayoutCount=1;lc.pSetLayouts=&dsl;")
once("if(layout)vkDestroyPipelineLayout(dev,layout,nullptr);if(pool)","if(layout)vkDestroyPipelineLayout(dev,layout,nullptr);if(dsl)vkDestroyDescriptorSetLayout(dev,dsl,nullptr);if(pool)")
once('std::cout<<"GT_SH_ATTACHMENT_CPU_VULKAN=true\\n";','std::cout<<"GT_SH_SAMPLER_BASIS_CPU_VULKAN=true\\n";')
once("void run(Context& c,int id,const std::string& dir,uint32_t slot0,uint32_t slot1,Color input,bool draw){",r'''struct Sample {
    Context& c;VkImage image{};VkDeviceMemory memory{};VkImageView view{};VkSampler sampler{};
    VkBuffer staging{};VkDeviceMemory stagingMem{};VkDescriptorPool pool{};VkDescriptorSet set{};
    explicit Sample(Context& x,uint32_t format,uint32_t mode):c(x){
        need(format<2&&mode<8,"sample_case");
        VkFormat f=format?VK_FORMAT_R8G8B8A8_UNORM:VK_FORMAT_R32G32B32A32_SFLOAT;
        VkFormatProperties p{};vkGetPhysicalDeviceFormatProperties(c.gpu,f,&p);
        auto required=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        need((p.optimalTilingFeatures&required)==required,"sampled_linear_format");
        VkImageCreateInfo i{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};i.imageType=VK_IMAGE_TYPE_2D;i.format=f;i.extent={2,2,1};i.mipLevels=1;i.arrayLayers=1;i.samples=VK_SAMPLE_COUNT_1_BIT;i.tiling=VK_IMAGE_TILING_OPTIMAL;i.usage=VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;i.sharingMode=VK_SHARING_MODE_EXCLUSIVE;i.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
        ck(vkCreateImage(c.dev,&i,nullptr,&image),"sample_image");VkMemoryRequirements mr{};vkGetImageMemoryRequirements(c.dev,image,&mr);memory=c.alloc(mr,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);ck(vkBindImageMemory(c.dev,image,memory,0),"sample_memory");
        VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=image;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=f;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};ck(vkCreateImageView(c.dev,&vi,nullptr,&view),"sample_view");
        VkDeviceSize bytes=format?16:64;VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=bytes;bi.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        ck(vkCreateBuffer(c.dev,&bi,nullptr,&staging),"basis_staging");vkGetBufferMemoryRequirements(c.dev,staging,&mr);stagingMem=c.alloc(mr,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);ck(vkBindBufferMemory(c.dev,staging,stagingMem,0),"basis_bind");
        void* data=nullptr;ck(vkMapMemory(c.dev,stagingMem,0,bytes,0,&data),"basis_map");
        if(format){std::array<uint8_t,16> basis{};for(size_t j=0;j<4;j++)basis[5*j]=255;std::memcpy(data,basis.data(),16);}
        else{std::array<float,16> basis{};for(size_t j=0;j<4;j++)basis[5*j]=1;std::memcpy(data,basis.data(),64);}
        vkUnmapMemory(c.dev,stagingMem);
        VkSamplerCreateInfo sc{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
        sc.magFilter=sc.minFilter=(mode==0||mode==7)?VK_FILTER_NEAREST:VK_FILTER_LINEAR;
        sc.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;
        sc.addressModeU=sc.addressModeV=sc.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
        sc.anisotropyEnable=(mode>=2&&mode<=6)?VK_TRUE:VK_FALSE;
        sc.maxAnisotropy=sc.anisotropyEnable?float(1u<<(mode-2)):1.0f;
        sc.minLod=0;sc.maxLod=0;sc.borderColor=VK_BORDER_COLOR_FLOAT_TRANSPARENT_BLACK;
        ck(vkCreateSampler(c.dev,&sc,nullptr,&sampler),"explicit_sampler");
        VkDescriptorPoolSize size{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1};
        VkDescriptorPoolCreateInfo dp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dp.maxSets=1;dp.poolSizeCount=1;dp.pPoolSizes=&size;ck(vkCreateDescriptorPool(c.dev,&dp,nullptr,&pool),"sample_pool");
        VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ai.descriptorPool=pool;ai.descriptorSetCount=1;ai.pSetLayouts=&c.dsl;ck(vkAllocateDescriptorSets(c.dev,&ai,&set),"sample_set");
        VkDescriptorImageInfo di{sampler,view,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w.dstSet=set;w.descriptorCount=1;w.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;w.pImageInfo=&di;vkUpdateDescriptorSets(c.dev,1,&w,0,nullptr);
    }
    void upload(VkCommandBuffer cmd){
        transition(cmd,image,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,VK_ACCESS_TRANSFER_WRITE_BIT);
        VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={2,2,1};
        vkCmdCopyBufferToImage(cmd,staging,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
        transition(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_VERTEX_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT);
    }
    ~Sample(){vkDestroyDescriptorPool(c.dev,pool,nullptr);vkDestroySampler(c.dev,sampler,nullptr);vkDestroyImageView(c.dev,view,nullptr);vkDestroyImage(c.dev,image,nullptr);vkFreeMemory(c.dev,memory,nullptr);vkDestroyBuffer(c.dev,staging,nullptr);vkFreeMemory(c.dev,stagingMem,nullptr);}
};
constexpr std::array<std::array<float,2>,13> Grid={{{.25f,.25f},{.375f,.375f},{.625f,.625f},{.75f,.75f},{.375f,.625f},{.625f,.375f},{.25f,.75f},{.75f,.25f},{.5f,.5f},{.125f,.875f},{.3125f,.6875f},{.5f,.25f},{.75f,.5f}}};
void run(Context& c,int id,const std::string& dir,uint32_t format,uint32_t mode,const std::array<float,2>& uv){
    const uint32_t slot0=0,slot1=1;Color input={uv[0],uv[1],mode==7?1.0f:0.0f,0.0f};const bool draw=true;
    Sample sample(c,format,mode);''')
once("    VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};VkClearColorValue clear{};","    sample.upload(cmd);\n    VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};VkClearColorValue clear{};")
once('vkCmdPushConstants(cmd,c.layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color),input.data());','vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,c.layout,0,1,&sample.set,0,nullptr);vkCmdPushConstants(cmd,c.layout,VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,0,sizeof(Color),input.data());')
once('        run(c,0,d,0,1,Base,false);run(c,1,d,0,1,Base,true);\n        for(int lane=0;lane<4;lane++){Color v=Base;v[lane]+=0.0625f;run(c,2+lane,d,0,1,v,true);}\n        run(c,6,d,0,1,Base,true);run(c,7,d,1,0,Base,true);\n        run(c,8,d,0,VK_ATTACHMENT_UNUSED,Base,true);run(c,9,d,VK_ATTACHMENT_UNUSED,1,Base,true);','') if False else None
once('        run(c,0,d,0,1,Base,false);run(c,1,d,0,1,Base,true);\n        for(int lane=0;lane<4;lane++){Color v=Base;v[lane]+=0.0625f;run(c,2+lane,d,0,1,v,true);}\n        run(c,6,d,0,1,Base,true);run(c,7,d,1,0,Base,true);\n        run(c,8,d,VK_ATTACHMENT_UNUSED,1,Base,true);run(c,9,d,0,VK_ATTACHMENT_UNUSED,Base,true);\n        std::cout<<"GT_SH_ATTACHMENT_CASES_COMPLETED=10\\n";return 0;',r'''        int id=0;for(uint32_t format=0;format<2;format++)for(uint32_t mode=0;mode<8;mode++)for(auto uv:Grid)run(c,id++,d,format,mode,uv);
        need(id==208,"sample_population");std::cout<<"GT_SH_SAMPLER_BASIS_CASES_COMPLETED=208\n";return 0;''')
Path(sys.argv[2]).write_text(s)
