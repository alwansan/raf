// Source-free unit tests for the authored descriptor reference tracker.
#include "descriptor_tracker.hpp"
#include <array>
#include <iostream>
#include <string>
using namespace wm02;
using K=Kind;using F=Fault;
void check(bool b){if(!b)throw std::runtime_error("assertion");}
template<class Fn>void rejects(F f,Fn fn){
    try{fn();}catch(const Rejected& e){check(e.fault==f);return;}
    throw std::runtime_error("missing_rejection");
}
struct Fixture{
    std::array<uint8_t,512> mem{};
    Tracker t{16};
    Fixture(bool coherent=true){
        for(size_t i=0;i<mem.size();++i)mem[i]=static_cast<uint8_t>(i%251);
        t.create_layout(1,{{5,K::opaque_static,1},{3,K::uniform_dynamic,1}});
        t.create_pipeline_layout(2,{1});t.create_descriptor_pool(3);
        t.allocate_set(4,3,1);t.allocate_set(5,3,1);
        t.allocate_memory(6,mem.size(),coherent);t.map_memory(6,16,WHOLE,mem.data()+16);
        t.create_buffer(7,256);t.bind_buffer_memory(7,6,32);
        t.write_uniform(4,{3,0},7,16,16);t.write_opaque(4,{5,0});
        t.copy(4,{3,0},5,{3,0},1);t.copy(4,{5,0},5,{5,0},1);
        t.write_uniform(4,{3,0},7,32,16);
        t.create_command_pool(8);t.allocate_command(9,8);
    }
    void start(){t.begin(9);}
    void bind(Handle set=5,uint32_t offset=32){t.bind_sets(9,2,0,{set},{offset});}
    void record(Handle set=5,uint32_t offset=32){start();bind(set,offset);t.record(9,2);t.end(9);}
    void pair(){start();bind(5,32);t.record(9,2);bind(4,48);t.record(9,2);t.end(9);}
};
void copied_update_submit(){
    Fixture f;f.pair();
    std::fill_n(f.mem.begin()+80,16,0xa1);std::fill_n(f.mem.begin()+112,16,0xb2);
    auto r=f.t.submit(9);check(r.size()==2);
    for(size_t i=0;i<r.size();++i){
        const auto& s=r[i];check(s.draw==i&&s.rows.size()==1&&s.opaque_slots==1&&s.coherent_host_snapshot_only&&!s.gpu_consumption_verified);
        const auto& a=s.rows[0];check(a.set==0&&a.binding==3&&a.element==0&&a.range==16);
        check(a.bytes==std::vector<uint8_t>(16,i?0xb2:0xa1));
    }
    rejects(F::invalid_command_state,[&]{f.t.submit(9);});
}
void dynamic_order(){
    Tracker t(16);std::array<uint8_t,512> mem{};for(size_t i=0;i<mem.size();++i)mem[i]=static_cast<uint8_t>(i%251);
    t.create_layout(1,{{9,K::uniform_dynamic,1},{3,K::uniform_dynamic,2},{1,K::uniform,1}});
    t.create_layout(2,{{0,K::uniform_dynamic,1}});
    t.create_pipeline_layout(3,{1,2});t.create_descriptor_pool(4);t.allocate_set(5,4,1);t.allocate_set(6,4,2);
    t.allocate_memory(7,512,true);t.map_memory(7,0,512,mem.data());t.create_buffer(8,480);t.bind_buffer_memory(8,7,16);
    t.write_uniform(5,{1,0},8,16,16);t.write_uniform(5,{3,0},8,32,16);t.write_uniform(5,{3,1},8,48,16);
    t.write_uniform(5,{9,0},8,64,16);t.write_uniform(6,{0,0},8,80,16);
    t.create_command_pool(9);t.allocate_command(10,9);t.begin(10);
    t.bind_sets(10,3,0,{5,6},{16,32,48,64});t.record(10,3);t.end(10);
    auto r=t.submit(10);check(r.size()==1&&r[0].rows.size()==5);
    std::array<size_t,5> expected{32,64,96,128,160};
    std::array<uint32_t,5> sets{0,0,0,0,1},bindings{1,3,3,9,0},elements{0,0,1,0,0};
    for(size_t i=0;i<5;++i){
        auto& a=r[0].rows[i];check(a.set==sets[i]&&a.binding==bindings[i]&&a.element==elements[i]);
        check(a.bytes==std::vector<uint8_t>(mem.begin()+expected[i],mem.begin()+expected[i]+16));
    }
}
void stale_set(){Fixture f;f.record();f.t.reset_descriptor_pool(3);f.t.allocate_set(5,3,1);rejects(F::stale_handle,[&]{f.t.submit(9);});}
void stale_buffer(){Fixture f;f.record();f.t.destroy_buffer(7);f.t.create_buffer(7,256);rejects(F::stale_handle,[&]{f.t.submit(9);});}
void stale_memory(){Fixture f;f.record();f.t.free_memory(6);f.t.allocate_memory(6,512,true);rejects(F::stale_handle,[&]{f.t.submit(9);});}
void changed_descriptor(){Fixture f;f.record();f.t.write_uniform(5,{3,0},7,48,16);rejects(F::descriptor_changed,[&]{f.t.submit(9);});}
void uninitialized(){Fixture f;f.t.allocate_set(12,3,1);f.record(12);rejects(F::uninitialized_descriptor,[&]{f.t.submit(9);});}
void no_map(){Fixture f;f.record();f.t.unmap_memory(6);rejects(F::unmapped_memory,[&]{f.t.submit(9);});}
void partial_map(){Fixture f;f.record();f.t.unmap_memory(6);f.t.map_memory(6,88,8,f.mem.data()+88);rejects(F::unmapped_memory,[&]{f.t.submit(9);});}
void noncoherent(){Fixture f(false);f.record();rejects(F::noncoherent_memory,[&]{f.t.submit(9);});}
void dynamic_bounds(){Fixture f;f.record(5,240);rejects(F::invalid_range,[&]{f.t.submit(9);});}
void dynamic_alignment(){
    Fixture f;f.start();
    rejects(F::invalid_dynamic_offsets,[&]{f.bind(5,1);});
    rejects(F::invalid_dynamic_offsets,[&]{f.t.bind_sets(9,2,0,{5},{});});
    rejects(F::invalid_dynamic_offsets,[&]{f.t.bind_sets(9,2,0,{5},{32,48});});
}
void incompatible_binding(){
    Fixture f;f.start();f.t.create_layout(12,{{3,K::uniform_dynamic,1},{5,K::opaque_static,1}});f.t.allocate_set(13,3,12);
    rejects(F::invalid_layout,[&]{f.t.bind_sets(9,2,0,{13},{32});});
    rejects(F::unsupported_bind,[&]{f.t.bind_sets(9,2,1,{5},{32});});
}
void reset_commands(){
    Fixture f;f.record();f.t.reset_command_pool(8);rejects(F::invalid_command_state,[&]{f.t.submit(9);});
    f.record();f.t.free_command(9,8);f.t.allocate_command(9,8);rejects(F::invalid_command_state,[&]{f.t.submit(9);});
    f.record();check(f.t.submit(9).size()==1);
}
void opaque_not_zero(){
    Fixture f;f.t.create_layout(12,{{0,K::opaque_static,1}});f.t.create_pipeline_layout(13,{12});
    f.t.allocate_set(14,3,12);f.t.write_opaque(14,{0,0});f.start();f.t.bind_sets(9,13,0,{14},{});f.t.record(9,13);f.t.end(9);
    rejects(F::unsupported_snapshot,[&]{f.t.submit(9);});
}
void copy_bounds(){
    Fixture f;rejects(F::unsupported_descriptor,[&]{f.t.copy(4,{3,0},5,{3,0},2);});
    rejects(F::unsupported_descriptor,[&]{f.t.copy(4,{3,0},4,{3,0},1);});
    rejects(F::unsupported_descriptor,[&]{f.t.copy(4,{5,0},5,{3,0},1);});
}
void unbound(){
    Fixture f;f.t.create_buffer(12,64);f.t.write_uniform(5,{3,0},12,0,16);f.record(5,0);
    rejects(F::unbound_buffer,[&]{f.t.submit(9);});
}
void whole_range(){
    Fixture f;f.t.write_uniform(5,{3,0},7,16,WHOLE);f.record(5,16);
    rejects(F::invalid_range,[&]{f.t.submit(9);});
}
int main(){
    const std::pair<const char*,void(*)()> cases[]={
        {"copied_update_submit",copied_update_submit},{"dynamic_order",dynamic_order},
        {"stale_set",stale_set},{"stale_buffer",stale_buffer},{"stale_memory",stale_memory},
        {"changed_descriptor",changed_descriptor},{"uninitialized",uninitialized},
        {"no_map",no_map},{"partial_map",partial_map},{"noncoherent",noncoherent},
        {"dynamic_bounds",dynamic_bounds},{"dynamic_alignment",dynamic_alignment},
        {"incompatible_binding",incompatible_binding},{"reset_commands",reset_commands},
        {"opaque_not_zero",opaque_not_zero},{"copy_bounds",copy_bounds},{"unbound",unbound},
        {"whole_range",whole_range}};
    for(auto c:cases){try{c.second();}catch(...){std::cerr<<"WM02_TRACKER_CONTROL_FAILED="<<c.first<<"\n";return 2;}}
    std::cout<<"WM02_DESCRIPTOR_TRACKER_CONTROLS {\"status\":\"AUTHORED_WM02_DESCRIPTOR_TRACKER_CONTROLS\",\"controls\":"<<std::size(cases)<<",\"failures\":0,\"generation_reuse_rejected\":true,\"dynamic_array_order_verified\":true,\"post_record_host_mutation_snapshot_verified\":true,\"uninitialized_and_opaque_not_zero\":true,\"noncoherent_rejected\":true,\"vulkan_interception_verified\":false,\"actual_gpu_values_verified\":false,\"game_runtime\":false,\"XAPK\":false}\n";
}
