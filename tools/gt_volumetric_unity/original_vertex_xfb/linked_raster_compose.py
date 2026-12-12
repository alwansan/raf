"""Combine the validated raster/texture runner with both actual stage ABIs.
Private header maps three complete dynamic UBOs and two separate image/sampler pairs.
"""
from pathlib import Path
from tools.gt_volumetric_unity.audit import need
from tools.gt_volumetric_unity.original_vertex_xfb.fragment_raster_compose import compose as fragment_compose

def compose(source,out):
    out=Path(out);fragment_compose(source,out);text=out.read_text()
    def replace(a,b):
        nonlocal text
        need(text.count(a)==1,"linked_raster_anchor")
        text=text.replace(a,b)
    def splice(a,b,c):
        nonlocal text
        i=text.index(a);j=text.index(b,i);text=text[:i]+c+text[j:]
    replace("N=56,R=3,GUARD=32","N=56,R=3,VB=32,GUARD=32")
    replace('need(arm=="normal"||arm=="swapped","image_arm");bool swap=arm=="swapped";',
            'need(arm=="positive_normal"||arm=="negative_normal"||arm=="positive_swapped"||arm=="negative_swapped","linked_arm");bool swap=arm.find("swapped")!=std::string::npos;bool negative=arm.find("negative")==0;')
    replace('auto code=read(root+"/capture.spv"),ub=read(root+"/uniform.bin",N*UB_SIZE);',
            'auto code=read(root+"/capture.spv"),vb=read(root+"/vertex.bin",N*R*VB);\n    std::array<std::vector<uint8_t>,3> ubs={read(root+"/uniform0.bin",N*UB_SIZE[0]),read(root+"/uniform1.bin",N*UB_SIZE[1]),read(root+"/uniform2.bin",N*UB_SIZE[2])};')
    splice("    std::array<Slot,5> slots=", "    VkFormatProperties tf",r'''    std::array<Slot,7> slots={UBO[0],UBO[1],UBO[2],IMAGE[0],IMAGE[1],SAMPLER[0],SAMPLER[1]};
    uint32_t setCount=0;for(auto s:slots){need(s.set<8&&s.binding<4096,"descriptor_bound");setCount=std::max(setCount,s.set+1);}
    for(size_t i=0;i<slots.size();i++)for(size_t j=0;j<i;j++)need(slots[i].set!=slots[j].set||slots[i].binding!=slots[j].binding,"descriptor_collision");
    need(setCount<=prop.limits.maxBoundDescriptorSets&&prop.limits.maxDescriptorSetUniformBuffersDynamic>=3&&prop.limits.maxPerStageDescriptorUniformBuffers>=2&&prop.limits.maxDescriptorSetUniformBuffers>=3&&prop.limits.maxPerStageDescriptorSampledImages>=2&&prop.limits.maxPerStageDescriptorSamplers>=2,"descriptor_limits");
    need(prop.limits.maxVertexInputAttributes>std::max(LOC[0],LOC[1])&&prop.limits.maxVertexInputBindingStride>=VB&&prop.limits.maxVertexInputAttributeOffset>=16,"vertex_limits");
    VkDeviceSize alignment=std::max<VkDeviceSize>(1,prop.limits.minUniformBufferOffsetAlignment);
    std::array<VkDeviceSize,3> strides{};
    for(uint32_t j=0;j<3;j++){
        need(UB_SIZE[j]>0&&UB_SIZE[j]<=prop.limits.maxUniformBufferRange,"uniform_range");
        // Deliberately different strides, even if block sizes happen to match.
        strides[j]=(UB_SIZE[j]+alignment-1)/alignment*alignment+alignment*(j+1);
    }
    if(strides[1]<=strides[0])strides[1]=strides[0]+alignment;
    if(strides[2]<=strides[1])strides[2]=strides[1]+alignment;
    for(auto s:strides)need(s*N<=UINT32_MAX,"uniform_stride");
    std::array<uint32_t,3> order={0,1,2};
    std::sort(order.begin(),order.end(),[&](uint32_t a,uint32_t b){return slots[a].set<slots[b].set||(slots[a].set==slots[b].set&&slots[a].binding<slots[b].binding);});
    {
    Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),uniform0(dev,phys,strides[0]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),uniform1(dev,phys,strides[1]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),uniform2(dev,phys,strides[2]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFER_DST_BIT);
    std::memcpy(vertex.map,vb.data(),vb.size());
    std::array<Buffer*,3> uniforms={&uniform0,&uniform1,&uniform2};
    for(uint32_t j=0;j<3;j++){
        std::memset(uniforms[j]->map,0x5a,strides[j]*N);
        for(uint32_t i=0;i<N;i++)std::memcpy(static_cast<uint8_t*>(uniforms[j]->map)+strides[j]*i,ubs[j].data()+UB_SIZE[j]*i,UB_SIZE[j]);
    }
    std::memset(output.map,0xa5,CAPTURE+2*GUARD);
''')
    replace("std::array<VkDescriptorType,5> kinds={VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLER};",
            "std::array<VkDescriptorType,7> kinds={VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLER};")
    replace("bindings.push_back({slots[i].binding,kinds[i],1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr});",
            "bindings.push_back({slots[i].binding,kinds[i],1,i<2?VK_SHADER_STAGE_VERTEX_BIT:VK_SHADER_STAGE_FRAGMENT_BIT,nullptr});")
    replace("{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}}",
            "{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,3},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}}")
    replace("VkDescriptorBufferInfo bi{uniform.b,0,UB_SIZE};",
            "VkDescriptorBufferInfo bi[3]{};for(uint32_t i=0;i<3;i++)bi[i]={uniforms[i]->b,0,UB_SIZE[i]};")
    replace("VkWriteDescriptorSet wr[5]{};","VkWriteDescriptorSet wr[7]{};")
    replace("for(uint32_t i=0;i<5;i++){wr[i].sType","for(uint32_t i=0;i<7;i++){wr[i].sType")
    replace("if(i)wr[i].pImageInfo=&ii[i-1];else wr[i].pBufferInfo=&bi;","if(i>=3)wr[i].pImageInfo=&ii[i-3];else wr[i].pBufferInfo=&bi[i];")
    replace("vkUpdateDescriptorSets(dev,5,wr,0,nullptr);","vkUpdateDescriptorSets(dev,7,wr,0,nullptr);")
    replace('stages[0].pName="main";','stages[0].pName=VERTEX_ENTRY;')
    replace("    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};\n",
            "    VkVertexInputBindingDescription vbdesc{0,VB,VK_VERTEX_INPUT_RATE_VERTEX};\n    VkVertexInputAttributeDescription attrs[2]={{LOC[0],0,VK_FORMAT_R32G32B32A32_SFLOAT,0},{LOC[1],0,VK_FORMAT_R32G32B32A32_SFLOAT,16}};\n    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};vi.vertexBindingDescriptionCount=1;vi.pVertexBindingDescriptions=&vbdesc;vi.vertexAttributeDescriptionCount=2;vi.pVertexAttributeDescriptions=attrs;\n")
    replace("    for(uint32_t i=0;i<N;i++){\n        uint32_t x=(i%8)*TILE", "    VkDeviceSize zero=0;vkCmdBindVertexBuffers(cmd,0,1,&vertex.b,&zero);\n    for(uint32_t i=0;i<N;i++){\n        uint32_t x=(i%8)*TILE")
    replace("VkViewport tile{float(x),float(y),float(TILE),float(TILE),0,1};","VkViewport tile{float(x),float(y+(negative?TILE:0)),float(TILE),negative?-float(TILE):float(TILE),0,1};")
    replace("uint32_t dyn=static_cast<uint32_t>(i*stride);\n        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),1,&dyn);\n        vkCmdDraw(cmd,3,1,0,0);",
            "uint32_t dyn[3]{};for(uint32_t j=0;j<3;j++)dyn[j]=static_cast<uint32_t>(i*strides[order[j]]);\n        vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),3,dyn);\n        vkCmdDraw(cmd,R,1,i*R,0);")
    out.write_text(text)
