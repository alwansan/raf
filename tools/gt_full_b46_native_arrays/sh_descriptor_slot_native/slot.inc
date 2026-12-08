// Authored-only extension. Never observes original acquisition or descriptor payloads.
uint64_t slot_types[12]{};
std::vector<std::string> slot_binds;
std::string slot_path(){
    if(std::getenv("GT_SH_CAPTURE_DIR"))return {};
    const char* p=std::getenv("GT_SH_SLOT_REPORT");if(!p)return {};
    std::string s(p),suffix="/gt-sh-template-generation-preflight/slots.tsv";
    if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};
    return s;
}
void slot_entry(VkDescriptorType t){
    if(slot_path().empty())return;
    auto n=static_cast<int64_t>(t);auto k=n>=0&&n<=10?size_t(n):size_t(11);
    if(slot_types[k]>=2147483647u){meta_bad=true;return;}++slot_types[k];
}
void slot_bind(uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd){
    meta_do([&]{
        if(slot_path().empty())return;
        if(!n||!sets||first>=32||n>32-first||nd>4096||slot_binds.size()>=64){meta_bad=true;return;}
        std::string row="BIND "+std::to_string(first)+" "+std::to_string(n)+" "+std::to_string(nd);
        uint32_t total=0;
        for(uint32_t j=0;j<n;j++){
            auto s=meta_sets.find(sets[j]);
            if(s==meta_sets.end()||!s->second.layout||!s->second.layout->supported){meta_bad=true;return;}
            std::vector<uint32_t> ids;
            for(const auto& b:s->second.layout->bindings)if(b.second.type==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC||b.second.type==VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC)ids.push_back(b.first);
            std::sort(ids.begin(),ids.end());
            for(auto id:ids){
                const auto& b=s->second.layout->bindings.at(id);
                if(b.count>4096-total){meta_bad=true;return;}
                for(uint32_t k=0;k<b.count;k++){
                    row+=" "+std::to_string(first+j)+":"+std::to_string(id)+":"+std::to_string(k)+":"+std::to_string(static_cast<int>(b.type));
                    ++total;
                }
            }
        }
        if(total!=nd||row.size()>8192){meta_bad=true;return;}
        slot_binds.push_back(std::move(row));
    });
}
void slot_finish_locked(){
    auto path=slot_path();if(path.empty())return;
    std::string s="GT_SH_SLOT_NATIVE_V1\nTYPES";
    for(auto n:slot_types)s+=" "+std::to_string(n);
    s+="\n";
    for(const auto& row:slot_binds)s+=row+"\n";
    s+="END 1\n";
    if(meta_bad||s.size()>16384||!exclusive_write(path,s.data(),s.size()))meta_bad=true;
}
