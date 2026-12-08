// Strict bounded declaration-only SPIR-V UBO census. Not static-use or semantic proof.
struct StageRoot{uint32_t set,binding,count;bool collision=false;};
struct StageDecor{bool block=false,buffer=false,has_set=false,has_binding=false;uint32_t set=0,binding=0;};
struct StageType{uint32_t op,a=0,b=0;};
bool stage_parse_ubo(const std::vector<uint32_t>& w,uint32_t model,const std::string& entry,std::vector<StageRoot>& out){
    out.clear();
    if(w.size()<5||w.size()>262144||w[0]!=0x07230203||w[3]<2||w[3]>1048576||w[4]||entry.empty()||entry.size()>128)return false;
    auto id=[&](uint32_t x){return x&&x<w[3];};
    std::unordered_map<uint32_t,StageDecor> dec;
    std::unordered_map<uint32_t,StageType> types;
    std::unordered_map<uint32_t,std::pair<uint32_t,uint32_t>> constants;
    std::vector<std::pair<uint32_t,uint32_t>> vars;
    uint32_t entries=0;
    for(size_t i=5;i<w.size();){
        uint32_t n=w[i]>>16,op=w[i]&65535u;if(!n||n>w.size()-i)return false;
        const uint32_t* p=w.data()+i;
        if(op==15){
            if(n<4||p[1]!=model||!id(p[2])||++entries!=1)return false;
            std::string name;bool end=false;
            for(uint32_t j=3;j<n&&!end;j++)for(uint32_t b=0;b<4;b++){
                char c=char((p[j]>>(8*b))&255u);
                if(!c){end=true;break;}
                if(name.size()>=128)return false;name+=c;
            }
            if(!end||name!=entry)return false;
        }else if(op==73||op==74||op==75||op==332)return false;
        else if(op==71){
            if(n<3||!id(p[1]))return false;
            if(p[2]==2||p[2]==3||p[2]==33||p[2]==34){
                auto& d=dec[p[1]];
                if(p[2]==2||p[2]==3){if(n!=3||d.block||d.buffer)return false;(p[2]==2?d.block:d.buffer)=true;}
                else{if(n!=4)return false;bool& have=p[2]==33?d.has_binding:d.has_set;if(have)return false;have=true;(p[2]==33?d.binding:d.set)=p[3];}
            }
        }else if(op==21||op==28||op==29||op==30||op==32){
            if(n<2||!id(p[1]))return false;
            StageType t{op};
            if(op==21){if(n!=4)return false;t.a=p[2];t.b=p[3];}
            if(op==28||op==32){if(n!=4)return false;t.a=p[2];t.b=p[3];}
            if(op==29){if(n!=3)return false;t.a=p[2];}
            if(!types.emplace(p[1],t).second)return false;
        }else if(op==43){
            if(n<4||!id(p[1])||!id(p[2]))return false;
            if(n==4&&!constants.emplace(p[2],std::make_pair(p[1],p[3])).second)return false;
        }else if(op==59){
            if(n<4||!id(p[1])||!id(p[2]))return false;
            if(p[3]==2){if(vars.size()>=256)return false;vars.emplace_back(p[2],p[1]);}
        }
        if(dec.size()>32768||types.size()>32768||constants.size()>32768)return false;
        i+=n;
    }
    if(entries!=1)return false;
    std::unordered_set<uint32_t> seen;
    for(auto v:vars){
        if(!seen.insert(v.first).second)return false;
        auto ptr=types.find(v.second);if(ptr==types.end()||ptr->second.op!=32||ptr->second.a!=2)return false;
        auto t=types.find(ptr->second.b);if(t==types.end())return false;
        uint32_t count=1;
        if(t->second.op==28){
            auto len=constants.find(t->second.b);if(len==constants.end())return false;
            auto integer=types.find(len->second.first);
            if(integer==types.end()||integer->second.op!=21||integer->second.a!=32||integer->second.b>1||!len->second.second||len->second.second>4096)return false;
            count=len->second.second;t=types.find(t->second.a);if(t==types.end())return false;
        }
        if(t->second.op!=30)return false;
        auto block=dec.find(t->first);
        if(block==dec.end()||(!block->second.block&&!block->second.buffer))return false;
        if(block->second.buffer)continue; // legacy Uniform BufferBlock is not a UBO
        auto d=dec.find(v.first);
        if(d==dec.end()||!d->second.has_set||!d->second.has_binding)return false;
        out.push_back({d->second.set,d->second.binding,count,false});
    }
    for(size_t i=0;i<out.size();i++)for(size_t j=i+1;j<out.size();j++)
        if(out[i].set==out[j].set&&out[i].binding==out[j].binding)out[i].collision=out[j].collision=true;
    return true;
}
