// Same tpl_mu, bounded recording-bind metadata only.
// Original/privacy mode never reads direct pImageInfo or template pData.
// Only aggregate counters are serialized, never handles, coordinates or payload.
enum SamRoute{SA_UNWRITTEN,SA_IMMUTABLE,SA_DIRECT,SA_COPY,SA_TEMPLATE_UNKNOWN,SA_DIRECT_UNKNOWN,SA_STALE,SA_UNSUPPORTED,SA_ROUTES};
const char* sam_route_names[]={"UNWRITTEN","IMMUTABLE","DIRECT","COPY","TEMPLATE_UNKNOWN","DIRECT_UNKNOWN","STALE","UNSUPPORTED"};
enum SamMetric{SA_CREATE,SA_ENABLED,SA_DISABLED,SA_CREATE_UNSUPPORTED,SA_DESTROY,SA_DESTROY_UNKNOWN,SA_DIRECT_SLOTS,SA_IMMUTABLE_SLOTS,SA_COPY_SLOTS,SA_TEMPLATE_SLOTS,SA_BIND_CALLS,SA_BIND_SETS,SA_BIND_UNKNOWN,SA_BIND_UNSUPPORTED,SA_BIND_SLOTS,SA_KNOWN_ENABLED,SA_KNOWN_DISABLED,SA_UNKNOWN_ANISO,SA_SKIPPED_DIRECT,SA_PUSH_UNSUPPORTED,SA_UNSUPPORTED_MUTATION,SA_POOL_RESET,SA_ERROR,SA_METRICS};
const char* sam_metric_names[]={"CREATE","CREATE_ENABLED","CREATE_DISABLED","CREATE_UNSUPPORTED","DESTROY","DESTROY_UNKNOWN","DIRECT_SLOTS","IMMUTABLE_SLOTS","COPY_SLOTS","TEMPLATE_SLOTS","BIND_CALLS","BIND_SETS","BIND_UNKNOWN","BIND_UNSUPPORTED","BIND_SLOTS","KNOWN_ENABLED","KNOWN_DISABLED","UNKNOWN_ANISO","SKIPPED_DIRECT","PUSH_UNSUPPORTED","UNSUPPORTED_MUTATION","POOL_RESET","ERROR"};
struct SamObject{VkSampler handle;bool supported,enabled;};
using SamRef=std::shared_ptr<SamObject>;
struct SamValue{SamRoute route=SA_UNWRITTEN;SamRef object;};
struct SamBinding{VkDescriptorType type;uint32_t count;bool immutable;std::vector<SamValue> initial;};
struct SamLayout{bool supported=false;std::unordered_map<uint32_t,SamBinding> bindings;};
using SamLayoutRef=std::shared_ptr<SamLayout>;
struct SamSet{VkDescriptorPool pool;SamLayoutRef layout;bool valid=true;std::unordered_map<uint32_t,std::vector<SamValue>> slots;};
struct SamEntry{uint32_t binding,first,count;VkDescriptorType type;};
struct SamTemplate{SamLayoutRef layout;bool supported=false;std::vector<SamEntry> entries;};
std::unordered_map<VkSampler,SamRef> sam_objects;
std::unordered_map<VkDescriptorSetLayout,SamLayoutRef> sam_layouts;
std::unordered_map<VkDescriptorPool,bool> sam_pools;
std::unordered_map<VkDescriptorSet,SamSet> sam_sets;
std::unordered_map<VkDescriptorUpdateTemplate,SamTemplate> sam_templates;
uint64_t sam_metrics[SA_METRICS]{},sam_routes[SA_ROUTES]{};
bool sam_bad=false;
constexpr uint32_t sam_max_bindings=256,sam_max_slots=4096;
std::string sam_authored_path(){
    if(std::getenv("GT_SH_CAPTURE_DIR"))return {};
    const char* p=std::getenv("GT_SH_SAMPLER_AGG_REPORT");if(!p)return {};
    std::string s(p),suffix="/gt-sh-template-generation-preflight/sampler.tsv";
    if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};
    const char* m=std::getenv("GT_SH_SAMPLER_MODE");
    return m&&(!std::strcmp(m,"authored")||!std::strcmp(m,"privacy"))?s:std::string{};
}
bool sam_enabled(){return meta_original()||!sam_authored_path().empty();}
bool sam_read_direct(){const char* p=std::getenv("GT_SH_SAMPLER_MODE");return !meta_original()&&!sam_authored_path().empty()&&p&&!std::strcmp(p,"authored");}
void sam_add(uint64_t& x,uint64_t n=1){if(n>2147483647u||x>2147483647u-n){sam_bad=true;return;}x+=n;}
void sam_hit(SamMetric m,uint64_t n=1){sam_add(sam_metrics[m],n);}
template<class F>void sam_locked(F f) noexcept {try{if(sam_enabled()&&!sam_bad)f();}catch(...){sam_bad=true;}}
template<class F>void sam_do(F f) noexcept {meta_do([&]{sam_locked(f);});}
template<class M,class H,class V>void sam_insert(M& m,H h,V&& v){if(!h||m.size()>=meta_object_limit||!m.emplace(h,std::forward<V>(v)).second)sam_bad=true;}
bool sam_type(VkDescriptorType t){return t==VK_DESCRIPTOR_TYPE_SAMPLER||t==VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;}
SamLayoutRef sam_layout(VkDescriptorSetLayout h){auto it=sam_layouts.find(h);return it==sam_layouts.end()?nullptr:it->second;}
SamValue sam_association(VkSampler h,SamRoute r){auto it=sam_objects.find(h);return it==sam_objects.end()?SamValue{SA_UNSUPPORTED,{}}:SamValue{r,it->second};}
void sam_sampler_create(const VkSamplerCreateInfo* i,VkSampler h) noexcept {sam_do([&]{
    sam_hit(SA_CREATE);bool supported=i&&!i->pNext&&!i->flags&&!i->compareEnable&&!i->unnormalizedCoordinates&&std::isfinite(i->maxAnisotropy)&&(!i->anisotropyEnable||i->maxAnisotropy>=1);
    bool enabled=i&&i->anisotropyEnable;
    sam_hit(!supported?SA_CREATE_UNSUPPORTED:enabled?SA_ENABLED:SA_DISABLED);
    sam_insert(sam_objects,h,std::make_shared<SamObject>(SamObject{h,supported,enabled}));
});}
void sam_sampler_destroy(VkSampler h) noexcept {sam_do([&]{if(!h)return;sam_hit(SA_DESTROY);if(!sam_objects.erase(h))sam_hit(SA_DESTROY_UNKNOWN);});}
VKAPI_ATTR VkResult VKAPI_CALL sam_create_api(VkDevice h,const VkSamplerCreateInfo* i,const VkAllocationCallbacks* a,VkSampler* out){
    auto d=dev(h);if(!d)return VK_ERROR_INITIALIZATION_FAILED;auto f=downstream<PFN_vkCreateSampler>(d,"vkCreateSampler");if(!f)return VK_ERROR_INITIALIZATION_FAILED;
    auto r=f(h,i,a,out);if(r==VK_SUCCESS&&out)sam_sampler_create(i,*out);return r;
}
VKAPI_ATTR void VKAPI_CALL sam_destroy_api(VkDevice h,VkSampler s,const VkAllocationCallbacks* a){
    auto d=dev(h);if(!d)return;auto f=downstream<PFN_vkDestroySampler>(d,"vkDestroySampler");if(!f)return;f(h,s,a);sam_sampler_destroy(s);
}
void sam_dsl_locked(const VkDescriptorSetLayoutCreateInfo* i,VkDescriptorSetLayout h){sam_locked([&]{
    auto l=std::make_shared<SamLayout>();
    l->supported=i&&!i->pNext&&!i->flags&&i->bindingCount<=sam_max_bindings&&(!i->bindingCount||i->pBindings);
    uint64_t total=0;
    if(l->supported)for(uint32_t j=0;j<i->bindingCount;j++){
        const auto& b=i->pBindings[j];if(!sam_type(b.descriptorType))continue;
        total+=b.descriptorCount;
        if(!b.descriptorCount||b.descriptorCount>sam_max_slots||total>sam_max_slots||l->bindings.count(b.binding)){l->supported=false;break;}
        SamBinding x{b.descriptorType,b.descriptorCount,b.pImmutableSamplers!=nullptr,{}};
        x.initial.resize(b.descriptorCount);
        if(x.immutable)for(uint32_t k=0;k<b.descriptorCount;k++)x.initial[k]=sam_association(b.pImmutableSamplers[k],SA_IMMUTABLE);
        l->bindings.emplace(b.binding,std::move(x));
    }
    if(!l->supported)l->bindings.clear();
    sam_insert(sam_layouts,h,std::move(l));
});}
void sam_dsl_drop_locked(VkDescriptorSetLayout h){sam_locked([&]{sam_layouts.erase(h);});}
void sam_pool_locked(VkDescriptorPool p){sam_locked([&]{sam_insert(sam_pools,p,true);});}
void sam_pool_clear_locked(VkDescriptorPool p,bool destroy){sam_locked([&]{
    for(auto i=sam_sets.begin();i!=sam_sets.end();)if(i->second.pool==p)i=sam_sets.erase(i);else ++i;
    if(destroy)sam_pools.erase(p);else sam_hit(SA_POOL_RESET);
});}
void sam_alloc_locked(const VkDescriptorSetAllocateInfo* i,const VkDescriptorSet* out){sam_locked([&]{
    if(!i||!out||i->descriptorSetCount>meta_object_limit||(i->descriptorSetCount&&!i->pSetLayouts)){sam_bad=true;return;}
    for(uint32_t j=0;j<i->descriptorSetCount;j++){
        auto l=(!i->pNext&&sam_pools.count(i->descriptorPool))?sam_layout(i->pSetLayouts[j]):nullptr;
        SamSet s{i->descriptorPool,l,true,{}};
        if(l&&l->supported)for(const auto& b:l->bindings){
            s.slots.emplace(b.first,b.second.initial);if(b.second.immutable)sam_hit(SA_IMMUTABLE_SLOTS,b.second.count);
        }
        sam_insert(sam_sets,out[j],std::move(s));
    }
});}
void sam_free_locked(VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){sam_locked([&]{
    if(n>meta_object_limit||(n&&!s)){sam_bad=true;return;}
    for(uint32_t j=0;j<n;j++){auto it=sam_sets.find(s[j]);if(it!=sam_sets.end()){if(it->second.pool!=p){sam_bad=true;return;}sam_sets.erase(it);}}
});}
struct SamRange{SamBinding* binding=nullptr;std::vector<SamValue>* values=nullptr;};
SamRange sam_range(SamSet& s,uint32_t b,uint32_t first,uint32_t n,VkDescriptorType type){
    if(!s.valid||!s.layout||!s.layout->supported||!n)return {};
    auto i=s.layout->bindings.find(b);auto v=s.slots.find(b);
    if(i==s.layout->bindings.end()||v==s.slots.end()||i->second.type!=type||first>i->second.count||n>i->second.count-first)return {};
    return {&i->second,&v->second};
}
void sam_invalidate(SamSet& s){s.valid=false;sam_hit(SA_UNSUPPORTED_MUTATION);}
void sam_write(uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c) noexcept {sam_do([&]{
    if(n>4096||k>4096||(n&&!w)||(k&&!c)){sam_bad=true;return;}
    for(uint32_t j=0;j<n;j++){
        const auto& x=w[j];auto it=sam_sets.find(x.dstSet);if(it==sam_sets.end()){sam_hit(SA_UNSUPPORTED_MUTATION);continue;}
        auto& s=it->second;
        if(!sam_type(x.descriptorType)){
            // A valid non-sampler write cannot mutate a sampler binding. Unknown pNext invalidates conservative admission.
            if(x.pNext)sam_invalidate(s);
            continue;
        }
        auto r=sam_range(s,x.dstBinding,x.dstArrayElement,x.descriptorCount,x.descriptorType);
        if(x.pNext||!r.binding){sam_invalidate(s);continue;}
        if(r.binding->immutable)continue;
        bool read=sam_read_direct();if(read&&!x.pImageInfo){sam_invalidate(s);continue;}
        for(uint32_t a=0;a<x.descriptorCount;a++){
            (*r.values)[x.dstArrayElement+a]=read?sam_association(x.pImageInfo[a].sampler,SA_DIRECT):SamValue{SA_DIRECT_UNKNOWN,{}};
            sam_hit(SA_DIRECT_SLOTS);if(!read)sam_hit(SA_SKIPPED_DIRECT);
        }
    }
    for(uint32_t j=0;j<k;j++){
        const auto& x=c[j];auto dst=sam_sets.find(x.dstSet),src=sam_sets.find(x.srcSet);
        if(dst==sam_sets.end()){sam_hit(SA_UNSUPPORTED_MUTATION);continue;}
        auto& d=dst->second;
        if(!d.valid||!d.layout||!d.layout->supported){sam_invalidate(d);continue;}
        auto b=d.layout->bindings.find(x.dstBinding);
        // For a non-sampler destination no sampler value is copied; rollover outside tracked bindings is not admitted.
        if(b==d.layout->bindings.end()){if(x.pNext||!x.descriptorCount)sam_invalidate(d);continue;}
        auto r=sam_range(d,x.dstBinding,x.dstArrayElement,x.descriptorCount,b->second.type);
        if(src==sam_sets.end()||x.pNext||!r.binding){sam_invalidate(d);continue;}
        auto a=sam_range(src->second,x.srcBinding,x.srcArrayElement,x.descriptorCount,b->second.type);
        if(!a.binding||a.binding->immutable||r.binding->immutable||(a.values==r.values&&x.srcArrayElement<x.dstArrayElement+x.descriptorCount&&x.dstArrayElement<x.srcArrayElement+x.descriptorCount)){sam_invalidate(d);continue;}
        auto values=std::vector<SamValue>(a.values->begin()+x.srcArrayElement,a.values->begin()+x.srcArrayElement+x.descriptorCount);
        for(uint32_t q=0;q<x.descriptorCount;q++){auto v=values[q];if(v.object)v.route=SA_COPY;(*r.values)[x.dstArrayElement+q]=v;sam_hit(SA_COPY_SLOTS);}
    }
});}
void sam_template_create_locked(const VkDescriptorUpdateTemplateCreateInfo* i,VkDescriptorUpdateTemplate h){sam_locked([&]{
    SamTemplate t{};
    if(i&&i->templateType==VK_DESCRIPTOR_UPDATE_TEMPLATE_TYPE_DESCRIPTOR_SET){
        t.layout=sam_layout(i->descriptorSetLayout);t.supported=t.layout&&t.layout->supported&&!i->pNext&&!i->flags&&i->descriptorUpdateEntryCount<=sam_max_bindings&&i->descriptorUpdateEntryCount&&i->pDescriptorUpdateEntries;
        if(t.supported)for(uint32_t j=0;j<i->descriptorUpdateEntryCount;j++){
            const auto& e=i->pDescriptorUpdateEntries[j];if(!sam_type(e.descriptorType))continue;
            auto b=t.layout->bindings.find(e.dstBinding);
            if(b==t.layout->bindings.end()||b->second.type!=e.descriptorType||!e.descriptorCount||e.dstArrayElement>b->second.count||e.descriptorCount>b->second.count-e.dstArrayElement){t.supported=false;break;}
            t.entries.push_back({e.dstBinding,e.dstArrayElement,e.descriptorCount,e.descriptorType});
        }
    }
    sam_insert(sam_templates,h,std::move(t));
});}
void sam_template_update_locked(VkDescriptorSet s,VkDescriptorUpdateTemplate h){sam_locked([&]{
    auto it=sam_sets.find(s);auto t=sam_templates.find(h);
    if(it==sam_sets.end()){sam_hit(SA_UNSUPPORTED_MUTATION);return;}
    auto& d=it->second;
    if(t==sam_templates.end()||!t->second.supported||d.layout!=t->second.layout){sam_invalidate(d);return;}
    for(const auto& e:t->second.entries){
        auto r=sam_range(d,e.binding,e.first,e.count,e.type);if(!r.binding){sam_invalidate(d);return;}if(r.binding->immutable)continue;
        for(uint32_t j=0;j<e.count;j++){(*r.values)[e.first+j]={SA_TEMPLATE_UNKNOWN,{}};sam_hit(SA_TEMPLATE_SLOTS);}
    }
});}
void sam_template_drop_locked(VkDescriptorUpdateTemplate h){sam_locked([&]{sam_templates.erase(h);});}
void sam_push() noexcept {sam_do([&]{sam_hit(SA_PUSH_UNSUPPORTED);});}
void sam_bind(uint32_t first,uint32_t n,const VkDescriptorSet* sets) noexcept {sam_do([&]{
    sam_hit(SA_BIND_CALLS);sam_hit(SA_BIND_SETS,n);
    if(!sets||!n||first>=32||n>32-first){sam_hit(SA_BIND_UNSUPPORTED);return;}
    for(uint32_t j=0;j<n;j++){
        auto it=sam_sets.find(sets[j]);if(it==sam_sets.end()||!it->second.layout){sam_hit(SA_BIND_UNKNOWN);continue;}
        auto& s=it->second;if(!s.valid||!s.layout->supported){sam_hit(SA_BIND_UNSUPPORTED);continue;}
        for(const auto& b:s.slots)for(const auto& v:b.second){
            SamRoute route=v.route;bool known=false,enabled=false;
            if(v.object){auto x=sam_objects.find(v.object->handle);
                if(x==sam_objects.end()||x->second!=v.object)route=SA_STALE;
                else if(!v.object->supported)route=SA_UNSUPPORTED;
                else{known=true;enabled=v.object->enabled;}
            }
            sam_add(sam_routes[route]);sam_hit(SA_BIND_SLOTS);sam_hit(!known?SA_UNKNOWN_ANISO:enabled?SA_KNOWN_ENABLED:SA_KNOWN_DISABLED);
        }
    }
});}
std::string sam_report_locked(){
    sam_metrics[SA_ERROR]=sam_bad?1:0;std::string s="GT_SH_SAMPLER_AGGREGATE_V1\n";
    for(size_t j=0;j<SA_METRICS;j++)s+=std::string(sam_metric_names[j])+" "+std::to_string(sam_metrics[j])+"\n";
    for(size_t j=0;j<SA_ROUTES;j++)s+=std::string("ROUTE_")+sam_route_names[j]+" "+std::to_string(sam_routes[j])+"\n";
    s+="LIVE_SAMPLERS "+std::to_string(sam_objects.size())+"\nEND 1\n";return s;
}
void sam_finish_locked(){
    auto p=sam_authored_path();if(p.empty())return;auto s=sam_report_locked();
    if(sam_bad||s.size()>8192||!exclusive_write(p,s.data(),s.size()))meta_bad=true;
}
bool sam_capture_locked(){
    if(!meta_original()||sam_bad)return false;auto s=sam_report_locked();
    return s.size()<=8192&&exclusive_write("/github/workspace/gt-mip-import-private/api-life-sampler-capture9.tsv",s.data(),s.size());
}
