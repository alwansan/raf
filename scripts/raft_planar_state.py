"""Isolated Android per-camera reflection state for the pinned ILSpy owner."""
import re
from scripts.raft_planar_pause import patch_pause, GUARD, executable_only

FIELDS = """
#if UNITY_ANDROID && !UNITY_EDITOR
struct RaftMirrorState {
    public UnityEngine.Texture image;
    public UnityEngine.Matrix4x4 projection;
    public float bias;
}
readonly System.Collections.Generic.Dictionary<UnityEngine.Camera,RaftMirrorState> raftMirrors =
    new System.Collections.Generic.Dictionary<UnityEngine.Camera,RaftMirrorState>();
#endif
"""
RESTORE = """
#if UNITY_ANDROID && !UNITY_EDITOR
    if (_RenderPlanarReflections && waterCamera.CameraComponent.enabled &&
        _TemporaryTargets.TryGetValue(waterCamera.CameraComponent, out _CurrentTarget) &&
        raftMirrors.TryGetValue(waterCamera.CameraComponent, out var raftSaved) &&
        raftSaved.image == _CurrentTarget.Texture)
    {
        var raftProps = _Water.Renderer.PropertyBlock;
        raftProps.SetTexture(ShaderVariables.PlanarReflectionTex, raftSaved.image);
        raftProps.SetMatrix("_PlanarReflectionProj", raftSaved.projection);
        raftProps.SetFloat("_PlanarReflectionMipBias", raftSaved.bias);
        return;
    }
#endif
"""
SAVE = """
#if UNITY_ANDROID && !UNITY_EDITOR
    var raftUpdated = _Water.Renderer.PropertyBlock;
    raftMirrors[waterCamera.CameraComponent] = new RaftMirrorState {
        image = _CurrentTarget.Texture,
        projection = raftUpdated.GetMatrix("_PlanarReflectionProj"),
        bias = raftUpdated.GetFloat("_PlanarReflectionMipBias")
    };
#endif
"""


def section(text, name):
    code = executable_only(text)
    m, = re.finditer(r'\bvoid\s+' + name + r'\s*\([^;{}]*\)\s*\{', code)
    depth = 1
    for i in range(m.end(), len(code)):
        depth += (code[i] == '{') - (code[i] == '}')
        if not depth:
            return m.start(), m.end(), i+1
    raise ValueError('incomplete method')


def patch_state(text):
    if 'raftMirrors' in text:
        raise ValueError('already staged')
    text = patch_pause(text).replace(GUARD, GUARD + RESTORE)
    start, opening, end = section(text, 'OnWaterRender')
    call, = re.finditer(r'\bUpdateRenderProperties\(\w+\);', executable_only(text[opening:end]))
    pos = opening + call.end()
    text = text[:pos] + SAVE + text[pos:]
    for name, statement in [('OnWaterPostRender','raftMirrors.Remove(waterCamera.CameraComponent);'),
                            ('ClearRenderTextures','raftMirrors.Clear();')]:
        _, pos, _ = section(text, name)
        text = text[:pos] + '\n#if UNITY_ANDROID && !UNITY_EDITOR\n' + statement + '\n#endif\n' + text[pos:]
    return text
