"""Extend the exact authored multiset fixture and observer; never observe originals."""
import sys
from pathlib import Path
s=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("stage_link_anchor")
    s=s.replace(a,b,1)
if sys.argv[1]=="fixture":
    once("#include <array>","#include <array>\n#include <cstdlib>")
    once("{5,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr}","{5,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT,nullptr}")
    once("Color value={n,n+0.25f,n+0.5f,n+0.75f};","Color value={n,n+0.25f,n+0.5f,n+0.75f};if(std::getenv(\"GT_SH_STAGE_FORCE_NEGATIVE\")&&(j==10||j==11))value[0]=-n;")
elif sys.argv[1]=="layer":
    once("template<class... T> void trace(",r"""uint32_t module_class(const VkShaderModuleCreateInfo* c){
    if(std::getenv("GT_SH_CAPTURE_DIR")||!c||!c->pCode||c->codeSize<20||c->codeSize>1048576||c->codeSize%4)return 0;
    const char* vars[]={"GT_SH_STAGE_EXPECT_VERT","GT_SH_STAGE_EXPECT_FRAG"};
    const char* suffixes[]={"/gt-sh-multiset-observer/vert.spv","/gt-sh-multiset-observer/frag.spv"};
    uint32_t found=0;
    for(uint32_t j=0;j<2;j++){
        auto p=std::getenv(vars[j]);if(!p)return 0;
        std::string path(p),suffix(suffixes[j]);
        if(path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return 0;
        std::ifstream f(path,std::ios::binary|std::ios::ate);if(!f)return 0;
        auto n=f.tellg();if(n<=0||n>1048576)return 0;
        if(size_t(n)!=c->codeSize)continue;
        std::vector<char> data(static_cast<size_t>(n));f.seekg(0);
        if(!f.read(data.data(),static_cast<std::streamsize>(n)))return 0;
        if(std::memcmp(data.data(),c->pCode,c->codeSize)==0){if(found)return 0;found=j?VK_SHADER_STAGE_FRAGMENT_BIT:VK_SHADER_STAGE_VERTEX_BIT;}
    }
    return found;
}
template<class... T> void trace(""")
    once("b.pImmutableSamplers||b.stageFlags!=VK_SHADER_STAGE_FRAGMENT_BIT","b.pImmutableSamplers||(b.stageFlags!=VK_SHADER_STAGE_FRAGMENT_BIT&&b.stageFlags!=(VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT))")
    once('trace("SLOT",hid(*out),b.binding,uint32_t(b.descriptorType),b.descriptorCount);','trace("SLOT",hid(*out),b.binding,uint32_t(b.descriptorType),b.descriptorCount);trace("SLOT_STAGE",hid(*out),b.binding,uint32_t(b.stageFlags));')
    once("    if(result==VK_SUCCESS&&c->pCode","    if(result==VK_SUCCESS)trace(\"MOD\",hid(*out),module_class(c));\n    if(result==VK_SUCCESS&&c->pCode")
    once('    downstream<PFN_vkDestroyShaderModule>(d,"vkDestroyShaderModule")(h,s,a);','    downstream<PFN_vkDestroyShaderModule>(d,"vkDestroyShaderModule")(h,s,a);trace("MOD_DROP",hid(s));')
    once('    for(uint32_t j=0;j<n;j++)trace("PIPE",hid(out[j]),hid(c[j].layout));',r'''    for(uint32_t j=0;j<n;j++){
        trace("PIPE",hid(out[j]),hid(c[j].layout));
        if(c[j].stageCount!=2||!c[j].pStages){trace("BAD",18);continue;}
        for(uint32_t k=0;k<c[j].stageCount;k++){
            const auto& row=c[j].pStages[k];
            if(!row.pName||std::strcmp(row.pName,"main")!=0||row.pNext){trace("BAD",19);continue;}
            trace("PIPE_STAGE",hid(out[j]),uint32_t(row.stage),hid(row.module));
        }
    }''')
else:raise ValueError("mode")
Path(sys.argv[3]).write_text(s)
