// Private, bounded temporal window counters. No shader, descriptor payload or handle export.
// The quality window is not a per-draw or submitted-execution attribution.
constexpr size_t sw_width=SA_METRICS+SA_ROUTES;
using SWArray=std::array<uint64_t,sw_width>;
int sw_fd=-1;
size_t sw_bytes=0,sw_rows=0;
bool sw_failed=false;
std::string sw_root(){
    if(meta_original())return "/github/workspace/gt-mip-import-private/quality-sampler-windows";
    if(sam_authored_path().empty())return {};
    const char* p=std::getenv("GT_SH_SAMPLER_WINDOW_ROOT");if(!p)return {};
    std::string s(p),suffix="/gt-sh-sampler-windows";
    if(s.size()<=suffix.size()||s.size()>4096||s.compare(s.size()-suffix.size(),suffix.size(),suffix)!=0)return {};
    return s;
}
bool sw_valid(const std::string& s){
    if(s.size()<12||s.size()>24||s[0]<'0'||s[0]>'2'||s[1]!='-'||s[2]<'1'||s[2]>'2'||s[3]!='-'||s[4]<'0'||s[4]>'1'||s[5]!='-'||s[6]<'0'||s[6]>'2'||s[7]!='-')return false;
    auto tag=s.substr(8);return tag=="first"||tag=="changed"||tag=="changed-repeat"||tag=="restore";
}
void sw_fail(const std::string& root) noexcept{
    sw_failed=true;sam_bad=true;
    if(!root.empty()){const char e='1';exclusive_write(root+"/window-error",&e,1);}
}
std::string sw_marker(const std::string& root){
    if(root.empty()||sw_failed)return {};
    int fd=open((root+"/marker").c_str(),O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0){if(errno!=ENOENT)sw_fail(root);return {};}
    char b[64]{};ssize_t n=::read(fd,b,sizeof(b));int close_result=close(fd);
    if(n<=1||n>=ssize_t(sizeof(b))||close_result||b[n-1]!='\n'){sw_fail(root);return {};}
    std::string s(b,size_t(n-1));if(!sw_valid(s)){sw_fail(root);return {};}return s;
}
SWArray sw_snapshot(){
    SWArray x{};std::copy(sam_metrics,sam_metrics+SA_METRICS,x.begin());
    std::copy(sam_routes,sam_routes+SA_ROUTES,x.begin()+SA_METRICS);return x;
}
void sw_emit(const std::string& root,const std::string& label,const SWArray& old){
    if(root.empty()||label.empty()||sw_failed)return;
    auto now=sw_snapshot();SWArray d{};bool any=false;
    for(size_t i=0;i<d.size();i++){if(now[i]<old[i]){sw_fail(root);return;}d[i]=now[i]-old[i];any=any||d[i]!=0;}
    if(!any)return;
    // Disallow ambiguous marker overlap. The observation is at hook return time.
    if(sw_marker(root)!=label){sw_fail(root);return;}
    std::string row=label;for(auto v:d)row+=" "+std::to_string(v);row+="\n";
    if(++sw_rows>65536||row.size()>1024||sw_bytes+row.size()>8*1024*1024){sw_fail(root);return;}
    if(sw_fd<0)sw_fd=open((root+"/events.tsv").c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(sw_fd<0){sw_fail(root);return;}
    size_t off=0;while(off<row.size()){auto n=::write(sw_fd,row.data()+off,row.size()-off);if(n<=0){sw_fail(root);return;}off+=size_t(n);}
    sw_bytes+=row.size();
}
