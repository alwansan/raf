// Authored host fixture, no original modules, real device, or guest.
// Include the generated observer in this TU to exercise its actual private
// create_pipelines path with a deliberately synthetic downstream dispatcher.
#include "reason.cpp"
#include <cassert>
#include <iostream>

namespace {
uintptr_t fixture_serial=0x1000;
VKAPI_ATTR VkResult VKAPI_CALL fixture_create(VkDevice,VkPipelineCache,uint32_t n,
    const VkGraphicsPipelineCreateInfo*,const VkAllocationCallbacks*,VkPipeline* out){
    for(uint32_t i=0;i<n;i++)out[i]=reinterpret_cast<VkPipeline>(++fixture_serial);
    return VK_SUCCESS;
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL fixture_gdpa(VkDevice,const char* n){
    return std::strcmp(n,"vkCreateGraphicsPipelines")==0?
        reinterpret_cast<PFN_vkVoidFunction>(fixture_create):nullptr;
}
struct Fixture {
    int key_token=0;
    void* dispatch=&key_token;
    VkDevice handle=reinterpret_cast<VkDevice>(&dispatch);
    std::shared_ptr<Device> state=std::make_shared<Device>();
    VkShaderModule v=reinterpret_cast<VkShaderModule>(uintptr_t(1));
    VkShaderModule f=reinterpret_cast<VkShaderModule>(uintptr_t(2));
    VkPipelineShaderStageCreateInfo stages[2]{};
    VkPipelineVertexInputStateCreateInfo vi{};
    VkGraphicsPipelineCreateInfo info{};
    Fixture(){
        state->handle=handle;state->next=fixture_gdpa;
        // Header-only synthetic words; not a valid/renderable SPIR-V module.
        state->shaders[v]=std::make_shared<Bytes>(Bytes{0x07230203u,0x00010000u,0u,1u,0u});
        state->shaders[f]=std::make_shared<Bytes>(Bytes{0x07230203u,0x00010000u,0u,1u,0u});
        stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=v;stages[0].pName="main";
        stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=f;stages[1].pName="main";
        vi.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO;
        info.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO;info.stageCount=2;info.pStages=stages;info.pVertexInputState=&vi;
        assert(devices.empty());devices.emplace(dispatch,state);
    }
    ~Fixture(){devices.erase(dispatch);}
    void expect(uint32_t reason,bool complete,bool dynamic=false){
        VkPipeline p=VK_NULL_HANDLE;
        assert(create_pipelines(handle,VK_NULL_HANDLE,1,&info,nullptr,&p)==VK_SUCCESS);
        assert(p!=VK_NULL_HANDLE&&state->pipes.count(p)==1);
        const Pipeline& q=state->pipes.at(p);
        assert(q.reason_mask==reason&&q.complete==complete&&q.dynamic==dynamic);
    }
};
}
int main(){
    {Fixture x;x.expect(0,true);}
    {Fixture x;x.info.stageCount=1;x.expect(1|128|256,false);}
    {Fixture x;x.info.pStages=nullptr;x.expect(2|128|256,false);}
    {Fixture x;x.info.pVertexInputState=nullptr;x.expect(4|128|256,false);}
    {Fixture x;x.state->shaders.erase(x.v);x.expect(8|128,false);}
    {Fixture x;x.stages[0].pName=nullptr;x.expect(16|128,false);}
    {Fixture x;VkSpecializationInfo s{};s.mapEntryCount=1;x.stages[1].pSpecializationInfo=&s;x.expect(32|256,false);}
    {Fixture x;x.vi.vertexAttributeDescriptionCount=33;x.expect(64,false);}
    {Fixture x;VkDynamicState d=VK_DYNAMIC_STATE_VERTEX_INPUT_EXT;VkPipelineDynamicStateCreateInfo s{};s.dynamicStateCount=1;s.pDynamicStates=&d;x.info.pDynamicState=&s;x.expect(512,true,true);}
    // Verify first-rejection short-circuit, not speculative all-cause labeling.
    {Fixture x;x.state->shaders.erase(x.v);x.stages[0].pName=nullptr;x.expect(8|128,false);}
    std::cout<<"WM01_ROUTE_REASON_NATIVE_FIXTURE=PASS cases=10 real_vulkan=false actual_guest=false\n";
}
