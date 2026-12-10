"""Run a narrow same-command-buffer Vulkan UBO intervention on authored data.
Independent SwiftShader CPU software fixture, not a layer/game/Android test.
The immutable prior probe is authenticated; only two exact source regions change.
"""
import argparse
import hashlib
from pathlib import Path

BASE_BLOB = '0a9a66b09e3d8b60c27e154dfba23ffaf532d230'
BASE_SHA256 = 'a0e743243bc876398556bc733f926d9450b3e500f829a6c9be0685cb4e82d581'

TAIL = r'''        # Preserve descriptor state, pipeline, shaders, geometry and one recording.
        # Only coherent host bytes change between fence-completed submissions.
        baseline = {i: struct.pack('<4I', *(v+i for v in (0x1000,0x2000,0x3000,0x4000))) for i in range(8)}
        for i,slot in enumerate((3,7,5)):
            baseline[slot] = struct.pack('<4I', *(v+i for v in (0xa101,0xb202,0xc303,0xd404)))
            require(C.string_at(up+slot*A,16)!=baseline[slot], 'record versus submit')
            C.memmove(up+slot*A, baseline[slot], 16)
        # Independent authored output order (attachment0 pixel0/1, attachment1 pixel0/1).
        positions = (3,5,7,7)
        base_expected = b''.join(baseline[s] for s in positions)
        require(hashlib.sha256(base_expected).hexdigest()=='af9e52a7aae7e117568ef8c9ff3517e278c95f45345a346b76ec84215d8cf776','baseline oracle identity')
        current = baseline.copy()
        fence=obj('vkCreateFence',FenceCI(8,None,0),'vkDestroyFence')
        ca=arr(H,cb);si=Submit(4,None,0,None,None,1,ptr(ca),0,None);fa=arr(H,fence)
        schedule = [('baseline',None,None,[]),
                    ('copied_only',3,0x11110000,[0]),('copied_rollback',3,0,[0]),
                    ('original_only',5,0x22220000,[1]),('original_rollback',5,0,[1]),
                    ('retained_only',7,0x33330000,[2,3]),('retained_rollback',7,0,[2,3]),
                    ('unused_only',4,0x44440000,[]),('unused_rollback',4,0,[])]
        rows=[];previous=None
        for j,(label,slot,mask,changed) in enumerate(schedule):
            if j:
                result('vkResetFences',device,1,ptr(fa),types=[H,U,P])
                next_value=struct.pack('<4I',*(v^mask for v in struct.unpack('<4I',baseline[slot])))
                require(current[slot]!=next_value,'mutation must change exactly one host row')
                current[slot]=next_value;C.memmove(up+slot*A,next_value,16)
            # Verify all authored UBO rows before and after. Poison the output
            # only while no submission is pending, to reject a stale readback.
            require(all(C.string_at(up+s*A,16)==current[s] for s in current),'pre-submit rows')
            C.memset(op,0xA5,64)
            result('vkQueueSubmit',queue,1,ptr(si),fence,types=[H,U,P,H])
            result('vkWaitForFences',device,1,ptr(fa),1,10000000000,types=[H,U,P,U,Q])
            data=C.string_at(op,64)
            expected=b''.join(current[s] for s in positions)
            require(data==expected,'readback '+label)
            require(all(C.string_at(up+s*A,16)==current[s] for s in current),'post-submit rows')
            delta=[] if previous is None else [k for k in range(4) if previous[16*k:16*k+16]!=data[16*k:16*k+16]]
            require(delta==changed,'unexpected affected pixel '+label)
            if label.endswith('rollback') or label=='unused_only':
                require(data==base_expected,'rollback/unused exact '+label)
            rows.append(dict(arm=label,changed_host_slot=slot,changed_pixels=delta,readback_sha256=hashlib.sha256(data).hexdigest(),exact_words=16))
            previous=data
        require(current==baseline and previous==base_expected,'final baseline restored')
        print(json.dumps(dict(status='OBSERVED_AUTHORED_SWIFTSHADER_INDEXED_RESUBMIT_CAUSAL_ROWS',driver=name,device_type=dtype,
            api_requested='1.0',command_buffer_recordings=1,submissions=len(rows),indexed_draws_per_submit=2,partial_bind_calls_recorded=3,
            descriptor_copies=1,exact_words_per_submit=16,exact_words_total=16*len(rows),output_slot_order=list(positions),
            same_recording=True,fence_each_submit=True,unused_slot_no_effect=True,all_rollbacks_exact=True,rows=rows,
            coherent_host_only=True,software_vulkan=True,spirv_validator_available=False,validation_enabled=False,validation_errors=None,
            observer_layer=False,lavapipe=False,android_runtime=False,actual_case2_values_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False),sort_keys=True))
'''


def stage(path):
    raw=path.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=BASE_BLOB or hashlib.sha256(raw).hexdigest()!=BASE_SHA256:
        raise ValueError('base source identity')
    s=raw.decode('utf-8')
    old='begin=Begin(42,None,1,None)'
    if s.count(old)!=1: raise ValueError('recording anchor')
    # Repeated sequential submissions require the reusable (not one-time) bit.
    s=s.replace(old,'begin=Begin(42,None,0,None)')
    # INDEX_READ and VERTEX_ATTRIBUTE_READ require VERTEX_INPUT stage coverage.
    old_barrier='0x4000,0x8|0x80,0,1,ptr(b)'
    if s.count(old_barrier)!=1: raise ValueError('host barrier anchor')
    s=s.replace(old_barrier,'0x4000,0x4|0x8|0x80,0,1,ptr(b)')
    start='        # Record-time data intentionally differs from independent submit-time oracle.\n'
    stop='    finally:\n'
    if s.count(start)!=1 or s.count(stop)!=1: raise ValueError('submit anchors')
    a=s.index(start);b=s.index(stop,a)
    return s[:a]+TAIL+s[b:]


def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=Path(__file__).with_name('local_swiftshader_indexed_probe.py'));a=p.parse_args()
    source=stage(a.base)
    # The base is a small pinned authored probe, not arbitrary external code.
    scope={'__name__':'__main__','__file__':str(a.base)}
    exec(compile(source,str(a.base)+'[resubmit]', 'exec'),scope)

if __name__=='__main__':main()
