#pragma once
// Source-free, strict same-layout partial descriptor binding plan.
// No Vulkan interception, memory reads, or GPU-consumption claims.
#include <cstdint>
#include <optional>
#include <stdexcept>
#include <vector>

namespace wm02_partial {
struct Token {
    uint64_t handle=0, generation=0;
    bool valid() const { return handle!=0 && generation!=0; }
    bool operator==(const Token& o) const { return handle==o.handle && generation==o.generation; }
};
struct LayoutSlot { Token layout; uint32_t dynamic_count=0; };
struct SetRef { Token set, layout; uint64_t revision=0; };
struct Binding { SetRef ref; std::vector<uint32_t> dynamic; };
enum class Fault { layout, range, offsets, incomplete, stale, capacity };
struct Rejected : std::exception { Fault fault; explicit Rejected(Fault f):fault(f){} };
inline void need(bool b,Fault f){if(!b)throw Rejected(f);}
class Plan {
    Token pipeline_{};
    std::vector<LayoutSlot> layout_;
    std::vector<std::optional<Binding>> bound_;
    uint32_t alignment_;
public:
    explicit Plan(uint32_t alignment):alignment_(alignment){need(alignment>0&&alignment<=65536,Fault::offsets);}
    void reset(){pipeline_={};layout_.clear();bound_.clear();}
    void select(Token pipeline,const std::vector<LayoutSlot>& layout){
        need(pipeline.valid(),Fault::layout);
        need(layout.size()<=32,Fault::capacity);
        uint32_t count=0;
        for(const auto& s:layout){need(s.layout.valid(),Fault::layout);need(s.dynamic_count<=4096-count,Fault::capacity);count+=s.dynamic_count;}
        // Do not infer compatibility between different layout generations.
        if(pipeline_.valid()){
            need(pipeline_==pipeline&&layout_.size()==layout.size(),Fault::layout);
            for(size_t i=0;i<layout.size();++i)need(layout_[i].layout==layout[i].layout&&layout_[i].dynamic_count==layout[i].dynamic_count,Fault::layout);
            return;
        }
        auto next_layout=layout;
        std::vector<std::optional<Binding>> next_bound(layout.size());
        layout_.swap(next_layout);bound_.swap(next_bound);pipeline_=pipeline;
    }
    void bind(Token pipeline,uint32_t first,const std::vector<SetRef>& sets,const std::vector<uint32_t>& offsets){
        need(pipeline_.valid()&&pipeline_==pipeline,Fault::layout);
        need(!sets.empty()&&first<=layout_.size()&&sets.size()<=layout_.size()-first,Fault::range);
        need(offsets.size()<=4096,Fault::capacity);
        auto next=bound_;size_t cursor=0;
        for(size_t j=0;j<sets.size();++j){
            const auto& s=sets[j];const auto& expected=layout_[first+j];
            need(s.set.valid()&&s.layout==expected.layout,Fault::layout);
            need(expected.dynamic_count<=offsets.size()-cursor,Fault::offsets);
            Binding b{s,{}};
            for(uint32_t k=0;k<expected.dynamic_count;++k){auto n=offsets[cursor++];need(n%alignment_==0,Fault::offsets);b.dynamic.push_back(n);}
            next[first+j]=std::move(b);
        }
        need(cursor==offsets.size(),Fault::offsets);
        bound_.swap(next);
    }
    // Caller supplies live generation-qualified revisions at draw/submit time.
    // This rejects changed/reallocated sets rather than refreshing old binds.
    std::vector<Binding> complete(Token pipeline,const std::vector<SetRef>& live)const{
        need(pipeline_.valid()&&pipeline_==pipeline,Fault::layout);
        need(live.size()==bound_.size(),Fault::incomplete);
        std::vector<Binding> result;
        for(size_t i=0;i<bound_.size();++i){
            need(bound_[i].has_value(),Fault::incomplete);const auto& b=*bound_[i];
            need(b.ref.set==live[i].set&&b.ref.layout==live[i].layout&&b.ref.revision==live[i].revision,Fault::stale);
            result.push_back(b);
        }
        return result;
    }
};
} // namespace wm02_partial
