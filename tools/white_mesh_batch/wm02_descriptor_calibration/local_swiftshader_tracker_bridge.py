"""Authored actual Vulkan call-boundary shadow tracker vs software raster.
Not an installed observer layer, original game, Android or Lavapipe test.
"""
import argparse, contextlib, ctypes as C, hashlib, io, json, os, subprocess, tempfile
from pathlib import Path

BASE='0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
BARRIER='7a92848fe4fde23c6b6f649952f3b1fb35ec5b09'
PINS={'descriptor_tracker.hpp':'392fd97183366689b2375874c33a7bafd55a08aa',
      'partial_bind_plan.hpp':'fd1e8e0add22a8d1d32f1364523cba9b157d6c35',
      'stage_partial_tracker.py':'eaa5bb20a03ddf51eeb667afce7cd9f9ec3dac76'}
GENERATED='62f19ffc2585507f11c6b9b9695518836db4a506'
CPP=r'''#include "descriptor_tracker_multiset.hpp"
#include <memory>
using namespace wm02_multiset;
static std::unique_ptr<Tracker> t;
extern "C" int event(uint32_t op,uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,void* p){
try {
    switch(op){
    case 0: t=std::make_unique<Tracker>(a);break;
    case 1: t->create_buffer(a,b);break;
    case 2: t->allocate_memory(a,b,c!=0);break;
    case 3: t->bind_buffer_memory(a,b,c);break;
    case 4: t->map_memory(a,b,c,static_cast<uint8_t*>(p));break;
    case 5: t->create_layout(a,{{static_cast<uint32_t>(b),Kind::uniform_dynamic,static_cast<uint32_t>(c)}});break;
    case 6: t->create_pipeline_layout(a,{b,c});break;
    case 7: t->create_descriptor_pool(a);break;
    case 8: t->allocate_set(a,b,c);break;
    case 9: t->write_uniform(a,{static_cast<uint32_t>(b),static_cast<uint32_t>(c)},d,e,f);break;
    case 10: t->copy(a,{3,0},b,{3,0},static_cast<uint32_t>(c));break;
    case 11: t->create_command_pool(a);break;
    case 12: t->allocate_command(a,b);break;
    case 13: t->begin(a);break;
    case 14: t->bind_sets(a,b,static_cast<uint32_t>(c),{d},{static_cast<uint32_t>(e)});break;
    case 15: t->record(a,b);break;
    case 16: t->end(a);break;
    case 17: {
        auto s=t->submit(a);
        if(s.size()!=2||!p||b!=64)return -2;
        auto out=static_cast<uint8_t*>(p);
        for(size_t i=0;i<2;++i){
            if(s[i].draw!=i||s[i].opaque_slots||s[i].rows.size()!=2||!s[i].coherent_host_snapshot_only||s[i].gpu_consumption_verified)return -2;
            for(size_t j=0;j<2;++j){
                auto& r=s[i].rows[j];
                if(r.set!=j||r.binding!=3||r.element||r.range!=16||r.bytes.size()!=16)return -2;
                std::memcpy(out+16*(2*i+j),r.bytes.data(),16);
            }
        }break;}
    case 18: t->unmap_memory(a);break;
    case 19: t->destroy_buffer(a);break;
    case 20: t->free_memory(a);break;
    case 21: t->destroy_layout(a);break;
    case 22: t->destroy_pipeline_layout(a);break;
    case 23: t->destroy_descriptor_pool(a);break;
    case 24: t->destroy_command_pool(a);break;
    case 25: t.reset();break;
    default:return -3;
    }return 0;
} catch(const Rejected& r){return 100+static_cast<int>(r.fault);}catch(...){return -1;}
}
'''

def need(ok,why):
    if not ok: raise RuntimeError(why)
def blob(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(path,sha):
    raw=path.read_bytes();need(blob(raw)==sha,'source pin '+path.name);return raw
def replace(src,old,new):
    need(src.count(old)==1,'anchor '+old[:80]);return src.replace(old,new,1)
def iv(x):
    return int(x.value or 0) if isinstance(x,C._SimpleCData) else int(x or 0)
def digest(x): return hashlib.sha256(x).hexdigest()

class Mirror:
    def __init__(self,lib,scope,negative):
        self.s=scope;self.negative=negative;self.count={};self.bound={};self.pipelines={};self.flags=None;self.snapshot=None
        self.fn=lib.event;self.fn.argtypes=[C.c_uint32]+[C.c_uint64]*6+[C.c_void_p];self.fn.restype=C.c_int
        self.event(0,4096) # authored stride contract, not device minimum claim
    def event(self,op,*args,p=None):
        need(len(args)<=6,'event arity');v=[iv(x) for x in args];r=self.fn(op,*v,*([0]*(6-len(v))),p)
        need(r==0,'tracker event %d: %d'%(op,r));self.count[op]=self.count.get(op,0)+1
    def get(self,x,key): return C.cast(x,C.POINTER(self.s[key])).contents
    def handles(self,p,n): return C.cast(p,C.POINTER(C.c_void_p*n)).contents
    def pre(self,name,args):
        if name=='vkQueueSubmit':
            need(args[1]==1 and self.snapshot is None,'one submit');si=self.get(args[2],'Submit')
            need(si.commandBufferCount==1 and not si.waitSemaphoreCount and not si.signalSemaphoreCount,'submit scope')
            out=(C.c_ubyte*64)();self.event(17,self.handles(si.pCommandBuffers,1)[0],64,p=out);self.snapshot=bytes(out)
    def post(self,name,a,r):
        # Each success is observed using the same actual arguments/returned handles.
        if r not in (None,0): return
        g,h,e=self.get,self.handles,self.event
        if name=='vkGetPhysicalDeviceMemoryProperties': self.flags=[x.propertyFlags for x in g(a[1],'MemProps').memoryTypes][:g(a[1],'MemProps').memoryTypeCount]
        elif name=='vkCreateBuffer': e(1,h(a[3],1)[0],g(a[1],'BufferCI').size)
        elif name=='vkAllocateMemory':
            c=g(a[1],'Allocation');need(self.flags is not None,'actual memory flags');e(2,h(a[3],1)[0],c.allocationSize,bool(self.flags[c.memoryTypeIndex]&4))
        elif name=='vkBindBufferMemory': e(3,a[1],a[2],a[3])
        elif name=='vkMapMemory': e(4,a[1],a[2],a[3],p=h(a[5],1)[0])
        elif name=='vkCreateDescriptorSetLayout':
            c=g(a[1],'LayoutCI');need(c.bindingCount==1,'layout count');b=g(c.pBindings,'Binding');need(b.descriptorType==8 and b.descriptorCount==1,'layout type');e(5,h(a[3],1)[0],b.binding,b.descriptorCount)
        elif name=='vkCreatePipelineLayout':
            c=g(a[1],'PipelineLayoutCI');need(c.setLayoutCount==2,'two layouts');e(6,h(a[3],1)[0],*h(c.pSetLayouts,2))
        elif name=='vkCreateDescriptorPool': e(7,h(a[3],1)[0])
        elif name=='vkAllocateDescriptorSets':
            c=g(a[1],'SetAI');need(c.descriptorSetCount==3,'three sets')
            for x,l in zip(h(a[2],3),h(c.pSetLayouts,3)): e(8,x,c.descriptorPool,l)
        elif name=='vkUpdateDescriptorSets':
            need(a[1] in (0,1) and a[3] in (0,1),'update scope')
            if a[1]:
                w=g(a[2],'Write');need(w.descriptorType==8 and w.descriptorCount==1,'write scope');b=g(w.pBufferInfo,'BufferInfo');e(9,w.dstSet,w.dstBinding,w.dstArrayElement,b.buffer,b.offset,b.range)
            if a[3]:
                c=g(a[4],'Copy');need((c.srcBinding,c.srcArrayElement,c.dstBinding,c.dstArrayElement,c.descriptorCount)==(3,0,3,0,1),'copy scope');e(10,c.srcSet,c.dstSet,c.descriptorCount)
        elif name=='vkCreateGraphicsPipelines':
            need(a[2]==1,'one pipeline');self.pipelines[iv(h(a[5],1)[0])]=g(a[3],'Graphics').layout
        elif name=='vkCreateCommandPool': e(11,h(a[3],1)[0])
        elif name=='vkAllocateCommandBuffers':
            c=g(a[1],'CmdAI');need(c.level==0 and c.commandBufferCount==1,'command scope');e(12,h(a[2],1)[0],c.commandPool)
        elif name=='vkBeginCommandBuffer': need(g(a[1],'Begin').flags==1,'one-time command');e(13,a[0])
        elif name=='vkCmdBindPipeline': need(a[1]==0,'graphics');self.bound[iv(a[0])]=self.pipelines[iv(a[2])]
        elif name=='vkCmdBindDescriptorSets':
            need(a[1]==0 and a[4]==1 and a[6]==1,'partial bind');off=C.cast(a[7],C.POINTER(C.c_uint32)).contents.value
            if self.negative and a[3]==1:
                need(off==4096,'intentional shadow-only control');off=0
            e(14,a[0],a[2],a[3],h(a[5],1)[0],off)
        elif name=='vkCmdDrawIndexed': need(tuple(a[1:])==(3,1,0,0,0),'indexed draw');e(15,a[0],self.bound[iv(a[0])])
        elif name=='vkEndCommandBuffer': e(16,a[0])
        elif name=='vkUnmapMemory': e(18,a[1])
        elif name=='vkDestroyBuffer': e(19,a[1])
        elif name=='vkFreeMemory': e(20,a[1])
        elif name=='vkDestroyDescriptorSetLayout': e(21,a[1])
        elif name=='vkDestroyPipelineLayout': e(22,a[1])
        elif name=='vkDestroyDescriptorPool': e(23,a[1])
        elif name=='vkDestroyCommandPool': e(24,a[1])
        elif name=='vkDestroyDevice': e(25)

def main(a):
    src=pin(a.base,BASE).decode();barrier_raw=pin(a.barrier,BARRIER);barrier={'__name__':'pinned','__file__':str(a.barrier)};exec(compile(barrier_raw,str(a.barrier),'exec'),barrier)
    for p,d in barrier['PINS'].items(): need(digest(p.read_bytes())==d,'local driver/layer pin')
    for n,p in PINS.items(): pin(a.root/n,p)
    with tempfile.TemporaryDirectory(prefix='wm02-shadow-') as tmp:
        t=Path(tmp);gen=t/'descriptor_tracker_multiset.hpp';subprocess.run(['python',str(a.root/'stage_partial_tracker.py'),'--root',str(a.root),'--out',str(gen)],check=True,timeout=30);pin(gen,GENERATED)
        bridge=t/'bridge.cpp';bridge.write_text(CPP);so=t/'bridge.so'
        subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-I',str(a.root),str(bridge),'-o',str(so)],check=True,timeout=60)
        scope={'__name__':'__main__','__file__':str(a.base)};mirror=Mirror(C.CDLL(str(so)),scope,a.mode=='negative') if a.mode!='off' else None
        messages=[];installed=[False];state={};U,I,H,P=(barrier[k] for k in ('U','I','H','P'));ptr,Debug,Callback,LayerProp=(barrier[k] for k in ('ptr','Debug','Callback','LayerProp'))
        @Callback
        def callback(severity,typ,data,user):
            if len(messages)<128: messages.append((int(severity),(data.contents.idName or b'').decode('utf8','replace')))
            return 0
        debug=Debug(1000128004,None,0,0x1100,7,callback,None);names=(C.c_char_p*1)(b'VK_LAYER_KHRONOS_validation');ext=(C.c_char_p*1)(b'VK_EXT_debug_utils')
        def setup(app,instance):
            vk,result,Instance=(scope[k] for k in ('vk','result','Instance'));count=U();result('vkEnumerateInstanceLayerProperties',ptr(count),None,types=[P,P]);need(0<count.value<=128,'layer count');props=(LayerProp*count.value)();result('vkEnumerateInstanceLayerProperties',ptr(count),ptr(props),types=[P,P]);found=[p for p in props if p.name==b'VK_LAYER_KHRONOS_validation'];need(len(found)==1 and found[0].specVersion==0x40414f,'validation layer pin')
            ci=Instance(1,ptr(debug),0,ptr(app),1,ptr(names),1,ptr(ext));result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);proc=vk('vkGetInstanceProcAddr',P,H,C.c_char_p);create=proc(instance,b'vkCreateDebugUtilsMessengerEXT');destroy=proc(instance,b'vkDestroyDebugUtilsMessengerEXT');need(create and destroy,'debug funcs');messenger=H();need(C.CFUNCTYPE(I,H,P,P,P)(create)(instance,ptr(debug),None,ptr(messenger))==0,'messenger');state.update(messenger=messenger,destroy=destroy);installed[0]=True
        def cleanup(instance):
            C.CFUNCTYPE(None,H,H,P)(state['destroy'])(instance,state['messenger'],None);scope['vk']('vkDestroyInstance',None,H,P)(instance,None)
        def wrap(name,f):
            if mirror is None:return f
            def invoke(*args):
                mirror.pre(name,args);r=f(*args);mirror.post(name,args,r);return r
            return invoke
        readback=[]
        def check(data): readback.append(bytes(data))
        manifest={'file_format_version':'1.1.2','layer':{'name':'VK_LAYER_KHRONOS_validation','type':'GLOBAL','library_path':str(barrier['LAYER']),'api_version':'1.4.335','implementation_version':'1','description':'Pinned installed Khronos validation'}}
        (t/'VkLayer_khronos_validation.json').write_text(json.dumps(manifest))
        src=replace(src,"V=C.CDLL('libvulkan.so.1');", "os.environ['VK_LAYER_PATH']="+repr(tmp)+"\nV=C.CDLL('libvulkan.so.1');")
        src=replace(src,'f.argtypes=types;return f','f.argtypes=types;return shadow_wrap(name,f)')
        src=replace(src,"ci=Instance(1,None,0,ptr(app),0,None,0,None)\n        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);count=U()","setup_validation(app,instance);count=U()")
        src=replace(src,"if instance:vk('vkDestroyInstance',None,H,P)(instance,None)","if instance:cleanup_validation(instance)")
        src=replace(src,'0x4000,0x8|0x80,0,1,ptr(b)','0x4000,0x4|0x8|0x80,0,1,ptr(b)')
        src=replace(src,"require(data==expected,'exact attachment readback '+data.hex()+' expected '+expected.hex())","require(data==expected,'exact attachment readback');shadow_readback(data)")
        scope.update(setup_validation=setup,cleanup_validation=cleanup,shadow_wrap=wrap,shadow_readback=check)
        capture=io.StringIO()
        try:
            with contextlib.redirect_stdout(capture):exec(compile(src,str(a.base)+'[shadow]','exec'),scope)
        finally:os.environ.pop('VK_LAYER_PATH',None)
        need(installed[0] and not messages and len(readback)==1 and len(readback[0])==64,'validation or readback '+repr(messages))
        gpu=readback[0];need(digest(gpu)=='af9e52a7aae7e117568ef8c9ff3517e278c95f45345a346b76ec84215d8cf776','fixed GPU oracle')
        delta=None;snapshot_sha=None;counts=None
        if mirror:
            need(mirror.snapshot is not None and mirror.count.get(14)==3 and mirror.count.get(15)==2 and mirror.count.get(17)==1 and mirror.count.get(25)==1,'shadow lifecycle')
            s=mirror.snapshot;snapshot_sha=digest(s);ordered=b''.join(s[i*16:i*16+16] for i in (0,2,1,3));delta=[i for i in range(4) if ordered[i*16:i*16+16]!=gpu[i*16:i*16+16]];need(delta==([2,3] if a.mode=='negative' else []),'shadow comparison');counts=mirror.count
        print(json.dumps(dict(mode=a.mode,actual_indexed_draws=2,actual_readback_bytes=64,readback_sha256=digest(gpu),validation_explicit=True,validation_errors=0,validation_warnings=0,shadow_enabled=bool(mirror),shadow_snapshot_draw_major_sha256=snapshot_sha,shadow_mismatch_pixels=delta,shadow_event_counts=counts,negative_shadow_only=a.mode=='negative',observer_layer=False,android=False,lavapipe=False,original_case2=False,white_mesh_repair=False,XAPK=False),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['off','on','negative']);p.add_argument('--root',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--barrier',type=Path,required=True);main(p.parse_args())
