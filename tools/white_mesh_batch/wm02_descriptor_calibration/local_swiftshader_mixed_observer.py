"""Authored mixed image/UBO loader observer. Not a Unity or original-game layer."""
import argparse, contextlib, hashlib, io, json, os, struct, subprocess, tempfile
from pathlib import Path

PINS = {'indexed_multiset_observer.cpp':'9c7c5a8f65c202729af75dd0dc956a2ecf9f81c0',
        'descriptor_tracker.hpp':'392fd97183366689b2375874c33a7bafd55a08aa',
        'partial_bind_plan.hpp':'fd1e8e0add22a8d1d32f1364523cba9b157d6c35',
        'stage_partial_tracker.py':'eaa5bb20a03ddf51eeb667afce7cd9f9ec3dac76'}
TEXTURE = '9a98cffcf03c05ef9e508774ef16916287429aef'
CORE = 'c9fb72974036c98525981a5b764f9bae05b9ce1c'
LAYER = 'cda4be985b413d55364cccc5684a8eeecc529da4'
GENERATED = '62f19ffc2585507f11c6b9b9695518836db4a506'
NAME = b'VK_LAYER_WM02_authored_mixed_image_ubo'
ENV = 'WM02_MIXED_CAPTURE_DIR'
ORACLES = {'forward':'295474c47507223a86d4760cdf323f021a3bb55aa2c9a264dacfe066e1de079b',
           'reverse':'b63fbe4c2e5ead56b3ba598252c976f59271561c5749b5fb2d400219feafcba6'}
SCHEDULES = {'forward':[(1,1),(0,1),(1,0),(0,0),(1,1)],
             'reverse':[(1,1),(1,0),(0,0),(0,1),(1,1)]}

def need(b, why):
    if not b: raise RuntimeError(why)
def pin(path, sha):
    b=path.read_bytes();need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha,'pin '+path.name);return b
def replace(s,a,b):
    need(s.count(a)==1,'anchor '+a[:80]);return s.replace(a,b,1)
def cut(s,a,b,new):
    need(s.count(a)==s.count(b)==1,'cut anchor');i=s.index(a);j=s.index(b,i);return s[:i]+new+s[j:]

def stage_observer(s):
    s=replace(s,'WM02_INDEXED_CAPTURE_DIR',ENV)
    s=replace(s,'WM02 authored indexed multiset canary','WM02 authored mixed image UBO canary')
    s=replace(s,'    std::mutex mutex;', '''    std::map<wm02_multiset::Handle,uint32_t> image_sets;
    std::vector<wm02_multiset::Handle> image_views;
    wm02_multiset::Handle sampler=0, command=0;
    uint32_t numeric_writes=0, selected_image=UINT32_MAX;
    std::vector<uint32_t> image_draws;
    std::mutex mutex;''')
    s=replace(s,'        case VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:return wm02_multiset::Kind::uniform;\n','')
    s=replace(s,'case VK_DESCRIPTOR_TYPE_STORAGE_BUFFER:', 'case VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER:')
    s=cut(s,'    track(d,"update_sets",','API VkResult CALL create_buffer', '''    track(d,"update_sets",[&](auto& t,auto& s){
        require(!s.command&&!s.captured&&nw==1&&!nc&&w);
        const auto& row=w[0];auto k=kind(row.descriptorType);
        require(!row.pNext&&row.dstBinding==3&&!row.dstArrayElement&&row.descriptorCount==1);
        if(k==wm02_multiset::Kind::opaque_static){
            require(row.pImageInfo&&s.image_views.size()<2);
            const auto& v=*row.pImageInfo;
            require(v.sampler&&v.imageView&&v.imageLayout==VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
            require(!s.sampler||s.sampler==id(v.sampler));s.sampler=id(v.sampler);
            require(std::find(s.image_views.begin(),s.image_views.end(),id(v.imageView))==s.image_views.end());
            require(s.image_sets.emplace(id(row.dstSet),static_cast<uint32_t>(s.image_views.size())).second);
            s.image_views.push_back(id(v.imageView));t.write_opaque(id(row.dstSet),{3,0});
        }else{
            require(row.pBufferInfo&&s.numeric_writes==0);++s.numeric_writes;
            const auto& b=*row.pBufferInfo;require(b.offset==0&&b.range==16);
            t.write_uniform(id(row.dstSet),{3,0},id(b.buffer),b.offset,b.range);
        }
    });
}
''')
    s=replace(s,'t.begin(id(c));s.bound_pipeline.erase', 'require(!s.command&&s.image_sets.size()==2&&s.numeric_writes==1);s.command=id(c);t.begin(id(c));s.bound_pipeline.erase')
    s=replace(s,'require(n==1&&nd==1&&s.partial_bind_calls<3);\n        require(first==(s.partial_bind_calls==0?1u:0u));', '''require(id(c)==s.command&&n==1&&s.partial_bind_calls<10);
        require(first==s.partial_bind_calls%2&&nd==first);
        if(!first)s.selected_image=s.image_sets.at(ids[0]);''')
    s=replace(s,'s.indexed_draws<2&&s.partial_bind_calls==s.indexed_draws+2','id(c)==s.command&&s.selected_image<2&&s.indexed_draws<5&&s.partial_bind_calls==2*(s.indexed_draws+1)')
    s=replace(s,'++s.indexed_draws;','++s.indexed_draws;s.image_draws.push_back(s.selected_image);')
    s=replace(s,'s.partial_bind_calls==3&&s.indexed_draws==2','s.partial_bind_calls==10&&s.indexed_draws==5&&s.image_draws.size()==5')
    s=cut(s,'        auto snapshots=t.submit','    });\n    auto r=f(q,n,info,fence);', '''        require(id(info->pCommandBuffers[0])==s.command);
        auto snapshots=t.submit(s.command);require(snapshots.size()==5);
        for(size_t i=0;i<snapshots.size();++i){
            const auto& snap=snapshots[i];require(snap.draw==i&&snap.opaque_slots==1&&snap.rows.size()==1&&snap.coherent_host_snapshot_only&&!snap.gpu_consumption_verified);
            const auto& row=snap.rows[0];require(row.set==1&&row.binding==3&&row.element==0&&row.range==16&&row.bytes.size()==16);
            bytes.push_back(static_cast<uint8_t>(s.image_draws[i]));bytes.insert(bytes.end(),3,0);
            bytes.insert(bytes.end(),row.bytes.begin(),row.bytes.end());
        }
        require(bytes.size()==100);
''')
    s=replace(s,'require(bytes.size()==64&&!s.captured);','require(bytes.size()==100&&!s.captured);')
    s=replace(s,'[&](auto& t,auto&){t.reset_descriptor_pool(id(p));}', '[&](auto& t,auto& s){require(s.captured||s.image_sets.empty());t.reset_descriptor_pool(id(p));}')
    s=replace(s,'[&](auto& t,auto&){for(uint32_t j=0;j<n;++j)t.free_set', '[&](auto& t,auto& s){require(s.captured||s.image_sets.empty());for(uint32_t j=0;j<n;++j)t.free_set')
    s=replace(s,'t.destroy_descriptor_pool(id(x)))','require(s.captured||s.image_sets.empty());t.destroy_descriptor_pool(id(x)))')
    s=replace(s,'DESTROY(destroy_layout,', '''DESTROY(destroy_view,VkImageView,vkDestroyImageView,require(s.captured||std::find(s.image_views.begin(),s.image_views.end(),id(x))==s.image_views.end()))
DESTROY(destroy_sampler,VkSampler,vkDestroySampler,require(s.captured||s.sampler!=id(x)))
DESTROY(destroy_layout,''')
    s=replace(s,'    HOOK(vkCreateBuffer,','    HOOK(vkDestroyImageView,destroy_view);HOOK(vkDestroySampler,destroy_sampler);\n    HOOK(vkCreateBuffer,')
    return s

def stage_core(s):
    # Exact declaration shapes from Khronos Vulkan-Headers v1.3.290;
    # reduced Linux x86_64 local header, not a general SDK.
    s=replace(s,'    VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER = 6,','    VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER = 1,\n    VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER = 6,')
    return s+'''\nVK_DEFINE_NON_DISPATCHABLE_HANDLE(VkImageView)
typedef enum VkImageLayout {
    VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL = 5,
    VK_IMAGE_LAYOUT_MAX_ENUM = 0x7FFFFFFF
} VkImageLayout;
typedef struct VkDescriptorImageInfo {
    VkSampler        sampler;
    VkImageView      imageView;
    VkImageLayout    imageLayout;
} VkDescriptorImageInfo;
typedef void (VKAPI_PTR *PFN_vkDestroyImageView)(VkDevice device, VkImageView imageView, const VkAllocationCallbacks* pAllocator);
typedef void (VKAPI_PTR *PFN_vkDestroySampler)(VkDevice device, VkSampler sampler, const VkAllocationCallbacks* pAllocator);
'''

def main(a):
    need(not os.environ.get(ENV),'external capture environment')
    need(os.uname().sysname=='Linux' and os.uname().machine=='x86_64','local ABI')
    sources={n:pin(a.root/n,h) for n,h in PINS.items()}
    tex=pin(a.texture,TEXTURE).decode();core=pin(a.include/'vulkan/vulkan_core.h',CORE).decode();layer=pin(a.include/'vulkan/vk_layer.h',LAYER)
    with tempfile.TemporaryDirectory(prefix='wm02-mixed-') as tmp:
        t=Path(tmp);inc=t/'include/vulkan';inc.mkdir(parents=True);cap=t/'capture';cap.mkdir()
        for n,b in sources.items():(t/n).write_bytes(b)
        gen=t/'descriptor_tracker_multiset.hpp'
        subprocess.run(['python',str(t/'stage_partial_tracker.py'),'--root',str(t),'--out',str(gen)],check=True,timeout=30);pin(gen,GENERATED)
        (inc/'vulkan_core.h').write_text(stage_core(core));(inc/'vk_layer.h').write_bytes(layer);(inc/'vulkan.h').write_text('#pragma once\n#include "vulkan_core.h"\n')
        obs=t/'mixed.cpp';obs.write_text(stage_observer(sources['indexed_multiset_observer.cpp'].decode()));so=t/'mixed.so'
        subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-fvisibility=hidden','-Wl,-Bsymbolic','-I',str(t/'include'),str(obs),'-o',str(so)],check=True,timeout=60)
        enabled=a.mode!='off';admitted=a.mode=='on';mapped=[]
        def configure(path):
            p=Path(path)/'mixed.json';p.write_text(json.dumps({'file_format_version':'1.1.2','layer':{'name':NAME.decode(),'type':'GLOBAL','library_path':str(so),'api_version':'1.1.0','implementation_version':'1','description':'Authored mixed observer only'}}));os.environ[ENV]=str(cap)
        def mapping():
            mapped.append(str(so) in Path('/proc/self/maps').read_text());need(mapped[-1]==enabled,'actual layer mapping')
        tex=replace(tex,"names=(C.c_char_p*1)(b'VK_LAYER_KHRONOS_validation')", "names=(C.c_char_p*%d)(*%r)"%(2 if enabled else 1,[b'VK_LAYER_KHRONOS_validation']+([NAME] if enabled else [])))
        tex=replace(tex,'0,ptr(app),1,ptr(names)', '0,ptr(app),len(names),ptr(names)')
        tex=replace(tex,'state.update(m=m,destroy=destroy)','state.update(m=m,destroy=destroy);observe_mapping()')
        tex=replace(tex,"Path(tmp,'validation.json').write_text(json.dumps(manifest))", "Path(tmp,'validation.json').write_text(json.dumps(manifest));configure_mixed(tmp)")
        name=b'WM02 authored mixed image UBO canary' if a.mode!='excluded' else b'WM02 excluded mixed canary'
        tex=replace(tex,"src=stage(pin(a.base,BASE).decode());", "src=stage(pin(a.base,BASE).decode());src=replace(src,\"b'WM02 independent authored SwiftShader raster'\",%r);"%repr(name))
        if a.mode=='rewrite':
            # A legal identical descriptor rewrite is outside the strict observer scope.
            tex=replace(tex,"update(device,1,ptr(w),0,None)\n'''\nUPLOAD=","update(device,1,ptr(w),0,None);update(device,1,ptr(w),0,None)\n'''\nUPLOAD=")
        scope={'__name__':'wm02_pinned_texture','__file__':str(a.texture),'configure_mixed':configure,'observe_mapping':mapping}
        exec(compile(tex,str(a.texture)+'[mixed]','exec'),scope);out=io.StringIO()
        try:
            with contextlib.redirect_stdout(out):scope['main'](argparse.Namespace(mode=a.schedule,base=a.base,barrier=a.barrier))
        finally:os.environ.pop(ENV,None)
        q=json.loads(out.getvalue());need(mapped==[enabled] and q['readback_sha256']==ORACLES[a.schedule] and q['validation_errors']==q['validation_warnings']==0,'raster oracle')
        files=sorted(p.name for p in cap.iterdir());need(files==(['snapshot.bin'] if admitted else ['capture-error'] if a.mode=='rewrite' else []),'capture files '+repr(files))
        if a.mode=='rewrite':need((cap/'capture-error').read_bytes()==b'update_sets\n','exact fail-closed marker')
        rows=[];snap=None
        if admitted:
            raw=(cap/'snapshot.bin').read_bytes();need(len(raw)==100,'snapshot length')
            for i,(texid,u) in enumerate(SCHEDULES[a.schedule]):
                row=struct.unpack_from('<5I',raw,20*i);need(row==(texid,u,u,u,1),'descriptor and UBO join')
                need(q['rows'][i]['texture']==row[0] and q['rows'][i]['ubo']==row[1],'raster row join');rows.append(list(row))
            snap=hashlib.sha256(raw).hexdigest()
        print(json.dumps(dict(mode=a.mode,schedule=a.schedule,actual_loader_mapping=enabled,capture_admitted=admitted,unsupported_rewrite_rejected=a.mode=='rewrite',snapshot_bytes=100 if admitted else 0,snapshot_sha256=snap,descriptor_ubo_rows=rows,raster_sha256=q['readback_sha256'],indexed_draws=q['indexed_draws'],exact_raster_words=q['exact_words'],validation_errors=0,validation_warnings=0,authored_fixture_only=True,descriptor_view_ordinals_in_write_order=True,image_contents_from_descriptor_not_claimed=True,game_runtime=False,white_mesh_repair_verified=False,XAPK=False),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['off','on','excluded','rewrite']);p.add_argument('schedule',choices=SCHEDULES)
    for n in ('root','include','texture','base','barrier'):p.add_argument('--'+n,type=Path,required=True)
    main(p.parse_args())
