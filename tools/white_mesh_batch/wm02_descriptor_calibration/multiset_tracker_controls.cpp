#include "descriptor_tracker.hpp"
#include "descriptor_tracker_multiset.hpp"
#include <array>
#include <iostream>
namespace M=wm02_multiset;
void check(bool b){if(!b)throw std::runtime_error("control");}
template<class Fn>void rejects(M::Fault f,Fn fn){try{fn();}catch(const M::Rejected& e){check(e.fault==f);return;}throw std::runtime_error("missing_rejection");}
using Memory=std::array<uint8_t,512>;
template<class T,class K>void setup(T& t,Memory& mem,K){
    t.create_layout(1,{{3,K::uniform_dynamic,2},{0,K::uniform,1}});
    t.create_layout(2,{{5,K::uniform_dynamic,1}});
    t.create_layout(3,{{0,K::opaque_static,1}});
    t.create_pipeline_layout(4,{1,2,3});t.create_descriptor_pool(5);
    t.allocate_set(6,5,1);t.allocate_set(7,5,2);t.allocate_set(8,5,3);t.allocate_set(9,5,2);
    t.allocate_memory(10,mem.size(),true);t.map_memory(10,16,mem.size()-16,mem.data()+16);
    t.create_buffer(11,448);t.bind_buffer_memory(11,10,32);
    t.write_uniform(6,{0,0},11,0,16);t.write_uniform(6,{3,0},11,16,16);
    t.write_uniform(6,{3,1},11,32,16);t.write_uniform(7,{5,0},11,48,16);
    t.write_uniform(9,{5,0},11,80,16);t.write_opaque(8,{0,0});
    t.create_command_pool(12);t.allocate_command(13,12);t.begin(13);
}
void partial(M::Tracker& t){t.bind_sets(13,4,1,{7,8},{64});t.bind_sets(13,4,0,{6},{16,32});}
void parity(){
    wm02::Tracker original(16);M::Tracker t(16);Memory a{},b{};
    setup(original,a,wm02::Kind::uniform);setup(t,b,M::Kind::uniform);
    t.bind_sets(13,4,1,{7,8},{64});rejects(M::Fault::unsupported_bind,[&]{t.record(13,4);});
    t.bind_sets(13,4,0,{6},{16,32});
    original.bind_sets(13,4,0,{6,7,8},{16,32,64});
    original.record(13,4);t.record(13,4);
    t.bind_sets(13,4,1,{9},{80});
    rejects(M::Fault::invalid_dynamic_offsets,[&]{t.bind_sets(13,4,0,{6,7},{16,32});});
    original.bind_sets(13,4,0,{6,9,8},{16,32,80});
    original.record(13,4);t.record(13,4);original.end(13);t.end(13);
    for(size_t i=0;i<a.size();++i)a[i]=b[i]=static_cast<uint8_t>(i%251);
    auto x=original.submit(13);auto y=t.submit(13);check(x.size()==2&&y.size()==2);
    const std::array<size_t,4> offsets0{32,64,96,144},offsets1{32,64,96,192};
    for(size_t i=0;i<2;++i){
        check(x[i].draw==y[i].draw&&y[i].opaque_slots==1&&x[i].opaque_slots==1&&y[i].rows.size()==4&&x[i].rows.size()==4);
        check(y[i].coherent_host_snapshot_only&&!y[i].gpu_consumption_verified);
        for(size_t j=0;j<4;++j){const auto& p=x[i].rows[j];const auto& q=y[i].rows[j];
            check(p.set==q.set&&p.binding==q.binding&&p.element==q.element&&p.range==q.range&&p.bytes==q.bytes);
            auto off=(i?offsets1:offsets0)[j];check(q.bytes==std::vector<uint8_t>(b.begin()+off,b.begin()+off+16));
        }
    }
}
void stale_before_record(){
    M::Tracker t(16);Memory m{};setup(t,m,M::Kind::uniform);partial(t);
    t.write_uniform(7,{5,0},11,64,16);rejects(M::Fault::descriptor_changed,[&]{t.record(13,4);});
    t.bind_sets(13,4,1,{7},{64});t.record(13,4);
    t.free_set(7,5);t.allocate_set(7,5,2);t.write_uniform(7,{5,0},11,48,16);
    rejects(M::Fault::descriptor_changed,[&]{t.record(13,4);});
    t.end(13);rejects(M::Fault::stale_handle,[&]{t.submit(13);});
}
void stale_after_record(){
    M::Tracker t(16);Memory m{};setup(t,m,M::Kind::uniform);partial(t);t.record(13,4);t.end(13);
    t.write_uniform(7,{5,0},11,64,16);rejects(M::Fault::descriptor_changed,[&]{t.submit(13);});
}
void reset_and_layout(){
    M::Tracker t(16);Memory m{};setup(t,m,M::Kind::uniform);partial(t);
    t.create_pipeline_layout(14,{1,2,3});rejects(M::Fault::invalid_layout,[&]{t.bind_sets(13,14,1,{9},{80});});
    t.record(13,4);t.end(13);check(t.submit(13).size()==1);
    t.reset_command_pool(12);t.begin(13);t.bind_sets(13,14,1,{9,8},{80});
    rejects(M::Fault::unsupported_bind,[&]{t.record(13,14);});
    t.bind_sets(13,14,0,{6},{16,32});t.record(13,14);t.end(13);check(t.submit(13).size()==1);
}
int main(){
    try{parity();stale_before_record();stale_after_record();reset_and_layout();}
    catch(...){std::cerr<<"WM02_MULTISET_TRACKER_CONTROLS FAIL\n";return 2;}
    std::cout<<"WM02_MULTISET_TRACKER_CONTROLS PASS 4/4; host snapshot parity only; no GPU claim\n";
}
