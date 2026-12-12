"""Local Khronos layer admission and exact host-write barrier discriminator.
Authored Vulkan commands only; no original assets, shaders, draw or Android.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path('/usr/lib/chromium')
ICD = ROOT / 'vk_swiftshader_icd.json'
LAYER = ROOT / 'libVkLayer_khronos_validation.so'
PINS = {ICD: 'c9eef28b6b984fec220ef0abfecc40b502d46946706e47bfe97707027cb818bd',
        ROOT / 'libvk_swiftshader.so': 'f91e503370930e033672174b847940da23cbd751efa083b60a3d8c0a70baa97c',
        LAYER: 'f95921ba6d01419339a8a199bbe055e327ae0cf409128f1416cc0a7bf945411d'}
U, I, Q, H, P, F = C.c_uint32, C.c_int32, C.c_uint64, C.c_void_p, C.c_void_p, C.c_float

def st(name, fields):
    return type(name, (C.Structure,), {'_fields_': fields})
def typed(name, fields):
    return st(name, [('sType', U), ('pNext', P)] + fields)
def ptr(value):
    return C.cast(C.byref(value), P)
def need(ok, why):
    if not ok:
        raise RuntimeError(why)

App = typed('App', [('name', C.c_char_p), ('version', U), ('engine', C.c_char_p), ('engineVersion', U), ('apiVersion', U)])
Instance = typed('Instance', [('flags', U), ('app', P), ('layerCount', U), ('layers', P), ('extensionCount', U), ('extensions', P)])
LayerProp = st('LayerProp', [('name', C.c_char * 256), ('specVersion', U), ('implementationVersion', U), ('description', C.c_char * 256)])
Message = typed('Message', [('flags', U), ('idName', C.c_char_p), ('idNumber', I), ('message', C.c_char_p)])
Callback = C.CFUNCTYPE(U, U, U, C.POINTER(Message), P)
Debug = typed('Debug', [('flags', U), ('severity', U), ('types', U), ('callback', Callback), ('data', P)])
QueueCI = typed('QueueCI', [('flags', U), ('family', U), ('count', U), ('priorities', P)])
DeviceCI = typed('DeviceCI', [('flags', U), ('queueCount', U), ('queues', P), ('layerCount', U), ('layers', P), ('extensionCount', U), ('extensions', P), ('features', P)])
QueueProp = st('QueueProp', [('flags', U), ('count', U), ('timestampBits', U), ('granularity', U * 3)])
PoolCI = typed('PoolCI', [('flags', U), ('family', U)])
Allocate = typed('Allocate', [('pool', H), ('level', U), ('count', U)])
Begin = typed('Begin', [('flags', U), ('inheritance', P)])
Barrier = typed('Barrier', [('srcAccess', U), ('dstAccess', U)])
FenceCI = typed('FenceCI', [('flags', U)])
Submit = typed('Submit', [('waitCount', U), ('waits', P), ('waitStages', P), ('cmdCount', U), ('cmds', P), ('signalCount', U), ('signals', P)])


def main(mode):
    need(mode in ('negative', 'corrected'), 'mode')
    need(sys.platform == 'linux' and C.sizeof(P) == 8, 'platform')
    for p, digest in PINS.items():
        need(hashlib.sha256(p.read_bytes()).hexdigest() == digest, 'pinned local library identity')
    for key in ('VK_INSTANCE_LAYERS','VK_LOADER_LAYERS_ENABLE','VK_LAYER_PATH','VK_ADD_LAYER_PATH','VK_LOADER_LAYERS_ALLOW','VK_LOADER_LAYERS_DISABLE','VK_ADD_DRIVER_FILES','VK_ICD_FILENAMES','VK_DRIVER_FILES'):
        need(not os.environ.get(key), 'unexpected Vulkan environment ' + key)
    with tempfile.TemporaryDirectory(prefix='wm02-validation-') as temp:
        # Manifest describes an already installed shared library, not a downloaded layer.
        manifest = {'file_format_version':'1.1.2','layer':{'name':'VK_LAYER_KHRONOS_validation','type':'GLOBAL','library_path':str(LAYER),'api_version':'1.4.335','implementation_version':'1','description':'Local pinned Chromium Khronos validation'}}
        Path(temp, 'VkLayer_khronos_validation.json').write_text(json.dumps(manifest))
        os.environ['VK_LAYER_PATH'] = temp
        os.environ['VK_DRIVER_FILES'] = str(ICD)
        v = C.CDLL('libvulkan.so.1')
        def fn(name, ret, *types):
            f = getattr(v, name); f.restype = ret; f.argtypes = types; return f
        def check(name, types, *args):
            r = fn(name, I, *types)(*args)
            need(r == 0, name + ': ' + str(r))
        count = U()
        check('vkEnumerateInstanceLayerProperties', (P,P), ptr(count), None)
        need(0 < count.value <= 128, 'layer enumeration bound')
        props = (LayerProp * count.value)()
        check('vkEnumerateInstanceLayerProperties', (P,P), ptr(count), ptr(props))
        rows = [p for p in props if p.name == b'VK_LAYER_KHRONOS_validation']
        need(len(rows) == 1 and rows[0].specVersion == 0x40414f and rows[0].implementationVersion == 1, 'layer enumeration exact')
        seen = []
        phase = 'create'
        @Callback
        def cb(severity, typ, data, user):
            if len(seen) < 128:
                d = data.contents
                seen.append((phase, int(severity), (d.idName or b'').decode('utf-8','replace'), (d.message or b'').decode('utf-8','replace')[:4096]))
            return 0
        debug = Debug(1000128004, None, 0, 0x1100, 7, cb, None)
        app = App(0, None, b'WM02 host barrier validation', 0, None, 0, 1 << 22)
        names = (C.c_char_p * 1)(b'VK_LAYER_KHRONOS_validation')
        extensions = (C.c_char_p * 1)(b'VK_EXT_debug_utils')
        ci = Instance(1, ptr(debug), 0, ptr(app), 1, ptr(names), 1, ptr(extensions))
        ins, dev, messenger, pool, fence, cmd = H(), H(), H(), H(), H(), H()
        destroy_debug = None
        submitted = False
        try:
            check('vkCreateInstance', (P,P,P), ptr(ci), None, ptr(ins))
            proc = fn('vkGetInstanceProcAddr', P, H, C.c_char_p)
            create_debug = proc(ins, b'vkCreateDebugUtilsMessengerEXT')
            destroy_debug = proc(ins, b'vkDestroyDebugUtilsMessengerEXT')
            need(create_debug and destroy_debug, 'debug messenger functions')
            need(C.CFUNCTYPE(I,H,P,P,P)(create_debug)(ins, ptr(debug), None, ptr(messenger)) == 0, 'debug messenger')
            phase = 'device'
            check('vkEnumeratePhysicalDevices', (H,P,P), ins, ptr(count), None)
            need(count.value == 1, 'one pinned device')
            physical = H()
            check('vkEnumeratePhysicalDevices', (H,P,P), ins, ptr(count), ptr(physical))
            raw = (C.c_ubyte * 4096)()
            fn('vkGetPhysicalDeviceProperties', None, H,P)(physical, ptr(raw))
            name = bytes(raw)[20:276].split(b'\0',1)[0].decode()
            need(int.from_bytes(bytes(raw)[16:20], 'little') == 4 and 'SwiftShader' in name, 'CPU SwiftShader')
            getq = fn('vkGetPhysicalDeviceQueueFamilyProperties', None,H,P,P)
            getq(physical, ptr(count), None)
            need(0 < count.value <= 64, 'queue bound')
            families = (QueueProp * count.value)(); getq(physical, ptr(count), ptr(families))
            family = next(i for i,p in enumerate(families) if p.flags & 1 and p.count)
            priority = F(1); qci = QueueCI(2,None,0,family,1,ptr(priority))
            dci = DeviceCI(3,None,0,1,ptr(qci),0,None,0,None,None)
            check('vkCreateDevice',(H,P,P,P),physical,ptr(dci),None,ptr(dev))
            queue = H(); fn('vkGetDeviceQueue',None,H,U,U,P)(dev,family,0,ptr(queue))
            pci = PoolCI(39,None,0,family)
            check('vkCreateCommandPool',(H,P,P,P),dev,ptr(pci),None,ptr(pool))
            ai = Allocate(40,None,pool,0,1)
            check('vkAllocateCommandBuffers',(H,P,P),dev,ptr(ai),ptr(cmd))
            bi = Begin(42,None,0,None)
            check('vkBeginCommandBuffer',(H,P),cmd,ptr(bi))
            phase = 'barrier'
            # Same access and stage masks as the WM02 authored raster correction.
            dst = 0x8 | 0x80 | (0x4 if mode == 'corrected' else 0)
            barrier = Barrier(46,None,0x4000,0x8|0x2|0x4)
            fn('vkCmdPipelineBarrier',None,H,U,U,U,U,P,U,P,U,P)(cmd,0x4000,dst,0,1,ptr(barrier),0,None,0,None)
            phase = 'end'
            check('vkEndCommandBuffer',(H,),cmd)
            if mode == 'corrected':
                phase = 'submit'
                fi = FenceCI(8,None,0); check('vkCreateFence',(H,P,P,P),dev,ptr(fi),None,ptr(fence))
                ca = (H * 1)(cmd); si = Submit(4,None,0,None,None,1,ptr(ca),0,None)
                check('vkQueueSubmit',(H,U,P,H),queue,1,ptr(si),fence)
                fa = (H * 1)(fence); check('vkWaitForFences',(H,U,P,U,Q),dev,1,ptr(fa),1,10000000000)
                submitted = True
        finally:
            phase = 'cleanup'
            if dev:
                fn('vkDeviceWaitIdle',I,H)(dev)
                if fence: fn('vkDestroyFence',None,H,H,P)(dev,fence,None)
                if pool: fn('vkDestroyCommandPool',None,H,H,P)(dev,pool,None)
                fn('vkDestroyDevice',None,H,P)(dev,None)
            if messenger: C.CFUNCTYPE(None,H,H,P)(destroy_debug)(ins,messenger,None)
            if ins: fn('vkDestroyInstance',None,H,P)(ins,None)
        need(len(seen) < 128, 'message cap')
        errors = [x for x in seen if x[1] & 0x1000]
        ids = [x[2] for x in errors]
        expected = [x for x in errors if x[0] == 'barrier' and x[2] == 'VUID-vkCmdPipelineBarrier-dstAccessMask-02816' and 'VK_PIPELINE_STAGE_VERTEX_SHADER_BIT|VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT' in x[3]]
        if mode == 'negative':
            need(len(errors) == len(expected) == 2 and sum('VK_ACCESS_INDEX_READ_BIT' in x[3] for x in expected) == 1 and sum('VK_ACCESS_VERTEX_ATTRIBUTE_READ_BIT' in x[3] for x in expected) == 1 and not submitted, 'negative must report both exact stage/access errors')
        else:
            need(not errors and submitted, 'corrected barrier must be error free and fence complete')
        need(not any(x[1] & 0x100 for x in seen), 'unexpected validation warnings')
        print(json.dumps({'mode':mode,'driver':name,'layer_spec':'1.4.335','layer_explicit':True,'debug_messenger':True,'destination_mask':dst,'error_count':len(errors),'warning_count':sum(bool(x[1]&0x100) for x in seen),'error_ids':ids,'expected_stage_access_errors':len(expected),'fence_completed':submitted,'negative_never_submitted':mode=='negative','draws':0,'raster':False,'observer_layer':False,'lavapipe':False,'android':False,'original_case2':False,'white_mesh_repair':False},sort_keys=True))

if __name__ == '__main__':
    main(sys.argv[1])
