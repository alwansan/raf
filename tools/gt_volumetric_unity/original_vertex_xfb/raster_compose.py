"""Adapt the accepted private two-UBO Xfb runner to uninstrumented raster draws.

No source or binary is rewritten. Only the diagnostic runner changes.
"""
from pathlib import Path
from tools.gt_volumetric_unity.audit import need
from tools.gt_volumetric_unity.original_vertex_xfb.compose import compose as dual_compose

def compose(source,out):
    out=Path(out)
    dual_compose(source,out)
    text=out.read_text()
    def replace(a,b):
        nonlocal text
        need(text.count(a)==1,"raster_runner_anchor")
        text=text.replace(a,b)
    replace("constexpr uint32_t N=56,R=3,VB=32,STRIDE=24,GUARD=24;\nconstexpr VkDeviceSize CAPTURE=VkDeviceSize(N)*R*STRIDE;",
            "constexpr uint32_t N=56,R=3,VB=32,GUARD=24,TILE=32,W=256,H=224;\nconstexpr VkDeviceSize CAPTURE=VkDeviceSize(W)*H*4;")
    # Remove transform feedback feature/extension dependency completely.
    a=text.index("    uint32_t exn=0;")
    b=text.index("    VkFormatProperties fmt",a)
    text=text[:a]+text[b:]
    a=text.index("    const char* ext=VK_EXT_TRANSFORM_FEEDBACK_EXTENSION_NAME;")
    b=text.index("    need(UBO[0].set",a)
    text=text[:a]+r'''    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&qi;
    VkDevice dev{};ck(vkCreateDevice(phys,&dci,nullptr,&dev),"device");VkQueue queue{};vkGetDeviceQueue(dev,q,0,&queue);
    VkFormatProperties colorProps{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R8G8B8A8_UNORM,&colorProps);
    need((colorProps.optimalTilingFeatures&(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT))==(VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT),"color_format");
'''+text[b:]
    replace('need(argc==2,"usage: probe fixture-directory");\n    std::string root=argv[1];',
            'need(argc==3,"usage: probe fixture-directory sign");\n    std::string root=argv[1],sign=argv[2];need(sign=="positive"||sign=="negative","viewport_sign");bool negative=sign=="negative";')
    replace("VK_BUFFER_USAGE_TRANSFORM_FEEDBACK_BUFFER_BIT_EXT);","VK_BUFFER_USAGE_TRANSFER_DST_BIT);")
    a=text.index("    VkSubpassDescription sub{};")
    b=text.index("    VkVertexInputBindingDescription vbdesc",a)
    text=text[:a]+r'''    auto frag=read(root+"/fragment.spv");need(frag.size()%4==0,"fragment_size");
    std::vector<uint32_t> fw(frag.size()/4);std::memcpy(fw.data(),frag.data(),frag.size());need(fw[0]==0x07230203,"fragment_magic");
    sm.codeSize=frag.size();sm.pCode=fw.data();VkShaderModule fragment{};ck(vkCreateShaderModule(dev,&sm,nullptr,&fragment),"fragment");
    VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=VK_FORMAT_R8G8B8A8_UNORM;im.extent={W,H,1};im.mipLevels=1;im.arrayLayers=1;im.samples=VK_SAMPLE_COUNT_1_BIT;im.tiling=VK_IMAGE_TILING_OPTIMAL;im.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;im.sharingMode=VK_SHARING_MODE_EXCLUSIVE;im.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
    VkImage image{};ck(vkCreateImage(dev,&im,nullptr,&image),"image");
    VkMemoryRequirements mr{};vkGetImageMemoryRequirements(dev,image,&mr);
    VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(phys,&mp);
    uint32_t mt=mp.memoryTypeCount;for(uint32_t i=0;i<mp.memoryTypeCount;i++)if(mr.memoryTypeBits&(1u<<i)){mt=i;break;}need(mt<mp.memoryTypeCount,"image_memory_type");
    VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;
    VkDeviceMemory memory{};ck(vkAllocateMemory(dev,&ma,nullptr,&memory),"image_memory");ck(vkBindImageMemory(dev,image,memory,0),"image_bind");
    VkImageViewCreateInfo iv{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};iv.image=image;iv.viewType=VK_IMAGE_VIEW_TYPE_2D;iv.format=im.format;iv.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    VkImageView view{};ck(vkCreateImageView(dev,&iv,nullptr,&view),"image_view");
    VkAttachmentDescription at{};at.format=im.format;at.samples=VK_SAMPLE_COUNT_1_BIT;at.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;at.storeOp=VK_ATTACHMENT_STORE_OP_STORE;at.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;at.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;at.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;at.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
    VkAttachmentReference ar{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=1;sub.pColorAttachments=&ar;
    VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
    VkRenderPassCreateInfo rpci{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};rpci.attachmentCount=1;rpci.pAttachments=&at;rpci.subpassCount=1;rpci.pSubpasses=&sub;rpci.dependencyCount=1;rpci.pDependencies=&dep;
    VkRenderPass pass{};ck(vkCreateRenderPass(dev,&rpci,nullptr,&pass),"renderpass");
    VkFramebufferCreateInfo fbci{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};fbci.renderPass=pass;fbci.attachmentCount=1;fbci.pAttachments=&view;fbci.width=W;fbci.height=H;fbci.layers=1;VkFramebuffer fb{};ck(vkCreateFramebuffer(dev,&fbci,nullptr,&fb),"framebuffer");
    VkPipelineShaderStageCreateInfo stages[2]={{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO},{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO}};
    stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=mod;stages[0].pName=ENTRY;
    stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=fragment;stages[1].pName="main";
'''+text[b:]
    replace("rs.rasterizerDiscardEnable=VK_TRUE;rs.polygonMode=VK_POLYGON_MODE_FILL;rs.lineWidth=1;",
            "rs.rasterizerDiscardEnable=VK_FALSE;rs.polygonMode=VK_POLYGON_MODE_FILL;rs.cullMode=VK_CULL_MODE_NONE;rs.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;rs.lineWidth=1;")
    replace("VkViewport vp{0,0,1,1,0,1};VkRect2D sc{{0,0},{1,1}};","VkViewport vp{0,0,float(W),float(H),0,1};VkRect2D sc{{0,0},{W,H}};")
    replace("VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};",
            "VkPipelineColorBlendAttachmentState ba{};ba.colorWriteMask=0xf;\n    VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};blend.attachmentCount=1;blend.pAttachments=&ba;\n    VkDynamicState ds[2]={VK_DYNAMIC_STATE_VIEWPORT,VK_DYNAMIC_STATE_SCISSOR};VkPipelineDynamicStateCreateInfo dynState{VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO};dynState.dynamicStateCount=2;dynState.pDynamicStates=ds;")
    replace("gp.stageCount=1;gp.pStages=&stage;","gp.stageCount=2;gp.pStages=stages;gp.pDynamicState=&dynState;")
    a=text.index("    VkRenderPassBeginInfo rb");b=text.index("    ck(vkEndCommandBuffer",a)
    text=text[:a]+r'''    VkClearValue clear{};
    VkRenderPassBeginInfo rb{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};rb.renderPass=pass;rb.framebuffer=fb;rb.renderArea=sc;rb.clearValueCount=1;rb.pClearValues=&clear;
    vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);
    VkDeviceSize zero=0;vkCmdBindVertexBuffers(cmd,0,1,&vertex.b,&zero);
    for(uint32_t i=0;i<N;i++){
        uint32_t x=(i%8)*TILE,y=(i/8)*TILE;
        VkViewport tile{float(x),float(y+(negative?TILE:0)),float(TILE),negative?-float(TILE):float(TILE),0,1};
        VkRect2D clip{{int32_t(x),int32_t(y)},{TILE,TILE}};
        vkCmdSetViewport(cmd,0,1,&tile);vkCmdSetScissor(cmd,0,1,&clip);
        uint32_t dyn[2]={static_cast<uint32_t>(i*stride0),static_cast<uint32_t>(i*stride1)};
        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),2,dyn);
        vkCmdDraw(cmd,R,1,i*R,0);
    }
    vkCmdEndRenderPass(cmd);
    VkBufferImageCopy copy{};copy.bufferOffset=GUARD;copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={W,H,1};
    vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,output.b,1,&copy);
    VkBufferMemoryBarrier mb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};mb.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;mb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;mb.srcQueueFamilyIndex=mb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;mb.buffer=output.b;mb.offset=0;mb.size=VK_WHOLE_SIZE;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&mb,0,nullptr);
'''+text[b:]
    replace("vkDestroyRenderPass(dev,pass,nullptr);vkDestroyShaderModule(dev,mod,nullptr);",
            "vkDestroyRenderPass(dev,pass,nullptr);vkDestroyImageView(dev,view,nullptr);vkDestroyImage(dev,image,nullptr);vkFreeMemory(dev,memory,nullptr);vkDestroyShaderModule(dev,fragment,nullptr);vkDestroyShaderModule(dev,mod,nullptr);")
    a=text.index('    std::ofstream o(root+"/caps.json");')
    b=text.index(' }catch(',a)
    text=text[:a]+r'''    std::ofstream o(root+"/caps.json");
    o<<"{\"cpu_vulkan\":true,\"raster_readback\":true,\"validation_errors\":"<<errors.load()<<",\"validation_warnings\":"<<warnings.load()<<"}\n";
    need(bool(o),"caps_write");std::cout<<"GT_VERTEX_RASTER_NATIVE_COMPLETE\n";return 0;
'''+text[b:]
    need("vkCmdBeginTransformFeedback" not in text and "VK_BUFFER_USAGE_TRANSFORM_FEEDBACK" not in text,"raster_no_xfb")
    out.write_text(text)
