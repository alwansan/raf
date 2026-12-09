"""Stage exact host graphics calibration sources for the Android authored APK.
No original content. Keep host proof sources immutable. Android uses the
debuggable app's configured Vulkan layer, not a desktop layer manifest.
"""
import argparse,hashlib
from pathlib import Path
ROOT=Path("tools/white_mesh_batch/wm02_descriptor_calibration")
EXPECTED={"graphics_canary.cpp":"8f06aa6c189e50602d72d07aaf844292ff0d2a33",
          "graphics_observer.cpp":"c60ba36a2777b320879c20fd08453ea02d391804"}
PACKAGE="org.raft.qa.wm02descriptor"
LAYER="VK_LAYER_WM02_authored_graphics_descriptor_observer"
def read(name):
    raw=(ROOT/name).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=EXPECTED[name]:raise ValueError("host_source_blob_drift")
    return raw.decode()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError("android_adapter_anchor_drift")
    return s.replace(a,b)
def stage(out):
    s=read("graphics_canary.cpp")
    def r(a,b):
        nonlocal s
        s=replace(s,a,b)
    r("#include <vulkan/vulkan.h>","#include <vulkan/vulkan.h>\n#include <jni.h>")
    r("int main(int argc,char** argv){","static int run(int argc,const char** argv){")
    # No Android Khronos validation library is assumed or claimed.
    start=s.index('    const char* layers[]=')
    end=s.index('    uint32_t count=0;',start)
    s=s[:start]+'''    VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&app;VkInstance instance;
    vk(vkCreateInstance(&ii,nullptr,&instance),"android_instance");
'''+s[end:]
    r('    std::string dev=props.deviceName;need(props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU&&(dev.find("llvmpipe")!=std::string::npos||dev.find("lavapipe")!=std::string::npos),"lavapipe_only");',
      '    need(props.apiVersion>=VK_API_VERSION_1_1&&uint32_t(props.deviceType)<=4,"android_vulkan_device");')
    r('    destroy_debug(instance,messenger,nullptr);vkDestroyInstance(instance,nullptr);\n    need(validation_errors.load()==0,"validation_errors");','    vkDestroyInstance(instance,nullptr);')
    r('    std::cout<<"WM02_GRAPHICS_CALIBRATION {','    std::ofstream receipt(std::string(output)+"/receipt.tmp",std::ios::trunc);\n    receipt<<"{')
    r(r'\"lavapipe\":true,\"khronos_validation_enabled\":true,\"validation_errors\":0,',r'\"android_device_type\":"<<uint32_t(props.deviceType)<<",\"android_api_from_native\":"<<android_get_device_api_level()<<",\"khronos_validation_enabled\":false,\"validation_errors\":null,')
    r("#include <jni.h>","#include <jni.h>\n#include <android/api-level.h>")
    r(r'\"android_runtime\":false',r'\"android_runtime\":true')
    r('    return 0;\n}catch(const std::exception& e){std::cerr<<"WM02_GRAPHICS_CALIBRATION_FAILURE="<<e.what()<<"\\n";return 2;}', '''    receipt.close();need(bool(receipt),"receipt_write");
    std::filesystem::rename(std::string(output)+"/receipt.tmp",std::string(output)+"/receipt.json");
    return 0;
}catch(const std::exception& e){
    const char* root=std::getenv("WM02_AUTHORED_RESULT_DIR");
    if(root&&*root){std::ofstream f(std::string(root)+"/failure-stage");f<<e.what()<<"\\n";}
    return 2;
}''')
    s+=r'''
extern "C" JNIEXPORT jint JNICALL Java_org_raft_qa_wm02descriptor_MainActivity_runNative(JNIEnv* env,jclass,jstring path,jboolean observed){
    const char* p=env->GetStringUTFChars(path,nullptr);
    if(!p)return 2;
    std::string root(p);env->ReleaseStringUTFChars(path,p);
    try{
        auto fail=[&](const char* stage){
            std::ofstream f(root+"/jni-stage",std::ios::trunc);f<<stage<<"\n";return 2;
        };
        {std::ofstream f(root+"/jni-stage");f<<"entered\n";}
        if(root!="/data/user/0/org.raft.qa.wm02descriptor/files"&&root!="/data/data/org.raft.qa.wm02descriptor/files")return fail("directory_not_admitted");
        if(setenv("WM02_AUTHORED_RESULT_DIR",root.c_str(),1)!=0)return fail("result_environment");
        if(observed){
            std::string cap=root+"/capture";
            std::filesystem::create_directory(cap);
            if(setenv("WM02_AUTHORED_CAPTURE_DIR",cap.c_str(),1)!=0)return fail("capture_environment");
        }else if(unsetenv("WM02_AUTHORED_CAPTURE_DIR")!=0)return fail("clear_capture_environment");
        std::string v=root+"/read.vert.spv",f=root+"/read.frag.spv";
        const char* argv[]={"wm02-android-raster",v.c_str(),f.c_str()};
        {std::ofstream f(root+"/jni-stage");f<<"run_entered\n";}
        int rc=run(3,argv);
        {std::ofstream f(root+"/jni-stage");f<<(rc==0?"run_pass":"run_failed")<<"\n";}
        return rc;
    }catch(...){std::ofstream f(root+"/jni-stage");f<<"jni_exception\n";return 2;}
}
'''
    o=read("graphics_observer.cpp")
    # Only the emulator/application admission in the host transport establishes
    # guest provenance. Device type may be virtual rather than CPU.
    o=replace(o,"require(properties.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU);",
              "require(properties.apiVersion>=VK_API_VERSION_1_1);")
    o+=r'''
EXPORT API VkResult CALL vkEnumerateInstanceLayerProperties(uint32_t* count,VkLayerProperties* props){
    if(!count)return VK_ERROR_INITIALIZATION_FAILED;
    if(!props){*count=1;return VK_SUCCESS;}
    if(*count==0)return VK_INCOMPLETE;
    VkLayerProperties p{};std::strncpy(p.layerName,"VK_LAYER_WM02_authored_graphics_descriptor_observer",sizeof(p.layerName)-1);
    std::strncpy(p.description,"WM02 authored Android graphics UBO observer",sizeof(p.description)-1);
    p.specVersion=VK_API_VERSION_1_1;p.implementationVersion=1;props[0]=p;*count=1;return VK_SUCCESS;
}
EXPORT API VkResult CALL vkEnumerateDeviceLayerProperties(VkPhysicalDevice,uint32_t* count,VkLayerProperties* props){
    return vkEnumerateInstanceLayerProperties(count,props);
}
EXPORT API VkResult CALL vkEnumerateInstanceExtensionProperties(const char* name,uint32_t* count,VkExtensionProperties*){
    if(!name||std::strcmp(name,"VK_LAYER_WM02_authored_graphics_descriptor_observer")!=0)return VK_ERROR_LAYER_NOT_PRESENT;
    if(!count)return VK_ERROR_INITIALIZATION_FAILED;*count=0;return VK_SUCCESS;
}
EXPORT API VkResult CALL vkEnumerateDeviceExtensionProperties(VkPhysicalDevice,const char* name,uint32_t* count,VkExtensionProperties* props){
    return vkEnumerateInstanceExtensionProperties(name,count,props);
}
'''
    out.mkdir(mode=0o700)
    (out/"android_canary.cpp").write_text(s)
    (out/"android_observer.cpp").write_text(o)
    print("WM02_ANDROID_DESCRIPTOR_STAGE=PASS exact_host_blobs=true")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);stage(p.parse_args().out)
