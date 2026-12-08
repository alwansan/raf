"""Compose window counters on calibrated layer, mark exact prior quality frames, authored native preflight fixture."""
from pathlib import Path
import sys
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("window_patch_anchor")
    return s.replace(a,b,1)
def layer(s,inc):
    s=once(s,"#include <cmath>","#include <cmath>\n#include <array>\n#include <cerrno>")
    a="template<class F>void sam_locked(F f) noexcept {try{if(sam_enabled()&&!sam_bad)f();}catch(...){sam_bad=true;}}"
    b="""template<class F>void sam_locked(F f) noexcept {
    try{
        if(!sam_enabled())return;
        auto root=sw_root();if(sam_bad){sw_fail(root);return;}
        auto label=sw_marker(root);if(sw_failed)return;
        auto old=sw_snapshot();f();if(sam_bad){sw_fail(root);return;}
        if(!label.empty())sw_emit(root,label,old);
    }catch(...){sam_bad=true;try{sw_fail(sw_root());}catch(...){}}
}"""
    return once(s,a,inc+"\n"+b)
def editor(s,inc):
    s=once(s,"    static int SHQualityWitness=-1;",inc+"\n    static int SHQualityWitness=-1;")
    s=once(s,"output[step]=DualPixels(cam,a,b,native,read);","output[step]=passes==1?SHQualityWindowPixels(cam,a,b,native,read,band,arm,step,\"first\"):DualPixels(cam,a,b,native,read);")
    s=once(s,"            QualitySettings.anisotropicFiltering=alternate;\n            Need(QualitySettings.anisotropicFiltering==alternate);\n            var changed=DualPixels(cam,a,b,native,read);\n            var repeat=DualPixels(cam,a,b,native,read);","            var changed=SHQualityWindowPixels(cam,a,b,native,read,band,arm,step,\"changed\",(int)alternate);\n            var repeat=SHQualityWindowPixels(cam,a,b,native,read,band,arm,step,\"changed-repeat\");")
    return once(s,"            QualitySettings.anisotropicFiltering=original;\n            var restored=DualPixels(cam,a,b,native,read);","            var restored=SHQualityWindowPixels(cam,a,b,native,read,band,arm,step,\"restore\",(int)original);")
def fixture(s):
    s=once(s,"#include <cstddef>","#include <cstddef>\n#include <fstream>\n#include <cstdio>\n#include <cstdlib>\n#include <string>")
    a="auto checkpoint=[&](VkDescriptorSet set){"
    b="""unsigned window_index=0;
    auto checkpoint=[&](VkDescriptorSet set){
        const char* root=std::getenv("GT_SH_SAMPLER_WINDOW_ROOT");std::string marker,tmp,key;
        if(root){
            need(window_index<8,"window index");
            const char* tags[]={"first","changed","changed-repeat","restore"};
            key="0-1-"+std::to_string(window_index/4)+"-0-"+tags[window_index%4];
            marker=std::string(root)+"/marker";tmp=marker+".tmp";
            {std::ofstream f(tmp);f<<key;f.put(char(10));need(bool(f),"write marker");}
            need(std::rename(tmp.c_str(),marker.c_str())==0,"rename marker");
        }
        ++window_index;"""
    s=once(s,a,b)
    a='ok(vkResetCommandBuffer(cmd,0),"reset cmd");};'
    b="""ok(vkResetCommandBuffer(cmd,0),"reset cmd");
        if(root){need(std::remove(marker.c_str())==0,"remove marker");std::ofstream f(std::string(root)+"/"+key+".done",std::ios::binary);f.put(1);need(bool(f),"window done");}
    };"""
    return once(s,a,b)
if __name__=="__main__":
    mode,src,dst,*extra=sys.argv[1:];s=Path(src).read_text()
    if mode=="fixture":assert not extra;r=fixture(s)
    else:assert len(extra)==1;r={"layer":layer,"editor":editor}[mode](s,Path(extra[0]).read_text())
    Path(dst).write_text(r)
