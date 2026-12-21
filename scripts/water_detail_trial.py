"""Stage the three SHA-bound Android fixture shaders only in private trial exports."""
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


def install(assets, trace, candidates):
    if set(candidates) != set(CHECKS):
        raise ValueError('incomplete water trial')
    plan = []
    for key, (name, count, digest) in CHECKS.items():
        data = candidates[key]
        if (hashlib.sha256(data).hexdigest() != digest
                or data.count(b'HLSLPROGRAM') != count
                or exported_shader_identity(data.decode()) != name):
            raise ValueError('water trial provenance mismatch')
        path, meta = traced_shader(assets, trace, ('resources.assets', key))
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
    print('RAFT_WATER_INSTALL targets=3 original_guids=true passes=14')


def recover(owner, root):
    result = {}
    for key in CHECKS:
        folder = root / str(key)
        subprocess.run([sys.executable, '-B', 'qa/water-detail/recover.py', owner, folder, str(key)],
                       env=dict(os.environ, PYTHONPATH='.'), check=True)
        result[key] = read_bounded(folder / 'Detail.shader', MAX_SHADER)
    return result


if __name__ == '__main__':
    temp = Path(os.environ['RUNNER_TEMP'])
    with tempfile.TemporaryDirectory(dir=temp) as work:
        data = recover(temp / 'gt-native-remaining-original/Raft_Data/resources.assets', Path(work))
        trace = json.loads(read_bounded(temp / 'private-export-lineage.json', 40000000))
        install(temp / 'project/ExportedProject/Assets', trace, data)
