"""Authored dynamic UBO array offset ordering, actual local software Vulkan.
Pins the previous fixture; no original assets, layer, Android or game claims.
Run with --base pointing to the authenticated local_swiftshader_indexed_probe.py.
"""
import argparse, hashlib
from pathlib import Path

BASE_BLOB='0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
BASE_SHA256='a0e743243bc876398556bc733f926d9450b3e500f829a6c9be0685cb4e82d581'

FRAGMENT=r'''# Static array element indices; no dynamic indexing feature required.
FRAG=module(24,ins(17,1),ins(14,0,1),ins(15,4,14,*string('main'),10,11),ins(16,14,7),
    ins(71,5,2),ins(72,5,0,35,0),ins(71,7,34,0),ins(71,7,33,3),ins(71,8,34,1),ins(71,8,33,3),ins(71,10,30,0),ins(71,11,30,1),
    ins(19,1),ins(33,2,1),ins(21,3,32,0),ins(23,4,3,4),ins(30,5,4),
    ins(43,3,12,0),ins(43,3,20,1),ins(43,3,21,2),ins(28,22,5,21),ins(32,6,2,22),ins(59,6,7,2),ins(59,6,8,2),
    ins(32,9,3,4),ins(59,9,10,3),ins(59,9,11,3),ins(32,13,2,4),
    ins(54,1,14,0,2),ins(248,15),ins(65,13,16,7,SET0_INDEX,12),ins(61,4,17,16),ins(62,10,17),
    ins(65,13,18,8,SET1_INDEX,12),ins(61,4,19,18),ins(62,11,19),ins(253),ins(56))
'''

WRITES=r'''        # Initialize every dynamic descriptor including the unused lower binding.
        def write(s,binding,bases):
            bis=arr(BufferInfo,*[BufferInfo(ubo,base*A,16) for base in bases])
            w=Write(35,None,s,binding,0,len(bases),8,None,ptr(bis),None);update(device,1,ptr(w),0,None)
        for s in sets:write(s,1,(36,))
        write(sets[0],3,(1,9))
        cp=Copy(36,None,sets[0],3,0,sets[1],3,0,2);update(device,0,None,1,ptr(cp))
        write(sets[0],3,(2,10));write(sets[2],3,(17,25))
'''

BIND=r'''        def bindset(first,s,offsets):
            one=arr(H,s);d=arr(U,*[x*A for x in offsets]);cmd('vkCmdBindDescriptorSets',cb,[U,H,U,U,P,U,P],0,pl,first,1,ptr(one),3,ptr(d))
        # The API order is increasing binding number then array element, not declaration order.
        bindset(1,sets[2],OFFSET_ROWS[2])
        for i in range(2):
            bindset(0,sets[1-i],OFFSET_ROWS[i]);tile=Rect(O2(i,0),E2(1,1));cmd('vkCmdSetScissor',cb,[U,U,P],0,1,ptr(tile));cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0)
'''

TAIL=r'''        # Independent fixed expected slot table supplied by the caller; no deriving it
        # from the array of dynamic offsets passed to Vulkan.
        expected=b''.join(struct.pack('<4I',*(v+s for v in (0x1000,0x2000,0x3000,0x4000))) for s in EXPECTED_SLOTS)
        fence=obj('vkCreateFence',FenceCI(8,None,0),'vkDestroyFence');ca=arr(H,cb);si=Submit(4,None,0,None,None,1,ptr(ca),0,None)
        result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H]);fa=arr(H,fence);result('vkWaitForFences',device,1,ptr(fa),1,10000000000,types=[H,U,P,U,Q])
        data=C.string_at(op,64);require(data==expected,'array readback '+data.hex()+' expected '+expected.hex())
        require(all(C.string_at(up+s*A,16)==struct.pack('<4I',*(v+s for v in (0x1000,0x2000,0x3000,0x4000))) for s in range(48)),'source rows unchanged')
        print(json.dumps(dict(status='OBSERVED_AUTHORED_SWIFTSHADER_DYNAMIC_ARRAY_OFFSET_ORDER',driver=name,device_type=dtype,
            declaration_order=DECL_ORDER,static_array_elements=ELEMENTS,offset_rows=OFFSET_ROWS,expected_slots=EXPECTED_SLOTS,
            exact_words=16,readback_sha256=hashlib.sha256(data).hexdigest(),indexed_draws=2,partial_bind_calls=3,
            dynamic_offsets_per_bind=3,array_descriptor_copy_count=2,unused_binding=1,
            source_rows_unchanged=True,coherent_host_only=True,spirv_validator_available=False,validation_enabled=False,validation_errors=None,
            observer_layer=False,lavapipe=False,android_runtime=False,actual_case2_values_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False),sort_keys=True))
'''

def stage(path, order, elements, rotate):
    raw=path.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=BASE_BLOB or hashlib.sha256(raw).hexdigest()!=BASE_SHA256:raise ValueError('base identity')
    s=raw.decode()
    def replace(old,new):
        nonlocal s
        if s.count(old)!=1:raise ValueError('anchor '+old[:60])
        s=s.replace(old,new)
    def region(start,stop,replacement):
        nonlocal s
        if s.count(start)!=1 or s.count(stop)!=1:raise ValueError('region anchors')
        a=s.index(start);b=s.index(stop,a+len(start));s=s[:a]+replacement+s[b:]
    offsets=((2,3,1),(5,6,4),(8,9,7)) if rotate else ((1,2,3),(4,5,6),(7,8,9))
    # Explicit independently enumerated attachment-major oracle, not computed from offsets.
    expected={((0,1),False):(3,7,34,34),((1,0),False):(12,16,25,25),
              ((0,1),True):(4,8,32,32),((1,0),True):(10,14,26,26)}[(elements,rotate)]
    fragment=FRAGMENT.replace('SET0_INDEX',str((12,20)[elements[0]])).replace('SET1_INDEX',str((12,20)[elements[1]]))
    region('# Fragment: copy two independent UBOs','\ndef main():',fragment)
    replace('ubo,up=buffer(A*8,0x10)','ubo,up=buffer(A*48,0x10)')
    replace('for i in range(8):C.memmove(up+i*A','for i in range(48):C.memmove(up+i*A')
    bindings=','.join('Binding(%d,8,%d,0x10,None)'%(b,2 if b==3 else 1) for b in order)
    replace('bind=Binding(3,8,1,0x10,None) # dynamic uniform buffer',f'bind=arr(Binding,{bindings})')
    replace('LayoutCI(32,None,0,1,ptr(bind))','LayoutCI(32,None,0,2,ptr(bind))')
    replace('ps=PoolSize(8,3)','ps=PoolSize(8,9)')
    region('        def write(s,base):','        def shader(words):',WRITES)
    # Include vertex-input stage for index and vertex attribute read accesses.
    replace('0x4000,0x8|0x80,0,1,ptr(b)','0x4000,0x4|0x8|0x80,0,1,ptr(b)')
    region('        def bindset(first,s,off):',"        cmd('vkCmdEndRenderPass'",BIND)
    region('        # Record-time data intentionally differs','    finally:\n',TAIL)
    scope={'__name__':'__main__','__file__':str(path),'DECL_ORDER':order,'ELEMENTS':elements,'OFFSET_ROWS':offsets,'EXPECTED_SLOTS':expected}
    return s,scope

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=Path(__file__).with_name('local_swiftshader_indexed_probe.py'))
    p.add_argument('--order',choices=('13','31'),required=True);p.add_argument('--elements',choices=('01','10'),required=True);p.add_argument('--rotate',action='store_true');a=p.parse_args()
    source,scope=stage(a.base,tuple(map(int,a.order)),tuple(map(int,a.elements)),a.rotate)
    exec(compile(source,str(a.base)+'[array-offsets]','exec'),scope)
if __name__=='__main__':main()
