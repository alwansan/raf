"""Pin and replay the authored indexed UBO raster with actual Khronos core validation.
No original data, Android, interception layer, synchronization-validation or repair claim.
"""
import argparse
import contextlib
import ctypes as C
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile

BASE = '0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
ADAPTER = 'b13c8868e4a008e95a9e9f12a5e85d14c3aebf85'
BARRIER = '7a92848fe4fde23c6b6f649952f3b1fb35ec5b09'
RASTER_SHA = '49a8e29e3dc1d33b3f19c0078a2d004931b40e96c1aabd1e70659a3f442c478f'

def need(b, why):
    if not b: raise RuntimeError(why)

def pinned(path, sha):
    raw = path.read_bytes()
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==sha, 'source pin '+path.name)
    return raw

def module(path, sha):
    raw = pinned(path, sha)
    scope = {'__name__':'wm02_pinned', '__file__':str(path)}
    exec(compile(raw, str(path), 'exec'), scope)
    return scope

def replace_once(src, old, new):
    need(src.count(old)==1, 'source anchor: '+old[:80])
    return src.replace(old,new,1)

class NegativeRecorded(Exception): pass

def main(a):
    pinned(a.base, BASE)
    adapter = module(a.adapter, ADAPTER)
    barrier = module(a.barrier, BARRIER)
    for path, digest in barrier['PINS'].items():
        need(hashlib.sha256(path.read_bytes()).hexdigest()==digest, 'local ICD/layer pin')
    src = adapter['stage'](a.base)
    # The OFF arm is the unmodified pinned causal replay; no layer injected.
    # Only the ON/negative arms add lifecycle hooks and a private manifest.
    U,I,H,P = (barrier[k] for k in ('U','I','H','P'))
    ptr, Debug, Callback, LayerProp = (barrier[k] for k in ('ptr','Debug','Callback','LayerProp'))
    messages=[]; overflow=[False]; state={'messenger':None,'installed':False,'submitted':0,'negative_recorded':False,'phase':'create'}
    @Callback
    def callback(severity, typ, data, user):
        if len(messages)>=128: overflow[0]=True; return 0
        d=data.contents
        messages.append((state['phase'],int(severity),(d.idName or b'').decode('utf8','replace'),(d.message or b'').decode('utf8','replace')[:4096]))
        return 0
    debug=Debug(1000128004,None,0,0x1100,7,callback,None)
    names=(C.c_char_p*1)(b'VK_LAYER_KHRONOS_validation'); extensions=(C.c_char_p*1)(b'VK_EXT_debug_utils')
    scope={'__name__':'__main__','__file__':str(a.base)}
    def setup(app, instance):
        vk, result, Instance = (scope[k] for k in ('vk','result','Instance'))
        count=U()
        result('vkEnumerateInstanceLayerProperties',ptr(count),None,types=[P,P]);need(0<count.value<=128,'layer count')
        props=(LayerProp*count.value)()
        result('vkEnumerateInstanceLayerProperties',ptr(count),ptr(props),types=[P,P])
        matches=[p for p in props if p.name==b'VK_LAYER_KHRONOS_validation']
        need(len(matches)==1 and matches[0].specVersion==0x40414f,'exact layer enumeration')
        ci=Instance(1,ptr(debug),0,ptr(app),1,ptr(names),1,ptr(extensions))
        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P])
        proc=vk('vkGetInstanceProcAddr',P,H,C.c_char_p)
        create=proc(instance,b'vkCreateDebugUtilsMessengerEXT'); destroy=proc(instance,b'vkDestroyDebugUtilsMessengerEXT')
        need(create and destroy,'debug utils functions')
        messenger=H();need(C.CFUNCTYPE(I,H,P,P,P)(create)(instance,ptr(debug),None,ptr(messenger))==0,'debug messenger creation')
        state.update(messenger=messenger,destroy=destroy,installed=True,phase='raster')
    def cleanup(instance):
        state['phase']='cleanup'
        if state['messenger']:
            C.CFUNCTYPE(None,H,H,P)(state['destroy'])(instance,state['messenger'],None)
        scope['vk']('vkDestroyInstance',None,H,P)(instance,None)
    def after_barrier():
        if a.mode=='negative':
            state['negative_recorded']=True
            raise NegativeRecorded()
        state['phase']='raster'
    def after_bad_descriptor():
        state['negative_recorded']=True
        raise NegativeRecorded()
    def before_submit():
        need(a.mode not in ('negative','negative_descriptor'),'never submit invalid commands')
        need(not overflow[0] and not messages,'validation before submit: '+repr([(x[0],x[2],x[3]) for x in messages][:12]))
        state['submitted']+=1
    with tempfile.TemporaryDirectory(prefix='wm02-full-validation-') as temp:
        if a.mode!='off':
            manifest={'file_format_version':'1.1.2','layer':{'name':'VK_LAYER_KHRONOS_validation','type':'GLOBAL','library_path':str(barrier['LAYER']),'api_version':'1.4.335','implementation_version':'1','description':'Local pinned Chromium Khronos validation'}}
            Path(temp,'VkLayer_khronos_validation.json').write_text(json.dumps(manifest))
            # Base rejects external injection before this exact insertion point.
            src=replace_once(src,"V=C.CDLL('libvulkan.so.1');", "os.environ['VK_LAYER_PATH']="+repr(temp)+"\nV=C.CDLL('libvulkan.so.1');")
            src=replace_once(src,"ci=Instance(1,None,0,ptr(app),0,None,0,None)\n        result('vkCreateInstance',ptr(ci),None,ptr(instance),types=[P,P,P]);count=U()", "setup_validation(app,instance);count=U()")
            src=replace_once(src,"if instance:vk('vkDestroyInstance',None,H,P)(instance,None)","if instance:cleanup_validation(instance)")
            anchor="b=Barrier(46,None,0x4000,0x8|0x2|0x4);cmd('vkCmdPipelineBarrier',cb,[U,U,U,U,P,U,P,U,P],0x4000,0x4|0x8|0x80,0,1,ptr(b),0,None,0,None)"
            old=anchor.replace('0x4|0x8|0x80','0x8|0x80') if a.mode=='negative' else anchor
            src=replace_once(src,anchor,"validation_state['phase']='host_barrier'\n        "+old+"\n        after_barrier()")
            src=replace_once(src,"result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H])", "before_submit()\n            result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H])")
            if a.mode=='negative_descriptor':
                src=replace_once(src,"bindset(1,sets[2],A)","validation_state['phase']='descriptor_bind'\n        bindset(1,sets[2],A+1)\n        after_bad_descriptor()")
            scope.update(setup_validation=setup,cleanup_validation=cleanup,after_barrier=after_barrier,after_bad_descriptor=after_bad_descriptor,before_submit=before_submit,validation_state=state)
        captured=io.StringIO(); negative=False
        try:
            with contextlib.redirect_stdout(captured):
                exec(compile(src,str(a.base)+'[validated-raster]','exec'),scope)
        except NegativeRecorded:
            negative=True
        finally:
            if a.mode!='off': os.environ.pop('VK_LAYER_PATH',None)
        raw=captured.getvalue().encode(); errors=[x for x in messages if x[1]&0x1000]; warnings=[x for x in messages if x[1]&0x100]
        need(not overflow[0], 'validation message overflow')
        need(not warnings,'validation warnings: '+repr(warnings))
        if a.mode in ('negative','negative_descriptor'):
            wanted=[x for x in errors if x[0]=='host_barrier' and x[2]=='VUID-vkCmdPipelineBarrier-dstAccessMask-02816']
            need(negative and state['installed'] and state['negative_recorded'] and state['submitted']==0 and not raw,'negative lifecycle')
            if a.mode=='negative':
                need(len(wanted)==len(errors)==2 and sum('VK_ACCESS_INDEX_READ_BIT' in x[3] for x in wanted)==1 and sum('VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT' in x[3] for x in wanted)==1,'negative errors: '+repr(errors))
            else:
                need(len(errors)==1 and errors[0][0]=='descriptor_bind' and errors[0][2]=='VUID-vkCmdBindDescriptorSets-pDynamicOffsets-01971','descriptor errors: '+repr(errors))
            payload=None
        else:
            need(not negative and not errors,'validation errors: '+repr(errors))
            need(hashlib.sha256(raw).hexdigest()==RASTER_SHA,'exact pinned prior causal output')
            payload=json.loads(raw)
            need(payload['exact_words_total']==144 and payload['submissions']==9 and payload['all_rollbacks_exact'] and payload['unused_slot_no_effect'],'raster result')
            need(a.mode=='off' or state['installed'] and state['submitted']==9,'on lifecycle')
        print(json.dumps({'mode':a.mode,'layer_explicit':state['installed'],'layer_spec':'1.4.335' if state['installed'] else None,'validation_errors':len(errors) if state['installed'] else None,'validation_warnings':len(warnings) if state['installed'] else None,'error_ids':[x[2] for x in errors],'invalid_command_never_submitted':negative,'negative_kind':a.mode if negative else None,'submissions':0 if negative else payload['submissions'],'indexed_draws':0 if negative else payload['submissions']*payload['indexed_draws_per_submit'],'exact_words':0 if negative else payload['exact_words_total'],'prior_payload_sha256':hashlib.sha256(raw).hexdigest() if raw else None,'rollbacks_exact':None if negative else payload['all_rollbacks_exact'],'unused_slot_no_effect':None if negative else payload['unused_slot_no_effect'],'output_slots':None if negative else payload['output_slot_order'],'driver':'SwiftShader Device (Subzero)','observer_layer':False,'synchronization_validation_enabled':False,'android':False,'lavapipe':False,'original_case2':False,'white_mesh_repair':False,'XAPK':False},sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['off','on','negative','negative_descriptor']);p.add_argument('--base',type=Path,default=Path(__file__).with_name('local_swiftshader_indexed_probe.py'));p.add_argument('--adapter',type=Path,default=Path(__file__).with_name('local_swiftshader_resubmit_controls.py'));p.add_argument('--barrier',type=Path,default=Path(__file__).with_name('local_swiftshader_validation_barrier.py'));main(p.parse_args())
