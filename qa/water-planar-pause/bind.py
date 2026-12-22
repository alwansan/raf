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
patched = patch_pause(original)
control = original.replace('OnWaterRender', 'ControlRender', 1)
Path(sys.argv[2]).write_text("""using UnityEngine;
using UltimateWater.Internal;
internal class Binding {
    class WaterCamera { public Camera CameraComponent; }
    bool _RenderPlanarReflections;
    readonly System.Collections.Generic.Dictionary<Camera,TemporaryRenderTexture> _TemporaryTargets =
        new System.Collections.Generic.Dictionary<Camera,TemporaryRenderTexture>();
    static Camera GetReflectionCamera(Camera camera){return camera;}
    int captures;
    TemporaryRenderTexture next;
    void RenderReflection(Camera source,Camera mirror){captures++;_CurrentTarget=next;}
    public bool Invoke(Camera camera,TemporaryRenderTexture lease,bool active,bool guarded,int expected){
        _RenderPlanarReflections=active;
        captures=0;
        next=lease;
        var waterCamera=new WaterCamera{CameraComponent=camera};
        if(guarded)OnWaterRender(waterCamera);else ControlRender(waterCamera);
        return captures==expected;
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
