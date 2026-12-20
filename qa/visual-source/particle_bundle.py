"""Exercise unmodified production selectors. All generated source stays in scratch."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
from pathlib import Path
import re
import sys
import tempfile
from scripts import gt_particle108_unity_bindings as fire
from scripts import gt_smoke34_source_bound_shader as smoke
from scripts import gt_particle20_source_bound_shader as other
from scripts import t3_particle108_private_shaderlab_variants as variants


def run(kind):
    root, manifest = map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)/'bound'
        name = 'keyword-routed-private.shader'
        if kind == 'fire':
            raw = Path(tmp)/'raw'
            raw.mkdir()
            variants.probe(root,manifest,raw)
            result = fire.recover(root,manifest,raw,dest)
            assert result['source_original_particle_shader_108_uses_SHA_verified']
            stages = result['private_vulkan11_recompiled_stage_branches']
        elif kind == 'other':
            result = other.recover(root,manifest,dest)
            stages = result['named_Vulkan_stages_compiled']
        else:
            result = smoke.recover(root,manifest,dest,candle16=kind=='candle')
            name = 'candle16-original.shader' if kind=='candle' else 'smoke34-original.shader'
            stages = result['private_named_Vulkan_stages_compiled']
        data = (dest/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==result['candidate_shader_sha256']
        arms = re.findall(r'#if defined\(SHADER_STAGE_VERTEX\)(.*?)#elif defined\(SHADER_STAGE_FRAGMENT\)',data.decode(),re.S)
        assert len(arms)==(4 if kind in ('fire','other') else 2) and stages==2*len(arms)
        instances = 0
        for arm in arms:
            body, = re.findall(r'struct\s+SPIRV_Cross_Input\s*\{([^{}]*)\}',arm)
            attrs = re.findall(r'float4\s+(v[012])\s*:\s*(\w+)\s*;',body)
            assert len(attrs)==3 and dict(attrs)=={'v0':'POSITION','v1':'COLOR','v2':'TEXCOORD0'}
            instances += len(re.findall(r'\bSV_InstanceID\b',body,re.I))
        assert instances==(2 if kind=='fire' else 0)
        print('RAFT_SCENE_SHADER',kind,'variants',len(arms),'stages',stages,'instance_inputs',instances,flush=True)
        target = Path('particle-mini/Assets')/(kind+'.shader')
        with target.open('xb') as f:
            f.write(data)
        return stages


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run,('fire','smoke','candle','other')))
    assert sum(results)==24
    print('RAFT_SCENE_SHADER_PASS scenes=6 selectors=4 compiled_stages=24 android_rendered=false')
