// Authored host fixture, no original modules, real device, or guest.
// Include the generated observer in this TU to exercise its actual private
// create_pipelines path with a deliberately synthetic downstream dispatcher.
#include "specialization.cpp"
#include <sstream>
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
    const Pipeline& expect(uint32_t reason,bool complete,bool dynamic=false){
        VkPipeline p=VK_NULL_HANDLE;
        assert(create_pipelines(handle,VK_NULL_HANDLE,1,&info,nullptr,&p)==VK_SUCCESS);
        assert(p!=VK_NULL_HANDLE&&state->pipes.count(p)==1);
        const Pipeline& q=state->pipes.at(p);
        assert(q.reason_mask==reason&&q.complete==complete&&q.dynamic==dynamic);
        return q;
    }
};
}
int main(){
    {Fixture x;const auto& p=x.expect(0,true);assert(p.vertex.spec.values.empty()&&p.fragment.spec.values.empty());}
    {Fixture x;uint8_t b[]={1,2,3,4,5,6,7,8};VkSpecializationMapEntry e[]={{9,4,4},{3,0,2}};VkSpecializationInfo sp{2,e,sizeof b,b};
     x.stages[0].pSpecializationInfo=&sp;x.stages[1].pSpecializationInfo=&sp;
     const auto& p=x.expect(0,true);
     assert(p.vertex.spec.data_size==8&&p.vertex.spec.values.size()==2&&p.fragment.spec.values.size()==2);
     assert(p.vertex.spec.values[0].id==3&&p.vertex.spec.values[0].offset==0&&p.vertex.spec.values[0].bytes==std::vector<uint8_t>({1,2}));
     assert(p.vertex.spec.values[1].id==9&&p.vertex.spec.values[1].bytes==std::vector<uint8_t>({5,6,7,8}));
     std::memset(b,0,sizeof b);e[0].constantID=0;x.state->shaders.erase(x.v);x.state->shaders.erase(x.f);
     assert(p.vertex.code&&p.fragment.code);
     std::ostringstream o;spec_json(o,p.vertex.spec);assert(o.str()=="{\"data_size\":8,\"entries\":[[3,0,\"0102\"],[9,4,\"05060708\"]]}");}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,0,4}};VkSpecializationInfo sp{1,e,4,b};x.stages[1].pSpecializationInfo=&sp;
     const auto& p=x.expect(0,true);assert(p.vertex.spec.values.empty()&&p.fragment.spec.values.size()==1);}
    {Fixture x;VkSpecializationInfo sp{};x.stages[0].pSpecializationInfo=&sp;x.expect(0,true);}
    {Fixture x;VkSpecializationInfo sp{};sp.mapEntryCount=1;x.stages[1].pSpecializationInfo=&sp;x.expect(32|256,false);}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,3,2}};VkSpecializationInfo sp{1,e,4,b};x.stages[0].pSpecializationInfo=&sp;x.expect(32|128,false);}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,0,2},{1,2,2}};VkSpecializationInfo sp{2,e,4,b};x.stages[0].pSpecializationInfo=&sp;x.expect(32|128,false);}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,0,3}};VkSpecializationInfo sp{1,e,4,b};x.stages[0].pSpecializationInfo=&sp;x.expect(32|128,false);}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,0,4}};VkSpecializationInfo sp{65,e,4,b};x.stages[0].pSpecializationInfo=&sp;x.expect(32|128,false);}
    {Fixture x;uint8_t b[4]={};VkSpecializationMapEntry e[]={{1,0,4}};VkSpecializationInfo sp{1,e,4097,b};x.stages[0].pSpecializationInfo=&sp;x.expect(32|128,false);}
    {Fixture x;x.state->shaders.erase(x.v);x.expect(8|128,false);}
    {Fixture x;VkDynamicState d=VK_DYNAMIC_STATE_VERTEX_INPUT_EXT;VkPipelineDynamicStateCreateInfo ds{};ds.dynamicStateCount=1;ds.pDynamicStates=&d;x.info.pDynamicState=&ds;x.expect(512,true,true);}
    std::cout<<"WM01_SPECIALIZATION_NATIVE_FIXTURE=PASS cases=12 real_vulkan=false actual_guest=false\n";
}
