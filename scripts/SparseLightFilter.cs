// Private bundle experiment: omit only the two unsupported vertex-light
// combinations, never substitute another original program.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;

public sealed class SparseLightFilter : IPreprocessShaders {
    public int callbackOrder { get { return int.MaxValue; } }
    public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data) {
        if (snippet.passType!=PassType.ForwardBase ||
            (snippet.shaderType!=ShaderType.Vertex && snippet.shaderType!=ShaderType.Fragment)) return;
        string path=AssetDatabase.GetAssetPath(shader);
        if (!((path=="Assets/w719.shader" && shader.name=="TextureOffset") ||
              (path=="Assets/w729.shader" && shader.name=="ParticleShader_Fresnel") ||
              (path=="Assets/w695.shader" && shader.name=="Particle"))) return;
        int removed=0;
        for(int i=data.Count-1;i>=0;i--) {
            if(data[i].shaderCompilerPlatform!=ShaderCompilerPlatform.Vulkan) continue;
            var keys=new HashSet<string>(data[i].shaderKeywordSet.GetShaderKeywords().Select(k=>k.name),StringComparer.Ordinal);
            keys.Remove("INSTANCING_ON");
            if(keys.SetEquals(new[]{"VERTEXLIGHT_ON"})) {
                data.RemoveAt(i);
                removed++;
            }
        }
        Debug.Log("SPARSE_FORWARD_FILTER stage="+snippet.shaderType+" excluded="+removed+" remaining="+data.Count);
    }
}
