// Authored declaration parser controls, not executable SPIR-V modules.
#include <cstdint>
#include <cstddef>
#include <string>
#include <vector>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <initializer_list>
#include <iostream>
#include <stdexcept>
#include "parser.inc"
using W=std::vector<uint32_t>;
void op(W& w,uint32_t code,std::initializer_list<uint32_t> args){w.push_back((uint32_t(args.size()+1)<<16)|code);w.insert(w.end(),args);}
W fixture(bool array=false,bool collision=false,uint32_t len=2,bool set=true,uint32_t deco=2,bool literal=true){
    W w={0x07230203,0x00010000,0,64,0};
    op(w,15,{4,1,0x6e69616d,0});
    op(w,21,{2,32,0});op(w,30,{3});
    if(deco)op(w,71,{3,deco});
    if(array){op(w,literal?43:50,{2,4,len});op(w,28,{5,3,4});}
    op(w,32,{6,2,array?5u:3u});op(w,59,{6,7,2});
    if(set)op(w,71,{7,34,0});
    op(w,71,{7,33,5});
    if(collision){op(w,59,{6,8,2});op(w,71,{8,34,0});op(w,71,{8,33,5});}
    return w;
}
int main(){
    size_t count=0;std::vector<StageRoot> r;
    auto parse=[&](const W& w,uint32_t model=4,const std::string& e="main"){return stage_parse_ubo(w,model,e,r);};
    auto ck=[&](bool v){if(!v)throw std::runtime_error("stage_parser_control");++count;};
    ck(parse(fixture())&&r.size()==1&&r[0].set==0&&r[0].binding==5&&r[0].count==1&&!r[0].collision);
    ck(parse(fixture(true))&&r.size()==1&&r[0].count==2);
    ck(parse(fixture(true,true))&&r.size()==2&&r[0].collision&&r[1].collision);
    ck(!parse(fixture(false,false,2,false)));
    ck(!parse(fixture(true,false,2,true,2,false)));
    ck(!parse(fixture(true,false,0)));
    ck(!parse(fixture(true,false,4097)));
    ck(!parse(fixture(false,false,2,true,0)));
    ck(parse(fixture(false,false,2,true,3))&&r.empty());
    ck(!parse(fixture(),0));
    ck(!parse(fixture(),4,"other"));
    auto w=fixture();op(w,73,{12});ck(!parse(w));
    w=fixture();op(w,71,{7,33,5});ck(!parse(w));
    w=fixture();op(w,15,{4,1,0x6e69616d,0});ck(!parse(w));
    w=fixture();w.pop_back();ck(!parse(w));
    w=fixture();w[3]=7;ck(!parse(w));
    std::cout<<"GT_SH_STAGE_PREFIX_NATIVE_PARSER_CONTROLS_PASS="<<count<<"\n";
}
