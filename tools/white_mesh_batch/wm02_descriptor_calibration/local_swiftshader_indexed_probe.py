"""Independent authored SwiftShader indexed raster probe (Linux x86_64).
No original game data, interception layer, validation or Android claim.
Minimal ctypes Vulkan 1.0 ABI; hand-assembled SPIR-V 1.0, two attachments.
"""
import ctypes as C
import hashlib, json, os, struct, sys
from pathlib import Path

ICD=Path('/usr/lib/chromium/vk_swiftshader_icd.json')
DRIVER=ICD.with_name('libvk_swiftshader.so')
assert sys.platform=='linux' and C.sizeof(C.c_void_p)==8
assert hashlib.sha256(ICD.read_bytes()).hexdigest()=='c9eef28b6b984fec220ef0abfecc40b502d46946706e47bfe97707027cb818bd'
assert hashlib.sha256(DRIVER.read_bytes()).hexdigest()=='f91e503370930e033672174b847940da23cbd751efa083b60a3d8c0a70baa97c'
os.environ['VK_DRIVER_FILES']=str(ICD)
os.environ.pop('VK_ICD_FILENAMES',None)
# Explicitly reject environmental layer injection rather than claiming validation.
for k in ('VK_INSTANCE_LAYERS','VK_LOADER_LAYERS_ENABLE','VK_LAYER_PATH','VK_ADD_LAYER_PATH','VK_LOADER_LAYERS_ALLOW','VK_LOADER_LAYERS_DISABLE','VK_ADD_DRIVER_FILES'):
    if os.environ.get(k): raise RuntimeError('unexpected Vulkan environment '+k)
V=C.CDLL('libvulkan.so.1'); U=C.c_uint32; I=C.c_int32; Q=C.c_uint64; H=C.c_void_p; P=C.c_void_p; F=C.c_float; S=C.c_size_t

def st(name,fields):
    return type(name,(C.Structure,),{'_fields_':fields})
def typed(name,fields): return st(name,[('sType',U),('pNext',P)]+fields)
def ptr(x): return C.cast(C.byref(x),P)
def arr(t,*x): return (t*len(x))(*x)
def vk(name,ret,*types):
    f=getattr(V,name);f.restype=ret;f.argtypes=types;return f
def ok(r,where):
    if r: raise RuntimeError(f'{where}: VkResult={r}')
def require(b,where):
    if not b: raise RuntimeError(where)
def call(name,*args,types=None):
    return vk(name,I,*(types or [H]+[P]*(len(args)-1)))(*args)
def result(name,*args,types=None): ok(call(name,*args,types=types),name)
def create(name,device,info):
    out=H();result(name,device,ptr(info),None,ptr(out),types=[H,P,P,P]);return out

def cmd(name,cb,types,*args): vk(name,None,H,*types)(cb,*args)
E2=st('Extent2D',[('width',U),('height',U)]);E3=st('Extent3D',[('width',U),('height',U),('depth',U)])
O2=st('Offset2D',[('x',I),('y',I)]);O3=st('Offset3D',[('x',I),('y',I),('z',I)])
Rect=st('Rect2D',[('offset',O2),('extent',E2)])
App=typed('ApplicationInfo',[('pApplicationName',C.c_char_p),('applicationVersion',U),('pEngineName',C.c_char_p),('engineVersion',U),('apiVersion',U)])
Instance=typed('InstanceCreateInfo',[('flags',U),('pApplicationInfo',P),('enabledLayerCount',U),('ppEnabledLayerNames',P),('enabledExtensionCount',U),('ppEnabledExtensionNames',P)])
QueueCI=typed('DeviceQueueCreateInfo',[('flags',U),('queueFamilyIndex',U),('queueCount',U),('pQueuePriorities',P)])
DeviceCI=typed('DeviceCreateInfo',[('flags',U),('queueCreateInfoCount',U),('pQueueCreateInfos',P),('enabledLayerCount',U),('ppEnabledLayerNames',P),('enabledExtensionCount',U),('ppEnabledExtensionNames',P),('pEnabledFeatures',P)])
QueueProps=st('QueueFamilyProperties',[('queueFlags',U),('queueCount',U),('timestampValidBits',U),('minImageTransferGranularity',E3)])
MemoryType=st('MemoryType',[('propertyFlags',U),('heapIndex',U)]);MemoryHeap=st('MemoryHeap',[('size',Q),('flags',U)])
MemProps=st('PhysicalDeviceMemoryProperties',[('memoryTypeCount',U),('memoryTypes',MemoryType*32),('memoryHeapCount',U),('memoryHeaps',MemoryHeap*16)])
MemReq=st('MemoryRequirements',[('size',Q),('alignment',Q),('memoryTypeBits',U)])
Allocation=typed('MemoryAllocateInfo',[('allocationSize',Q),('memoryTypeIndex',U)])
BufferCI=typed('BufferCreateInfo',[('flags',U),('size',Q),('usage',U),('sharingMode',U),('queueFamilyIndexCount',U),('pQueueFamilyIndices',P)])
ImageCI=typed('ImageCreateInfo',[('flags',U),('imageType',U),('format',U),('extent',E3),('mipLevels',U),('arrayLayers',U),('samples',U),('tiling',U),('usage',U),('sharingMode',U),('queueFamilyIndexCount',U),('pQueueFamilyIndices',P),('initialLayout',U)])
ComponentMap=st('ComponentMapping',[('r',U),('g',U),('b',U),('a',U)])
Range=st('ImageSubresourceRange',[('aspectMask',U),('baseMipLevel',U),('levelCount',U),('baseArrayLayer',U),('layerCount',U)])
ViewCI=typed('ImageViewCreateInfo',[('flags',U),('image',H),('viewType',U),('format',U),('components',ComponentMap),('subresourceRange',Range)])
FormatProps=st('FormatProperties',[('linearTilingFeatures',U),('optimalTilingFeatures',U),('bufferFeatures',U)])
Attachment=st('AttachmentDescription',[('flags',U),('format',U),('samples',U),('loadOp',U),('storeOp',U),('stencilLoadOp',U),('stencilStoreOp',U),('initialLayout',U),('finalLayout',U)])
AttRef=st('AttachmentReference',[('attachment',U),('layout',U)])
Subpass=st('SubpassDescription',[('flags',U),('pipelineBindPoint',U),('inputAttachmentCount',U),('pInputAttachments',P),('colorAttachmentCount',U),('pColorAttachments',P),('pResolveAttachments',P),('pDepthStencilAttachment',P),('preserveAttachmentCount',U),('pPreserveAttachments',P)])
Dependency=st('SubpassDependency',[('srcSubpass',U),('dstSubpass',U),('srcStageMask',U),('dstStageMask',U),('srcAccessMask',U),('dstAccessMask',U),('dependencyFlags',U)])
RenderCI=typed('RenderPassCreateInfo',[('flags',U),('attachmentCount',U),('pAttachments',P),('subpassCount',U),('pSubpasses',P),('dependencyCount',U),('pDependencies',P)])
FB=typed('FramebufferCreateInfo',[('flags',U),('renderPass',H),('attachmentCount',U),('pAttachments',P),('width',U),('height',U),('layers',U)])
Binding=st('DescriptorSetLayoutBinding',[('binding',U),('descriptorType',U),('descriptorCount',U),('stageFlags',U),('pImmutableSamplers',P)])
LayoutCI=typed('DescriptorSetLayoutCreateInfo',[('flags',U),('bindingCount',U),('pBindings',P)])
PipelineLayoutCI=typed('PipelineLayoutCreateInfo',[('flags',U),('setLayoutCount',U),('pSetLayouts',P),('pushConstantRangeCount',U),('pPushConstantRanges',P)])
PoolSize=st('DescriptorPoolSize',[('type',U),('descriptorCount',U)])
PoolCI=typed('DescriptorPoolCreateInfo',[('flags',U),('maxSets',U),('poolSizeCount',U),('pPoolSizes',P)])
SetAI=typed('DescriptorSetAllocateInfo',[('descriptorPool',H),('descriptorSetCount',U),('pSetLayouts',P)])
BufferInfo=st('DescriptorBufferInfo',[('buffer',H),('offset',Q),('range',Q)])
Write=typed('WriteDescriptorSet',[('dstSet',H),('dstBinding',U),('dstArrayElement',U),('descriptorCount',U),('descriptorType',U),('pImageInfo',P),('pBufferInfo',P),('pTexelBufferView',P)])
Copy=typed('CopyDescriptorSet',[('srcSet',H),('srcBinding',U),('srcArrayElement',U),('dstSet',H),('dstBinding',U),('dstArrayElement',U),('descriptorCount',U)])
ShaderCI=typed('ShaderModuleCreateInfo',[('flags',U),('codeSize',S),('pCode',P)])
Stage=typed('PipelineShaderStageCreateInfo',[('flags',U),('stage',U),('module',H),('pName',C.c_char_p),('pSpecializationInfo',P)])
VertexBind=st('VertexInputBindingDescription',[('binding',U),('stride',U),('inputRate',U)])
VertexAttr=st('VertexInputAttributeDescription',[('location',U),('binding',U),('format',U),('offset',U)])
VertexInput=typed('PipelineVertexInputStateCreateInfo',[('flags',U),('vertexBindingDescriptionCount',U),('pVertexBindingDescriptions',P),('vertexAttributeDescriptionCount',U),('pVertexAttributeDescriptions',P)])
Assembly=typed('PipelineInputAssemblyStateCreateInfo',[('flags',U),('topology',U),('primitiveRestartEnable',U)])
Viewport=st('Viewport',[('x',F),('y',F),('width',F),('height',F),('minDepth',F),('maxDepth',F)])
ViewportState=typed('PipelineViewportStateCreateInfo',[('flags',U),('viewportCount',U),('pViewports',P),('scissorCount',U),('pScissors',P)])
Raster=typed('PipelineRasterizationStateCreateInfo',[('flags',U),('depthClampEnable',U),('rasterizerDiscardEnable',U),('polygonMode',U),('cullMode',U),('frontFace',U),('depthBiasEnable',U),('depthBiasConstantFactor',F),('depthBiasClamp',F),('depthBiasSlopeFactor',F),('lineWidth',F)])
MS=typed('PipelineMultisampleStateCreateInfo',[('flags',U),('rasterizationSamples',U),('sampleShadingEnable',U),('minSampleShading',F),('pSampleMask',P),('alphaToCoverageEnable',U),('alphaToOneEnable',U)])
BlendAtt=st('PipelineColorBlendAttachmentState',[('blendEnable',U),('srcColorBlendFactor',U),('dstColorBlendFactor',U),('colorBlendOp',U),('srcAlphaBlendFactor',U),('dstAlphaBlendFactor',U),('alphaBlendOp',U),('colorWriteMask',U)])
Blend=typed('PipelineColorBlendStateCreateInfo',[('flags',U),('logicOpEnable',U),('logicOp',U),('attachmentCount',U),('pAttachments',P),('blendConstants',F*4)])
Dynamic=typed('PipelineDynamicStateCreateInfo',[('flags',U),('dynamicStateCount',U),('pDynamicStates',P)])
Graphics=typed('GraphicsPipelineCreateInfo',[('flags',U),('stageCount',U),('pStages',P),('pVertexInputState',P),('pInputAssemblyState',P),('pTessellationState',P),('pViewportState',P),('pRasterizationState',P),('pMultisampleState',P),('pDepthStencilState',P),('pColorBlendState',P),('pDynamicState',P),('layout',H),('renderPass',H),('subpass',U),('basePipelineHandle',H),('basePipelineIndex',I)])
CmdPool=typed('CommandPoolCreateInfo',[('flags',U),('queueFamilyIndex',U)])
CmdAI=typed('CommandBufferAllocateInfo',[('commandPool',H),('level',U),('commandBufferCount',U)])
Begin=typed('CommandBufferBeginInfo',[('flags',U),('pInheritanceInfo',P)])
RenderBegin=typed('RenderPassBeginInfo',[('renderPass',H),('framebuffer',H),('renderArea',Rect),('clearValueCount',U),('pClearValues',P)])
ImageLayers=st('ImageSubresourceLayers',[('aspectMask',U),('mipLevel',U),('baseArrayLayer',U),('layerCount',U)])
ImageCopy=st('BufferImageCopy',[('bufferOffset',Q),('bufferRowLength',U),('bufferImageHeight',U),('imageSubresource',ImageLayers),('imageOffset',O3),('imageExtent',E3)])
Barrier=typed('MemoryBarrier',[('srcAccessMask',U),('dstAccessMask',U)])
FenceCI=typed('FenceCreateInfo',[('flags',U)])
Submit=typed('SubmitInfo',[('waitSemaphoreCount',U),('pWaitSemaphores',P),('pWaitDstStageMask',P),('commandBufferCount',U),('pCommandBuffers',P),('signalSemaphoreCount',U),('pSignalSemaphores',P)])

def ins(op,*args): return [((1+len(args))<<16)|op,*args]
def string(s):
    b=s.encode()+b'\0';b+=b'\0'*((-len(b))%4);return list(struct.unpack('<'+'I'*(len(b)//4),b))
def module(bound,*instructions): return [0x07230203,0x00010000,0,bound,0]+sum(instructions,[])
# Vertex: location0 vec2 -> Position member of output block.
VERT=module(24,ins(17,1),ins(14,0,1),ins(15,0,16,*string('main'),7,10),
    ins(71,7,30,0),ins(71,8,2),ins(72,8,0,11,0),
    ins(19,1),ins(33,2,1),ins(22,3,32),ins(23,4,3,2),ins(23,5,3,4),
    ins(32,6,1,4),ins(59,6,7,1),ins(30,8,5),ins(32,9,3,8),ins(59,9,10,3),
    ins(21,11,32,0),ins(43,11,12,0),ins(32,13,3,5),ins(43,3,14,0),ins(43,3,15,0x3f800000),
    ins(54,1,16,0,2),ins(248,17),ins(61,4,18,7),ins(81,3,19,18,0),ins(81,3,20,18,1),
    ins(80,5,21,19,20,14,15),ins(65,13,22,10,12),ins(62,22,21),ins(253),ins(56))
# Fragment: copy two independent UBOs to integer attachment locations 0,1.
FRAG=module(22,ins(17,1),ins(14,0,1),ins(15,4,14,*string('main'),10,11),ins(16,14,7),
    ins(71,5,2),ins(72,5,0,35,0),ins(71,7,34,0),ins(71,7,33,3),ins(71,8,34,1),ins(71,8,33,3),ins(71,10,30,0),ins(71,11,30,1),
    ins(19,1),ins(33,2,1),ins(21,3,32,0),ins(23,4,3,4),ins(30,5,4),ins(32,6,2,5),ins(59,6,7,2),ins(59,6,8,2),
    ins(32,9,3,4),ins(59,9,10,3),ins(59,9,11,3),ins(43,3,12,0),ins(32,13,2,4),
    ins(54,1,14,0,2),ins(248,15),ins(65,13,16,7,12),ins(61,4,17,16),ins(62,10,17),
    ins(65,13,18,8,12),ins(61,4,19,18),ins(62,11,19),ins(253),ins(56))

def main():
    instance=H();device=H();cleanup=[]
    def destroy(name,h): cleanup.append((name,h))
    def obj(name,info,destroy_name):
        h=create(name,device,info);destroy(destroy_name,h);return h
    try:
        app=App(0,None,b'WM02 independent authored SwiftShader raster',0,None,0,1<<22)
        ci=Instance(1,None,0,ptr(app),0,None,0,None)
        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);count=U()
        result('vkEnumeratePhysicalDevices',instance,ptr(count),None);require(count.value==1,'one physical device')
        physical=H();result('vkEnumeratePhysicalDevices',instance,ptr(count),ptr(physical))
        props=(C.c_ubyte*2048)();vk('vkGetPhysicalDeviceProperties',None,H,P)(physical,ptr(props))
        dtype=struct.unpack_from('<I',bytes(props),16)[0];name=bytes(props)[20:276].split(b'\0',1)[0].decode()
        require(dtype==4 and 'SwiftShader' in name,'exact CPU software driver')
        n=U();vk('vkGetPhysicalDeviceQueueFamilyProperties',None,H,P,P)(physical,ptr(n),None);require(0<n.value<=64,'queue count')
        families=(QueueProps*n.value)();vk('vkGetPhysicalDeviceQueueFamilyProperties',None,H,P,P)(physical,ptr(n),ptr(families))
        family=next(i for i,x in enumerate(families) if x.queueFlags&1 and x.queueCount)
        priority=F(1);qci=QueueCI(2,None,0,family,1,ptr(priority));dci=DeviceCI(3,None,0,1,ptr(qci),0,None,0,None,None)
        result('vkCreateDevice',physical,ptr(dci),None,ptr(device),types=[H,P,P,P]);queue=H();vk('vkGetDeviceQueue',None,H,U,U,P)(device,family,0,ptr(queue))
        mp=MemProps();vk('vkGetPhysicalDeviceMemoryProperties',None,H,P)(physical,ptr(mp))
        # Each buffer is bound at a nonzero aligned offset in its own allocation.
        # Cleanup is grouped manually: unmap, destroy buffer/image, free memory.
        def allocate(rq,flags):
            index=next(i for i in range(mp.memoryTypeCount) if rq.memoryTypeBits&(1<<i) and mp.memoryTypes[i].propertyFlags&flags==flags)
            return create('vkAllocateMemory',device,Allocation(5,None,rq.size+rq.alignment,index))
        def buffer(size,usage):
            b=create('vkCreateBuffer',device,BufferCI(12,None,0,size,usage,0,0,None));rq=MemReq()
            vk('vkGetBufferMemoryRequirements',None,H,H,P)(device,b,ptr(rq));require(0<rq.alignment<=1048576 and rq.size<=1048576,'buffer bounds')
            m=allocate(rq,6);destroy('vkFreeMemory',m);destroy('vkDestroyBuffer',b)
            result('vkBindBufferMemory',device,b,m,rq.alignment,types=[H,H,H,Q]);p=P()
            result('vkMapMemory',device,m,0,rq.size+rq.alignment,0,ptr(p),types=[H,H,Q,Q,U,P]);cleanup.append(('vkUnmapMemory',m))
            C.memset(p.value,0,rq.size+rq.alignment);return b,p.value+rq.alignment
        A=4096;ubo,up=buffer(A*8,0x10);vertex,vp=buffer(24,0x80);idx,ip=buffer(8,0x40);out,op=buffer(64,2)
        # Sentinel index at offset zero must be skipped. Reordered triangle is still full-screen.
        C.memmove(vp,struct.pack('<6f',-1,-1,3,-1,-1,3),24);C.memmove(ip,struct.pack('<4H',65535,2,0,1),8)
        C.memset(op,0xA5,64)
        for i in range(8):C.memmove(up+i*A,struct.pack('<4I',*(v+i for v in (0x1000,0x2000,0x3000,0x4000))),16)
        fmt=107 # VK_FORMAT_R32G32B32A32_UINT
        fp=FormatProps();vk('vkGetPhysicalDeviceFormatProperties',None,H,U,P)(physical,fmt,ptr(fp));require(fp.optimalTilingFeatures&0x80,'integer color attachment')
        images=[];views=[]
        for _ in range(2):
            im=create('vkCreateImage',device,ImageCI(14,None,0,1,fmt,E3(2,1,1),1,1,1,0,0x11,0,0,None,0));rq=MemReq()
            vk('vkGetImageMemoryRequirements',None,H,H,P)(device,im,ptr(rq));m=allocate(rq,1);destroy('vkFreeMemory',m);destroy('vkDestroyImage',im)
            result('vkBindImageMemory',device,im,m,0,types=[H,H,H,Q]);images.append(im)
            views.append(obj('vkCreateImageView',ViewCI(15,None,0,im,1,fmt,ComponentMap(0,0,0,0),Range(1,0,1,0,1)),'vkDestroyImageView'))
        attachments=arr(Attachment,*[Attachment(0,fmt,1,1,0,2,1,0,6) for _ in range(2)])
        refs=arr(AttRef,AttRef(0,2),AttRef(1,2));sub=Subpass(0,0,0,None,2,ptr(refs),None,None,0,None)
        dep=Dependency(0,0xffffffff,0x400,0x1000,0x100,0x800,0)
        render=obj('vkCreateRenderPass',RenderCI(38,None,0,2,ptr(attachments),1,ptr(sub),1,ptr(dep)),'vkDestroyRenderPass')
        va=arr(H,*views);frame=obj('vkCreateFramebuffer',FB(37,None,0,render,2,ptr(va),2,1,1),'vkDestroyFramebuffer')
        bind=Binding(3,8,1,0x10,None) # dynamic uniform buffer
        layout=obj('vkCreateDescriptorSetLayout',LayoutCI(32,None,0,1,ptr(bind)),'vkDestroyDescriptorSetLayout')
        layouts=arr(H,layout,layout);pl=obj('vkCreatePipelineLayout',PipelineLayoutCI(30,None,0,2,ptr(layouts),0,None),'vkDestroyPipelineLayout')
        ps=PoolSize(8,3);pool=obj('vkCreateDescriptorPool',PoolCI(33,None,0,3,1,ptr(ps)),'vkDestroyDescriptorPool')
        ls=arr(H,layout,layout,layout);sets=(H*3)();sai=SetAI(34,None,pool,3,ptr(ls));result('vkAllocateDescriptorSets',device,ptr(sai),ptr(sets))
        update=vk('vkUpdateDescriptorSets',None,H,U,P,U,P)
        def write(s,base):
            bi=BufferInfo(ubo,base,16);w=Write(35,None,s,3,0,1,8,None,ptr(bi),None);update(device,1,ptr(w),0,None)
        write(sets[0],A);cp=Copy(36,None,sets[0],3,0,sets[1],3,0,1);update(device,0,None,1,ptr(cp));write(sets[0],2*A);write(sets[2],6*A)
        def shader(words):
            raw=arr(U,*words);return obj('vkCreateShaderModule',ShaderCI(16,None,0,C.sizeof(raw),ptr(raw)),'vkDestroyShaderModule')
        vs,fs=shader(VERT),shader(FRAG);stages=arr(Stage,Stage(18,None,0,1,vs,b'main',None),Stage(18,None,0,16,fs,b'main',None))
        vb=VertexBind(0,8,0);at=VertexAttr(0,0,103,0) # R32G32_SFLOAT
        vi=VertexInput(19,None,0,1,ptr(vb),1,ptr(at));ass=Assembly(20,None,0,3,0)
        viewport=Viewport(0,0,2,1,0,1);scissor=Rect(O2(0,0),E2(2,1));vps=ViewportState(22,None,0,1,ptr(viewport),1,ptr(scissor))
        raster=Raster(23,None,0,0,0,0,0,0,0,0,0,0,1);ms=MS(24,None,0,1,0,0,None,0,0)
        blendrows=arr(BlendAtt,BlendAtt(0,0,0,0,0,0,0,15),BlendAtt(0,0,0,0,0,0,0,15));blend=Blend(26,None,0,0,0,2,ptr(blendrows),(F*4)())
        state=U(1);dynamic=Dynamic(27,None,0,1,ptr(state));gci=Graphics(28,None,0,2,ptr(stages),ptr(vi),ptr(ass),None,ptr(vps),ptr(raster),ptr(ms),None,ptr(blend),ptr(dynamic),pl,render,0,None,-1)
        pipe=H();result('vkCreateGraphicsPipelines',device,None,1,ptr(gci),None,ptr(pipe),types=[H,H,U,P,P,P]);destroy('vkDestroyPipeline',pipe)
        pool_cmd=obj('vkCreateCommandPool',CmdPool(39,None,0,family),'vkDestroyCommandPool');cai=CmdAI(40,None,pool_cmd,0,1);cb=H();result('vkAllocateCommandBuffers',device,ptr(cai),ptr(cb));begin=Begin(42,None,1,None);result('vkBeginCommandBuffer',cb,ptr(begin),types=[H,P])
        # Coherent host writes before submission. This dependency covers vertex/index/uniform reads.
        # The later UBO mutation occurs after recording and before actual vkQueueSubmit.
        b=Barrier(46,None,0x4000,0x8|0x2|0x4);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x4000,0x8|0x80,0,1,ptr(b),0,None,0,None)
        clear=arr(U,*([0]*8));rb=RenderBegin(43,None,render,frame,Rect(O2(0,0),E2(2,1)),2,ptr(clear));cmd('vkCmdBeginRenderPass',cb,[P,U],ptr(rb),0)
        cmd('vkCmdBindPipeline',cb,[U,H],0,pipe);vba=arr(H,vertex);zero=Q(0);cmd('vkCmdBindVertexBuffers',cb,[U,U,P,P],0,1,ptr(vba),ptr(zero));cmd('vkCmdBindIndexBuffer',cb,[H,Q,U],idx,2,0)
        def bindset(first,s,off):
            one=arr(H,s);d=U(off);cmd('vkCmdBindDescriptorSets',cb,[U,H,U,U,P,U,P],0,pl,first,1,ptr(one),1,ptr(d))
        bindset(1,sets[2],A)
        for i in range(2):
            bindset(0,sets[1-i],(2+i)*A);tile=Rect(O2(i,0),E2(1,1));cmd('vkCmdSetScissor',cb,[U,U,P],0,1,ptr(tile));cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0)
        cmd('vkCmdEndRenderPass',cb,[])
        for i,im in enumerate(images):
            region=ImageCopy(i*32,0,0,ImageLayers(1,0,0,1),O3(0,0,0),E3(2,1,1));cmd('vkCmdCopyImageToBuffer',cb,[H,U,H,U,P],im,6,out,1,ptr(region))
        b=Barrier(46,None,0x1000,0x2000);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x1000,0x4000,0,1,ptr(b),0,None,0,None)
        result('vkEndCommandBuffer',cb,types=[H])
        # Record-time data intentionally differs from independent submit-time oracle.
        offsets=[3,7,5];values=[]
        for i,slot in enumerate(offsets):
            value=struct.pack('<4I',*(v+i for v in (0xa101,0xb202,0xc303,0xd404)));values.append(value);require(C.string_at(up+slot*A,16)!=value,'record discriminator');C.memmove(up+slot*A,value,16)
        fence=obj('vkCreateFence',FenceCI(8,None,0),'vkDestroyFence');ca=arr(H,cb);si=Submit(4,None,0,None,None,1,ptr(ca),0,None)
        result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H]);fa=arr(H,fence);result('vkWaitForFences',device,1,ptr(fa),1,10000000000,types=[H,U,P,U,Q])
        data=C.string_at(op,64);expected=values[0]+values[2]+values[1]+values[1]
        require(data==expected,'exact attachment readback '+data.hex()+' expected '+expected.hex())
        print(json.dumps(dict(status='OBSERVED_AUTHORED_SWIFTSHADER_INDEXED_DUAL_SET_RASTER',driver=name,device_type=dtype,api_requested='1.0',indexed_draws=2,partial_bind_calls=3,descriptor_copies=1,attachments=2,integer_pixels=4,exact_words=16,actual_readback_sha256=hashlib.sha256(data).hexdigest(),retained_set_equal=True,copied_set_base_retained=True,post_record_pre_submit_host_mutation=True,nonzero_buffer_memory_binding=True,software_vulkan=True,spirv_hand_assembled=True,spirv_validator_available=False,validation_enabled=False,validation_errors=None,observer_layer=False,lavapipe=False,android_runtime=False,actual_case2_values_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False),sort_keys=True))
    finally:
        if device:
            vk('vkDeviceWaitIdle',I,H)(device)
            for n,h in reversed(cleanup):
                if n=='vkUnmapMemory':vk(n,None,H,H)(device,h)
                else:vk(n,None,H,H,P)(device,h,None)
            vk('vkDestroyDevice',None,H,P)(device,None)
        if instance:vk('vkDestroyInstance',None,H,P)(instance,None)

if __name__=='__main__':main()
