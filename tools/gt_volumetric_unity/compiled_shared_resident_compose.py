"""Join the two already-tested generated raster runners on one VkDevice.

Producer and consumer use distinct submissions on the same graphics queue.
The producer copies into an optimal-tiling sampled image before its wait.
Only readbacks go to the host; the consumer never opens texture0.bin.
Generated sources/layouts remain private. Original modules are unchanged.
"""
from pathlib import Path
from tools.gt_volumetric_unity.audit import need

BRIDGE=r'''
struct ResidentBridge {
    VkInstance inst{};VkDebugUtilsMessengerEXT messenger{};
    PFN_vkDestroyDebugUtilsMessengerEXT destroyDebug{};
    VkPhysicalDevice phys{};VkPhysicalDeviceProperties prop{};
    VkDevice dev{};VkQueue queue{};uint32_t q{};
    VkImage image{};VkImageView view{};VkDeviceMemory memory{};
    std::array<uint32_t,64> coordinates{};
    void create(){
        VkFormatProperties fp{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R16G16B16A16_SFLOAT,&fp);
        const VkFormatFeatureFlags req=VK_FORMAT_FEATURE_TRANSFER_DST_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
        if((fp.optimalTilingFeatures&req)!=req)throw std::runtime_error("resident_optimal_features");
        VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ci.imageType=VK_IMAGE_TYPE_2D;ci.format=VK_FORMAT_R16G16B16A16_SFLOAT;ci.extent={8,8,1};ci.mipLevels=1;ci.arrayLayers=1;ci.samples=VK_SAMPLE_COUNT_1_BIT;ci.tiling=VK_IMAGE_TILING_OPTIMAL;ci.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;ci.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
        if(vkCreateImage(dev,&ci,nullptr,&image)!=VK_SUCCESS)throw std::runtime_error("resident_image");
        VkMemoryRequirements mr{};vkGetImageMemoryRequirements(dev,image,&mr);
        VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(phys,&mp);
        uint32_t mt=mp.memoryTypeCount;
        for(uint32_t i=0;i<mp.memoryTypeCount;i++)if((mr.memoryTypeBits&(1u<<i))&&(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)){mt=i;break;}
        if(mt==mp.memoryTypeCount)throw std::runtime_error("resident_memory_type");
        VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;
        if(vkAllocateMemory(dev,&ma,nullptr,&memory)!=VK_SUCCESS||vkBindImageMemory(dev,image,memory,0)!=VK_SUCCESS)throw std::runtime_error("resident_image_memory");
        VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=image;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=ci.format;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        if(vkCreateImageView(dev,&vi,nullptr,&view)!=VK_SUCCESS)throw std::runtime_error("resident_view");
    }
    void transition(VkCommandBuffer cmd,VkImageLayout old,VkImageLayout next,VkPipelineStageFlags src,VkPipelineStageFlags dst,VkAccessFlags sa,VkAccessFlags da){
        VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};b.oldLayout=old;b.newLayout=next;b.srcAccessMask=sa;b.dstAccessMask=da;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=image;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        vkCmdPipelineBarrier(cmd,src,dst,0,0,nullptr,0,nullptr,1,&b);
    }
    void copy(VkCommandBuffer cmd,VkImage from,VkBuffer readback){
        transition(cmd,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,VK_ACCESS_TRANSFER_WRITE_BIT);
        std::array<VkImageCopy,64> regions{};
        for(uint32_t i=0;i<64;i++){
            uint32_t v=coordinates[i];
            if(v>=128*112||(i&&coordinates[i-1]>=v))throw std::runtime_error("resident_region_bounds");
            auto& r=regions[i];r.srcSubresource=r.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};
            r.srcOffset={int32_t(v%128),int32_t(v/128),0};r.dstOffset={int32_t(i%8),int32_t(i/8),0};r.extent={1,1,1};
        }
        vkCmdCopyImage(cmd,from,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,64,regions.data());
        transition(cmd,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT);
        VkBufferImageCopy r{};r.bufferOffset=32;r.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};r.imageExtent={8,8,1};
        vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback,1,&r);
        transition(cmd,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT);
        VkBufferMemoryBarrier b{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};b.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;b.dstAccessMask=VK_ACCESS_HOST_READ_BIT;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.buffer=readback;b.offset=0;b.size=VK_WHOLE_SIZE;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&b,0,nullptr);
    }
    ~ResidentBridge(){
        if(dev){vkDeviceWaitIdle(dev);if(view)vkDestroyImageView(dev,view,nullptr);if(image)vkDestroyImage(dev,image,nullptr);if(memory)vkFreeMemory(dev,memory,nullptr);vkDestroyDevice(dev,nullptr);}
        if(messenger&&destroyDebug)destroyDebug(inst,messenger,nullptr);
        if(inst)vkDestroyInstance(inst,nullptr);
    }
};
'''

def transform(text,layout,producer):
    def rep(a,b):
        nonlocal text
        need(text.count(a)==1,"resident_compose_anchor")
        text=text.replace(a,b)
    def splice(a,b,c):
        nonlocal text
        need(text.count(a)==text.count(b)==1,"resident_compose_splice")
        i=text.index(a);j=text.index(b,i);text=text[:i]+c+text[j:]
    # Both generated runners contain private ABI constants. Namespace them;
    # standard headers must remain outside the namespaces.
    headers=[l for l in text.splitlines() if l.startswith("#include ") and l!='#include "layout.hpp"']
    text="\n".join(l for l in text.splitlines() if not l.startswith("#include "))+"\n"
    rep("int main(int argc,char** argv){","int stage(int argc,char** argv,ResidentBridge& bridge){")
    if producer:
        rep("const char* layer=\"VK_LAYER_KHRONOS_validation\";const char* debugExt=VK_EXT_DEBUG_UTILS_EXTENSION_NAME;",
            "const char* layer=\"VK_LAYER_KHRONOS_validation\";const char* debugExt[]={VK_EXT_DEBUG_UTILS_EXTENSION_NAME,VK_EXT_VALIDATION_FEATURES_EXTENSION_NAME};")
        rep("VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;ici.pNext=&dbg;ici.enabledLayerCount=1;ici.ppEnabledLayerNames=&layer;ici.enabledExtensionCount=1;ici.ppEnabledExtensionNames=&debugExt;",
            "VkValidationFeatureEnableEXT sync=VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION_EXT;VkValidationFeaturesEXT vf{VK_STRUCTURE_TYPE_VALIDATION_FEATURES_EXT};vf.enabledValidationFeatureCount=1;vf.pEnabledValidationFeatures=&sync;vf.pNext=&dbg;\n    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;ici.pNext=&vf;ici.enabledLayerCount=1;ici.ppEnabledLayerNames=&layer;ici.enabledExtensionCount=2;ici.ppEnabledExtensionNames=debugExt;")
        rep("VkInstance inst{};ck(vkCreateInstance(&ici,nullptr,&inst),\"instance\");","VkInstance inst{};ck(vkCreateInstance(&ici,nullptr,&inst),\"instance\");bridge.inst=inst;")
        rep("need(createDebug&&destroyDebug,\"debug_functions\");VkDebugUtilsMessengerEXT messenger{};ck(createDebug(inst,&dbg,nullptr,&messenger),\"debug_messenger\");",
            "need(createDebug&&destroyDebug,\"debug_functions\");VkDebugUtilsMessengerEXT messenger{};ck(createDebug(inst,&dbg,nullptr,&messenger),\"debug_messenger\");bridge.messenger=messenger;bridge.destroyDebug=destroyDebug;")
        rep('VkDevice dev{};ck(vkCreateDevice(phys,&dci,nullptr,&dev),"device");VkQueue queue{};vkGetDeviceQueue(dev,q,0,&queue);',
            'VkDevice dev{};ck(vkCreateDevice(phys,&dci,nullptr,&dev),"device");VkQueue queue{};vkGetDeviceQueue(dev,q,0,&queue);bridge.phys=phys;bridge.prop=prop;bridge.dev=dev;bridge.queue=queue;bridge.q=q;bridge.create();')
        rep("    std::memset(output.map,0xa5,CAPTURE+2*GUARD);","    std::memset(output.map,0xa5,CAPTURE+2*GUARD);\n    Buffer gathered(dev,phys,576,VK_BUFFER_USAGE_TRANSFER_DST_BIT);std::memset(gathered.map,0xa5,576);")
        rep("    vkCmdEndRenderPass(cmd);","    vkCmdEndRenderPass(cmd);\n    bridge.copy(cmd,image,gathered.b);")
        rep("cap.close();","cap.close();std::ofstream gc(root+\"/gather.bin\",std::ios::binary|std::ios::trunc);need(bool(gc.write(static_cast<const char*>(gathered.map),576)),\"resident_gather_write\");gc.close();")
    else:
        splice("    VkApplicationInfo app","    VkFormatProperties colorProps",r'''    VkPhysicalDevice phys=bridge.phys;VkPhysicalDeviceProperties prop=bridge.prop;
    VkDevice dev=bridge.dev;VkQueue queue=bridge.queue;uint32_t q=bridge.q;
    need(dev!=VK_NULL_HANDLE&&bridge.view!=VK_NULL_HANDLE,"resident_shared_device");
    VkFormatProperties fmt{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R32G32B32A32_SFLOAT,&fmt);need(fmt.bufferFeatures&VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT,"vertex_format");
''')
        rep('const uint32_t chainSlot=chainSlotBytes[0];need(chainSlot<2,"chain_slot");','const uint32_t chainSlot=chainSlotBytes[0];need(chainSlot==0&&halfMask==1&&!swap,"resident_slot0");')
        # Skip the entire allocation and mapping of slot0, including file read.
        rep("    for(uint32_t t=0;t<2;t++){\n        const bool half=",r'''    for(uint32_t t=0;t<2;t++){
        if(t==0){
            tex[t].image=bridge.image;tex[t].view=bridge.view;
            VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=si.minFilter=VK_FILTER_LINEAR;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxLod=0;
            ck(vkCreateSampler(dev,&si,nullptr,&tex[t].sampler),"resident_slot0_sampler");continue;
        }
        const bool half=''')
        rep("for(uint32_t t=0;t<2;t++){tb[t].sType=", "for(uint32_t t=1;t<2;t++){tb[t].sType=")
        rep("0,0,nullptr,0,nullptr,2,tb);","0,0,nullptr,0,nullptr,1,tb+1);")
        rep("for(auto t:tex){vkDestroySampler(dev,t.sampler,nullptr);vkDestroyImageView(dev,t.view,nullptr);vkDestroyImage(dev,t.image,nullptr);vkFreeMemory(dev,t.mem,nullptr);}",
            "vkDestroySampler(dev,tex[0].sampler,nullptr);auto t=tex[1];vkDestroySampler(dev,t.sampler,nullptr);vkDestroyImageView(dev,t.view,nullptr);vkDestroyImage(dev,t.image,nullptr);vkFreeMemory(dev,t.mem,nullptr);")
    rep("    vkDestroyDevice(dev,nullptr);destroyDebug(inst,messenger,nullptr);vkDestroyInstance(inst,nullptr);","    // Device and bridge image owned by ResidentBridge.")
    # Producer callback owns the validation messenger for both stages.
    name="producer_stage" if producer else "consumer_stage"
    layout=layout.replace("#pragma once","")
    need("#include" not in layout and "#include" not in text,"resident_namespace_includes")
    return headers,"namespace "+name+" {\n"+layout+"\n"+text+"\n}\n"

def compose(producer,consumer,out):
    p,pt=transform((producer/"runner.cpp").read_text(),(producer/"layout.hpp").read_text(),True)
    c,ct=transform((consumer/"runner.cpp").read_text(),(consumer/"layout.hpp").read_text(),False)
    main=r'''
int main(int argc,char** argv){
    try{
        if(argc!=6)throw std::runtime_error("resident_args");
        {
            ResidentBridge bridge;
            std::ifstream f(argv[5],std::ios::binary);
            if(!f.read(reinterpret_cast<char*>(bridge.coordinates.data()),256)||f.peek()!=EOF)throw std::runtime_error("resident_coordinates");
            char* pa[]={argv[0],argv[1],argv[2]};char* ca[]={argv[0],argv[3],argv[4]};
            if(producer_stage::stage(3,pa,bridge)!=0)throw std::runtime_error("resident_producer_stage");
            if(consumer_stage::stage(3,ca,bridge)!=0)throw std::runtime_error("resident_consumer_stage");
        }
        if(producer_stage::errors.load()||producer_stage::warnings.load()||consumer_stage::errors.load()||consumer_stage::warnings.load())throw std::runtime_error("resident_validation");
        std::cout<<"GT_ACTUAL_RESIDENT_BRIDGE_COMPLETE\n";return 0;
    }catch(const std::exception& e){std::cerr<<"GT_RESIDENT_BRIDGE_FAILED "<<e.what()<<"\n";return 2;}
}
'''
    out.write_text("\n".join(dict.fromkeys(p+c))+"\n"+BRIDGE+pt+ct+main)
