"""Authored Vulkan 1.1 clip-Y / viewport / face-culling contrast. No game data."""
import ctypes as C
import hashlib, itertools, json, os, struct, tempfile
from pathlib import Path

W=HGT=32
POINTS=(-.75,-.625,.6875,-.375,-.3125,.75)
ROOT=Path('/usr/lib/chromium')
PINS={'vk_swiftshader_icd.json':'c9eef28b6b984fec220ef0abfecc40b502d46946706e47bfe97707027cb818bd','libvk_swiftshader.so':'f91e503370930e033672174b847940da23cbd751efa083b60a3d8c0a70baa97c','libVkLayer_khronos_validation.so':'f95921ba6d01419339a8a199bbe055e327ae0cf409128f1416cc0a7bf945411d'}
U,I,Q,H,P,F,S=C.c_uint32,C.c_int32,C.c_uint64,C.c_void_p,C.c_void_p,C.c_float,C.c_size_t
T=C.c_char_p

def need(b,msg):
    if not b: raise RuntimeError(msg)
def st(n,fields):return type(n,(C.Structure,),{'_fields_':fields})
def typed(n,fields):return st(n,[('sType',U),('pNext',P)]+fields)
def ptr(x):return C.cast(C.byref(x),P)
def arr(t,*x):return (t*len(x))(*x)
def ins(op,*args):return [(len(args)+1)*65536+op,*args]
def string(s):
    b=s.encode()+b'\0';b+=b'\0'*((-len(b))%4);return list(struct.unpack('<'+'I'*(len(b)//4),b))
def spv(bound,*code):return [0x07230203,0x10000,0,bound,0]+sum(code,[])

def vertex(neg):
    return spv(24,ins(17,1),ins(14,0,1),ins(15,0,16,*string('main'),7,10),ins(71,7,30,0),ins(71,8,2),ins(72,8,0,11,0),ins(19,1),ins(33,2,1),ins(22,3,32),ins(23,4,3,2),ins(23,5,3,4),ins(32,6,1,4),ins(59,6,7,1),ins(30,8,5),ins(32,9,3,8),ins(59,9,10,3),ins(21,11,32,0),ins(43,11,12,0),ins(32,13,3,5),ins(43,3,14,0),ins(43,3,15,0x3f800000),ins(54,1,16,0,2),ins(248,17),ins(61,4,18,7),ins(81,3,19,18,0),ins(81,3,20,18,1),ins(127,3,23,20) if neg else [],ins(80,5,21,19,23 if neg else 20,14,15),ins(65,13,22,10,12),ins(62,22,21),ins(253),ins(56))
FRAG=spv(12,ins(17,1),ins(14,0,1),ins(15,4,9,*string('main'),6),ins(16,9,7),ins(71,6,30,0),ins(19,1),ins(33,2,1),ins(21,3,32,0),ins(23,4,3,4),ins(32,5,3,4),ins(59,5,6,3),ins(43,3,7,1),ins(44,4,8,7,7,7,7),ins(54,1,9,0,2),ins(248,10),ins(62,6,8),ins(253),ins(56))

# Minimal Linux x86_64 Vulkan ABI: opaque pointer handles and exact struct fields.
def fields(spec):return [(k,globals()[t]) for k,t in (p.split(':') for p in spec.split())]
def plain(n,s):return st(n,fields(s))
def ts(n,s):return typed(n,fields(s))
E2=plain('Extent2D','width:U height:U');E3=plain('Extent3D','width:U height:U depth:U')
O2=plain('Offset2D','x:I y:I');O3=plain('Offset3D','x:I y:I z:I');Rect=plain('Rect','offset:O2 extent:E2')
App=ts('App','name:T version:U engine:T engineVersion:U api:U');Inst=ts('Instance','flags:U app:P nl:U layers:P ne:U extensions:P')
Queue=ts('Queue','flags:U family:U count:U priorities:P');Dev=ts('Device','flags:U count:U queues:P nl:U layers:P ne:U extensions:P features:P')
QP=plain('QueueProps','flags:U count:U timestamp:U granularity:E3');MT=plain('MemoryType','flags:U heap:U');MH=plain('MemoryHeap','size:Q flags:U');MT32=MT*32;MH16=MH*16
MP=plain('MemoryProps','count:U types:MT32 heaps:U heap:MH16');Req=plain('Requirements','size:Q align:Q bits:U');Alloc=ts('Allocation','size:Q index:U')
Buf=ts('Buffer','flags:U size:Q usage:U share:U count:U indices:P');Img=ts('Image','flags:U typ:U format:U extent:E3 mips:U layers:U samples:U tiling:U usage:U share:U count:U indices:P layout:U')
CM=plain('Components','r:U g:U b:U a:U');Range=plain('Range','aspect:U mip:U mips:U layer:U layers:U');View=ts('View','flags:U image:H type:U format:U components:CM range:Range')
Attach=plain('Attachment','flags:U format:U samples:U load:U store:U stencilLoad:U stencilStore:U initial:U final:U');Ref=plain('AttachmentRef','attachment:U layout:U')
Sub=plain('Subpass','flags:U bind:U count:U inputs:P colors:U color:P resolve:P depth:P preserveCount:U preserve:P');Dep=plain('Dependency','src:U dst:U srcStage:U dstStage:U srcAccess:U dstAccess:U flags:U')
Render=ts('Render','flags:U count:U attachments:P subcount:U subs:P depcount:U deps:P');FB=ts('Framebuffer','flags:U pass_:H count:U views:P width:U height:U layers:U')
PL=ts('PipelineLayout','flags:U count:U sets:P ranges:U push:P');Shader=ts('Shader','flags:U size:S code:P');Stage=ts('Stage','flags:U stage:U module:H name:T specialization:P')
VB=plain('VertexBinding','binding:U stride:U rate:U');VA=plain('VertexAttribute','location:U binding:U format:U offset:U');VI=ts('VertexInput','flags:U nb:U bindings:P na:U attrs:P');IA=ts('InputAssembly','flags:U topology:U restart:U')
VP=plain('Viewport','x:F y:F width:F height:F min:F max:F');VPS=ts('ViewportState','flags:U nv:U viewports:P ns:U scissors:P');RS=ts('Raster','flags:U clamp:U discard:U polygon:U cull:U front:U bias:U constant:F biasClamp:F slope:F line:F')
MS=ts('Multisample','flags:U samples:U shading:U min:F mask:P alpha:U alphaOne:U');BA=plain('BlendAttachment','enable:U src:U dst:U op:U srcA:U dstA:U opA:U mask:U');F4=F*4;Blend=ts('Blend','flags:U logic:U op:U count:U attachments:P constants:F4')
GP=ts('Graphics','flags:U count:U stages:P vi:P ia:P tess:P vp:P rs:P ms:P depth:P blend:P dynamic:P layout:H pass_:H subpass:U base:H index:I')
CP=ts('CommandPool','flags:U family:U');CA=ts('CommandAlloc','pool:H level:U count:U');Begin=ts('Begin','flags:U inheritance:P');RB=ts('RenderBegin','pass_:H frame:H area:Rect count:U clear:P')
Layers=plain('ImageLayers','aspect:U mip:U layer:U count:U');Copy=plain('Copy','offset:Q row:U height:U layers:Layers origin:O3 extent:E3');Barrier=ts('Barrier','src:U dst:U');Fence=ts('Fence','flags:U');Submit=ts('Submit','nw:U wait:P stages:P nc:U commands:P ns:U signal:P')
DebugData=ts('DebugData','flags:U idName:T idNumber:I message:T');Callback=C.CFUNCTYPE(U,U,U,C.POINTER(DebugData),P);Debug=ts('Debug','flags:U severity:U types:U callback:Callback user:P')

# CPU reference independent of shader/pipeline execution. No sample lies on an edge.
def oracle(mirror):
    v=[((POINTS[i]+1)*W/2,(1+POINTS[i+1]*(-1 if mirror else 1))*HGT/2) for i in range(0,6,2)]
    mask=[]
    for y in range(HGT):
        for x in range(W):
            z=[(b[0]-a[0])*(y+.5-a[1])-(b[1]-a[1])*(x+.5-a[0]) for a,b in zip(v,v[1:]+v[:1])]
            need(all(z),'sample on edge');mask.append(int(all(k>0 for k in z) or all(k<0 for k in z)))
    return tuple(mask)

def run():
    need(C.sizeof(P)==8,'64-bit ABI')
    for name,d in PINS.items():need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==d,'driver pin '+name)
    for k in ('VK_INSTANCE_LAYERS','VK_LOADER_LAYERS_ENABLE','VK_LAYER_PATH','VK_ADD_LAYER_PATH','VK_LOADER_LAYERS_ALLOW','VK_LOADER_LAYERS_DISABLE','VK_ADD_DRIVER_FILES'):need(not os.environ.get(k),'unexpected layer environment')
    os.environ['VK_DRIVER_FILES']=str(ROOT/'vk_swiftshader_icd.json');os.environ.pop('VK_ICD_FILENAMES',None)
    with tempfile.TemporaryDirectory(prefix='wm02-cull-') as tmp:
        Path(tmp,'layer.json').write_text(json.dumps({'file_format_version':'1.1.2','layer':{'name':'VK_LAYER_KHRONOS_validation','type':'GLOBAL','library_path':str(ROOT/'libVkLayer_khronos_validation.so'),'api_version':'1.4.335','implementation_version':'1','description':'pinned local validation'}}))
        os.environ['VK_LAYER_PATH']=tmp
        try:return raster()
        finally:os.environ.pop('VK_LAYER_PATH',None)

def raster():
    V=C.CDLL('libvulkan.so.1');instance=H();device=H();cleanup=[];msgs=[];rows={}
    def vk(n,ret,*types):
        f=getattr(V,n);f.restype=ret;f.argtypes=types;return f
    def result(n,*args,types=None):
        r=vk(n,I,*(types or [H]+[P]*(len(args)-1)))(*args);need(r==0,n+': '+str(r))
    def create(n,info,destroy):
        h=H();result(n,device,ptr(info),None,ptr(h));cleanup.append((destroy,h));return h
    def cmd(n,c,types,*args):vk(n,None,H,*types)(c,*args)
    @Callback
    def callback(sev,typ,data,user):
        if len(msgs)<100:msgs.append((int(sev),(data.contents.idName or b'').decode(errors='replace'),(data.contents.message or b'').decode(errors='replace')[:1000]))
        return 0
    dbg=Debug(1000128004,None,0,0x1100,7,callback,None);names=arr(T,b'VK_LAYER_KHRONOS_validation');ext=arr(T,b'VK_EXT_debug_utils');app=App(0,None,b'WM02 cull contrast',0,None,0,(1<<22)|(1<<12));ci=Inst(1,ptr(dbg),0,ptr(app),1,ptr(names),1,ptr(ext));mess=H();destroy_debug=None
    try:
        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);proc=vk('vkGetInstanceProcAddr',P,H,T)
        create_debug=proc(instance,b'vkCreateDebugUtilsMessengerEXT');destroy_debug=proc(instance,b'vkDestroyDebugUtilsMessengerEXT');need(create_debug and destroy_debug,'debug utils')
        need(C.CFUNCTYPE(I,H,P,P,P)(create_debug)(instance,ptr(dbg),None,ptr(mess))==0,'debug messenger')
        count=U();result('vkEnumeratePhysicalDevices',instance,ptr(count),None);need(count.value==1,'device count');physical=H();result('vkEnumeratePhysicalDevices',instance,ptr(count),ptr(physical));props=(C.c_ubyte*2048)();vk('vkGetPhysicalDeviceProperties',None,H,P)(physical,ptr(props));api=struct.unpack_from('<I',bytes(props))[0];dtype=struct.unpack_from('<I',bytes(props),16)[0];name=bytes(props)[20:276].split(b'\0',1)[0].decode();need(api>=app.api and dtype==4 and 'SwiftShader' in name,'device/API')
        n=U();vk('vkGetPhysicalDeviceQueueFamilyProperties',None,H,P,P)(physical,ptr(n),None);need(0<n.value<=64,'queue count');families=(QP*n.value)();vk('vkGetPhysicalDeviceQueueFamilyProperties',None,H,P,P)(physical,ptr(n),ptr(families));family=next(i for i,x in enumerate(families) if x.flags&1 and x.count);priority=F(1);qci=Queue(2,None,0,family,1,ptr(priority));dci=Dev(3,None,0,1,ptr(qci),0,None,0,None,None);result('vkCreateDevice',physical,ptr(dci),None,ptr(device),types=[H,P,P,P]);queue=H();vk('vkGetDeviceQueue',None,H,U,U,P)(device,family,0,ptr(queue));mp=MP();vk('vkGetPhysicalDeviceMemoryProperties',None,H,P)(physical,ptr(mp))
        def mem(req,flags):
            need(0<req.size<=1048576,'allocation bound');i=next(i for i in range(mp.count) if req.bits&(1<<i) and mp.types[i].flags&flags==flags);return create('vkAllocateMemory',Alloc(5,None,req.size,i),'vkFreeMemory')
        def buf(size,usage):
            b=create('vkCreateBuffer',Buf(12,None,0,size,usage,0,0,None),'vkDestroyBuffer');rq=Req();vk('vkGetBufferMemoryRequirements',None,H,H,P)(device,b,ptr(rq));cleanup.pop();m=mem(rq,6);cleanup.append(('vkDestroyBuffer',b));result('vkBindBufferMemory',device,b,m,0,types=[H,H,H,Q]);p=P();result('vkMapMemory',device,m,0,rq.size,0,ptr(p),types=[H,H,Q,Q,U,P]);cleanup.append(('vkUnmapMemory',m));return b,p.value
        size=W*HGT*16;vb,vp=buf(24,0x80);ib,ip=buf(12,0x40);out,op=buf(size,2);C.memmove(vp,struct.pack('<6f',*POINTS),24);C.memmove(ip,struct.pack('<6H',0,1,2,0,2,1),12)
        fmt=107;im=create('vkCreateImage',Img(14,None,0,1,fmt,E3(W,HGT,1),1,1,1,0,0x11,0,0,None,0),'vkDestroyImage');rq=Req();vk('vkGetImageMemoryRequirements',None,H,H,P)(device,im,ptr(rq));cleanup.pop();m=mem(rq,1);cleanup.append(('vkDestroyImage',im));result('vkBindImageMemory',device,im,m,0,types=[H,H,H,Q]);view=create('vkCreateImageView',View(15,None,0,im,1,fmt,CM(0,0,0,0),Range(1,0,1,0,1)),'vkDestroyImageView')
        a=Attach(0,fmt,1,1,0,2,1,0,6);ref=Ref(0,2);sub=Sub(0,0,0,None,1,ptr(ref),None,None,0,None);dep=Dep(0,0xffffffff,0x400,0x1000,0x100,0x800,0);rp=create('vkCreateRenderPass',Render(38,None,0,1,ptr(a),1,ptr(sub),1,ptr(dep)),'vkDestroyRenderPass');va=arr(H,view);fb=create('vkCreateFramebuffer',FB(37,None,0,rp,1,ptr(va),W,HGT,1),'vkDestroyFramebuffer');pl=create('vkCreatePipelineLayout',PL(30,None,0,0,None,0,None),'vkDestroyPipelineLayout')
        def shader(words):
            raw=arr(U,*words);return create('vkCreateShaderModule',Shader(16,None,0,C.sizeof(raw),ptr(raw)),'vkDestroyShaderModule')
        vss=[shader(vertex(i)) for i in (0,1)];fs=shader(FRAG);binding=VB(0,8,0);attr=VA(0,0,103,0);vi=VI(19,None,0,1,ptr(binding),1,ptr(attr));ia=IA(20,None,0,3,0);sc=Rect(O2(0,0),E2(W,HGT));ms=MS(24,None,0,1,0,0,None,0,0);ba=BA(0,0,0,0,0,0,0,15);blend=Blend(26,None,0,0,0,1,ptr(ba),F4());pool=create('vkCreateCommandPool',CP(39,None,0,family),'vkDestroyCommandPool');fence=create('vkCreateFence',Fence(8,None,0),'vkDestroyFence')
        refs=(oracle(False),oracle(True));need(0<sum(refs[0])<W*HGT and refs[0]!=refs[1],'asymmetric coverage')
        for flip,negative,front,cull in itertools.product(range(2),range(2),range(2),(0,1,2)):
            stages=arr(Stage,Stage(18,None,0,1,vss[flip],b'main',None),Stage(18,None,0,16,fs,b'main',None));v=VP(0,HGT if negative else 0,W,-HGT if negative else HGT,0,1);vs=VPS(22,None,0,1,ptr(v),1,ptr(sc));rs=RS(23,None,0,0,0,0,cull,front,0,0,0,0,1);g=GP(28,None,0,2,ptr(stages),ptr(vi),ptr(ia),None,ptr(vs),ptr(rs),ptr(ms),None,ptr(blend),None,pl,rp,0,None,-1);p=H();result('vkCreateGraphicsPipelines',device,None,1,ptr(g),None,ptr(p),types=[H,H,U,P,P,P]);cleanup.append(('vkDestroyPipeline',p))
            for reverse in range(2):
                C.memset(op,0xa5,size);cb=H();ca=CA(40,None,pool,0,1);result('vkAllocateCommandBuffers',device,ptr(ca),ptr(cb));b=Begin(42,None,1,None);result('vkBeginCommandBuffer',cb,ptr(b),types=[H,P]);bar=Barrier(46,None,0x4000,0x6);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x4000,0x4,0,1,ptr(bar),0,None,0,None);clear=arr(U,0,0,0,0);rb=RB(43,None,rp,fb,sc,1,ptr(clear));cmd('vkCmdBeginRenderPass',cb,[P,U],ptr(rb),0);cmd('vkCmdBindPipeline',cb,[U,H],0,p);verts=arr(H,vb);zero=Q(0);cmd('vkCmdBindVertexBuffers',cb,[U,U,P,P],0,1,ptr(verts),ptr(zero));cmd('vkCmdBindIndexBuffer',cb,[H,Q,U],ib,6*reverse,0);cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0);cmd('vkCmdEndRenderPass',cb,[]);region=Copy(0,0,0,Layers(1,0,0,1),O3(0,0,0),E3(W,HGT,1));cmd('vkCmdCopyImageToBuffer',cb,[H,U,H,U,P],im,6,out,1,ptr(region));bar=Barrier(46,None,0x1000,0x2000);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x1000,0x4000,0,1,ptr(bar),0,None,0,None);result('vkEndCommandBuffer',cb,types=[H]);need(not msgs,'validation before submit '+repr(msgs));cs=arr(H,cb);si=Submit(4,None,0,None,None,1,ptr(cs),0,None);result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H]);fa=arr(H,fence);result('vkWaitForFences',device,1,ptr(fa),1,10000000000,types=[H,U,P,U,Q]);result('vkResetFences',device,1,ptr(fa),types=[H,U,P]);vk('vkFreeCommandBuffers',None,H,H,U,P)(device,pool,1,ptr(cs));raw=C.string_at(op,size);words=list(struct.iter_unpack('<4I',raw));need(all(x in ((0,0,0,0),(1,1,1,1)) for x in words),'unexpected pixel');mask=tuple(x[0] for x in words);need(mask in (refs[flip^negative],(0,)*(W*HGT)),'coverage oracle');rows[flip,negative,front,cull,reverse]=mask
        # Culling tests do not depend on assuming which API frontFace name maps to the input order.
        zero=(0,)*(W*HGT);checks=0
        for flip,negative,front,reverse in itertools.product(range(2),repeat=4):
            a,b,c=[rows[flip,negative,front,k,reverse] for k in (0,1,2)];r=refs[flip^negative];need(a==r and {b,c}=={r,zero},'complement');checks+=1
            for k in (1,2):
                need(rows[flip,negative,front,k,reverse]==rows[flip^1,negative^1,front,k,reverse],'double flip');need(rows[flip,negative,front,k,reverse]==rows[flip,negative,front^1,3-k,reverse],'frontFace exchange');need(rows[flip,negative,front,k,reverse]==rows[flip,negative,front,3-k,reverse^1],'index winding exchange');need(bool(sum(rows[flip,negative,front,k,reverse]))!=bool(sum(rows[flip^1,negative,front,k,reverse])),'single shader flip');need(bool(sum(rows[flip,negative,front,k,reverse]))!=bool(sum(rows[flip,negative^1,front,k,reverse])),'single viewport flip');checks+=5
        result_rows=[{'shader_y_flip':f,'negative_viewport':n,'front_face':ff,'cull':c,'reverse_indices':r,'visible_pixels':sum(m),'mask_sha256':hashlib.sha256(bytes(m)).hexdigest()} for (f,n,ff,c,r),m in sorted(rows.items())]
    finally:
        if device:
            vk('vkDeviceWaitIdle',I,H)(device)
            for n,h in reversed(cleanup):
                if n=='vkUnmapMemory':vk(n,None,H,H)(device,h)
                else:vk(n,None,H,H,P)(device,h,None)
            vk('vkDestroyDevice',None,H,P)(device,None)
        if instance:
            if mess:C.CFUNCTYPE(None,H,H,P)(destroy_debug)(instance,mess,None)
            vk('vkDestroyInstance',None,H,P)(instance,None)
    need(not msgs,'validation '+repr(msgs));return dict(status='AUTHORED_WM02_Y_VIEWPORT_CULL_CONTRAST',driver=name,api='1.1',validation_errors=0,validation_warnings=0,submissions=len(rows),indexed_draws=len(rows),pixel_comparisons=len(rows)*W*HGT,coverage_pixels=sum(refs[0]),checks=checks,rows=result_rows,original_read=False,android=False,game=False,repair=False,XAPK=False)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
