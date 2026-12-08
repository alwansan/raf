// Authored fixture-only observer. Never enable this layer with original game inputs.
#include <type_traits>
#include <sstream>
#include <cmath>
#include <iomanip>
#include <limits>

struct SamBinding { VkDescriptorType type; uint32_t count; bool immutable; };
using SamLayout=std::unordered_map<uint32_t,SamBinding>;
struct SamSet { VkDescriptorPool pool; std::shared_ptr<SamLayout> layout; };
std::mutex sam_mu;
bool sam_active=false,sam_bad=false;
std::string sam_path,sam_text;
size_t sam_events=0;
std::unordered_map<VkDescriptorSetLayout,std::shared_ptr<SamLayout>> sam_layouts;
std::unordered_map<VkDescriptorSet,SamSet> sam_sets;
constexpr uint32_t sam_limit=256;
template<class H> std::string sam_id(H h) {
    uint64_t v;
    if constexpr(std::is_pointer_v<H>)v=uint64_t(reinterpret_cast<uintptr_t>(h));
    else v=uint64_t(h);
    if(!v)throw std::runtime_error("null handle");
    return "\"h"+std::to_string(v)+"\"";
}
const char* sam_type(VkDescriptorType t){
    switch(t){case VK_DESCRIPTOR_TYPE_SAMPLER:return "\"sampler\"";case VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER:return "\"combined\"";case VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE:return "\"other\"";default:throw std::runtime_error("unsupported type");}
}
void sam_need(bool b){if(!b)throw std::runtime_error("unsupported fixture metadata");}
void sam_event(const std::string& s){
    sam_need(++sam_events<=4096&&s.size()<=32768&&sam_text.size()+s.size()+3<=1048576);
    if(!sam_text.empty())sam_text+=",\n";
    sam_text+=s;
}
template<class F>void sam_do(F f) noexcept {
    try{std::lock_guard<std::mutex> l(sam_mu);if(sam_active&&!sam_bad){try{f();}catch(...){sam_bad=true;}}}catch(...){}
}
void sam_start() noexcept {
    try{std::lock_guard<std::mutex> l(sam_mu);const char* p=std::getenv("GT_SH_SAMPLER_AUTHORED_TRACE");
        if(!p)return;
        std::string path(p),suffix="/gt-sh-sampler-native/private/events.json";
        if(std::getenv("GT_SH_CAPTURE_DIR")||path.size()<=suffix.size()||path.size()>4096||path.compare(path.size()-suffix.size(),suffix.size(),suffix)!=0)return;
        if(sam_active){sam_bad=true;return;}
        sam_active=true;sam_path=path;
    }catch(...){sam_bad=true;}
}
void sam_finish() noexcept {
    try{std::lock_guard<std::mutex> l(sam_mu);if(!sam_active)return;
        auto s=(sam_bad||!sam_sets.empty()||!sam_layouts.empty())?std::string("{\"error\":true}\n"):"[\n"+sam_text+"\n]\n";
        exclusive_write(sam_path,s.data(),s.size());sam_active=false;
    }catch(...){}
}
template<class H>void sam_object(const char* op,H h){sam_event(std::string("{\"op\":\"")+op+"\",\"handle\":"+sam_id(h)+"}");}
VKAPI_ATTR VkResult VKAPI_CALL sam_create(VkDevice h,const VkSamplerCreateInfo* i,const VkAllocationCallbacks* a,VkSampler* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkCreateSampler>(d,"vkCreateSampler");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,i,a,out);
    if(r==VK_SUCCESS)sam_do([&]{sam_need(i&&out&&std::isfinite(i->maxAnisotropy)&&i->maxAnisotropy>=0);
        bool supported=!i->pNext&&!i->flags&&!i->compareEnable&&!i->unnormalizedCoordinates;
        std::ostringstream o;o<<"{\"op\":\"sampler\",\"handle\":"<<sam_id(*out)<<",\"aniso\":"<<(i->anisotropyEnable?"true":"false")<<",\"maxAniso\":"<<std::setprecision(std::numeric_limits<float>::max_digits10)<<i->maxAnisotropy<<",\"supported\":"<<(supported?"true":"false")<<"}";sam_event(o.str());
    });return r;
}
VKAPI_ATTR void VKAPI_CALL sam_destroy(VkDevice h,VkSampler s,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkDestroySampler>(d,"vkDestroySampler");if(!f)return;f(h,s,a);if(s)sam_do([&]{sam_object("destroySampler",s);});
}
VKAPI_ATTR VkResult VKAPI_CALL sam_dsl(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkCreateDescriptorSetLayout>(d,"vkCreateDescriptorSetLayout");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,i,a,out);
    if(r==VK_SUCCESS)sam_do([&]{
        sam_need(i&&out&&!i->pNext&&!i->flags&&i->bindingCount<=sam_limit&&(!i->bindingCount||i->pBindings));
        auto l=std::make_shared<SamLayout>();std::ostringstream o;o<<"{\"op\":\"layout\",\"handle\":"<<sam_id(*out)<<",\"bindings\":[";
        for(uint32_t j=0;j<i->bindingCount;j++){const auto& b=i->pBindings[j];sam_need(b.descriptorCount&&b.descriptorCount<=sam_limit);
            sam_need(l->emplace(b.binding,SamBinding{b.descriptorType,b.descriptorCount,b.pImmutableSamplers!=nullptr}).second);
            if(j)o<<',';
            o<<"{\"binding\":"<<b.binding<<",\"type\":"<<sam_type(b.descriptorType)<<",\"count\":"<<b.descriptorCount<<",\"immutable\":";
            if(b.pImmutableSamplers){sam_need(b.descriptorType!=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE);o<<'[';for(uint32_t k=0;k<b.descriptorCount;k++){if(k)o<<',';o<<sam_id(b.pImmutableSamplers[k]);}o<<']';}
            else o<<"null";o<<'}';
        }
        sam_need(sam_layouts.size()<sam_limit&&sam_layouts.emplace(*out,l).second);o<<"]}";sam_event(o.str());
    });return r;
}
VKAPI_ATTR void VKAPI_CALL sam_dsl_drop(VkDevice h,VkDescriptorSetLayout x,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkDestroyDescriptorSetLayout>(d,"vkDestroyDescriptorSetLayout");if(!f)return;f(h,x,a);if(x)sam_do([&]{sam_need(sam_layouts.erase(x)==1);sam_object("destroyLayout",x);});
}
VKAPI_ATTR VkResult VKAPI_CALL sam_pool(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkCreateDescriptorPool>(d,"vkCreateDescriptorPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,i,a,out);
    if(r==VK_SUCCESS)sam_do([&]{sam_need(i&&out&&!i->pNext);sam_object("pool",*out);});return r;
}
void sam_clear_pool(VkDescriptorPool p,const char* op){
    for(auto j=sam_sets.begin();j!=sam_sets.end();)if(j->second.pool==p)j=sam_sets.erase(j);else ++j;
    sam_object(op,p);
}
VKAPI_ATTR void VKAPI_CALL sam_pool_drop(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkDestroyDescriptorPool>(d,"vkDestroyDescriptorPool");if(!f)return;f(h,p,a);if(p)sam_do([&]{sam_clear_pool(p,"destroyPool");});
}
VKAPI_ATTR VkResult VKAPI_CALL sam_pool_reset(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags flags){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkResetDescriptorPool>(d,"vkResetDescriptorPool");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,p,flags);if(r==VK_SUCCESS)sam_do([&]{sam_clear_pool(p,"resetPool");});return r;
}
VKAPI_ATTR VkResult VKAPI_CALL sam_alloc(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkAllocateDescriptorSets>(d,"vkAllocateDescriptorSets");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,i,out);
    if(r==VK_SUCCESS)sam_do([&]{sam_need(i&&!i->pNext&&i->descriptorSetCount<=sam_limit&&i->pSetLayouts&&out);
        for(uint32_t j=0;j<i->descriptorSetCount;j++){auto l=sam_layouts.at(i->pSetLayouts[j]);sam_need(sam_sets.size()<sam_limit&&sam_sets.emplace(out[j],SamSet{i->descriptorPool,l}).second);
            sam_event("{\"op\":\"allocate\",\"handle\":"+sam_id(out[j])+",\"pool\":"+sam_id(i->descriptorPool)+",\"layout\":"+sam_id(i->pSetLayouts[j])+"}");}
    });return r;
}
VKAPI_ATTR VkResult VKAPI_CALL sam_free(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkFreeDescriptorSets>(d,"vkFreeDescriptorSets");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,p,n,s);
    if(r==VK_SUCCESS)sam_do([&]{sam_need(n<=sam_limit&&(!n||s));for(uint32_t j=0;j<n;j++){sam_need(sam_sets.at(s[j]).pool==p);sam_sets.erase(s[j]);sam_event("{\"op\":\"free\",\"handle\":"+sam_id(s[j])+",\"pool\":"+sam_id(p)+"}");}});return r;
}
SamBinding sam_range(VkDescriptorSet s,uint32_t binding,uint32_t first,uint32_t count){
    auto b=sam_sets.at(s).layout->at(binding);sam_need(count&&first<=b.count&&count<=b.count-first);return b;
}
VKAPI_ATTR void VKAPI_CALL sam_write(VkDevice h,uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkUpdateDescriptorSets>(d,"vkUpdateDescriptorSets");if(!f)return;f(h,n,w,k,c);
    sam_do([&]{sam_need(n<=sam_limit&&k<=sam_limit&&(!n||w)&&(!k||c));
        for(uint32_t j=0;j<n;j++){const auto& x=w[j];auto b=sam_range(x.dstSet,x.dstBinding,x.dstArrayElement,x.descriptorCount);sam_need(!x.pNext&&b.type==x.descriptorType);
            std::ostringstream o;o<<"{\"op\":\"write\",\"set\":"<<sam_id(x.dstSet)<<",\"binding\":"<<x.dstBinding<<",\"first\":"<<x.dstArrayElement<<",\"count\":"<<x.descriptorCount<<",\"type\":"<<sam_type(b.type)<<",\"samplers\":";
            if(b.immutable||b.type==VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE)o<<"null";
            else {sam_need(x.pImageInfo);o<<'[';for(uint32_t a=0;a<x.descriptorCount;a++){if(a)o<<',';o<<sam_id(x.pImageInfo[a].sampler);}o<<']';}
            o<<'}';sam_event(o.str());
        }
        for(uint32_t j=0;j<k;j++){const auto& x=c[j];auto a=sam_range(x.srcSet,x.srcBinding,x.srcArrayElement,x.descriptorCount);auto b=sam_range(x.dstSet,x.dstBinding,x.dstArrayElement,x.descriptorCount);sam_need(!x.pNext&&a.type==b.type&&!a.immutable&&!b.immutable&&a.type!=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE);
            std::ostringstream o;o<<"{\"op\":\"copy\",\"src\":"<<sam_id(x.srcSet)<<",\"srcBinding\":"<<x.srcBinding<<",\"srcFirst\":"<<x.srcArrayElement<<",\"dst\":"<<sam_id(x.dstSet)<<",\"dstBinding\":"<<x.dstBinding<<",\"dstFirst\":"<<x.dstArrayElement<<",\"count\":"<<x.descriptorCount<<",\"type\":"<<sam_type(a.type)<<"}";sam_event(o.str());
        }
    });
}
VKAPI_ATTR VkResult VKAPI_CALL sam_template(VkDevice h,const VkDescriptorUpdateTemplateCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorUpdateTemplate* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkCreateDescriptorUpdateTemplate>(d,"vkCreateDescriptorUpdateTemplate");if(!f)return VK_ERROR_INITIALIZATION_FAILED;auto r=f(h,i,a,out);
    if(r==VK_SUCCESS)sam_do([&]{sam_need(i&&out&&!i->pNext&&!i->flags&&i->templateType==VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET&&i->descriptorUpdateEntryCount&&i->descriptorUpdateEntryCount<=sam_limit&&i->pDescriptorUpdateEntries);
        std::ostringstream o;o<<"{\"op\":\"template\",\"handle\":"<<sam_id(*out)<<",\"layout\":"<<sam_id(i->descriptorSetLayout)<<",\"entries\":[";
        for(uint32_t j=0;j<i->descriptorUpdateEntryCount;j++){const auto& e=i->pDescriptorUpdateEntries[j];if(j)o<<',';o<<"{\"binding\":"<<e.dstBinding<<",\"first\":"<<e.dstArrayElement<<",\"count\":"<<e.descriptorCount<<",\"type\":"<<sam_type(e.descriptorType)<<",\"offset\":"<<e.offset<<",\"stride\":"<<e.stride<<"}";}
        o<<"]}";sam_event(o.str());
    });return r;
}
VKAPI_ATTR void VKAPI_CALL sam_update_template(VkDevice h,VkDescriptorSet s,VkDescriptorUpdateTemplate t,const void* p){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkUpdateDescriptorSetWithTemplate>(d,"vkUpdateDescriptorSetWithTemplate");if(!f)return;
    f(h,s,t,p); // Forward pData unchanged; never inspect it.
    sam_do([&]{sam_event("{\"op\":\"templateUpdate\",\"handle\":"+sam_id(t)+",\"set\":"+sam_id(s)+"}");});
}
VKAPI_ATTR void VKAPI_CALL sam_drop_template(VkDevice h,VkDescriptorUpdateTemplate t,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkDestroyDescriptorUpdateTemplate>(d,"vkDestroyDescriptorUpdateTemplate");if(!f)return;f(h,t,a);if(t)sam_do([&]{sam_object("destroyTemplate",t);});
}
VKAPI_ATTR void VKAPI_CALL sam_bind(VkCommandBuffer c,VkPipelineBindPoint p,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* s,uint32_t nd,const uint32_t* offsets){
    auto d=dev(c);if(!d)return;auto f=downstream<PFN_vkCmdBindDescriptorSets>(d,"vkCmdBindDescriptorSets");if(!f)return;f(c,p,l,first,n,s,nd,offsets);
    sam_do([&]{sam_need(p==VK_PIPELINE_BIND_POINT_COMPUTE&&first==0&&n==1&&nd==0&&s&&sam_sets.count(s[0]));sam_event("{\"op\":\"checkpoint\",\"set\":"+sam_id(s[0])+"}");});
}
