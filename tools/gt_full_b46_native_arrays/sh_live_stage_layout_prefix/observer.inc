// Same-device metadata only. All handle identities remain in memory.
struct StagePL{bool supported=false;std::vector<MetaLayoutRef> sets;};
struct StageBound{VkDescriptorSet set{};uint64_t generation=0;};
struct StageCmd{
    VkCommandPool pool{};bool secondary=false,recording=false;
    std::shared_ptr<StagePL> layout;
    std::shared_ptr<const int> pipeline;
    std::unordered_map<uint32_t,StageBound> bound;
};
std::unordered_map<VkPipelineLayout,std::shared_ptr<StagePL>> stage_pls;
std::unordered_map<VkCommandBuffer,StageCmd> stage_cmds;
enum StageMetric{DRAWS,SECONDARY_DRAWS,STAGES,PARSED,PARSE_UNSUPPORTED,ROOTS,ROOT_MATCH,ROOT_COLLISION,ROOT_NO_PIPE,ROOT_NO_COMMAND,ROOT_PIPELINE_STALE,ROOT_LAYOUT_UNSUPPORTED,ROOT_LAYOUT_DIFFERENT,ROOT_NO_SET,ROOT_STALE_SET,ROOT_NO_BINDING,ROOT_TYPE,ROOT_COUNT,ROOT_VISIBILITY,MATCH_SLOTS,DYNAMIC_SLOTS,STATIC_SLOTS,VERTEX_MATCH_SLOTS,FRAGMENT_MATCH_SLOTS,STAGE_ERROR,STAGE_METRIC_COUNT};
const char* stage_names[]={"DRAWS","SECONDARY_DRAWS","STAGES","PARSED","PARSE_UNSUPPORTED","ROOTS","ROOT_MATCH","ROOT_COLLISION","ROOT_NO_PIPE","ROOT_NO_COMMAND","ROOT_PIPELINE_STALE","ROOT_LAYOUT_UNSUPPORTED","ROOT_LAYOUT_DIFFERENT","ROOT_NO_SET","ROOT_STALE_SET","ROOT_NO_BINDING","ROOT_TYPE","ROOT_COUNT","ROOT_VISIBILITY","MATCH_SLOTS","DYNAMIC_SLOTS","STATIC_SLOTS","VERTEX_MATCH_SLOTS","FRAGMENT_MATCH_SLOTS","ERROR"};
uint64_t stage_counts[STAGE_METRIC_COUNT]{};
bool stage_bad=false;
std::string stage_authored_path(){
    if(std::getenv("GT_SH_CAPTURE_DIR"))return {};
    const char* p=std::getenv("GT_SH_STAGE_LAYOUT_REPORT");if(!p)return {};
    std::string s(p),suffix="/gt-sh-template-generation-preflight/stage.tsv";
    if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};
    return s;
}
bool stage_enabled(){return meta_original()||!stage_authored_path().empty();}
void stage_hit(StageMetric m,uint64_t n=1){if(n>2147483647u||stage_counts[m]>2147483647u-n){stage_bad=true;return;}stage_counts[m]+=n;}
template<class F>void stage_do(F f) noexcept {meta_do([&]{if(stage_enabled()&&!stage_bad)f();});}
std::shared_ptr<StagePL> stage_get_pl(VkPipelineLayout h) noexcept{
    std::shared_ptr<StagePL> result;
    stage_do([&]{auto i=stage_pls.find(h);if(i!=stage_pls.end())result=i->second;});return result;
}
void stage_pl_create(const VkPipelineLayoutCreateInfo* i,VkPipelineLayout h) noexcept{
    stage_do([&]{
        auto x=std::make_shared<StagePL>();x->supported=i&&!i->pNext&&!i->flags&&i->setLayoutCount<=32&&(!i->setLayoutCount||i->pSetLayouts)&&i->pushConstantRangeCount<=256&&(!i->pushConstantRangeCount||i->pPushConstantRanges);
        if(x->supported)for(uint32_t j=0;j<i->setLayoutCount;j++){auto l=meta_get(i->pSetLayouts[j]);if(!l||!l->supported)x->supported=false;x->sets.push_back(l);}
        meta_insert(stage_pls,h,x);
    });
}
void stage_pl_drop(VkPipelineLayout h) noexcept{stage_do([&]{stage_pls.erase(h);});}
void stage_clear(StageCmd& q){q.layout.reset();q.pipeline.reset();q.bound.clear();}
void stage_alloc(const VkCommandBufferAllocateInfo* i,const VkCommandBuffer* out) noexcept{
    stage_do([&]{
        if(!i||i->pNext||i->commandBufferCount>meta_object_limit||(i->commandBufferCount&&!out)){stage_bad=true;return;}
        for(uint32_t j=0;j<i->commandBufferCount;j++){StageCmd q{};q.pool=i->commandPool;q.secondary=i->level==VK_COMMAND_BUFFER_LEVEL_SECONDARY;meta_insert(stage_cmds,out[j],std::move(q));}
    });
}
void stage_begin(VkCommandBuffer c) noexcept{stage_do([&]{auto i=stage_cmds.find(c);if(i!=stage_cmds.end()){stage_clear(i->second);i->second.recording=true;}});}
void stage_end(VkCommandBuffer c) noexcept{stage_do([&]{auto i=stage_cmds.find(c);if(i!=stage_cmds.end())i->second.recording=false;});}
void stage_reset(VkCommandBuffer c) noexcept{stage_do([&]{auto i=stage_cmds.find(c);if(i!=stage_cmds.end()){stage_clear(i->second);i->second.recording=false;}});}
void stage_pool_clear(VkCommandPool p,bool destroy) noexcept{
    stage_do([&]{for(auto i=stage_cmds.begin();i!=stage_cmds.end();){if(i->second.pool!=p){++i;continue;}if(destroy)i=stage_cmds.erase(i);else{stage_clear(i->second);i->second.recording=false;++i;}}});
}
void stage_free(VkCommandPool p,uint32_t n,const VkCommandBuffer* c) noexcept{
    stage_do([&]{if(n>meta_object_limit||(n&&!c)){stage_bad=true;return;}for(uint32_t j=0;j<n;j++){auto i=stage_cmds.find(c[j]);if(i!=stage_cmds.end()){if(i->second.pool!=p){stage_bad=true;return;}stage_cmds.erase(i);}}});
}
void stage_invalidate(VkCommandBuffer c) noexcept{stage_do([&]{auto i=stage_cmds.find(c);if(i!=stage_cmds.end())stage_clear(i->second);});}
void stage_pipeline_bind(VkCommandBuffer c,const std::shared_ptr<const int>& token) noexcept{
    stage_do([&]{auto i=stage_cmds.find(c);if(i!=stage_cmds.end()&&i->second.recording)i->second.pipeline=token;});
}
void stage_bind(VkCommandBuffer c,VkPipelineBindPoint point,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* sets,uint32_t nd) noexcept{
    if(point!=VK_PIPELINE_BIND_POINT_GRAPHICS)return;
    stage_do([&]{
        auto it=stage_cmds.find(c);if(it==stage_cmds.end()||!it->second.recording)return;
        auto& q=it->second;auto p=stage_pls.find(l);
        auto reject=[&]{q.bound.clear();q.layout.reset();};
        if(p==stage_pls.end()||!p->second->supported||!n||!sets||first>=32||n>32-first||first+n>p->second->sets.size()||nd>4096){reject();return;}
        uint64_t dynamic=0;std::vector<StageBound> rows;
        for(uint32_t j=0;j<n;j++){
            auto d=meta_sets.find(sets[j]);auto layout=p->second->sets[first+j];
            if(d==meta_sets.end()||!layout||d->second.layout!=layout){reject();return;}
            for(const auto& b:layout->bindings){auto t=static_cast<int64_t>(b.second.type);if(t<0||t>10||!b.second.count){reject();return;}if(b.second.type==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC||b.second.type==VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC)dynamic+=b.second.count;if(dynamic>4096){reject();return;}}
            rows.push_back({sets[j],d->second.generation});
        }
        if(dynamic!=nd){reject();return;}
        if(q.layout!=p->second){q.bound.clear();q.layout=p->second;}
        for(uint32_t j=0;j<n;j++)q.bound[first+j]=rows[j];
    });
}
void stage_one(const Stage& shader,uint32_t model,VkShaderStageFlags flag,const Pipeline& p,const StageCmd* q){
    stage_hit(STAGES);std::vector<StageRoot> roots;
    if(!shader.code||!stage_parse_ubo(*shader.code,model,shader.entry,roots)){stage_hit(PARSE_UNSUPPORTED);return;}
    stage_hit(PARSED);
    for(const auto& root:roots){
        stage_hit(ROOTS);StageMetric verdict=ROOT_MATCH;
        VkDescriptorType type=VK_DESCRIPTOR_TYPE_MAX_ENUM;
        if(root.collision)verdict=ROOT_COLLISION;
        else if(!p.stage_layout||!p.stage_token)verdict=ROOT_NO_PIPE;
        else if(!q||!q->recording)verdict=ROOT_NO_COMMAND;
        else if(q->pipeline!=p.stage_token)verdict=ROOT_PIPELINE_STALE;
        else if(!p.stage_layout->supported||root.set>=p.stage_layout->sets.size()||!p.stage_layout->sets[root.set]||!p.stage_layout->sets[root.set]->supported)verdict=ROOT_LAYOUT_UNSUPPORTED;
        else if(q->layout&&q->layout!=p.stage_layout)verdict=ROOT_LAYOUT_DIFFERENT;
        else{
            auto b=q->bound.find(root.set);
            if(b==q->bound.end())verdict=ROOT_NO_SET;
            else{
                auto d=meta_sets.find(b->second.set);auto l=p.stage_layout->sets[root.set];
                if(d==meta_sets.end()||d->second.generation!=b->second.generation)verdict=ROOT_STALE_SET;
                else if(d->second.layout!=l)verdict=ROOT_LAYOUT_DIFFERENT;
                else{
                    auto k=l->bindings.find(root.binding);
                    if(k==l->bindings.end())verdict=ROOT_NO_BINDING;
                    else{
                        type=k->second.type;
                        if((type!=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER&&type!=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC)||k->second.immutable)verdict=ROOT_TYPE;
                        else if(k->second.count!=root.count)verdict=ROOT_COUNT;
                        else if((k->second.stages&flag)!=flag)verdict=ROOT_VISIBILITY;
                    }
                }
            }
        }
        stage_hit(verdict);
        if(verdict==ROOT_MATCH){stage_hit(MATCH_SLOTS,root.count);stage_hit(type==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC?DYNAMIC_SLOTS:STATIC_SLOTS,root.count);stage_hit(flag==VK_SHADER_STAGE_VERTEX_BIT?VERTEX_MATCH_SLOTS:FRAGMENT_MATCH_SLOTS,root.count);}
    }
}
void stage_draw_record(VkCommandBuffer c,const Pipeline& p) noexcept{
    stage_do([&]{stage_hit(DRAWS);auto i=stage_cmds.find(c);auto q=i==stage_cmds.end()?nullptr:&i->second;if(q&&q->secondary)stage_hit(SECONDARY_DRAWS);stage_one(p.vertex,0,VK_SHADER_STAGE_VERTEX_BIT,p,q);stage_one(p.fragment,4,VK_SHADER_STAGE_FRAGMENT_BIT,p,q);});
}
void stage_authored_draw(VkCommandBuffer c,const Pipeline& p) noexcept{try{if(!stage_authored_path().empty())stage_draw_record(c,p);}catch(...){}}
std::string stage_report_locked(){
    stage_counts[STAGE_ERROR]=(stage_bad||meta_bad)?1:0;
    std::string s="GT_SH_STAGE_LAYOUT_PREFIX_V1\n";for(size_t i=0;i<STAGE_METRIC_COUNT;i++)s+=std::string(stage_names[i])+" "+std::to_string(stage_counts[i])+"\n";return s+"END 1\n";
}
void stage_finish_locked(){auto p=stage_authored_path();if(p.empty())return;auto s=stage_report_locked();if(stage_bad||s.size()>8192||!exclusive_write(p,s.data(),s.size()))meta_bad=true;}
bool stage_capture_locked(){
    if(!meta_original()||stage_bad||stage_counts[DRAWS]!=9)return false;
    auto s=stage_report_locked();return s.size()<=8192&&exclusive_write("/github/workspace/gt-mip-import-private/api-life-stage-layout-capture9.tsv",s.data(),s.size());
}
