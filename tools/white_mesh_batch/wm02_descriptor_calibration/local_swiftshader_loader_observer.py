"""Actual loader-layer test on a separate authored SwiftShader raster.
Not the exact Lavapipe canary, Android or original game test.
The local extracted header subset is pinned and scoped to Linux x86_64.
"""
import argparse
import contextlib
import ctypes as C
import hashlib
import io
import json
import os
import platform
import subprocess
import tempfile
from pathlib import Path

PINS = {
    'indexed_multiset_observer.cpp': '9c7c5a8f65c202729af75dd0dc956a2ecf9f81c0',
    'descriptor_tracker.hpp': '392fd97183366689b2375874c33a7bafd55a08aa',
    'partial_bind_plan.hpp': 'fd1e8e0add22a8d1d32f1364523cba9b157d6c35',
    'stage_partial_tracker.py': 'eaa5bb20a03ddf51eeb667afce7cd9f9ec3dac76',
}
BASE = '0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
BARRIER = '7a92848fe4fde23c6b6f649952f3b1fb35ec5b09'
GENERATED = '62f19ffc2585507f11c6b9b9695518836db4a506'
HEADERS = {'vulkan_core.h': 'c9fb72974036c98525981a5b764f9bae05b9ce1c',
           'vk_layer.h': 'cda4be985b413d55364cccc5684a8eeecc529da4'}
NORMAL = ('af9e52a7aae7e117568ef8c9ff3517e278c95f45345a346b76ec84215d8cf776',
          '2928022c3ed32413efff07cef0581907e305b012d168e7f121443d9a4bd31b2b')
SHIFTED = ('491c5b204b6d30be8077864b80430e7fb6ba800b98391aa5a3696216f1d46705',
           '6df40486aeaba18b89fdf04f45abe8efcaf06f6ae81e06065e52b90db4f6a9b1')
OBSERVER = b'VK_LAYER_WM02_authored_indexed_multiset_observer'
VALIDATION = b'VK_LAYER_KHRONOS_validation'

def need(b, reason):
    if not b: raise RuntimeError(reason)
def digest(b): return hashlib.sha256(b).hexdigest()
def pin(p, sha):
    b = p.read_bytes()
    need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha, 'source pin: '+p.name)
    return b
def replace(s, old, new):
    need(s.count(old)==1, 'anchor: '+old[:80])
    return s.replace(old,new,1)
def main(a):
    need(platform.system()=='Linux' and platform.machine()=='x86_64' and C.sizeof(C.c_void_p)==8,'platform')
    need(not os.environ.get('WM02_INDEXED_CAPTURE_DIR'),'external capture environment')
    src=pin(a.base,BASE).decode(); raw=pin(a.barrier,BARRIER)
    barrier={'__name__':'pinned','__file__':str(a.barrier)};exec(compile(raw,str(a.barrier),'exec'),barrier)
    for p,d in barrier['PINS'].items():need(digest(p.read_bytes())==d,'local Vulkan pin')
    for n,s in PINS.items():pin(a.root/n,s)
    need(not (a.root/'descriptor_tracker_multiset.hpp').exists(),'generated header must be isolated')
    for n,s in HEADERS.items():pin(a.include/'vulkan'/n,s)
    need((a.include/'vulkan/vulkan.h').read_bytes()==b'#pragma once\n#include "vulkan_core.h"\n','header wrapper')
    with tempfile.TemporaryDirectory(prefix='wm02-loader-') as tmp:
        t=Path(tmp);capture=t/'capture';capture.mkdir();gen=t/'descriptor_tracker_multiset.hpp';so=t/'observer.so'
        subprocess.run(['python',str(a.root/'stage_partial_tracker.py'),'--root',str(a.root),'--out',str(gen)],check=True,timeout=30);pin(gen,GENERATED)
        subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-fvisibility=hidden','-Wl,-Bsymbolic','-I',str(a.include),'-I',str(t),'-I',str(a.root),str(a.root/'indexed_multiset_observer.cpp'),'-o',str(so)],check=True,timeout=60)
        enabled=a.mode!='off';admitted=a.mode in ('on','shifted');oracle=SHIFTED if a.mode=='shifted' else NORMAL
        names=(C.c_char_p*(2 if enabled else 1))(*([VALIDATION,OBSERVER] if enabled else [VALIDATION]));ext=(C.c_char_p*1)(b'VK_EXT_debug_utils')
        U,I,H,P=(barrier[k] for k in ('U','I','H','P'));ptr,Debug,Callback,LayerProp=(barrier[k] for k in ('ptr','Debug','Callback','LayerProp'))
        messages=[];state={};readback=[];overflow=[False];scope={'__name__':'__main__','__file__':str(a.base)}
        @Callback
        def callback(severity,typ,data,user):
            if len(messages)>=128:overflow[0]=True;return 0
            d=data.contents;messages.append((int(severity),(d.idName or b'').decode('utf8','replace'),(d.message or b'').decode('utf8','replace')[:4096]));return 0
        debug=Debug(1000128004,None,0,0x1100,7,callback,None)
        def setup(app,instance):
            vk,result,Instance=(scope[k] for k in ('vk','result','Instance'));count=U()
            result('vkEnumerateInstanceLayerProperties',ptr(count),None,types=[P,P]);need(0<count.value<=128,'layer count')
            props=(LayerProp*count.value)();result('vkEnumerateInstanceLayerProperties',ptr(count),ptr(props),types=[P,P]);v=[p for p in props if p.name==VALIDATION];o=[p for p in props if p.name==OBSERVER]
            need(len(v)==1 and v[0].specVersion==0x40414f and len(o)==1,'explicit layer enumeration')
            ci=Instance(1,ptr(debug),0,ptr(app),len(names),ptr(names),1,ptr(ext));result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P])
            proc=vk('vkGetInstanceProcAddr',P,H,C.c_char_p);create=proc(instance,b'vkCreateDebugUtilsMessengerEXT');destroy=proc(instance,b'vkDestroyDebugUtilsMessengerEXT');need(create and destroy,'debug functions')
            m=H();need(C.CFUNCTYPE(I,H,P,P,P)(create)(instance,ptr(debug),None,ptr(m))==0,'debug messenger')
            mapped=str(so) in Path('/proc/self/maps').read_text();need(mapped==enabled,'actual observer library mapping')
            state.update(messenger=m,destroy=destroy,observer_mapped=mapped,validation=True)
        def cleanup(instance):
            C.CFUNCTYPE(None,H,H,P)(state['destroy'])(instance,state['messenger'],None);scope['vk']('vkDestroyInstance',None,H,P)(instance,None)
        def check(data):readback.append(bytes(data))
        def manifest(name,path,api):return {'file_format_version':'1.1.2','layer':{'name':name.decode(),'type':'GLOBAL','library_path':str(path),'api_version':api,'implementation_version':'1','description':'Local authored observer calibration'}}
        (t/'validation.json').write_text(json.dumps(manifest(VALIDATION,barrier['LAYER'],'1.4.335')))
        (t/'observer.json').write_text(json.dumps(manifest(OBSERVER,so,'1.1.0')))
        src=replace(src,"V=C.CDLL('libvulkan.so.1');", "os.environ['VK_LAYER_PATH']="+repr(tmp)+"\nos.environ['WM02_INDEXED_CAPTURE_DIR']="+repr(str(capture))+"\nV=C.CDLL('libvulkan.so.1');")
        appname='WM02 authored indexed multiset canary' if a.mode!='excluded' else 'WM02 excluded app-name control'
        src=replace(src,"b'WM02 independent authored SwiftShader raster'",repr(appname.encode()))
        src=replace(src,"ci=Instance(1,None,0,ptr(app),0,None,0,None)\n        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);count=U()","setup_validation(app,instance);count=U()")
        src=replace(src,"if instance:vk('vkDestroyInstance',None,H,P)(instance,None)","if instance:cleanup_validation(instance)")
        src=replace(src,'0x4000,0x8|0x80,0,1,ptr(b)','0x4000,0x4|0x8|0x80,0,1,ptr(b)')
        if a.mode=='shifted':
            src=replace(src,'bindset(1,sets[2],A)','bindset(1,sets[2],0)')
            src=replace(src,'expected=values[0]+values[2]+values[1]+values[1]',"expected=values[0]+values[2]+struct.pack('<4I',0x1006,0x2006,0x3006,0x4006)*2")
        src=replace(src,"require(data==expected,'exact attachment readback '+data.hex()+' expected '+expected.hex())","require(data==expected,'exact attachment readback');observe_readback(data)")
        scope.update(setup_validation=setup,cleanup_validation=cleanup,observe_readback=check)
        stdout=io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout):exec(compile(src,str(a.base)+'[loader-observer]','exec'),scope)
        finally:
            os.environ.pop('VK_LAYER_PATH',None);os.environ.pop('WM02_INDEXED_CAPTURE_DIR',None)
        need(state['validation'] and not messages and not overflow[0] and len(readback)==1 and len(readback[0])==64,'validation/readback: '+repr(messages))
        payload=json.loads(stdout.getvalue());need(payload['indexed_draws']==2 and payload['partial_bind_calls']==3 and payload['exact_words']==16,'draw receipt')
        gpu=readback[0];need(digest(gpu)==oracle[0],'fixed raster oracle')
        files=sorted(p.name for p in capture.iterdir());need(files==(['snapshot.bin'] if admitted else []),'capture files: '+repr(files))
        snapshot_sha=None
        if admitted:
            p=capture/'snapshot.bin';need(p.is_file() and not p.is_symlink() and p.stat().st_size==64,'snapshot identity')
            snap=p.read_bytes();snapshot_sha=digest(snap);need(snapshot_sha==oracle[1],'fixed snapshot oracle')
            ordered=b''.join(snap[i*16:i*16+16] for i in (0,2,1,3));need(ordered==gpu,'snapshot vs fenced readback')
        print(json.dumps(dict(mode=a.mode,validation_explicit=True,validation_errors=0,validation_warnings=0,observer_explicit=enabled,observer_library_mapped=state['observer_mapped'],capture_admitted=admitted,snapshot_bytes=64 if admitted else 0,snapshot_draw_major_sha256=snapshot_sha,snapshot_matches_raster=True if admitted else None,readback_bytes=64,readback_attachment_major_sha256=digest(gpu),indexed_draws=2,partial_binds=3,coherent_host_only=True,header_subset=True,original_observer_source_unchanged=True,lavapipe=False,android=False,original_case2=False,game_runtime=False,white_mesh_repair=False,XAPK=False),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['off','on','shifted','excluded']);p.add_argument('--root',type=Path,required=True);p.add_argument('--include',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--barrier',type=Path,required=True);main(p.parse_args())
