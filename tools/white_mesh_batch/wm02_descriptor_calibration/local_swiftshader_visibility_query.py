"""Bounded authored occlusion versus color-contribution discriminator.
Run against the exact prior local Y/viewport/culling probe, not game assets.
The query is a diagnostic observation, not a proposed production injection.
"""
import argparse
import hashlib
import json
from pathlib import Path

BASE_BLOB='d1fdb247d88841f3f601f0fcca6224faf628d15c'
BASE_SHA='994bd07c4e9d674da162c3d03b9cc14664838adc5a9b9f327ba7362b000b6a23'


def need(x,label):
    if not x: raise RuntimeError(label)


def replace(s,a,b):
    need(s.count(a)==1,'source anchor '+a[:80]); return s.replace(a,b,1)


def stage(base):
    raw=base.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==BASE_SHA,'base sha256')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BASE_BLOB,'base git blob')
    s=raw.decode('ascii')
    s=replace(s,"DebugData=ts(","QueryCI=ts('QueryPool','flags:U type:U count:U statistics:U')\nDebugData=ts(")
    s=replace(s,"dci=Dev(3,None,0,1,ptr(qci),0,None,0,None,None)","features=(U*55)();vk('vkGetPhysicalDeviceFeatures',None,H,P)(physical,ptr(features));need(features[23]==1,'precise occlusion supported');enabled=(U*55)();enabled[23]=1;dci=Dev(3,None,0,1,ptr(qci),0,None,0,None,ptr(enabled))")
    s=replace(s,"vss=[shader(vertex(i)) for i in (0,1)];fs=shader(FRAG)","vss=[shader(vertex(0))];fs=shader(FRAG);kill=lambda early: spv(12,ins(17,1),ins(14,0,1),ins(15,4,9,*string('main'),6),ins(16,9,7),ins(16,9,9) if early else [],ins(71,6,30,0),ins(19,1),ins(33,2,1),ins(21,3,32,0),ins(23,4,3,4),ins(32,5,3,4),ins(59,5,6,3),ins(54,1,9,0,2),ins(248,10),ins(252),ins(56));kill_fs=[shader(kill(i)) for i in (0,1)]")
    s=replace(s,"fence=create('vkCreateFence',Fence(8,None,0),'vkDestroyFence')","fence=create('vkCreateFence',Fence(8,None,0),'vkDestroyFence');qp=create('vkCreateQueryPool',QueryCI(11,None,0,0,1,0),'vkDestroyQueryPool')")
    # The two culling modes complement. Invisibility mechanisms other than culling
    # use unchanged shader, viewport, vertex and index bytes unless explicitly noted.
    s=replace(s,"for flip,negative,front,cull in itertools.product(range(2),range(2),range(2),(0,1,2)):","for mode in ('visible','front_cull','back_cull','color_mask_zero','fragment_kill','early_fragment_kill','outside_scissor','rasterizer_discard'):\n            flip=negative=front=0;cull={'front_cull':1,'back_cull':2}.get(mode,0);ba.mask=0 if mode=='color_mask_zero' else 15;frag=kill_fs[int(mode=='early_fragment_kill')] if mode in ('fragment_kill','early_fragment_kill') else fs;small=Rect(O2(0,0),E2(1,1)) if mode=='outside_scissor' else sc")
    s=replace(s,"Stage(18,None,0,16,fs,b'main',None)","Stage(18,None,0,16,frag,b'main',None)")
    s=replace(s,"ptr(v),1,ptr(sc));rs=RS(23,None,0,0,0,0,cull,front,0,0,0,0,1)","ptr(v),1,ptr(small));rs=RS(23,None,0,0,int(mode=='rasterizer_discard'),0,cull,front,0,0,0,0,1)")
    s=replace(s,"g=GP(28,None,0,2,ptr(stages),ptr(vi),ptr(ia),None,ptr(vs),ptr(rs),ptr(ms),None,ptr(blend),None,pl,rp,0,None,-1)","g=GP(28,None,0,1 if mode=='rasterizer_discard' else 2,ptr(stages),ptr(vi),ptr(ia),None,ptr(vs),ptr(rs),None if mode=='rasterizer_discard' else ptr(ms),None,None if mode=='rasterizer_discard' else ptr(blend),None,pl,rp,0,None,-1)")
    s=replace(s,"for reverse in range(2):","for reverse in range(1):")
    s=replace(s,"clear=arr(U,0,0,0,0);rb=RB","cmd('vkCmdResetQueryPool',cb,[H,U,U],qp,0,1);clear=arr(U,0,0,0,0);rb=RB")
    s=replace(s,"cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0);cmd('vkCmdEndRenderPass',cb,[])","cmd('vkCmdBeginQuery',cb,[H,U,U],qp,0,1);cmd('vkCmdDrawIndexed',cb,[U,U,U,I,U],3,1,0,0,0);cmd('vkCmdEndQuery',cb,[H,U],qp,0);cmd('vkCmdEndRenderPass',cb,[])")
    s=replace(s,"result('vkResetFences',device,1,ptr(fa),types=[H,U,P])","query=(Q*2)(0xdeadbeef,0);qr=vk('vkGetQueryPoolResults',I,H,H,U,U,S,P,Q,U)(device,qp,0,1,16,ptr(query),16,5);need(qr in (0,1),'query status '+repr((mode,qr,tuple(query))));samples=Q(query[0]) if qr==0 and query[1] else None;result('vkResetFences',device,1,ptr(fa),types=[H,U,P])")
    s=replace(s,"rows[flip,negative,front,cull,reverse]=mask","rows[mode]={'coverage_pixels':sum(mask),'occlusion_samples':samples.value if samples is not None else None,'query_available':samples is not None,'query_vk_result':qr,'raw_availability':query[1],'mask_sha256':hashlib.sha256(bytes(mask)).hexdigest()}")
    start=s.index('        # Culling tests do not depend')
    end=s.index('    finally:\n        if device:',start)
    s=s[:start]+'''        count=sum(refs[0]);need(all(row['query_available'] for mode,row in rows.items() if mode!='rasterizer_discard'),'query availability');need(rows['visible']['coverage_pixels']==rows['visible']['occlusion_samples']==count,'baseline exact')
        need(sorted((rows[m]['coverage_pixels'],rows[m]['occlusion_samples']) for m in ('front_cull','back_cull'))==[(0,0),(count,count)],'cull complement')
        need(rows['color_mask_zero']['coverage_pixels']==0 and rows['color_mask_zero']['occlusion_samples']==count,'masked color with samples')
        need(rows['outside_scissor']['coverage_pixels']==rows['outside_scissor']['occlusion_samples']==0,'outside scissor')
        need(rows['rasterizer_discard']['coverage_pixels']==0 and rows['rasterizer_discard']['occlusion_samples'] in (0,None),'rasterizer discard')
        for m in ('fragment_kill','early_fragment_kill'):
            need(rows[m]['coverage_pixels']==0 and rows[m]['occlusion_samples'] in (0,count),m)
        # Kill query behavior is measured, not forced to a guessed early/late policy.
        result_rows=rows
'''+s[end:]
    start=s.index("    need(not msgs,'validation '+repr(msgs));return dict(")
    end=s.index("\n\nif __name__",start)
    s=s[:start]+'''    need(not msgs,'validation '+repr(msgs));return dict(status='AUTHORED_WM02_VISIBILITY_QUERY_DISCRIMINATOR',driver=name,api='1.1',precise_occlusion=True,validation_errors=0,validation_warnings=0,indexed_draws=len(rows),submissions=len(rows),pixel_comparisons=len(rows)*W*HGT,reference_coverage=count,rows=result_rows,original_read=False,android=False,game=False,repair=False,XAPK=False)
'''+s[end:]
    return s


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);a=p.parse_args()
    scope={'__name__':'wm02_visibility_probe','__file__':str(a.base)}
    exec(compile(stage(a.base),str(a.base)+'[visibility query]','exec'),scope)
    print(json.dumps(scope['run'](),sort_keys=True))
