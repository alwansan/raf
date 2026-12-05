"""Android adapter of the exact lifecycle-fixed authored GT observer.
No original shader data. Keep all pipeline observation hooks intact.
"""
import argparse,hashlib
from pathlib import Path
EXPECTED="fc6c3badb5a094b0b8eccb72a1dc6e86d34957d2"
LAYER="VK_LAYER_GT_fire34_draw_observer"
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def adapt(raw):
    if blob(raw)!=EXPECTED:raise ValueError("observer_blob_drift")
    s=raw.decode();old='const char* root=std::getenv("GT_LIVE_CAPTURE_DIR");if(!root||!*root)return;'
    if s.count(old)!=1:raise ValueError("observer_anchor_drift")
    s=s.replace(old,'const char* root="/data/user/0/org.raft.qa.wm01native/files/wm01-layer-capture";')
    # Android discovers layer properties from the native library, not a desktop JSON manifest.
    s+=r'''
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateInstanceLayerProperties(uint32_t* count,VkLayerProperties* props){
    if(!count)return VK_ERROR_INITIALIZATION_FAILED;
    if(!props){*count=1;return VK_SUCCESS;}
    if(*count==0)return VK_INCOMPLETE;
    VkLayerProperties p{};std::strncpy(p.layerName,"VK_LAYER_GT_fire34_draw_observer",sizeof(p.layerName)-1);
    std::strncpy(p.description,"WM01 authored Android draw observer",sizeof(p.description)-1);
    p.specVersion=VK_API_VERSION_1_1;p.implementationVersion=1;
    props[0]=p;*count=1;return VK_SUCCESS;
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateDeviceLayerProperties(VkPhysicalDevice,uint32_t* count,VkLayerProperties* props){
    return vkEnumerateInstanceLayerProperties(count,props);
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateInstanceExtensionProperties(const char* name,uint32_t* count,VkExtensionProperties*){
    if(!name||std::strcmp(name,"VK_LAYER_GT_fire34_draw_observer")!=0)return VK_ERROR_LAYER_NOT_PRESENT;
    if(!count)return VK_ERROR_INITIALIZATION_FAILED;*count=0;return VK_SUCCESS;
}
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL vkEnumerateDeviceExtensionProperties(VkPhysicalDevice,const char* name,uint32_t* count,VkExtensionProperties* props){
    return vkEnumerateInstanceExtensionProperties(name,count,props);
}
'''
    return s.encode()
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.source.is_symlink() or any(x.is_symlink() for x in (a.out,*a.out.parents)):raise ValueError("observer_path")
    with a.out.open("xb") as f:f.write(adapt(a.source.read_bytes()))
    print("WM01_ANDROID_LAYER_ADAPTER=PASS fixed_lifecycle_blob_verified=true")
if __name__=="__main__":main()
