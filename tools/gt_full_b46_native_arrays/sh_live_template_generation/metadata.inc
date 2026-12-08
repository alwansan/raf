// Bounded one-device metadata census. No descriptor pData, payload, or mapped memory reads.
// Shared tpl_mu serializes template return counters and generation state.
// Unknown and unsupported are observation categories, not Vulkan validation errors.
enum MetaMetric { M_CREATE,M_ORDINARY,M_PUSH,M_OTHER,M_ORDINARY_ELIGIBLE,M_ORDINARY_LAYOUT_UNKNOWN,M_ORDINARY_LAYOUT_UNSUPPORTED,M_ORDINARY_ENTRY_UNSUPPORTED,M_ENTRY_ROWS,M_ELEMENTS,M_ENTRY_UBO,M_ENTRY_DYNAMIC_UBO,M_ENTRY_STORAGE,M_ENTRY_DYNAMIC_STORAGE,M_ENTRY_OTHER,M_ENTRY_ARRAY,M_ENTRY_NONZERO_OFFSET,M_ENTRY_NONZERO_STRIDE,M_UPDATE,M_UPDATE_SAME_GENERATION,M_UPDATE_DIFFERENT_GENERATION,M_UPDATE_TEMPLATE_UNKNOWN,M_UPDATE_SET_UNKNOWN,M_UPDATE_TEMPLATE_UNSUPPORTED,M_DESTROY,M_DESTROY_KNOWN,M_DESTROY_UNKNOWN,M_LIVE_TEMPLATES,M_LIVE_LAYOUTS,M_LIVE_SETS,M_LIVE_POOLS,M_CORE_CREATE,M_KHR_CREATE,M_CORE_UPDATE,M_KHR_UPDATE,M_CORE_DESTROY,M_KHR_DESTROY,M_PUSH_TEMPLATE_CALLS,M_ERROR, M_COUNT };
const char* meta_names[]={"CREATE","ORDINARY","PUSH","OTHER","ORDINARY_ELIGIBLE","ORDINARY_LAYOUT_UNKNOWN","ORDINARY_LAYOUT_UNSUPPORTED","ORDINARY_ENTRY_UNSUPPORTED","ENTRY_ROWS","ELEMENTS","ENTRY_UBO","ENTRY_DYNAMIC_UBO","ENTRY_STORAGE","ENTRY_DYNAMIC_STORAGE","ENTRY_OTHER","ENTRY_ARRAY","ENTRY_NONZERO_OFFSET","ENTRY_NONZERO_STRIDE","UPDATE","UPDATE_SAME_GENERATION","UPDATE_DIFFERENT_GENERATION","UPDATE_TEMPLATE_UNKNOWN","UPDATE_SET_UNKNOWN","UPDATE_TEMPLATE_UNSUPPORTED","DESTROY","DESTROY_KNOWN","DESTROY_UNKNOWN","LIVE_TEMPLATES","LIVE_LAYOUTS","LIVE_SETS","LIVE_POOLS","CORE_CREATE","KHR_CREATE","CORE_UPDATE","KHR_UPDATE","CORE_DESTROY","KHR_DESTROY","PUSH_TEMPLATE_CALLS","ERROR"};
uint64_t meta_counts[M_COUNT]{};
bool meta_active=false,meta_bad=false;
constexpr size_t meta_object_limit=32768,meta_entry_limit=256;
struct MetaBinding{VkDescriptorType type;uint32_t count;bool immutable;};
struct MetaLayout{bool supported=false;std::unordered_map<uint32_t,MetaBinding> bindings;};
using MetaLayoutRef=std::shared_ptr<MetaLayout>;
struct MetaSet{VkDescriptorPool pool;MetaLayoutRef layout;};
struct MetaTemplate{MetaLayoutRef layout;bool eligible=false;};
std::unordered_map<VkDescriptorSetLayout,MetaLayoutRef> meta_layouts;
std::unordered_map<VkDescriptorPool,bool> meta_pools;
std::unordered_map<VkDescriptorSet,MetaSet> meta_sets;
std::unordered_map<VkDescriptorUpdateTemplate,MetaTemplate> meta_templates;
void meta_hit(MetaMetric m,uint64_t n=1){if(n>2147483647u||meta_counts[m]>2147483647u-n){meta_bad=true;return;}meta_counts[m]+=n;}
bool meta_original(){const char* p=std::getenv("GT_SH_CAPTURE_DIR");return p&&std::strcmp(p,"/github/workspace/gt-mip-import-private/vktrace")==0;}
std::string meta_authored_path(){const char* p=std::getenv("GT_SH_TEMPLATE_GENERATION_REPORT");if(!p)return {};std::string s(p),suffix="/gt-sh-template-generation-preflight/meta.tsv";if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};return s;}
void meta_start() noexcept {try{std::lock_guard<std::mutex> l(tpl_mu);if(!meta_original()&&meta_authored_path().empty())return;if(meta_active){meta_bad=true;return;}meta_active=true;}catch(...){meta_bad=true;}}
template<class F>void meta_do(F fn) noexcept {try{std::lock_guard<std::mutex> l(tpl_mu);if(meta_active&&!meta_bad){try{fn();}catch(...){meta_bad=true;}}}catch(...){}}
template<class K,class V,class H,class X>void meta_insert(std::unordered_map<K,V>& m,H h,X&& value){if(!h||m.size()>=meta_object_limit||!m.emplace(h,std::forward<X>(value)).second)meta_bad=true;}
MetaLayoutRef meta_get(VkDescriptorSetLayout h){auto it=meta_layouts.find(h);return it==meta_layouts.end()?nullptr:it->second;}
void meta_dsl(const VkDescriptorSetLayoutCreateInfo* i,VkDescriptorSetLayout h){meta_do([&]{
    auto x=std::make_shared<MetaLayout>();x->supported=i&&!i->pNext&&!i->flags&&i->bindingCount<=meta_entry_limit&&(!i->bindingCount||i->pBindings);
    if(x->supported)for(uint32_t j=0;j<i->bindingCount;j++){const auto& b=i->pBindings[j];if(!x->bindings.emplace(b.binding,MetaBinding{b.descriptorType,b.descriptorCount,b.pImmutableSamplers!=nullptr}).second)x->supported=false;}
    meta_insert(meta_layouts,h,x);
});}
void meta_dsl_drop(VkDescriptorSetLayout h){meta_do([&]{meta_layouts.erase(h);});}
void meta_pool(VkDescriptorPool h){meta_do([&]{meta_insert(meta_pools,h,true);});}
void meta_pool_clear(VkDescriptorPool h,bool destroy){meta_do([&]{for(auto i=meta_sets.begin();i!=meta_sets.end();)if(i->second.pool==h)i=meta_sets.erase(i);else ++i;if(destroy)meta_pools.erase(h);});}
void meta_alloc(const VkDescriptorSetAllocateInfo* i,const VkDescriptorSet* out){meta_do([&]{
    if(!i||i->descriptorSetCount>meta_object_limit||(i->descriptorSetCount&&(!out||!i->pSetLayouts))){meta_bad=true;return;}
    for(uint32_t j=0;j<i->descriptorSetCount;j++){auto l=(!i->pNext&&meta_pools.count(i->descriptorPool))?meta_get(i->pSetLayouts[j]):nullptr;meta_insert(meta_sets,out[j],MetaSet{i->descriptorPool,l});}
});}
void meta_free(VkDescriptorPool p,uint32_t n,const VkDescriptorSet* sets){meta_do([&]{if(n>meta_object_limit||(n&&!sets)){meta_bad=true;return;}for(uint32_t j=0;j<n;j++){auto i=meta_sets.find(sets[j]);if(i!=meta_sets.end()){if(i->second.pool!=p){meta_bad=true;return;}meta_sets.erase(i);}}});}
MetaMetric meta_type(VkDescriptorType t){switch(t){case VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:return M_ENTRY_UBO;case VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC:return M_ENTRY_DYNAMIC_UBO;case VK_DESCRIPTOR_TYPE_STORAGE_BUFFER:return M_ENTRY_STORAGE;case VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC:return M_ENTRY_DYNAMIC_STORAGE;default:return M_ENTRY_OTHER;}}
void meta_template_create(size_t alias,const VkDescriptorUpdateTemplateCreateInfo* i,VkDescriptorUpdateTemplate h){
    meta_hit(M_CREATE);meta_hit(alias==0?M_CORE_CREATE:M_KHR_CREATE);
    MetaTemplate x{};
    bool ordinary=i&&i->templateType==VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET;
    bool push=i&&i->templateType==VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_PUSH_DESCRIPTORS_KHR;
    meta_hit(ordinary?M_ORDINARY:(push?M_PUSH:M_OTHER));
    bool bounded=i&&i->descriptorUpdateEntryCount<=meta_entry_limit&&(!i->descriptorUpdateEntryCount||i->pDescriptorUpdateEntries);
    bool entries_ok=bounded&&i&&!i->pNext&&!i->flags&&i->descriptorUpdateEntryCount>0;
    if(ordinary)x.layout=meta_get(i->descriptorSetLayout);
    if(bounded)for(uint32_t j=0;j<i->descriptorUpdateEntryCount;j++){
        const auto& e=i->pDescriptorUpdateEntries[j];meta_hit(M_ENTRY_ROWS);meta_hit(M_ELEMENTS,e.descriptorCount);meta_hit(meta_type(e.descriptorType));if(e.descriptorCount>1)meta_hit(M_ENTRY_ARRAY);if(e.offset)meta_hit(M_ENTRY_NONZERO_OFFSET);if(e.stride)meta_hit(M_ENTRY_NONZERO_STRIDE);
        if(!e.descriptorCount||!x.layout||!x.layout->supported){entries_ok=false;continue;}
        auto b=x.layout->bindings.find(e.dstBinding);
        // Only one-binding ranges admitted. Consecutive binding rollover is deliberately unsupported.
        if(b==x.layout->bindings.end()||b->second.immutable||b->second.type!=e.descriptorType||e.dstArrayElement>b->second.count||e.descriptorCount>b->second.count-e.dstArrayElement)entries_ok=false;
    }
    if(ordinary){
        if(!x.layout)meta_hit(M_ORDINARY_LAYOUT_UNKNOWN);
        else if(!x.layout->supported)meta_hit(M_ORDINARY_LAYOUT_UNSUPPORTED);
        else if(!entries_ok)meta_hit(M_ORDINARY_ENTRY_UNSUPPORTED);
        else{x.eligible=true;meta_hit(M_ORDINARY_ELIGIBLE);}
    }
    meta_insert(meta_templates,h,std::move(x));
}
void meta_template_update(size_t alias,VkDescriptorSet s,VkDescriptorUpdateTemplate h){
    meta_hit(M_UPDATE);meta_hit(alias==2?M_CORE_UPDATE:M_KHR_UPDATE);
    auto t=meta_templates.find(h);auto d=meta_sets.find(s);
    if(t==meta_templates.end())meta_hit(M_UPDATE_TEMPLATE_UNKNOWN);
    else if(!t->second.eligible)meta_hit(M_UPDATE_TEMPLATE_UNSUPPORTED);
    else if(d==meta_sets.end()||!d->second.layout)meta_hit(M_UPDATE_SET_UNKNOWN);
    else if(t->second.layout==d->second.layout)meta_hit(M_UPDATE_SAME_GENERATION);
    else meta_hit(M_UPDATE_DIFFERENT_GENERATION);
}
void meta_template_destroy(size_t alias,VkDescriptorUpdateTemplate h){meta_hit(M_DESTROY);meta_hit(alias==4?M_CORE_DESTROY:M_KHR_DESTROY);meta_hit(meta_templates.erase(h)?M_DESTROY_KNOWN:M_DESTROY_UNKNOWN);}
template<class F>void meta_exit(size_t alias,bool ok,F fn) noexcept {
    try{std::lock_guard<std::mutex> l(tpl_mu);++tpl_counts[alias].returned;if(ok)++tpl_counts[alias].success;
        if(meta_active&&!meta_bad){try{fn();}catch(...){meta_bad=true;}}
    }catch(...){}
}
std::string meta_report_locked(){
    meta_counts[M_LIVE_TEMPLATES]=meta_templates.size();meta_counts[M_LIVE_LAYOUTS]=meta_layouts.size();meta_counts[M_LIVE_SETS]=meta_sets.size();meta_counts[M_LIVE_POOLS]=meta_pools.size();meta_counts[M_PUSH_TEMPLATE_CALLS]=tpl_counts[7].returned;meta_counts[M_ERROR]=meta_bad?1:0;
    std::string s="GT_SH_TEMPLATE_GENERATION_V1\n";
    for(size_t j=0;j<M_COUNT;j++)s+=std::string(meta_names[j])+" "+std::to_string(meta_counts[j])+"\n";
    s+="END 1\n";return s;
}
void meta_finish() noexcept {try{auto path=meta_authored_path();if(path.empty())return;std::lock_guard<std::mutex> l(tpl_mu);if(!meta_active)return;auto s=meta_report_locked();if(s.size()<=8192)exclusive_write(path,s.data(),s.size());}catch(...){}}
