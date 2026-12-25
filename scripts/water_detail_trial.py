"""Stage SHA-bound Android shaders only in private trial exports."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from scripts.b45_install_original_blur import _atomic_replace_bytes
from scripts.gt_install_original_particle108 import MAX_SHADER, read_bounded, traced_shader
from scripts.restore_builtin_shaders import exported_shader_identity

# Source replay 50737317279 and Android Vulkan fixture 50736377953.
CHECKS = {
    859: ('UltimateWater/Utility/Noise', 4, 'ca6ccff30ac3f977ace5d07b7fe76e0a1e39cb126ed461ae1e8386f5f490638e'),
    869: ('UltimateWater/Underwater/Base IME', 8, '9f7592970c16a9ca386cb2cdc7a746ea53336291dce106a297897d8d0a8be0b5'),
    872: ('UltimateWater/Volumes/Front', 2, '019c11b6b5b6395e7e138282d967df9faf6b8429c4bdde867a48430c0d7200b1'),
}


# All 22 accepted by private Unity Android bundle check 50737441570.
BATCH = {**CHECKS,
    857: ('UltimateWater/Volumes/Front Simple', 1, '2857b3eec21b4999c76563653d89db562f6335305a96bc016ea0b156b45faf9c'),
    860: ('UltimateWater/Dynamic/Translate', 1, '3529c65cf64351aa04781666a924589ea8a65aee43ded6d12bc3a3e7734d2cd4'),
    881: ('UltimateWater/IME/Water Drops Mask', 1, '2daa7514d16bab302f2d93ecf9696ca93754fc5c58eb4dcb3fa43bd28e60005d'),
    882: ('UltimateWater/IME/Water Drops Normal', 1, '86d0ac35efbfb15efba3ef186960d557482cbc649655f110894ed414fae95bea'),
    892: ('UltimateWater/Underwater/Compose Underwater Mask', 1, '896715639afceba71da807914a218b046919eb7f2437e120c75492c87029b252'),
    897: ('UltimateWater/Dynamic/Depth', 1, 'e67798e5ebdaaccddd77c0579eff9f0c9cae35cd2860b32c8e90da7022dca634'),
    898: ('UltimateWater/Volumes/Back', 1, 'be7df9e65db4109ed008e27983a922a048067a201c43771ca79853afef8bcacb'),
    2408: ('UltimateWater/Variations/Water _ALPHABLEND_ON _PLANAR_REFLECTIONS _WATER_REFRACTION _WATER_OVERLAYS _WAVES_FFT _PROJECTION_GRID', 5, '44b7563b1de5721add8166d44f5806b073465239e11c7a646b9226f8fbb35b97'),
    2413: ('UltimateWater/Utility/MergeDisplacements', 2, '243b09aeaed320531b49e881494dd37c79b9df46a315a34b46a9ca37698eed47'),
    2418: ('UltimateWater/Utility/Map Local Displacements', 3, 'f1f91741d679ad0731bec306d45f5f4e754daca7e9f6e895f99f70da54911ff2'),
    2423: ('UltimateWater/Foam/Local', 1, 'ab4e2f6ed5ed47bf7d1fdd7d703a90ee7e4d30ca6ac32702f64ce22f3e522092'),
    2425: ('UltimateWater/Utilities/Blur (Underwater)', 1, '0b12995a85141f6f38c0b2493eb84ef95ac50e6e070bcf5ae35964bae99881bd'),
    2428: ('UltimateWater/Variations/Water Volume _ALPHABLEND_ON _WATER_REFRACTION _WATER_OVERLAYS _WAVES_FFT _PROJECTION_GRID', 5, 'a134e9c8a507457ae65b251a391d3d37b582c8924ce5841a734f12b1c88cbb85'),
    2431: ('UltimateWater/Deferred/GBuffer0Mix', 1, '68a41e11463ee18ffb88a1b0d34256a7f5a10ca539ec7ce88a2b240656c726df'),
    2435: ('UltimateWater/Deferred/GBuffer123Mix', 1, 'f73a4c1cb14854eba49dbb48fc416af08deeed059f6937a3a323493ff1cb54be'),
    2437: ('UltimateWater/Utility/ShorelineMaskRender', 3, 'f290b9159261c098e83447e037792d013a02c2b9b73a120b36f66af316fe2065'),
    2446: ('UltimateWater/Deferred/FinalColorMix', 2, '14834e7e04d48e36bc3ba7fef6d597cc3f0dd477e9e6747f90f4896414ec6549'),
    2449: ('UltimateWater/Utility/ShadowEnforcer', 1, '082027a5de24c7674c499f54891cb78e04ee1d3a83aa7d87493415efde193a6f'),
    2450: ('UltimateWater/Utilities/PlanarReflection - Utilities', 1, '3dc3e2a458171f25b27fde85254ee53e0719bbab9237453c04dbd5942f2e6acc'),
}


# Private dispatch hypothesis only. 862 reuses the tested masked program
# at index zero; 893 starts at the first active subshader. Neither claims
# to reconstruct missing bytecode from the stripped Windows slots.
DEPTH_BATCH = {**BATCH,
    862: ('UltimateWater/Depth/Water Depth', 3, 'a26343907858359a5af95591d6d66db9f72581752d0f9e7650d03ec3da28ac80'),
    893: ('UltimateWater/Underwater/Screen-Space Mask', 2, 'ce17c388e4fc49a1edf1bb4e2ca0564b9acbcd83ea3a5f58fb06c24b3c9ffede'),
}


def paired_depth(data, root):
    if hashlib.sha256(data).hexdigest() != '0e06fcde29a9103a0df21ff05abd159c5f9de03f081bc431cc1515658aeac868':
        raise ValueError('unexpected original depth candidate')
    file = root / 'tiny/Assets/Resources/D862.shader'
    file.parent.mkdir(parents=True)
    file.write_bytes(data)
    script = Path('qa/depth-pair/pair.py').resolve(strict=True)
    subprocess.run([sys.executable, '-B', script], cwd=root, check=True)
    return read_bounded(file, MAX_SHADER)


def owner_for(key):
    return 'resources.assets' if key < 2000 else 'sharedassets0.assets'


def install(assets, trace, candidates, *, batch=False, depth_batch=False):
    checks = DEPTH_BATCH if depth_batch else BATCH if batch else CHECKS
    if set(candidates) != set(checks):
        raise ValueError('incomplete water trial')
    plan = []
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(assets)
    for key, (name, count, digest) in checks.items():
        data = candidates[key]
        if (hashlib.sha256(data).hexdigest() != digest
                or data.count(b'HLSLPROGRAM') != count
                or exported_shader_identity(data.decode()) != name):
            raise ValueError('water trial provenance mismatch')
        path, meta = traced_shader(assets, trace, (owner_for(key), key), batch_index=batch_index)
        old = read_bounded(path, MAX_SHADER)
        if (exported_shader_identity(old.decode('utf-8-sig')) != name
                or b'DummyShaderTextExporter' not in old):
            raise ValueError('unexpected water trial target')
        plan.append((path, old, data, meta, read_bounded(meta, 65536)))
    changed = []
    try:
        for path, old, data, meta, metadata in plan:
            if path.read_bytes() != old or meta.read_bytes() != metadata:
                raise ValueError('water trial export drift')
            _atomic_replace_bytes(path, data, '.water-trial-')
            changed.append((path, old))
        for path, old, data, meta, metadata in plan:
            if path.read_bytes() != data or meta.read_bytes() != metadata:
                raise ValueError('water trial readback mismatch')
    except BaseException:
        for path, old in reversed(changed):
            _atomic_replace_bytes(path, old, '.water-rollback-')
        raise
    print('RAFT_WATER_INSTALL targets=%d original_guids=true passes=%d' %
          (len(plan), sum(row[1] for row in checks.values())))


def recover(owner, root, *, batch=False, depth_batch=False):
    result = {}
    for key in (DEPTH_BATCH if depth_batch else BATCH if batch else CHECKS):
        surface = key in (2408, 2428)
        module = 'water-surface' if surface else 'water-detail'
        entry = 'depth_routes' if key in (862, 893) else 'recover'
        source = owner.parent / owner_for(key)
        folder = root / str(key)
        subprocess.run([sys.executable, '-B', f'qa/{module}/{entry}.py', source, folder, str(key)],
                       env=dict(os.environ, PYTHONPATH='.'), check=True)
        result[key] = read_bounded(folder / ('Surface.shader' if surface else 'Detail.shader'), MAX_SHADER)
    if depth_batch:
        result[862] = paired_depth(result[862], root)
    return result


def main(args):
    if args not in ([], ['--batch'], ['--depth-batch']):
        raise ValueError('unknown water installation mode')
    temp = Path(os.environ['RUNNER_TEMP'])
    mode = dict(batch=args == ['--batch'], depth_batch=args == ['--depth-batch'])
    with tempfile.TemporaryDirectory(dir=temp) as work:
        data = recover(temp / 'gt-native-remaining-original/Raft_Data/resources.assets', Path(work), **mode)
        trace = json.loads(read_bounded(temp / 'private-export-lineage.json', 40000000))
        install(temp / 'project/ExportedProject/Assets', trace, data, **mode)


if __name__ == '__main__':
    main(sys.argv[1:])
