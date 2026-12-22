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
Path(sys.argv[2]).write_text("""using UnityEngine;
using UltimateWater.Internal;
internal class Binding {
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
""" + method + "\n}\n")
