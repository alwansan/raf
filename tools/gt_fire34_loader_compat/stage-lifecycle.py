#!/usr/bin/env python3
"""Build a bounded lifecycle-only candidate from the exact historical observer.
The live-pipeline file is deliberately NOT changed: its push triggers Unity.
No source assets, capture logic or production code are staged here.
"""
import argparse, hashlib
from pathlib import Path

OLD = "ea86901fcca896fcf8bd35e1fa74164672e9b440"
NEW = "fc6c3badb5a094b0b8eccb72a1dc6e86d34957d2"
EDITS = [
    ("#include <memory>\n",
     "#include <memory>\n#include <new>\n"),
    ("struct Instance { VkInstance handle; PFN_vkGetInstanceProcAddr next; };",
     "struct Instance {\n    VkInstance handle=VK_NULL_HANDLE;\n    PFN_vkGetInstanceProcAddr next=nullptr;\n    PFN_vkDestroyInstance destroy=nullptr;\n    bool destroying=false;\n};"),
    ("std::unordered_map<void*,Instance> instances;",
     "std::unordered_map<void*,std::shared_ptr<Instance>> instances;"),
    ("VKAPI_ATTR VkResult VKAPI_CALL create_instance(const VkInstanceCreateInfo* ci,const VkAllocationCallbacks* a,VkInstance* out){\n    auto* link=chain<VkLayerInstanceCreateInfo>(ci->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);\n    if(!link||!link->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;\n    auto g=link->u.pLayerInfo->pfnNextGetInstanceProcAddr;\n    auto fn=reinterpret_cast<PFN_vkCreateInstance>(g(VK_NULL_HANDLE,\"vkCreateInstance\"));\n    link->u.pLayerInfo=link->u.pLayerInfo->pNext;\n    if(!fn)return VK_ERROR_INITIALIZATION_FAILED;\n    VkResult r=fn(ci,a,out);\n    if(r==VK_SUCCESS){std::lock_guard<std::mutex> l(mu);instances[key(*out)]={*out,g};}\n    return r;\n}\nVKAPI_ATTR void VKAPI_CALL destroy_instance(VkInstance i,const VkAllocationCallbacks* a){\n    PFN_vkDestroyInstance fn=nullptr;\n    {std::lock_guard<std::mutex> l(mu);auto it=instances.find(key(i));if(it!=instances.end()){\n        fn=reinterpret_cast<PFN_vkDestroyInstance>(it->second.next(i,\"vkDestroyInstance\"));instances.erase(it);}}\n    if(fn)fn(i,a);\n}",
     "VKAPI_ATTR void VKAPI_CALL destroy_instance(VkInstance i,const VkAllocationCallbacks* a);\nVKAPI_ATTR VkResult VKAPI_CALL create_instance(const VkInstanceCreateInfo* ci,const VkAllocationCallbacks* a,VkInstance* out){\n    if(!ci||!out)return VK_ERROR_INITIALIZATION_FAILED;\n    auto* link=chain<VkLayerInstanceCreateInfo>(ci->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);\n    if(!link||!link->u.pLayerInfo)return VK_ERROR_INITIALIZATION_FAILED;\n    auto g=link->u.pLayerInfo->pfnNextGetInstanceProcAddr;\n    if(!g)return VK_ERROR_INITIALIZATION_FAILED;\n    auto fn=reinterpret_cast<PFN_vkCreateInstance>(g(VK_NULL_HANDLE,\"vkCreateInstance\"));\n    if(!fn||fn==create_instance)return VK_ERROR_INITIALIZATION_FAILED;\n    std::shared_ptr<Instance> state;\n    try{state=std::make_shared<Instance>();}catch(const std::bad_alloc&){return VK_ERROR_OUT_OF_HOST_MEMORY;}\n    link->u.pLayerInfo=link->u.pLayerInfo->pNext;\n    VkResult r=fn(ci,a,out);\n    if(r!=VK_SUCCESS)return r;\n    // Khronos loader: initialize intercepted downstream dispatch once after create.\n    if(!*out)std::abort(); // Invalid successful downstream creation; never pretend success.\n    state->handle=*out;state->next=g;\n    state->destroy=reinterpret_cast<PFN_vkDestroyInstance>(g(*out,\"vkDestroyInstance\"));\n    if(!state->destroy||state->destroy==destroy_instance)std::abort();\n    try{\n        std::lock_guard<std::mutex> l(mu);\n        auto k=key(*out);\n        auto it=instances.find(k);\n        // Never overwrite another live instance's ownership.\n        if(it!=instances.end()&&!it->second->destroying)std::abort();\n        instances.insert_or_assign(k,state);\n    }catch(const std::bad_alloc&){\n        // Creation succeeded downstream, so release it through the cached chain.\n        state->destroy(*out,a);*out=VK_NULL_HANDLE;\n        return VK_ERROR_OUT_OF_HOST_MEMORY;\n    }\n    return r;\n}\nVKAPI_ATTR void VKAPI_CALL destroy_instance(VkInstance i,const VkAllocationCallbacks* a){\n    if(!i)return;\n    auto k=key(i); // The handle may be invalid immediately after downstream destroy.\n    std::shared_ptr<Instance> state;\n    {\n        std::lock_guard<std::mutex> l(mu);\n        auto it=instances.find(k);\n        if(it==instances.end()||it->second->destroying||it->second->handle!=i)std::abort();\n        state=it->second;state->destroying=true;\n    }\n    // No late GIPA query or global lock across a downstream call. Keep the\n    // owned dispatch state visible until downstream teardown has returned.\n    state->destroy(i,a);\n    {\n        std::lock_guard<std::mutex> l(mu);\n        auto it=instances.find(k);\n        // A newly created instance can reuse the retired dispatch key.\n        if(it!=instances.end()&&it->second==state)instances.erase(it);\n    }\n}"),
    ("if(it!=instances.end())i=it->second.handle;",
     "if(it!=instances.end()&&!it->second->destroying)i=it->second->handle;"),
    ("if(it!=instances.end())g=it->second.next;",
     "if(it!=instances.end())g=it->second->next;"),
]

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def render(raw):
    if blob(raw) != OLD:
        raise ValueError("historical_layer_blob_drift")
    text = raw.decode("utf-8")
    for before, after in EDITS:
        if text.count(before) != 1:
            raise ValueError("nonunique_lifecycle_anchor")
        text = text.replace(before, after)
    result = text.encode("utf-8")
    if blob(result) != NEW:
        raise ValueError("candidate_blob_drift")
    return result

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    if a.source.is_symlink() or any(x.is_symlink() for x in (a.out, *a.out.parents)):
        raise ValueError("unsafe_lifecycle_stage")
    with a.out.open("xb") as f:
        f.write(render(a.source.read_bytes()))
    print("GT_FIRE34_LIFECYCLE_STAGE=PASS historical_and_candidate_git_blobs_verified=true")
