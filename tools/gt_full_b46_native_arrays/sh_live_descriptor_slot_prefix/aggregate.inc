// Same template mutex, count-only scoped observation. No payload, handle, offset or coordinate export.
enum SlotMetric{S_CALLS,S_SET_COUNT,S_OFFSET_COUNT,S_FIRST_NONZERO,S_MULTI_SET,S_MATCH,S_UNKNOWN,S_UNSUPPORTED,S_EXTENT,S_MISMATCH,S_MATCH_OFFSET_COUNT,S_MATCH_UBO,S_MATCH_SSBO,S_ERROR,S_COUNT};
const char* slot_metric_names[]={"BIND_CALLS","BIND_SET_COUNT","BIND_OFFSET_COUNT","BIND_FIRST_NONZERO","BIND_MULTI_SET","BIND_MATCH","BIND_UNKNOWN","BIND_UNSUPPORTED","BIND_EXTENT","BIND_MISMATCH","MATCH_OFFSET_COUNT","MATCH_UBO","MATCH_SSBO","ERROR"};
const char* slot_types_names[]={"SAMPLER","COMBINED_IMAGE_SAMPLER","SAMPLED_IMAGE","STORAGE_IMAGE","UNIFORM_TEXEL_BUFFER","STORAGE_TEXEL_BUFFER","UBO","SSBO","DYNAMIC_UBO","DYNAMIC_SSBO","INPUT_ATTACHMENT","UNKNOWN"};
uint64_t slot_rows[12]{},slot_declared[12]{},slot_counts[S_COUNT]{};
bool slot_bad=false;
std::string slot_authored_path(){
    if(std::getenv("GT_SH_CAPTURE_DIR"))return {};
    const char* p=std::getenv("GT_SH_SLOT_AGGREGATE_REPORT");if(!p)return {};
    std::string s(p),suffix="/gt-sh-template-generation-preflight/aggregate.tsv";
    if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};
    return s;
}
bool slot_enabled(){return meta_original()||!slot_authored_path().empty();}
void slot_add(uint64_t& dst,uint64_t n=1){if(n>2147483647u||dst>2147483647u-n){slot_bad=true;return;}dst+=n;}
void slot_entry(VkDescriptorType t,uint32_t n){
    if(!slot_enabled())return;
    auto x=static_cast<int64_t>(t);auto k=x>=0&&x<=10?size_t(x):size_t(11);
    slot_add(slot_rows[k]);slot_add(slot_declared[k],n);
}
void slot_bind(uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd) noexcept {
    meta_do([&]{
        if(!slot_enabled()||slot_bad)return;
        slot_add(slot_counts[S_CALLS]);slot_add(slot_counts[S_SET_COUNT],n);slot_add(slot_counts[S_OFFSET_COUNT],nd);
        if(first)slot_add(slot_counts[S_FIRST_NONZERO]);if(n>1)slot_add(slot_counts[S_MULTI_SET]);
        if(!n||!sets||first>=32||n>32-first||nd>4096){slot_add(slot_counts[S_EXTENT]);return;}
        // Unknown and unsupported are observer categories, not Vulkan validation failures.
        bool unknown=false,unsupported=false,extent=false;
        uint64_t u=0,v=0;
        for(uint32_t j=0;j<n;j++){
            auto s=meta_sets.find(sets[j]);
            if(s==meta_sets.end()||!s->second.layout){unknown=true;continue;}
            const auto& l=*s->second.layout;
            if(!l.supported){unsupported=true;continue;}
            for(const auto& item:l.bindings){
                const auto& b=item.second;auto t=static_cast<int64_t>(b.type);
                if(t<0||t>10||!b.count){unsupported=true;continue;}
                if(b.type==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC)u+=b.count;
                if(b.type==VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC)v+=b.count;
                if(u+v>4096){extent=true;break;}
            }
        }
        if(unknown)slot_add(slot_counts[S_UNKNOWN]);
        else if(unsupported)slot_add(slot_counts[S_UNSUPPORTED]);
        else if(extent)slot_add(slot_counts[S_EXTENT]);
        else if(u+v!=nd)slot_add(slot_counts[S_MISMATCH]);
        else{slot_add(slot_counts[S_MATCH]);slot_add(slot_counts[S_MATCH_OFFSET_COUNT],nd);slot_add(slot_counts[S_MATCH_UBO],u);slot_add(slot_counts[S_MATCH_SSBO],v);}
    });
}
std::string slot_report_locked(){
    slot_counts[S_ERROR]=slot_bad?1:0;
    std::string s="GT_SH_SLOT_AGGREGATE_V1\n";
    for(size_t i=0;i<12;i++)s+="ROW_"+std::string(slot_types_names[i])+" "+std::to_string(slot_rows[i])+"\n";
    for(size_t i=0;i<12;i++)s+="DECLARED_"+std::string(slot_types_names[i])+" "+std::to_string(slot_declared[i])+"\n";
    for(size_t i=0;i<S_COUNT;i++)s+=std::string(slot_metric_names[i])+" "+std::to_string(slot_counts[i])+"\n";
    s+="END 1\n";return s;
}
void slot_finish_locked(){
    auto path=slot_authored_path();if(path.empty())return;
    auto s=slot_report_locked();
    if(slot_bad||s.size()>8192||!exclusive_write(path,s.data(),s.size()))meta_bad=true;
}
bool slot_capture_locked(){
    if(!meta_original()||slot_bad)return false;
    auto s=slot_report_locked();
    return s.size()<=8192&&exclusive_write("/github/workspace/gt-mip-import-private/api-life-descriptor-slot-capture9.tsv",s.data(),s.size());
}
