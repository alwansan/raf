"""Guard only enabled Android cameras with a disabled planar profile."""
from scripts.instrument_android_runtime_operations import executable_only
import re

GUARD = """
#if UNITY_ANDROID && !UNITY_EDITOR
    if (!_RenderPlanarReflections && waterCamera.CameraComponent.enabled)
    {
        _Water.Renderer.PropertyBlock.SetTexture(ShaderVariables.PlanarReflectionTex, UnityEngine.Texture2D.blackTexture);
        return;
    }
#endif
"""


def locate(text):
    code = executable_only(text)
    match, = re.finditer(r'\bvoid\s+OnWaterRender\s*\(\s*WaterCamera\s+waterCamera\s*\)\s*\{', code)
    depth = 1
    for i in range(match.end(), len(code)):
        depth += (code[i] == '{') - (code[i] == '}')
        if not depth:
            return match.start(), match.end(), i+1
    raise ValueError('unterminated callback')


def patch_pause(text):
    start, opening, end = locate(text)
    body = executable_only(text[opening:end])
    if GUARD in text or any(body.count(k) != 1 for k in (
            '_RenderPlanarReflections', 'CameraComponent', 'TryGetValue(',
            'GetReflectionCamera(', 'RenderReflection(', 'UpdateRenderProperties(')):
        raise ValueError('unexpected reflection callback')
    return text[:opening]+GUARD+text[opening:]
