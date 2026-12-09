#include "partial_bind_plan.hpp"
#include <iostream>
using namespace wm02_partial;
void check(bool b){if(!b)throw std::runtime_error("control");}
template<class Fn>void rejects(Fault f,Fn fn){try{fn();}catch(const Rejected& e){check(e.fault==f);return;}throw std::runtime_error("missing_rejection");}
int main(){
    try{
        const Token pipe{1,1},l0{2,1},l1{3,1},l2{4,1};
        const SetRef a{{10,1},l0,3},b{{11,1},l1,4},c{{12,1},l2,5},d{{13,1},l1,6};
        const std::vector<LayoutSlot> layout{{l0,2},{l1,1},{l2,0}};
        Plan p(16);p.select(pipe,layout);
        p.bind(pipe,1,{b,c},{64});
        rejects(Fault::incomplete,[&]{p.complete(pipe,{a,b,c});});
        p.bind(pipe,0,{a},{16,32});
        auto first=p.complete(pipe,{a,b,c});
        check(first[0].dynamic==std::vector<uint32_t>({16,32})&&first[1].dynamic==std::vector<uint32_t>({64})&&first[2].dynamic.empty());
        p.bind(pipe,1,{d},{80});
        auto second=p.complete(pipe,{a,d,c});
        check(second[0].dynamic==first[0].dynamic&&second[1].dynamic==std::vector<uint32_t>({80})&&second[2].ref.set==c.set);
        check(first[1].ref.set==b.set&&first[1].dynamic==std::vector<uint32_t>({64}));
        rejects(Fault::offsets,[&]{p.bind(pipe,0,{a,d},{16,32});});
        check(p.complete(pipe,{a,d,c})[1].dynamic==second[1].dynamic);
        rejects(Fault::offsets,[&]{p.bind(pipe,1,{d},{1});});
        rejects(Fault::offsets,[&]{p.bind(pipe,2,{c},{16});});
        rejects(Fault::layout,[&]{p.bind(pipe,1,{a},{16});});
        rejects(Fault::range,[&]{p.bind(pipe,3,{a},{16,32});});
        auto changed=d;changed.revision++;
        rejects(Fault::stale,[&]{p.complete(pipe,{a,changed,c});});
        changed=d;changed.set.generation++;
        rejects(Fault::stale,[&]{p.complete(pipe,{a,changed,c});});
        rejects(Fault::layout,[&]{p.select({1,2},layout);});
        check(p.complete(pipe,{a,d,c})[0].ref.set==a.set);
        p.reset();p.select({1,2},layout);
        rejects(Fault::incomplete,[&]{p.complete({1,2},{a,d,c});});
        std::cout<<"WM02_PARTIAL_BIND_PLAN_CONTROLS PASS; source-free; no GPU claim\n";
    }catch(...){std::cerr<<"WM02_PARTIAL_BIND_PLAN_CONTROLS FAIL\n";return 2;}
}
