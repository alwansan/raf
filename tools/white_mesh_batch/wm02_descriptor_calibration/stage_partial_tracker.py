"""Generate an isolated partial-bind tracker from exact authored source blobs."""
import argparse
import hashlib
from pathlib import Path

BASE = "392fd97183366689b2375874c33a7bafd55a08aa"
PLAN = "fd1e8e0add22a8d1d32f1364523cba9b157d6c35"


def authenticated(path, expected):
    raw = path.read_bytes()
    if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != expected:
        raise ValueError("source_blob_mismatch")
    return raw.decode("utf-8")


def generate(root):
    source = authenticated(root / "descriptor_tracker.hpp", BASE)
    authenticated(root / "partial_bind_plan.hpp", PLAN)

    def replace(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("source_anchor_mismatch")
        source = source.replace(old, new)

    replace("namespace wm02 {", "namespace wm02_multiset {")
    replace("} // namespace wm02\n", "} // namespace wm02_multiset\n")
    replace("#include <vector>\n", '#include <vector>\n#include "partial_bind_plan.hpp"\n')
    replace("// Strict subset: full compatible set binding, static/dynamic UBOs, opaque",
            "// Strict subset: partial binds of one exact pipeline-layout generation, UBOs, opaque")
    replace("std::vector<BoundSet> bound;std::vector<Draw> draws;};",
            "std::optional<wm02_partial::Plan> plan;std::vector<Handle> partial_handles;std::vector<Draw> draws;};")
    replace("c.bound.clear();c.draws.clear();", "c.plan.reset();c.partial_handles.clear();c.draws.clear();")
    start = source.index("    void bind_sets(Handle command,")
    stop = source.index("    void end(Handle command)", start)
    if source[start:stop].count("void record(") != 1:
        raise ValueError("bind_record_anchor_mismatch")
    source = source[:start] + r'''    static wm02_partial::Token token(Ref r){return {r.handle,r.generation};}
    static Ref ref(wm02_partial::Token t){return {t.handle,t.generation};}
    [[noreturn]] static void partial_error(const wm02_partial::Rejected& e){
        using P=wm02_partial::Fault;
        switch(e.fault){
            case P::layout:throw Rejected(Fault::invalid_layout);
            case P::range:case P::incomplete:throw Rejected(Fault::unsupported_bind);
            case P::offsets:throw Rejected(Fault::invalid_dynamic_offsets);
            case P::stale:throw Rejected(Fault::descriptor_changed);
            case P::capacity:throw Rejected(Fault::capacity);
        }
        throw Rejected(Fault::unsupported_bind);
    }
    wm02_partial::SetRef live_set(Handle h)const{
        auto sr=sets.ref(h);const auto& s=sets.at(sr);
        descriptor_pools.at(s.pool);layouts.at(s.layout);
        return {token(sr),token(s.layout),s.revision};
    }
    void bind_sets(Handle command,Handle pipeline,uint32_t first,const std::vector<Handle>& ids,const std::vector<uint32_t>& dynamic){
        auto& c=recording(command);auto pr=pipelines.ref(pipeline);const auto& p=pipelines.at(pr);
        need(!ids.empty()&&first<=p.layouts.size()&&ids.size()<=p.layouts.size()-first,Fault::unsupported_bind);
        need(dynamic.size()<=MAX_SLOTS,Fault::capacity);
        // A failed bind must leave the preceding plan and its handles untouched.
        auto plan=c.plan.value_or(wm02_partial::Plan(static_cast<uint32_t>(alignment)));
        auto handles=c.partial_handles;
        if(!c.plan)handles.resize(p.layouts.size());
        std::vector<wm02_partial::LayoutSlot> slots;
        for(auto lr:p.layouts){
            const auto& l=layouts.at(lr);uint32_t count=0;
            for(const auto& it:l.bindings)if(it.second.kind==Kind::uniform_dynamic)count+=it.second.count;
            slots.push_back({token(lr),count});
        }
        std::vector<wm02_partial::SetRef> refs;
        for(auto h:ids)refs.push_back(live_set(h));
        try{plan.select(token(pr),slots);plan.bind(token(pr),first,refs,dynamic);}
        catch(const wm02_partial::Rejected& e){partial_error(e);}
        for(size_t i=0;i<ids.size();++i)handles[first+i]=ids[i];
        c.plan=std::move(plan);c.partial_handles=std::move(handles);c.pipeline=pr;
    }
    void record(Handle command,Handle pipeline){
        auto& c=recording(command);auto pr=pipelines.ref(pipeline);const auto& p=pipelines.at(pr);
        need(c.plan.has_value()&&c.pipeline==pr&&c.partial_handles.size()==p.layouts.size(),Fault::unsupported_bind);
        need(c.draws.size()<MAX_DRAWS,Fault::capacity);
        std::vector<wm02_partial::SetRef> live;
        for(auto h:c.partial_handles)live.push_back(h?live_set(h):wm02_partial::SetRef{});
        std::vector<wm02_partial::Binding> resolved;
        try{resolved=c.plan->complete(token(pr),live);}
        catch(const wm02_partial::Rejected& e){partial_error(e);}
        std::vector<BoundSet> bound;
        for(size_t i=0;i<resolved.size();++i){
            const auto& b=resolved[i];auto sr=ref(b.ref.set);const auto& s=sets.at(sr);
            need(s.layout==p.layouts[i]&&s.revision==b.ref.revision,Fault::descriptor_changed);
            BoundSet bs{sr,s.revision,{}};const auto& l=layouts.at(s.layout);size_t cursor=0;
            for(const auto& it:l.bindings)if(it.second.kind==Kind::uniform_dynamic)
                for(uint32_t j=0;j<it.second.count;++j){
                    need(cursor<b.dynamic.size(),Fault::invalid_dynamic_offsets);
                    bs.dynamic[{it.first,j}]=b.dynamic[cursor++];
                }
            need(cursor==b.dynamic.size(),Fault::invalid_dynamic_offsets);
            bound.push_back(std::move(bs));
        }
        // Copy generation-qualified descriptor references into the draw. The
        // unchanged submit path revalidates them and reads coherent host bytes.
        c.draws.push_back(Draw{pr,std::move(bound)});
    }
''' + source[stop:]
    return source


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        out.write(generate(args.root))
