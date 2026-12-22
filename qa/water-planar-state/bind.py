from pathlib import Path
import hashlib
import re
import sys
from scripts.instrument_android_runtime_operations import executable_only

text = Path(sys.argv[1]).read_bytes().decode('utf-8-sig')
assert hashlib.sha256(text.encode()).hexdigest() == '8a8df0f074bf9cb63c4bc9abb11fbba5f29e748279fa88511013f2b114c4e63d'
match, = re.finditer(r'\bvoid\s+UpdateRenderProperties\s*\([^{};]+\)\s*\{[^{}]*\}', executable_only(text))
method = text[match.start():match.end()]
assert all(method.count(k) == 1 for k in ['SetTexture(', 'SetFloat(', 'SetMatrix(', '_PlanarReflectionProj', '_PlanarReflectionMipBias'])
from scripts.raft_planar_pause import locate, patch_pause
start, _, end = locate(text)
original = text[start:end]
assert executable_only(original).count('Reflection.GetReflectionCamera(') == 1
from scripts.raft_planar_state import FIELDS, patch_state, section
staged = patch_state(text)
parts = []
for name in ('OnWaterRender','OnWaterPostRender','ClearRenderTextures'):
    left, _, right = section(staged, name)
    parts.append(staged[left:right])
patched = FIELDS + '\n'.join(parts)
control = original.replace('OnWaterRender', 'ControlRender', 1)
Path(sys.argv[2]).write_text("""using UnityEngine;
using UltimateWater.Internal;
namespace UltimateWater.Internal {
    // Supply the fixture's pre-rendered mirror in place of the game camera manager.
    internal static class Reflection {
        internal static Camera Source, Mirror;
        internal static int Requests;
        internal static Camera GetReflectionCamera(Camera camera){
            if(camera!=Source||!Mirror||Mirror==camera)throw new System.InvalidOperationException();
            Requests++;
            return Mirror;
        }
    }
}
internal class Binding {
    class WaterCamera { public Camera CameraComponent; }
    bool _RenderPlanarReflections;
    readonly System.Collections.Generic.Dictionary<Camera,TemporaryRenderTexture> _TemporaryTargets =
        new System.Collections.Generic.Dictionary<Camera,TemporaryRenderTexture>();
    public void Scale(float scale){_FinalResolutionMultiplier=scale;}
    public bool Finish(Camera camera,int expected){
        if(camera)OnWaterPostRender(new WaterCamera{CameraComponent=camera});
        else ClearRenderTextures();
        Debug.Log("RAFT_STATE_STAGE cleanup "+expected+" "+raftMirrors.Count+" "+_TemporaryTargets.Count);
        return raftMirrors.Count==expected&&_TemporaryTargets.Count==expected;
    }
    int captures;
    TemporaryRenderTexture next;
    void RenderReflection(Camera source,Camera mirror){
        if(source!=Reflection.Source||mirror!=Reflection.Mirror)throw new System.InvalidOperationException();
        captures++;_CurrentTarget=next;_TemporaryTargets.Add(source,next);
    }
    public bool Invoke(Camera camera,Camera mirror,TemporaryRenderTexture lease,bool active,bool guarded,int expected){
        _RenderPlanarReflections=active;
        captures=0;
        next=lease;
        var waterCamera=new WaterCamera{CameraComponent=camera};
        Reflection.Source=camera;
        Reflection.Mirror=mirror;
        Reflection.Requests=0;
        try {
            if(guarded)OnWaterRender(waterCamera);else ControlRender(waterCamera);
            Debug.Log("RAFT_STATE_STAGE requests "+expected+" "+Reflection.Requests+" "+captures);
            return captures==expected&&Reflection.Requests==expected;
        } finally {Reflection.Source=null;Reflection.Mirror=null;}
    }
    class WaterStub {
        public WaterStub Renderer => this;
        public MaterialPropertyBlock PropertyBlock = new MaterialPropertyBlock();
    }
    static class ShaderVariables {
        public static int PlanarReflectionTex => Shader.PropertyToID("_PlanarReflectionTex");
    }
    readonly WaterStub _Water = new WaterStub();
    TemporaryRenderTexture _CurrentTarget;
    float _FinalResolutionMultiplier;
    public MaterialPropertyBlock Apply(Camera cam, TemporaryRenderTexture lease, float scale){
        _CurrentTarget=lease;
        _FinalResolutionMultiplier=scale;
        UpdateRenderProperties(cam);
        return _Water.Renderer.PropertyBlock;
    }
""" + control + "\n" + patched + "\n" + method + "\n}\n")
