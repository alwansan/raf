"""Compare final routed files, bypassing only scene selection in this isolated fixture."""
from contextlib import nullcontext
import hashlib
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch
from scripts import gt_smoke34_source_bound_shader as build
from scripts import gt_particle_vertex_inputs as vertex

root = Path(sys.argv[1]).resolve()
key = int(sys.argv[2])
assert key in (2442,2417)
candle = key == 2417
owner = 'sharedassets0.assets'
with (root/'Raft_Data'/owner).open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3'
selector = 'original_candle_target' if candle else 'original_private_smoke_target'
target = (owner,key)
name = 'candle16-original.shader' if candle else 'smoke34-original.shader'


def assemble(dest,baseline):
    control = patch.object(vertex,'restore_vertex_inputs',lambda text,dx:text) if baseline else nullcontext()
    with patch.object(build,selector,return_value=target if candle else (target,None)),control:
        report = build.recover(root,None,dest,candle16=candle)
    assert report['private_named_Vulkan_stages_compiled']==4
    data = (dest/name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == report['candidate_shader_sha256']
    return data.decode()


def canonical(text,corrected):
    # Replace just the three annotations in each vertex arm with markers.
    # Comparing the remaining bytes catches unrelated changes to either stage.
    expected = ['POSITION','COLOR','TEXCOORD0'] if corrected else ['TEXCOORD0','TEXCOORD1','TEXCOORD2']
    seen = []
    def body(m):
        def field(f):
            index = int(f[2])
            assert f[3]==expected[index]
            seen.append(index)
            return f[1]+'ATTR'+str(index)
        return re.sub(r'(\bfloat4\s+v([012])\s*:\s*)(\w+)(?=\s*;)',field,m[0])
    masked = re.sub(r'#if defined\(SHADER_STAGE_VERTEX\).*?(?=#elif defined\(SHADER_STAGE_FRAGMENT\))',
                    body,text,flags=re.S)
    assert sorted(seen)==[0,0,1,1,2,2]
    return masked


with tempfile.TemporaryDirectory() as tmp:
    before = assemble(Path(tmp)/'baseline',True)
    after = assemble(Path(tmp)/'production',False)
    assert before!=after and canonical(before,False)==canonical(after,True)
    assert canonical(after.replace('#elif defined(SHADER_STAGE_FRAGMENT)','#elif defined(SHADER_STAGE_FRAGMENT)\n// mutation',1),True)!=canonical(before,False)
    print('RAFT_PAIR_PASS',key,'arms=2 stage_compiles=8 semantic_changes=6 other_bytes_equal=true scene_selection_tested=false android_rendered=false')
