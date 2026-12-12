"""Reuse the verified raster runner's Vulkan lifetime/readback, replacing its
vertex ABI with a private fragment ABI and authored full-screen vertex.
All textures and uniforms are synthetic; no binary rewrite."""
from pathlib import Path
from tools.gt_volumetric_unity.audit import need
from tools.gt_volumetric_unity.original_vertex_xfb.raster_compose import compose as vertex_compose

def compose(source,out):
    out=Path(out)
    vertex_compose(source,out)
    text=out.read_text()
    def replace(a,b):
        nonlocal text
        need(text.count(a)==1,"fraster_runner_anchor")
        text=text.replace(a,b)
    def splice(a,b,insert):
        nonlocal text
        i=text.index(a);j=text.index(b,i)
        text=text[:i]+insert+text[j:]
    replace("constexpr uint32_t N=56,R=3,VB=32,GUARD=24,TILE=32,W=256,H=224;\nconstexpr VkDeviceSize CAPTURE=VkDeviceSize(W)*H*4;",
            "constexpr uint32_t N=56,R=3,GUARD=32,TILE=16,W=128,H=112;\nconstexpr VkDeviceSize CAPTURE=VkDeviceSize(W)*H*16;")
    replace('need(argc==3,"usage: probe fixture-directory sign");\n    std::string root=argv[1],sign=argv[2];need(sign=="positive"||sign=="negative","viewport_sign");bool negative=sign=="negative";',
            'need(argc==3,"usage: probe fixture-directory arm");\n    std::string root=argv[1],arm=argv[2];need(arm=="normal"||arm=="swapped","image_arm");bool swap=arm=="swapped";')
    splice('    auto vb=read(root+"/vertex.bin"', '    need(code.size()%4==0',r'''    auto code=read(root+"/capture.spv"),ub=read(root+"/uniform.bin",N*UB_SIZE);
''')
    text=text.replace("VK_FORMAT_R8G8B8A8_UNORM","VK_FORMAT_R32G32B32A32_SFLOAT")
    splice("    need(UBO[0].set", "    VkShaderModuleCreateInfo sm",r'''    std::array<Slot,5> slots={UBO,IMAGE[0],IMAGE[1],SAMPLER[0],SAMPLER[1]};
    uint32_t setCount=0;for(auto s:slots){need(s.set<8&&s.binding<4096,"descriptor_bound");setCount=std::max(setCount,s.set+1);}
    for(size_t i=0;i<slots.size();i++)for(size_t j=0;j<i;j++)need(slots[i].set!=slots[j].set||slots[i].binding!=slots[j].binding,"descriptor_collision");
    need(setCount<=prop.limits.maxBoundDescriptorSets&&prop.limits.maxDescriptorSetUniformBuffersDynamic>=1&&prop.limits.maxPerStageDescriptorSampledImages>=2&&prop.limits.maxPerStageDescriptorSamplers>=2,"descriptor_limits");
    VkDeviceSize alignment=std::max<VkDeviceSize>(1,prop.limits.minUniformBufferOffsetAlignment);
    VkDeviceSize stride=(UB_SIZE+alignment-1)/alignment*alignment;
    need(stride*N<=UINT32_MAX&&UB_SIZE<=prop.limits.maxUniformBufferRange,"uniform_limits");
    {
    Buffer uniform(dev,phys,stride*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFER_DST_BIT);
    std::memset(uniform.map,0x5a,stride*N);
    for(uint32_t i=0;i<N;i++)std::memcpy(static_cast<uint8_t*>(uniform.map)+stride*i,ub.data()+UB_SIZE*i,UB_SIZE);
    std::memset(output.map,0xa5,CAPTURE+2*GUARD);
    VkFormatProperties tf{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R32G32B32A32_SFLOAT,&tf);
    need((tf.linearTilingFeatures&(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT))==(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT),"sample_format");
    struct Texture {VkImage image{};VkImageView view{};VkDeviceMemory mem{};VkSampler sampler{};};
    std::array<Texture,2> tex{};
    VkPhysicalDeviceMemoryProperties memProps{};vkGetPhysicalDeviceMemoryProperties(phys,&memProps);
    for(uint32_t t=0;t<2;t++){
        VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=VK_FORMAT_R32G32B32A32_SFLOAT;im.extent={8,8,1};im.mipLevels=1;im.arrayLayers=1;im.samples=VK_SAMPLE_COUNT_1_BIT;im.tiling=VK_IMAGE_TILING_LINEAR;im.usage=VK_IMAGE_USAGE_SAMPLED_BIT;im.sharingMode=VK_SHARING_MODE_EXCLUSIVE;im.initialLayout=VK_IMAGE_LAYOUT_PREINITIALIZED;
        ck(vkCreateImage(dev,&im,nullptr,&tex[t].image),"sample_image");
        VkMemoryRequirements mr{};vkGetImageMemoryRequirements(dev,tex[t].image,&mr);
        uint32_t mt=memProps.memoryTypeCount;VkMemoryPropertyFlags want=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        for(uint32_t i=0;i<memProps.memoryTypeCount;i++)if((mr.memoryTypeBits&(1u<<i))&&(memProps.memoryTypes[i].propertyFlags&want)==want){mt=i;break;}
        need(mt<memProps.memoryTypeCount,"sample_memory");
        VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;
        ck(vkAllocateMemory(dev,&ma,nullptr,&tex[t].mem),"sample_allocate");ck(vkBindImageMemory(dev,tex[t].image,tex[t].mem,0),"sample_bind");
        VkImageSubresource sr{VK_IMAGE_ASPECT_COLOR_BIT,0,0};VkSubresourceLayout sl{};vkGetImageSubresourceLayout(dev,tex[t].image,&sr,&sl);
        need(sl.rowPitch>=128&&sl.offset+7*sl.rowPitch+128<=mr.size,"sample_layout");
        void* p{};ck(vkMapMemory(dev,tex[t].mem,0,mr.size,0,&p),"sample_map");
        for(uint32_t y=0;y<8;y++)for(uint32_t x=0;x<8;x++){
            float rgba[4];for(uint32_t c=0;c<4;c++)rgba[c]=float(1+((x*(3+t)+y*(5+2*t)+c*7+t*11)%29))/32.f;
            std::memcpy(static_cast<uint8_t*>(p)+sl.offset+y*sl.rowPitch+x*16,rgba,16);
        }
        vkUnmapMemory(dev,tex[t].mem);
        VkImageViewCreateInfo iv{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};iv.image=tex[t].image;iv.viewType=VK_IMAGE_VIEW_TYPE_2D;iv.format=im.format;iv.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        ck(vkCreateImageView(dev,&iv,nullptr,&tex[t].view),"sample_view");
        VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=si.minFilter=t?VK_FILTER_LINEAR:VK_FILTER_NEAREST;
        si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=t?VK_SAMPLER_ADDRESS_MODE_REPEAT:VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxLod=0;
        ck(vkCreateSampler(dev,&si,nullptr,&tex[t].sampler),"sampler");
    }
    std::array<VkDescriptorType,5> kinds={VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLER};
    std::vector<VkDescriptorSetLayout> setLayouts(setCount);
    for(uint32_t s=0;s<setCount;s++){
        std::vector<VkDescriptorSetLayoutBinding> bindings;
        for(uint32_t i=0;i<slots.size();i++)if(slots[i].set==s)bindings.push_back({slots[i].binding,kinds[i],1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr});
        VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=bindings.size();sl.pBindings=bindings.data();
        ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&setLayouts[s]),"set_layout");
    }
    VkDescriptorPoolSize ps[3]={{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}};
    VkDescriptorPoolCreateInfo dp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dp.maxSets=setCount;dp.poolSizeCount=3;dp.pPoolSizes=ps;
    VkDescriptorPool descPool{};ck(vkCreateDescriptorPool(dev,&dp,nullptr,&descPool),"descriptor_pool");
    std::vector<VkDescriptorSet> sets(setCount);
    VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=descPool;da.descriptorSetCount=setCount;da.pSetLayouts=setLayouts.data();ck(vkAllocateDescriptorSets(dev,&da,sets.data()),"descriptor_sets");
    VkDescriptorBufferInfo bi{uniform.b,0,UB_SIZE};
    VkDescriptorImageInfo ii[4]{};
    for(uint32_t t=0;t<2;t++){ii[t].imageView=tex[swap?1-t:t].view;ii[t].imageLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;ii[2+t].sampler=tex[t].sampler;}
    VkWriteDescriptorSet wr[5]{};
    for(uint32_t i=0;i<5;i++){wr[i].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;wr[i].dstSet=sets[slots[i].set];wr[i].dstBinding=slots[i].binding;wr[i].descriptorCount=1;wr[i].descriptorType=kinds[i];if(i)wr[i].pImageInfo=&ii[i-1];else wr[i].pBufferInfo=&bi;}
    vkUpdateDescriptorSets(dev,5,wr,0,nullptr);
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=setCount;pli.pSetLayouts=setLayouts.data();VkPipelineLayout layout{};ck(vkCreatePipelineLayout(dev,&pli,nullptr,&layout),"pipeline_layout");
''')
    replace('auto frag=read(root+"/fragment.spv");','auto frag=read(root+"/vertex.spv");')
    replace('stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=mod;stages[0].pName=ENTRY;\n    stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=fragment;stages[1].pName="main";',
            'stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=fragment;stages[0].pName="main";\n    stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=mod;stages[1].pName=ENTRY;')
    splice("    VkVertexInputBindingDescription vbdesc","    VkPipelineInputAssemblyStateCreateInfo ia",
            "    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};\n")
    replace("    VkClearValue clear{};","    VkImageMemoryBarrier tb[2]{};\n    for(uint32_t t=0;t<2;t++){tb[t].sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;tb[t].srcAccessMask=VK_ACCESS_HOST_WRITE_BIT;tb[t].dstAccessMask=VK_ACCESS_SHADER_READ_BIT;tb[t].oldLayout=VK_IMAGE_LAYOUT_PREINITIALIZED;tb[t].newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;tb[t].srcQueueFamilyIndex=tb[t].dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;tb[t].image=tex[t].image;tb[t].subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};}\n    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,0,0,nullptr,0,nullptr,2,tb);\n    VkClearValue clear{};for(float& v:clear.color.float32)v=-1234567.f;")
    replace("    VkDeviceSize zero=0;vkCmdBindVertexBuffers(cmd,0,1,&vertex.b,&zero);\n","")
    replace("VkViewport tile{float(x),float(y+(negative?TILE:0)),float(TILE),negative?-float(TILE):float(TILE),0,1};","VkViewport tile{float(x),float(y),float(TILE),float(TILE),0,1};")
    replace("uint32_t dyn[2]={static_cast<uint32_t>(i*stride0),static_cast<uint32_t>(i*stride1)};\n        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),2,dyn);\n        vkCmdDraw(cmd,R,1,i*R,0);",
            "uint32_t dyn=static_cast<uint32_t>(i*stride);\n        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),1,&dyn);\n        vkCmdDraw(cmd,3,1,0,0);")
    replace("for(auto l:setLayouts)vkDestroyDescriptorSetLayout(dev,l,nullptr);","for(auto l:setLayouts)vkDestroyDescriptorSetLayout(dev,l,nullptr);\n    for(auto t:tex){vkDestroySampler(dev,t.sampler,nullptr);vkDestroyImageView(dev,t.view,nullptr);vkDestroyImage(dev,t.image,nullptr);vkFreeMemory(dev,t.mem,nullptr);}")
    need("stride0" not in text and "UBO[0]" not in text and "LOC[" not in text and "vkCmdBindVertexBuffers" not in text and "negative?" not in text,"fraster_old_abi")
    out.write_text(text)
