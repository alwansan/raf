// Authored fake downstream: execute the exact old or staged observer source.
// This is not a real Vulkan driver; it proves lifecycle contract behavior.
#include GT_LAYER_SOURCE
#include <cstdio>
namespace {
struct FakeHandle {void* dispatch;};
int token_a,token_b;
FakeHandle fake_a{&token_a},fake_b{&token_b};
VkInstance wanted=VK_NULL_HANDLE;
VkLayerInstanceLink* expected_tail=nullptr;
VkAllocationCallbacks allocator{};
bool lookup_allowed=true,fail_create=false;
unsigned queries=0,creates=0,downstream_destroys=0,visible_during_destroy=0;
void require(bool ok,const char* why){
    if(!ok){std::fprintf(stderr,"GT_LIFECYCLE_CONTRACT_FAIL %s\n",why);std::exit(2);}
}
VKAPI_ATTR void VKAPI_CALL fake_property(VkPhysicalDevice,VkPhysicalDeviceProperties*){}
VKAPI_ATTR void VKAPI_CALL fake_destroy(VkInstance i,const VkAllocationCallbacks* a){
    require(a==&allocator,"allocator_identity_destroy");
    ++downstream_destroys;
    // A synchronous downstream lookup must find this still-owned state.
    if(vkGetInstanceProcAddr(i,"vkGetPhysicalDeviceProperties")
       ==reinterpret_cast<PFN_vkVoidFunction>(fake_property))++visible_during_destroy;
}
VKAPI_ATTR VkResult VKAPI_CALL fake_create(const VkInstanceCreateInfo* ci,const VkAllocationCallbacks* a,VkInstance* out){
    auto* info=chain<VkLayerInstanceCreateInfo>(ci->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
    require(info&&info->u.pLayerInfo==expected_tail&&a==&allocator,"chain_and_allocator_create");
    if(fail_create)return VK_ERROR_INITIALIZATION_FAILED;
    ++creates;*out=wanted;return VK_SUCCESS;
}
VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL fake_gipa(VkInstance i,const char* name){
    if(std::strcmp(name,"vkCreateInstance")==0){
        require(i==VK_NULL_HANDLE,"global_create_lookup");return reinterpret_cast<PFN_vkVoidFunction>(fake_create);
    }
    if(std::strcmp(name,"vkDestroyInstance")==0){
        require(i!=VK_NULL_HANDLE,"destroy_lookup_has_instance");++queries;
        return lookup_allowed?reinterpret_cast<PFN_vkVoidFunction>(fake_destroy):nullptr;
    }
    if(std::strcmp(name,"vkGetPhysicalDeviceProperties")==0)
        return reinterpret_cast<PFN_vkVoidFunction>(fake_property);
    return nullptr;
}
VkResult make(FakeHandle& handle,VkInstance& out){
    VkLayerInstanceLink tail{},head{};
    head.pNext=&tail;head.pfnNextGetInstanceProcAddr=fake_gipa;expected_tail=&tail;
    VkLayerInstanceCreateInfo link{};
    link.sType=VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO;link.function=VK_LAYER_LINK_INFO;
    link.u.pLayerInfo=&head;
    VkInstanceCreateInfo ci{};ci.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;ci.pNext=&link;
    wanted=reinterpret_cast<VkInstance>(&handle);
    return create_instance(&ci,&allocator,&out);
}
}
int main(){
    VkInstance a=VK_NULL_HANDLE,b=VK_NULL_HANDLE;
    fail_create=true;
    require(make(fake_a,a)==VK_ERROR_INITIALIZATION_FAILED&&instances.empty()&&queries==0,"failed_create_no_state");
    fail_create=false;
    require(make(fake_a,a)==VK_SUCCESS&&make(fake_b,b)==VK_SUCCESS&&instances.size()==2&&creates==2,"two_owned_instances");
#ifdef GT_FIXED
    require(queries==2,"cached_once_per_create");
#else
    require(queries==0,"historical_late_lookup_negative");
#endif
    lookup_allowed=false;
    destroy_instance(a,&allocator);
    require(instances.size()==1,"other_instance_retained");
    destroy_instance(b,&allocator);
    require(instances.empty(),"retired_records");
#ifdef GT_FIXED
    require(queries==2&&downstream_destroys==2&&visible_during_destroy==2,"cached_forwarding_and_visibility");
#else
    require(queries==2&&downstream_destroys==0&&visible_during_destroy==0,"historical_skips_destroy_when_lookup_unavailable");
#endif
    lookup_allowed=true;
    require(make(fake_a,a)==VK_SUCCESS,"dispatch_key_reuse");
    destroy_instance(a,&allocator);
    destroy_instance(VK_NULL_HANDLE,&allocator);
    require(instances.empty()&&queries==3&&creates==3,"reuse_and_null_cleanup");
#ifdef GT_FIXED
    require(downstream_destroys==3&&visible_during_destroy==3,"fixed_owned_dispatch");
#else
    require(downstream_destroys==1&&visible_during_destroy==0,"historical_erases_before_downstream");
#endif
    // Existing diagnostic boundaries must not be weakened.
    require(MAX_MODULE==2*1024*1024&&MAX_TOTAL==128*1024*1024&&MAX_OBJECTS==16384,"capture_budgets");
    require(safe_marker("authored-canary_1")&&!safe_marker("../bad")&&!safe_marker("")&&!safe_marker(std::string(81,'a')),"marker_guard");
#ifdef GT_FIXED
    std::puts("GT_FIRE34_LIFECYCLE_CONTRACT=PASS arm=candidate cached_queries=3 downstream_destroys=3 owned_during_destroy=3");
#else
    std::puts("GT_FIRE34_LIFECYCLE_CONTRACT=PASS arm=historical_negative late_queries=3 downstream_destroys=1 owned_during_destroy=0");
#endif
}
