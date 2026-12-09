#pragma once
// Authored WM02 descriptor-state reference model. Not a Vulkan layer yet.
// Strict subset: full compatible set binding, static/dynamic UBOs, opaque
// static descriptors, coherent mapped host memory, explicit submit boundary.
// External synchronization and valid mapped pointer lifetime are the caller's
// responsibility. A snapshot is NOT proof of GPU consumption.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <stdexcept>
#include <utility>
#include <vector>

namespace wm02 {
using Handle=uint64_t;
using Size=uint64_t;
constexpr Size WHOLE=std::numeric_limits<Size>::max();
constexpr Size MAX_BYTES=1024*1024,MAX_ROW=64*1024;
constexpr size_t MAX_OBJECTS=16384,MAX_SLOTS=4096,MAX_DRAWS=256;
enum class Fault {
    invalid_handle,duplicate_handle,stale_handle,capacity,invalid_layout,
    unsupported_bind,unsupported_descriptor,uninitialized_descriptor,
    invalid_range,invalid_dynamic_offsets,invalid_command_state,
    descriptor_changed,unbound_buffer,unmapped_memory,noncoherent_memory,
    unsupported_snapshot
};
struct Rejected:std::exception {
    Fault fault;explicit Rejected(Fault f):fault(f){}
    const char* what()const noexcept override{return "wm02_reference_model_rejected";}
};
inline void need(bool b,Fault f){if(!b)throw Rejected(f);}
inline bool within(Size off,Size len,Size bound){return off<=bound&&len<=bound-off;}
struct Ref{
    Handle handle=0;uint64_t generation=0;
    bool operator==(const Ref& b)const{return handle==b.handle&&generation==b.generation;}
    bool operator!=(const Ref& b)const{return !(*this==b);}
};
template<class T>class Objects {
    struct Entry{uint64_t generation;T data;};
    std::map<Handle,Entry> objects;
    uint64_t serial=0;
public:
    Ref add(Handle h,T data){
        need(h!=0,Fault::invalid_handle);need(!objects.count(h),Fault::duplicate_handle);
        need(objects.size()<MAX_OBJECTS&&serial<WHOLE,Fault::capacity);
        objects.emplace(h,Entry{++serial,std::move(data)});return {h,serial};
    }
    Ref ref(Handle h)const{
        auto i=objects.find(h);need(i!=objects.end(),Fault::invalid_handle);return {h,i->second.generation};
    }
    T& at(Ref r){
        auto i=objects.find(r.handle);need(i!=objects.end()&&i->second.generation==r.generation,Fault::stale_handle);return i->second.data;
    }
    const T& at(Ref r)const{
        auto i=objects.find(r.handle);need(i!=objects.end()&&i->second.generation==r.generation,Fault::stale_handle);return i->second.data;
    }
    T& get(Handle h){return at(ref(h));}
    const T& get(Handle h)const{return at(ref(h));}
    void erase(Handle h){need(objects.erase(h)==1,Fault::invalid_handle);}
    template<class Pred>void erase_if(Pred pred){
        for(auto i=objects.begin();i!=objects.end();){if(pred(i->second.data))i=objects.erase(i);else ++i;}
    }
    template<class Fn>void each(Fn fn){for(auto& e:objects)fn(e.second.data);}
};
enum class Kind{uniform,uniform_dynamic,opaque_static};
struct Binding{uint32_t number;Kind kind;uint32_t count;};
using Slot=std::pair<uint32_t,uint32_t>;
struct SnapshotRow{
    uint32_t set,binding,element;Size range;
    std::vector<uint8_t> bytes; // runner-private only; never print these
};
struct Snapshot{
    uint32_t draw;size_t opaque_slots=0;
    std::vector<SnapshotRow> rows;
    bool coherent_host_snapshot_only=true;
    bool gpu_consumption_verified=false;
};
class Tracker{
    struct Layout{std::map<uint32_t,Binding> bindings;};
    struct PipelineLayout{std::vector<Ref> layouts;};
    struct Pool{};
    struct Memory{Size size;bool coherent;Size map_offset=0,map_size=0;const uint8_t* pointer=nullptr;};
    struct Buffer{Size size;Ref memory{};Size memory_offset=0;};
    struct Descriptor{Kind kind;Ref buffer{};Size offset=0,range=0;};
    struct Set{Ref pool,layout;uint64_t revision=0;std::map<Slot,Descriptor> slots;};
    struct BoundSet{Ref set;uint64_t revision;std::map<Slot,Size> dynamic;};
    struct Draw{Ref pipeline;std::vector<BoundSet> sets;};
    enum class State{initial,recording,executable,submitted};
    struct Command{Ref pool;State state=State::initial;Ref pipeline{};std::vector<BoundSet> bound;std::vector<Draw> draws;};
    Objects<Layout> layouts;
    Objects<PipelineLayout> pipelines;
    Objects<Pool> descriptor_pools,command_pools;
    Objects<Memory> memories;
    Objects<Buffer> buffers;
    Objects<Set> sets;
    Objects<Command> commands;
    Size alignment;
    static bool numeric(Kind k){return k==Kind::uniform||k==Kind::uniform_dynamic;}
    const Binding& binding(const Set& s,Slot pos)const{
        descriptor_pools.at(s.pool);const auto& l=layouts.at(s.layout);
        auto i=l.bindings.find(pos.first);
        need(i!=l.bindings.end()&&pos.second<i->second.count,Fault::invalid_layout);return i->second;
    }
    static void bump(Set& s){need(s.revision<WHOLE,Fault::capacity);++s.revision;}
    void put(Set& s,Slot pos,Descriptor d){
        need(binding(s,pos).kind==d.kind,Fault::unsupported_descriptor);
        s.slots[pos]=d;bump(s);
    }
    const Descriptor& value(const Set& s,Slot pos)const{
        const auto& b=binding(s,pos);auto i=s.slots.find(pos);
        need(i!=s.slots.end(),Fault::uninitialized_descriptor);
        need(i->second.kind==b.kind,Fault::unsupported_descriptor);return i->second;
    }
    Command& recording(Handle h){
        auto& c=commands.get(h);command_pools.at(c.pool);
        need(c.state==State::recording,Fault::invalid_command_state);return c;
    }
    static void clear(Command& c){c.state=State::initial;c.pipeline={};c.bound.clear();c.draws.clear();}
public:
    explicit Tracker(Size uniform_alignment):alignment(uniform_alignment){
        need(alignment>0&&alignment<=MAX_ROW,Fault::invalid_range);
    }
    void create_layout(Handle h,const std::vector<Binding>& bs){
        Layout l;size_t count=0;
        for(auto b:bs){
            need(b.count>0&&b.count<=MAX_SLOTS&&count<=MAX_SLOTS-b.count,Fault::capacity);
            need(numeric(b.kind)||b.kind==Kind::opaque_static,Fault::unsupported_descriptor);
            need(l.bindings.emplace(b.number,b).second,Fault::invalid_layout);count+=b.count;
        }
        layouts.add(h,std::move(l));
    }
    void destroy_layout(Handle h){layouts.erase(h);}
    void create_pipeline_layout(Handle h,const std::vector<Handle>& ls){
        need(ls.size()<=32,Fault::capacity);PipelineLayout p;
        for(auto l:ls)p.layouts.push_back(layouts.ref(l));
        pipelines.add(h,std::move(p));
    }
    void destroy_pipeline_layout(Handle h){pipelines.erase(h);}
    void create_descriptor_pool(Handle h){descriptor_pools.add(h,{});}
    void reset_descriptor_pool(Handle h){
        auto r=descriptor_pools.ref(h);sets.erase_if([&](const Set& s){return s.pool==r;});
    }
    void destroy_descriptor_pool(Handle h){reset_descriptor_pool(h);descriptor_pools.erase(h);}
    void allocate_set(Handle h,Handle pool,Handle layout){
        sets.add(h,Set{descriptor_pools.ref(pool),layouts.ref(layout)});
    }
    void free_set(Handle h,Handle pool){
        auto r=descriptor_pools.ref(pool);need(sets.get(h).pool==r,Fault::invalid_handle);sets.erase(h);
    }
    void allocate_memory(Handle h,Size size,bool coherent){
        need(size>0,Fault::invalid_range);memories.add(h,Memory{size,coherent});
    }
    void free_memory(Handle h){memories.erase(h);}
    void map_memory(Handle h,Size offset,Size length,const uint8_t* pointer){
        auto& m=memories.get(h);need(m.pointer==nullptr&&pointer!=nullptr&&offset<=m.size,Fault::invalid_range);
        if(length==WHOLE)length=m.size-offset;
        need(length>0&&within(offset,length,m.size),Fault::invalid_range);
        m.map_offset=offset;m.map_size=length;m.pointer=pointer;
    }
    void unmap_memory(Handle h){
        auto& m=memories.get(h);need(m.pointer!=nullptr,Fault::unmapped_memory);
        m.pointer=nullptr;m.map_offset=m.map_size=0;
    }
    void create_buffer(Handle h,Size size){need(size>0,Fault::invalid_range);buffers.add(h,Buffer{size});}
    void destroy_buffer(Handle h){buffers.erase(h);}
    void bind_buffer_memory(Handle h,Handle memory,Size offset){
        auto& b=buffers.get(h);auto r=memories.ref(memory);const auto& m=memories.at(r);
        need(!b.memory.handle&&within(offset,b.size,m.size),Fault::invalid_range);
        b.memory=r;b.memory_offset=offset;
    }
    void write_uniform(Handle set,Slot pos,Handle buffer,Size offset,Size range){
        auto& s=sets.get(set);auto k=binding(s,pos).kind;need(numeric(k),Fault::unsupported_descriptor);
        auto r=buffers.ref(buffer);const auto& b=buffers.at(r);
        need(offset<b.size&&offset%alignment==0,Fault::invalid_range);
        if(range==WHOLE)range=b.size-offset;
        need(range>0&&within(offset,range,b.size),Fault::invalid_range);
        put(s,pos,Descriptor{k,r,offset,range});
    }
    void write_opaque(Handle set,Slot pos){put(sets.get(set),pos,Descriptor{Kind::opaque_static});}
    void copy(Handle source,Slot from,Handle destination,Slot to,uint32_t count){
        // Deliberately reject cross-binding/overlapping copies, not guess.
        const auto& s=sets.get(source);auto& d=sets.get(destination);
        const auto& a=binding(s,from);const auto& b=binding(d,to);
        need(count>0&&count<=a.count-from.second&&count<=b.count-to.second&&a.kind==b.kind,Fault::unsupported_descriptor);
        if(source==destination&&from.first==to.first)
            need(from.second+count<=to.second||to.second+count<=from.second,Fault::unsupported_descriptor);
        std::vector<Descriptor> tmp;
        for(uint32_t i=0;i<count;++i)tmp.push_back(value(s,{from.first,from.second+i}));
        for(uint32_t i=0;i<count;++i)put(d,{to.first,to.second+i},tmp[i]);
    }
    void create_command_pool(Handle h){command_pools.add(h,{});}
    void allocate_command(Handle h,Handle pool){commands.add(h,Command{command_pools.ref(pool)});}
    void free_command(Handle h,Handle pool){
        need(commands.get(h).pool==command_pools.ref(pool),Fault::invalid_handle);commands.erase(h);
    }
    void reset_command_pool(Handle h){
        auto r=command_pools.ref(h);commands.each([&](Command& c){if(c.pool==r)clear(c);});
    }
    void destroy_command_pool(Handle h){
        auto r=command_pools.ref(h);commands.erase_if([&](const Command& c){return c.pool==r;});command_pools.erase(h);
    }
    void reset_command(Handle h){auto& c=commands.get(h);command_pools.at(c.pool);clear(c);}
    void begin(Handle h){
        auto& c=commands.get(h);command_pools.at(c.pool);
        need(c.state==State::initial,Fault::invalid_command_state);c.state=State::recording;
    }
    void bind_sets(Handle command,Handle pipeline,uint32_t first,const std::vector<Handle>& ids,const std::vector<uint32_t>& dynamic){
        auto& c=recording(command);auto pr=pipelines.ref(pipeline);const auto& p=pipelines.at(pr);
        need(first==0&&ids.size()==p.layouts.size(),Fault::unsupported_bind);
        std::vector<BoundSet> bound;size_t cursor=0;
        for(size_t i=0;i<ids.size();++i){
            auto sr=sets.ref(ids[i]);const auto& s=sets.at(sr);descriptor_pools.at(s.pool);
            need(s.layout==p.layouts[i],Fault::invalid_layout);
            const auto& l=layouts.at(s.layout);BoundSet bs{sr,s.revision,{}};
            // Vulkan dynamic offsets ordered by set, then ascending binding, then array element.
            for(const auto& it:l.bindings)if(it.second.kind==Kind::uniform_dynamic)
                for(uint32_t j=0;j<it.second.count;++j){
                    need(cursor<dynamic.size()&&dynamic[cursor]%alignment==0,Fault::invalid_dynamic_offsets);
                    bs.dynamic[{it.first,j}]=dynamic[cursor++];
                }
            bound.push_back(std::move(bs));
        }
        need(cursor==dynamic.size(),Fault::invalid_dynamic_offsets);
        c.pipeline=pr;c.bound=std::move(bound);
    }
    void record(Handle command,Handle pipeline){
        auto& c=recording(command);auto pr=pipelines.ref(pipeline);const auto& p=pipelines.at(pr);
        need(c.pipeline==pr&&c.bound.size()==p.layouts.size(),Fault::unsupported_bind);
        need(c.draws.size()<MAX_DRAWS,Fault::capacity);
        for(const auto& bs:c.bound){
            const auto& s=sets.at(bs.set);need(s.revision==bs.revision,Fault::descriptor_changed);
        }
        c.draws.push_back(Draw{pr,c.bound});
    }
    void end(Handle command){auto& c=recording(command);c.state=State::executable;}
    std::vector<Snapshot> submit(Handle command){
        auto& c=commands.get(command);command_pools.at(c.pool);
        need(c.state==State::executable&&!c.draws.empty(),Fault::invalid_command_state);
        std::vector<Snapshot> result;Size bytes=0;
        for(const auto& draw:c.draws){
            const auto& p=pipelines.at(draw.pipeline);need(p.layouts.size()==draw.sets.size(),Fault::invalid_layout);
            Snapshot snap{static_cast<uint32_t>(result.size()),0,{}};
            for(size_t si=0;si<draw.sets.size();++si){
                const auto& bs=draw.sets[si];const auto& s=sets.at(bs.set);descriptor_pools.at(s.pool);
                need(s.revision==bs.revision,Fault::descriptor_changed);
                need(s.layout==p.layouts[si],Fault::invalid_layout);const auto& l=layouts.at(s.layout);
                for(const auto& it:l.bindings)for(uint32_t j=0;j<it.second.count;++j){
                    Slot pos{it.first,j};const auto& d=value(s,pos);
                    if(!numeric(d.kind)){++snap.opaque_slots;continue;}
                    const auto& b=buffers.at(d.buffer);
                    need(b.memory.handle!=0,Fault::unbound_buffer);
                    const auto& m=memories.at(b.memory);
                    Size dyn=0;
                    if(d.kind==Kind::uniform_dynamic){auto di=bs.dynamic.find(pos);need(di!=bs.dynamic.end(),Fault::invalid_dynamic_offsets);dyn=di->second;}
                    need(within(d.offset,dyn,b.size),Fault::invalid_range);
                    Size off=d.offset+dyn;need(within(off,d.range,b.size),Fault::invalid_range);
                    need(within(b.memory_offset,off,m.size),Fault::invalid_range);off+=b.memory_offset;
                    need(within(off,d.range,m.size),Fault::invalid_range);
                    need(m.coherent,Fault::noncoherent_memory);need(m.pointer!=nullptr,Fault::unmapped_memory);
                    need(off>=m.map_offset&&within(off-m.map_offset,d.range,m.map_size),Fault::unmapped_memory);
                    need(d.range<=MAX_ROW&&within(bytes,d.range,MAX_BYTES),Fault::capacity);
                    need(off-m.map_offset<=std::numeric_limits<size_t>::max(),Fault::invalid_range);
                    SnapshotRow row{static_cast<uint32_t>(si),it.first,j,d.range,{}};
                    row.bytes.resize(static_cast<size_t>(d.range));
                    std::memcpy(row.bytes.data(),m.pointer+static_cast<size_t>(off-m.map_offset),row.bytes.size());
                    bytes+=d.range;snap.rows.push_back(std::move(row));
                }
            }
            need(!snap.rows.empty(),Fault::unsupported_snapshot);result.push_back(std::move(snap));
        }
        c.state=State::submitted;return result;
    }
};
} // namespace wm02
