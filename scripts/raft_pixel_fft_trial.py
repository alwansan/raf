"""Opt-in private Android trial; keep both original FFT implementations."""
from pathlib import Path
import hashlib
import json
import re
import sys

# Unity Android Vulkan readback: run 50661993121, passes 0..5, 4096 pixels each.
DIGEST = 'c268ec44c563c613a94375a5b52a6ee98e24f86085750096cb7bfdf878894265'


def select_pixel(text):
    anchors = list(re.finditer(r'\bChooseBestFFTAlgorithm\s*\([^;{}]*\)\s*\{', text))
    if len(anchors) != 1 or 'raftComputeFft' in text:
        raise ValueError('ambiguous FFT selector')
    start = anchors[0].end()
    end = text.index('new PixelShaderFFT(', start)
    region = text[start:end]
    token = r'\b(?:UnityEngine\.)?SystemInfo\.supportsComputeShaders\b'
    changed, count = re.subn(token, 'raftComputeFft', region)
    if count != 1 or 'ForcePixelShader' not in region or region.count('new Dx11FFT(') != 1:
        raise ValueError('FFT selection contract changed')
    override = '''
#if UNITY_ANDROID && !UNITY_EDITOR
            bool raftComputeFft = false;
            UnityEngine.Debug.Log("RAFT_FFT_TRIAL requested=PixelShaderFFT");
#else
            bool raftComputeFft = UnityEngine.SystemInfo.supportsComputeShaders;
#endif
'''
    return text[:start] + override + changed + text[end:]


def stage_selector(temp):
    from scripts.adapt_android_render_lifetimes import adapt
    project = temp / 'project/ExportedProject'
    path, = [p for p in project.rglob('WavesRendererFFT.cs') if 'Assembly-CSharp' in str(p)]
    original = temp / 'original-render-lifetimes' / path.relative_to(project)
    expected = adapt(path.stem, original.read_bytes().decode('utf-8-sig'))
    raw = path.read_bytes()
    if raw.decode('utf-8-sig') != expected:
        raise ValueError('unexpected FFT changes after lifetime adaptation')
    encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    path.write_bytes(select_pixel(expected).encode(encoding))
    print('RAFT_FFT_TRIAL selector=android_pixel desktop=original')


def stage_shader(temp):
    from scripts.gt_install_original_particle108 import traced_shader, read_bounded, MAX_SHADER
    from scripts.restore_builtin_shaders import exported_shader_identity
    from scripts.b45_install_original_blur import _atomic_replace_bytes
    project = temp / 'project/ExportedProject'
    trace = json.loads(read_bounded(temp / 'private-export-lineage.json', 40000000))
    path, meta = traced_shader(project / 'Assets', trace, ('sharedassets0.assets', 2419))
    old = read_bounded(path, MAX_SHADER)
    metadata = read_bounded(meta, 65536)
    candidate = read_bounded(temp / 'pixel-fft-private/BaseFFT.shader', MAX_SHADER)
    if (hashlib.sha256(candidate).hexdigest() != DIGEST
            or b'DummyShaderTextExporter' not in old
            or candidate.count(b'HLSLPROGRAM') != 6
            or any(exported_shader_identity(s.decode('utf-8-sig')) != 'UltimateWater/Base/FFT'
                   for s in (old, candidate))):
        raise ValueError('unverified FFT trial shader')
    try:
        _atomic_replace_bytes(path, candidate, '.pixel-fft-')
        if path.read_bytes() != candidate or meta.read_bytes() != metadata:
            raise ValueError('FFT installation drift')
    except BaseException:
        _atomic_replace_bytes(path, old, '.pixel-fft-rollback-')
        raise
    print('RAFT_FFT_TRIAL passes=6 original_guid=true')


if __name__ == '__main__':
    {'selector': stage_selector, 'shader': stage_shader}[sys.argv[1]](Path(sys.argv[2]))
