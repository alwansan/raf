"""Actual authored Vulkan image-binding versus UBO factor discriminator.
This is an independent integer raster fixture, not original Case2 lighting.
No invalid/null descriptors, original game, Android or observer claims.
"""
import argparse, contextlib, ctypes as C, hashlib, io, json, os, struct, tempfile
from pathlib import Path

BASE='0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
BARRIER='7a92848fe4fde23c6b6f649952f3b1fb35ec5b09'
# Four factorial combinations plus a baseline rollback. Reverse the order
# of the middle interventions in the second arm to reject pixel-position alias.
SCHEDULES={'forward':[(1,1),(0,1),(1,0),(0,0),(1,1)],
           'reverse':[(1,1),(1,0),(0,0),(0,1),(1,1)]}
TEXTURES=((0,0,0,1),(17,29,43,1))


def need(ok,why):
    if not ok: raise RuntimeError(why)
def pin(path,sha):
    b=path.read_bytes();need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha,'source pin '+path.name);return b
def replace(s,old,new):
    need(s.count(old)==1,'source anchor '+old[:80]);return s.replace(old,new,1)

FRAGMENT=r'''# Authored SPIR-V: sampled integer image -> attachment 0; multiply by independent UBO -> attachment 1.
FRAG=module(32,ins(17,1),ins(14,0,1),ins(15,4,24,*string('main'),10,11),ins(16,24,7),
    ins(71,5,2),ins(72,5,0,35,0),ins(71,8,34,1),ins(71,8,33,3),ins(71,19,34,0),ins(71,19,33,3),ins(71,10,30,0),ins(71,11,30,1),
    ins(19,1),ins(33,2,1),ins(21,3,32,0),ins(23,4,3,4),ins(30,5,4),ins(32,6,2,5),ins(59,6,8,2),
    ins(32,9,3,4),ins(59,9,10,3),ins(59,9,11,3),ins(43,3,12,0),ins(32,13,2,4),
    ins(22,14,32),ins(23,15,14,2),ins(25,16,3,1,0,0,0,1,0),ins(27,17,16),ins(32,18,0,17),ins(59,18,19,0),
    ins(43,14,20,0x3f000000),ins(43,14,21,0),ins(44,15,22,20,20),
    ins(54,1,24,0,2),ins(248,25),ins(61,17,26,19),ins(88,4,27,26,22,2,21),ins(62,10,27),
    ins(65,13,28,8,12),ins(61,4,29,28),ins(132,4,30,27,29),ins(62,11,30),ins(253),ins(56))

SamplerCI=typed('SamplerCreateInfo',[('flags',U),('magFilter',U),('minFilter',U),('mipmapMode',U),('addressModeU',U),('addressModeV',U),('addressModeW',U),('mipLodBias',F),('anisotropyEnable',U),('maxAnisotropy',F),('compareEnable',U),('compareOp',U),('minLod',F),('maxLod',F),('borderColor',U),('unnormalizedCoordinates',U)])
DescriptorImageInfo=st('DescriptorImageInfo',[('sampler',H),('imageView',H),('imageLayout',U)])
ImageBarrier=typed('ImageMemoryBarrier',[('srcAccessMask',U),('dstAccessMask',U),('oldLayout',U),('newLayout',U),('srcQueueFamilyIndex',U),('dstQueueFamilyIndex',U),('image',H),('subresourceRange',Range)])
'''
DESCRIPTORS=r'''        # Both texture descriptors are valid and backed by independent uploaded texels.
        # No null descriptor feature or undefined sampling is used.
        staging,sp=buffer(32,1)
        C.memmove(sp,struct.pack('<8I',*TEXTURES[0],*TEXTURES[1]),32)
        for i in (0,1):C.memmove(up+i*A,struct.pack('<4I',i,i,i,1),16)
        require(fp.optimalTilingFeatures&1,'sampled integer format')
        teximages=[];texviews=[]
        for i in range(2):
            im=create('vkCreateImage',device,ImageCI(14,None,0,1,fmt,E3(1,1,1),1,1,1,0,6,0,0,None,0));rq=MemReq()
            vk('vkGetImageMemoryRequirements',None,H,H,P)(device,im,ptr(rq));m=allocate(rq,1);destroy('vkFreeMemory',m);destroy('vkDestroyImage',im)
            result('vkBindImageMemory',device,im,m,0,types=[H,H,H,Q]);teximages.append(im)
            texviews.append(obj('vkCreateImageView',ViewCI(15,None,0,im,1,fmt,ComponentMap(0,0,0,0),Range(1,0,1,0,1)),'vkDestroyImageView'))
        sampler=obj('vkCreateSampler',SamplerCI(31,None,0,0,0,0,2,2,2,0,0,1,0,0,0,0,0,0),'vkDestroySampler')
        tb=Binding(3,1,1,16,None);ub=Binding(3,8,1,16,None)
        tl=obj('vkCreateDescriptorSetLayout',LayoutCI(32,None,0,1,ptr(tb)),'vkDestroyDescriptorSetLayout')
        ul=obj('vkCreateDescriptorSetLayout',LayoutCI(32,None,0,1,ptr(ub)),'vkDestroyDescriptorSetLayout')
        layouts=arr(H,tl,ul);pl=obj('vkCreatePipelineLayout',PipelineLayoutCI(30,None,0,2,ptr(layouts),0,None),'vkDestroyPipelineLayout')
        ps=arr(PoolSize,PoolSize(1,2),PoolSize(8,1));pool=obj('vkCreateDescriptorPool',PoolCI(33,None,0,3,2,ptr(ps)),'vkDestroyDescriptorPool')
        ls=arr(H,tl,tl,ul);sets=(H*3)();sai=SetAI(34,None,pool,3,ptr(ls));result('vkAllocateDescriptorSets',device,ptr(sai),ptr(sets))
        update=vk('vkUpdateDescriptorSets',None,H,U,P,U,P)
        for i in range(2):
            ii=DescriptorImageInfo(sampler,texviews[i],5);w=Write(35,None,sets[i],3,0,1,1,ptr(ii),None,None);update(device,1,ptr(w),0,None)
        bi=BufferInfo(ubo,0,16);w=Write(35,None,sets[2],3,0,1,8,None,ptr(bi),None);update(device,1,ptr(w),0,None)
'''
UPLOAD=r'''        b=Barrier(46,None,0x4000,0x8|0x2|0x4|0x800);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x4000,0x4|0x80|0x1000,0,1,ptr(b),0,None,0,None)
        for i,im in enumerate(teximages):
            r=Range(1,0,1,0,1);ib=ImageBarrier(45,None,0,0x1000,0,7,0xffffffff,0xffffffff,im,r)
            cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],1,0x1000,0,0,None,0,None,1,ptr(ib))
            region=ImageCopy(i*16,0,0,ImageLayers(1,0,0,1),O3(0,0,0),E3(1,1,1))
            cmd('vkCmdCopyBufferToImage',cb,[H,H,U,U,P],staging,im,7,1,ptr(region))
            ib=ImageBarrier(45,None,0x1000,0x20,7,5,0xffffffff,0xffffffff,im,r)
            cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x1000,0x80,0,0,None,0,None,1,ptr(ib))
'''
DRAWS=r'''        for i,(texture,light) in enumerate(SCHEDULE):
            tex=arr(H,sets[texture]);numeric=arr(H,sets[2]);d=U(light*A)
            cmd('vkCmdBindDescriptorSets',cb,[U,H,U,U,P,U,P],0,pl,0,1,ptr(tex),0,None)
            cmd('vkCmdBindDescriptorSets',cb,[U,H,U,U,P,U,P],0,pl,1,1,ptr(numeric),1,ptr(d))
            tile=Rect(O2(i,0),E2(1,1));cmd('vkCmdSetScissor',cb,[U,U,P],0,1,ptr(tile));cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0)
'''
TAIL=r'''        fence=obj('vkCreateFence',FenceCI(8,None,0),'vkDestroyFence');ca=arr(H,cb);si=Submit(4,None,0,None,None,1,ptr(ca),0,None)
        result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H]);fa=arr(H,fence);result('vkWaitForFences',device,1,ptr(fa),1,10000000000,types=[H,U,P,U,Q])
        observe_readback(C.string_at(op,160))
'''

def stage(s):
    a=s.index('# Fragment: copy two independent UBOs');b=s.index('\ndef main():',a);s=s[:a]+FRAGMENT+s[b:]
    s=replace(s,'out,op=buffer(64,2)','out,op=buffer(160,2)')
    s=replace(s,'C.memset(op,0xA5,64)','C.memset(op,0xA5,160)')
    s=replace(s,'fmt,E3(2,1,1),1,1,1,0,0x11','fmt,E3(5,1,1),1,1,1,0,0x11')
    s=replace(s,'ptr(va),2,1,1)','ptr(va),5,1,1)')
    a=s.index('        bind=Binding(3,8');b=s.index('        def shader(words):',a);s=s[:a]+DESCRIPTORS+s[b:]
    s=replace(s,'Viewport(0,0,2,1,0,1);scissor=Rect(O2(0,0),E2(2,1))','Viewport(0,0,5,1,0,1);scissor=Rect(O2(0,0),E2(5,1))')
    a=s.index('        # Coherent host writes before submission.');b=s.index('        clear=arr(U,',a);s=s[:a]+UPLOAD+s[b:]
    s=replace(s,'Rect(O2(0,0),E2(2,1)),2,ptr(clear)','Rect(O2(0,0),E2(5,1)),2,ptr(clear)')
    a=s.index('        def bindset(first,s,off):');b=s.index("        cmd('vkCmdEndRenderPass'",a);s=s[:a]+DRAWS+s[b:]
    s=replace(s,'ImageCopy(i*32,0,0,ImageLayers(1,0,0,1),O3(0,0,0),E3(2,1,1))','ImageCopy(i*80,0,0,ImageLayers(1,0,0,1),O3(0,0,0),E3(5,1,1))')
    a=s.index('        # Record-time data intentionally');b=s.index('    finally:',a);return s[:a]+TAIL+s[b:]

def main(a):
    src=stage(pin(a.base,BASE).decode());raw=pin(a.barrier,BARRIER)
    barrier={'__name__':'pinned','__file__':str(a.barrier)};exec(compile(raw,str(a.barrier),'exec'),barrier)
    for p,d in barrier['PINS'].items():need(hashlib.sha256(p.read_bytes()).hexdigest()==d,'local driver/layer pin')
    U,I,H,P=(barrier[k] for k in ('U','I','H','P'));ptr,Debug,Callback,LayerProp=(barrier[k] for k in ('ptr','Debug','Callback','LayerProp'))
    schedule=SCHEDULES[a.mode];scope={'__name__':'__main__','__file__':str(a.base),'SCHEDULE':schedule,'TEXTURES':TEXTURES}
    messages=[];state={};readback=[];overflow=[False]
    @Callback
    def callback(severity,typ,data,user):
        if len(messages)>=128:overflow[0]=True;return 0
        d=data.contents;messages.append((int(severity),(d.idName or b'').decode('utf8','replace'),(d.message or b'').decode('utf8','replace')[:4096]));return 0
    debug=Debug(1000128004,None,0,0x1100,7,callback,None)
    names=(C.c_char_p*1)(b'VK_LAYER_KHRONOS_validation');ext=(C.c_char_p*1)(b'VK_EXT_debug_utils')
    def setup(app,instance):
        vk,result,Instance=(scope[k] for k in ('vk','result','Instance'));n=U()
        result('vkEnumerateInstanceLayerProperties',ptr(n),None,types=[P,P]);need(0<n.value<=128,'layer count')
        props=(LayerProp*n.value)();result('vkEnumerateInstanceLayerProperties',ptr(n),ptr(props),types=[P,P]);v=[p for p in props if p.name==names[0]];need(len(v)==1 and v[0].specVersion==0x40414f,'validation layer version')
        ci=Instance(1,ptr(debug),0,ptr(app),1,ptr(names),1,ptr(ext));result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);proc=vk('vkGetInstanceProcAddr',P,H,C.c_char_p)
        create=proc(instance,b'vkCreateDebugUtilsMessengerEXT');destroy=proc(instance,b'vkDestroyDebugUtilsMessengerEXT');need(create and destroy,'debug functions');m=H()
        need(C.CFUNCTYPE(I,H,P,P,P)(create)(instance,ptr(debug),None,ptr(m))==0,'debug messenger');state.update(m=m,destroy=destroy)
    def cleanup(instance):
        C.CFUNCTYPE(None,H,H,P)(state['destroy'])(instance,state['m'],None);scope['vk']('vkDestroyInstance',None,H,P)(instance,None)
    def check(data):readback.append(bytes(data))
    with tempfile.TemporaryDirectory(prefix='wm02-texture-') as tmp:
        manifest={'file_format_version':'1.1.2','layer':{'name':names[0].decode(),'type':'GLOBAL','library_path':str(barrier['LAYER']),'api_version':'1.4.335','implementation_version':'1','description':'Pinned local Khronos validation'}}
        Path(tmp,'validation.json').write_text(json.dumps(manifest))
        src=replace(src,"V=C.CDLL('libvulkan.so.1');","os.environ['VK_LAYER_PATH']="+repr(tmp)+"\nV=C.CDLL('libvulkan.so.1');")
        src=replace(src,"ci=Instance(1,None,0,ptr(app),0,None,0,None)\n        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);count=U()","setup_validation(app,instance);count=U()")
        src=replace(src,"if instance:vk('vkDestroyInstance',None,H,P)(instance,None)","if instance:cleanup_validation(instance)")
        scope.update(setup_validation=setup,cleanup_validation=cleanup,observe_readback=check)
        try:
            with contextlib.redirect_stdout(io.StringIO()):exec(compile(src,str(a.base)+'[texture-ubo]','exec'),scope)
        finally:
            os.environ.pop('VK_LAYER_PATH',None)
    need(state and not messages and not overflow[0],'validation: '+repr(messages))
    need(len(readback)==1 and len(readback[0])==160,'fenced readback size')
    # Independent literal oracle, not derived from shader or uploaded memory.
    oracle={(1,1):((17,29,43,1),(17,29,43,1)),(0,1):((0,0,0,1),(0,0,0,1)),(1,0):((17,29,43,1),(0,0,0,1)),(0,0):((0,0,0,1),(0,0,0,1))}
    data=readback[0];rows=[]
    for i,k in enumerate(schedule):
        raw=struct.unpack_from('<4I',data,i*16);product=struct.unpack_from('<4I',data,80+i*16);need((raw,product)==oracle[k],'exact texel and product at '+str(i));rows.append(dict(texture=k[0],ubo=k[1],raw=list(raw),product=list(product)))
    need(rows[0]==rows[-1],'baseline rollback')
    print(json.dumps(dict(status='OBSERVED_AUTHORED_TEXTURE_UBO_DISCRIMINATOR',mode=a.mode,driver='SwiftShader Device (Subzero)',validation_explicit=True,validation_errors=0,validation_warnings=0,indexed_draws=5,exact_words=40,readback_sha256=hashlib.sha256(data).hexdigest(),rows=rows,baseline_rollback_exact=True,valid_image_descriptors=True,independent_texture_and_ubo_controls=True,black_output_not_unique_cause=True,original_case2_values_verified=False,actual_game_lighting_verified=False,observer_layer=False,lavapipe=False,android=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=SCHEDULES);p.add_argument('--base',type=Path,required=True);p.add_argument('--barrier',type=Path,required=True);main(p.parse_args())
