#!/usr/bin/env python3
"""Source-free translation control-flow fixtures, not compiler/GPU execution.
translate excerpt: fce7fe2ac6635f9e67e03ea4aa8ec7b462603352.
state_of excerpt: 1bb3f32de2fa90594d913450dd9972f8d74e1763.
External commands are replaced by deterministic test doubles.
"""
import hashlib
import itertools
import json
import tempfile
from pathlib import Path

FIELDS=("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")
STATES=("roundtrip_vulkan11_valid","hlsl_roundtrip_unproven","spirv_valid_hlsl_unproven",
        "spirv_translation_or_validation_unproven","tool_or_receipt_unproven")

def need(ok,label):
    if not ok:
        raise ValueError(label)

def state_of(result,ident,code):
    need(type(result) is dict and result.get("stage")==ident[0]
         and result.get("dxbc_sha256")==ident[1] and result.get("bytes")==len(code)
         and all(type(result.get(k)) is bool for k in FIELDS),"translation_identity")
    v,h,t=(result[k] for k in FIELDS)
    need((not h or v) and (not t or h),"translation_state_order")
    return STATES[0] if t else STATES[1] if h else STATES[2] if v else STATES[3]

def translate(dxbc, stage, directory):
    src, spv, hlsl, roundtrip = (directory / n for n in ('source.dxbc', 'original.spv', 'private.hlsl', 'roundtrip.spv'))
    for path in (src, spv, hlsl, roundtrip):
        path.unlink(missing_ok=True)
    src.write_bytes(dxbc)
    result = {'dxbc_sha256': hashlib.sha256(dxbc).hexdigest(), 'bytes': len(dxbc),
              'stage': stage, 'vulkan11_valid': False, 'hlsl_recovered': False,
              'roundtrip_vulkan11_valid': False, 'numeric_or_visual_equivalence': False}
    if not command(['vkd3d-compiler', '-x', 'dxbc-tpf', '-b', 'spirv-binary', '-o', str(spv), str(src)]):
        return result
    result['vulkan11_valid'] = command(['spirv-val', '--target-env', 'vulkan1.1', str(spv)])
    if not result['vulkan11_valid']:
        return result
    if not command(['spirv-cross', str(spv), '--hlsl', '--shader-model', '50', '--output', str(hlsl)]):
        return result
    if not hlsl.is_file() or not 0 < hlsl.stat().st_size <= 1024 * 1024:
        return result
    result['hlsl_recovered'] = True
    result['hlsl_sha256'] = hashlib.sha256(hlsl.read_bytes()).hexdigest()
    suffix = {0: 'frag', 1: 'vert'}[stage]
    if command(['glslangValidator', '-V', '-D', '-S', suffix, '-e', 'main', '-o', str(roundtrip), str(hlsl)]):
        result['roundtrip_vulkan11_valid'] = command(['spirv-val', '--target-env', 'vulkan1.1', str(roundtrip)])
    return result

def main():
    global command
    cases=0
    stale=0
    counts={s:0 for s in STATES}
    src=b'authored-fixture-not-dxbc'
    expected_tools=['vkd3d-compiler','spirv-val','spirv-cross','glslangValidator','spirv-val']
    # Cross product of all 32 external success/failure patterns, both stages,
    # five HLSL file boundary conditions and absent/stale initial artifacts.
    for stage,flags,mode,preseed in itertools.product((0,1),itertools.product((False,True),repeat=5),('missing','empty','one','max','oversize'),(False,True)):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            if preseed:
                for name in ('source.dxbc','original.spv','private.hlsl','roundtrip.spv'):
                    (folder/name).write_bytes(b'stale')
            seen=[]
            def mock(argv):
                j=len(seen)
                assert argv[0]==expected_tools[j]
                seen.append(argv[0])
                if j==0:
                    assert (folder/'source.dxbc').read_bytes()==src
                    assert not any((folder/n).exists() for n in ('original.spv','private.hlsl','roundtrip.spv'))
                    if flags[j]:
                        (folder/'original.spv').write_bytes(b'authored-spv')
                elif j==1 or j==4:
                    assert argv[1:3]==['--target-env','vulkan1.1']
                    assert Path(argv[-1]).is_file()
                elif j==2 and flags[j] and mode!='missing':
                    size={'empty':0,'one':1,'max':1048576,'oversize':1048577}[mode]
                    (folder/'private.hlsl').write_bytes(b'x'*size)
                elif j==3:
                    assert argv[argv.index('-S')+1]==('frag' if stage==0 else 'vert')
                    if flags[j]:
                        (folder/'roundtrip.spv').write_bytes(b'authored-roundtrip')
                return flags[j]
            command=mock
            actual=translate(src,stage,folder)
            v=flags[0] and flags[1]
            h=v and flags[2] and mode in ('one','max')
            t=h and flags[3] and flags[4]
            assert tuple(actual[f] for f in FIELDS)==(v,h,t)
            assert len(seen)==(1 if not flags[0] else 2 if not flags[1] else 3 if not h else 4 if not flags[3] else 5)
            assert not actual['numeric_or_visual_equivalence']
            assert ('hlsl_sha256' in actual)==h
            result=state_of(actual,(stage,hashlib.sha256(src).hexdigest()),src)
            assert result== (STATES[0] if t else STATES[1] if h else STATES[2] if v else STATES[3])
            counts[result]+=1
            cases+=1
            stale+=int(preseed)
    rejects=0
    ident=(1,hashlib.sha256(src).hexdigest())
    base=dict(stage=1,dxbc_sha256=ident[1],bytes=len(src),vulkan11_valid=True,hlsl_recovered=True,roundtrip_vulkan11_valid=True)
    for bad in ({**base,'stage':0},{**base,'bytes':0},{**base,'dxbc_sha256':'0'*64},{**base,'hlsl_recovered':1},{**base,'vulkan11_valid':False},{**base,'hlsl_recovered':False}):
        try: state_of(bad,ident,src)
        except ValueError: rejects+=1
        else: raise AssertionError('invalid receipt admitted')
    print(json.dumps(dict(cases=cases,stale_output_controls=stale,invalid_receipts_rejected=rejects,state_counts=counts,real_compiler=False,original_source=False,numerical_equivalence=False,gpu=False),sort_keys=True))

if __name__=='__main__': main()
