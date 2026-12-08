// Source-free mock dispatch fixture for the exact observer emission path.
// Not a GPU driver or Android execution. Compiled with the enhanced observer
// in this translation unit; only the private capture directory is redirected.
#include "observer-fixture.inc"
#include <cassert>
#include <filesystem>
#include <iterator>
namespace fs=std::filesystem;
namespace {
uint64_t next_handle=1000;
unsigned shader_calls=0,pipeline_calls=0,draw_calls=0,destroy_calls=0;
VKAPI_ATTR VkResult VKAPI_CALL fake_shader(VkDevice,const VkShaderModuleCreateInfo*,const VkAllocationCallbacks*,VkShaderModule* out){
    *out=reinterpret_cast<VkShaderModule>(++next_handle);++shader_calls;return VK_SUCCESS;
}
VKAPI_ATTR void VKAPI_CALL fake_destroy_shader(VkDevice,VkShaderModule,const VkAllocationCallbacks*){++destroy_calls;}
VKAPI_ATTR VkResult VKAPI_CALL fake_pipes(VkDevice,VkPipelineCache,uint32_t n,const VkGraphicsPipelineCreateInfo*,const VkAllocationCallbacks*,VkPipeline* out){
    for(uint32_t i=0;i<n;i++)out[i]=reinterpret_cast<VkPipeline>(++next_handle);
    pipeline_calls+=n;return VK_SUCCESS;
}
VKAPI_ATTR VkResult VKAPI_CALL fake_begin(VkCommandBuffer,const VkCommandBufferBeginInfo*){return VK_SUCCESS;}
VKAPI_ATTR void VKAPI_CALL fake_bind(VkCommandBuffer,VkPipelineBindPoint,VkPipeline){}
VKAPI_ATTR void VKAPI_CALL fake_draw(VkCommandBuffer,uint32_t n,uint32_t inst,uint32_t first,int32_t off,uint32_t base){
    assert(n==3&&inst==1&&first==0&&off==0&&base==0);++draw_calls;
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL fake_next(VkDevice,const char* n){
#define MOCK(name,fn) if(std::strcmp(n,name)==0)return reinterpret_cast<PFN_vkVoidFunction>(fn)
    MOCK("vkCreateShaderModule",fake_shader);MOCK("vkDestroyShaderModule",fake_destroy_shader);
    MOCK("vkCreateGraphicsPipelines",fake_pipes);MOCK("vkBeginCommandBuffer",fake_begin);
    MOCK("vkCmdBindPipeline",fake_bind);MOCK("vkCmdDrawIndexed",fake_draw);
#undef MOCK
    return nullptr;
}
std::vector<uint32_t> words(const char* file){
    std::ifstream f(file,std::ios::binary|std::ios::ate);assert(f);
    auto n=f.tellg();assert(n>=20&&n%4==0&&n<=2*1024*1024);
    std::vector<uint32_t> v(static_cast<size_t>(n)/4);f.seekg(0);f.read(reinterpret_cast<char*>(v.data()),n);assert(f);return v;
}
VkShaderModule shader(VkDevice dev,const std::vector<uint32_t>& v){
    VkShaderModuleCreateInfo q{};q.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO;q.codeSize=v.size()*4;q.pCode=v.data();
    VkShaderModule h=VK_NULL_HANDLE;assert(create_shader(dev,&q,nullptr,&h)==VK_SUCCESS&&h);return h;
}
}
int main(int argc,char** argv){
    assert(argc==4);const fs::path root(argv[1]);assert(fs::is_directory(root)&&fs::is_empty(root));
    assert(setenv("WM01_FIXTURE_CAPTURE_DIR",argv[1],1)==0);
    auto v=words(argv[2]),f=words(argv[3]);
    int cookie=0;void* device_cell=&cookie;void* command_cell=&cookie;
    VkDevice dev=reinterpret_cast<VkDevice>(&device_cell);
    VkCommandBuffer cmd=reinterpret_cast<VkCommandBuffer>(&command_cell);
    auto d=std::make_shared<Device>();d->handle=dev;d->next=fake_next;devices[key(dev)]=d;
    auto vs=shader(dev,v),fsmod=shader(dev,f);
    const char* names[]={"complete","special","missing","dynamic","badinput","threestage","retained"};
    VkPipeline keep=VK_NULL_HANDLE;
    for(unsigned i=0;i<7;i++){
        VkPipeline p=VK_NULL_HANDLE;
        if(i==6){ // The pipeline must retain both modules after shader handles are destroyed.
            destroy_shader(dev,vs,nullptr);destroy_shader(dev,fsmod,nullptr);assert(d->shaders.empty());
            p=keep;
        }else{
            VkPipelineShaderStageCreateInfo stages[3]{};
            for(auto& s:stages){s.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;s.pName="main";}
            stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[0].module=vs;
            stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[1].module=fsmod;
            stages[2]=stages[1];
            uint32_t value=1;VkSpecializationMapEntry me{0,0,sizeof(value)};
            VkSpecializationInfo spec{1,&me,sizeof(value),&value};
            if(i==1)stages[1].pSpecializationInfo=&spec;
            if(i==2)stages[1].module=reinterpret_cast<VkShaderModule>(99999);
            VkPipelineVertexInputStateCreateInfo vi{};vi.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO;
            if(i==4)vi.vertexBindingDescriptionCount=33;
            VkDynamicState state=VK_DYNAMIC_STATE_VERTEX_INPUT_BINDING_STRIDE_EXT;
            VkPipelineDynamicStateCreateInfo dy{};dy.sType=VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO;dy.dynamicStateCount=1;dy.pDynamicStates=&state;
            VkGraphicsPipelineCreateInfo q{};q.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO;q.stageCount=i==5?3:2;q.pStages=stages;q.pVertexInputState=&vi;
            if(i==3)q.pDynamicState=&dy;
            assert(create_pipelines(dev,VK_NULL_HANDLE,1,&q,nullptr,&p)==VK_SUCCESS&&p);
            if(i==0)keep=p;
        }
        VkCommandBufferBeginInfo bi{};bi.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;assert(begin_command(cmd,&bi)==VK_SUCCESS);
        bind_pipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,p);
        {std::ofstream marker(root/"marker");marker<<names[i];assert(marker.good());}
        draw_indexed(cmd,3,1,0,0,0);
        fs::remove(root/"marker");
    }
    assert(shader_calls==2&&pipeline_calls==6&&draw_calls==7&&destroy_calls==2&&serial==7);
    std::puts("WM01_OBSERVER_MOCK_DISPATCH=PASS shaders=2 pipelines=6 forwarded_draws=7 destroyed_shaders=2");
    return 0;
}
