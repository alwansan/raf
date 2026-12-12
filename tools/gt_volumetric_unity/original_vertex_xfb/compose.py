"""Adapt the exact accepted Xfb runner to two independently bound UBOs.

The private generated header contains only the verified vertex ABI.
No original shader contents or coordinates are published.
"""
from pathlib import Path
from tools.gt_volumetric_unity.audit import need

def compose(source,out):
    text=Path(source).read_text()
    def replace(a,b):
        nonlocal text
        need(text.count(a)==1,"xfb_runner_anchor")
        text=text.replace(a,b)
    replace('#include <iostream>','#include <iostream>\n#include "layout.hpp"')
    replace('constexpr uint32_t N=56,R=3,VB=32,UB=144,STRIDE=24,GUARD=24;',
            'constexpr uint32_t N=56,R=3,VB=32,STRIDE=24,GUARD=24;')
    replace('++errors;std::cerr<<"AUTHORED_VALIDATION "<<d->pMessage<<"\\n";','++errors;(void)d;')
    replace('auto vb=read(root+"/vertex.bin",N*R*VB),ub=read(root+"/uniform.bin",N*UB),code=read(root+"/capture.spv");',
            'auto vb=read(root+"/vertex.bin",N*R*VB),code=read(root+"/capture.spv");\n    std::array<std::vector<uint8_t>,2> ubs={read(root+"/uniform0.bin",N*UBO[0].size),read(root+"/uniform1.bin",N*UBO[1].size)};')
    a=text.index('    VkDeviceSize alignment=')
    b=text.index('    VkShaderModuleCreateInfo sm',a)
    text=text[:a]+r'''    need(UBO[0].set<=UBO[1].set&&(UBO[0].set<UBO[1].set||UBO[0].binding<UBO[1].binding),"descriptor_order");
    uint32_t setCount=UBO[1].set+1;
    need(setCount<=8&&setCount<=prop.limits.maxBoundDescriptorSets&&prop.limits.maxDescriptorSetUniformBuffersDynamic>=2&&prop.limits.maxPerStageDescriptorUniformBuffers>=2,"descriptor_limits");
    need(prop.limits.maxVertexInputAttributes>std::max(LOC[0],LOC[1])&&prop.limits.maxVertexInputBindingStride>=VB&&prop.limits.maxVertexInputAttributeOffset>=16,"vertex_limits");
    VkDeviceSize alignment=std::max<VkDeviceSize>(1,prop.limits.minUniformBufferOffsetAlignment);
    VkDeviceSize stride0=(UBO[0].size+alignment-1)/alignment*alignment;
    VkDeviceSize stride1=(UBO[1].size+alignment-1)/alignment*alignment;
    need(stride0*N<=UINT32_MAX&&stride1*N<=UINT32_MAX&&UBO[0].size<=prop.limits.maxUniformBufferRange&&UBO[1].size<=prop.limits.maxUniformBufferRange,"uniform_limits");
    {
    Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),uniform0(dev,phys,stride0*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),uniform1(dev,phys,stride1*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFORM_FEEDBACK_BUFFER_BIT_EXT);
    std::memcpy(vertex.map,vb.data(),vb.size());
    std::array<Buffer*,2> uniforms={&uniform0,&uniform1};
    std::array<VkDeviceSize,2> strides={stride0,stride1};
    for(uint32_t j=0;j<2;j++){
        std::memset(uniforms[j]->map,0x5a,strides[j]*N);
        for(uint32_t i=0;i<N;i++)std::memcpy(static_cast<uint8_t*>(uniforms[j]->map)+strides[j]*i,ubs[j].data()+UBO[j].size*i,UBO[j].size);
    }
    std::memset(output.map,0xa5,CAPTURE+2*GUARD);
    std::vector<VkDescriptorSetLayout> setLayouts(setCount);
    for(uint32_t s=0;s<setCount;s++){
        std::vector<VkDescriptorSetLayoutBinding> bindings;
        for(uint32_t j=0;j<2;j++)if(UBO[j].set==s)bindings.push_back({UBO[j].binding,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr});
        VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=bindings.size();sl.pBindings=bindings.data();
        ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&setLayouts[s]),"set_layout");
    }
    VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,2};VkDescriptorPoolCreateInfo dp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dp.maxSets=setCount;dp.poolSizeCount=1;dp.pPoolSizes=&ps;
    VkDescriptorPool descPool{};ck(vkCreateDescriptorPool(dev,&dp,nullptr,&descPool),"descriptor_pool");
    std::vector<VkDescriptorSet> sets(setCount);
    VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=descPool;da.descriptorSetCount=setCount;da.pSetLayouts=setLayouts.data();ck(vkAllocateDescriptorSets(dev,&da,sets.data()),"descriptor_sets");
    for(uint32_t j=0;j<2;j++){
        VkDescriptorBufferInfo bi{uniforms[j]->b,0,UBO[j].size};VkWriteDescriptorSet wr{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr.dstSet=sets[UBO[j].set];wr.dstBinding=UBO[j].binding;wr.descriptorCount=1;wr.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;wr.pBufferInfo=&bi;vkUpdateDescriptorSets(dev,1,&wr,0,nullptr);
    }
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=setCount;pli.pSetLayouts=setLayouts.data();VkPipelineLayout layout{};ck(vkCreatePipelineLayout(dev,&pli,nullptr,&layout),"pipeline_layout");
'''+text[b:]
    replace('stage.pName="main";','stage.pName=ENTRY;')
    replace('attrs[2]={{2,0,VK_FORMAT_R32G32B32A32_SFLOAT,0},{5,0,VK_FORMAT_R32G32B32A32_SFLOAT,16}};',
            'attrs[2]={{LOC[0],0,VK_FORMAT_R32G32B32A32_SFLOAT,0},{LOC[1],0,VK_FORMAT_R32G32B32A32_SFLOAT,16}};')
    replace('uint32_t dyn=static_cast<uint32_t>(i*stride);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&set,1,&dyn);',
            'uint32_t dyn[2]={static_cast<uint32_t>(i*stride0),static_cast<uint32_t>(i*stride1)};vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),2,dyn);')
    replace('vkDestroyDescriptorSetLayout(dev,setLayout,nullptr);','for(auto l:setLayouts)vkDestroyDescriptorSetLayout(dev,l,nullptr);')
    Path(out).write_text(text)
