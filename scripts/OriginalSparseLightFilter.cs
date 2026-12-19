// Match Android probe 50476585417: omit only the two unsupported vertex-light
// combinations, never substitute another original program.
using System;
using System.IO;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;

public sealed class OriginalSparseLightFilter : IPreprocessShaders {
    public int callbackOrder { get { return int.MaxValue; } }
    public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data) {
        if (snippet.passType!=PassType.ForwardBase ||
            (snippet.shaderType!=ShaderType.Vertex && snippet.shaderType!=ShaderType.Fragment)) return;
        if(EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android) return;
        string expected;
        switch(shader.name) {
            case "Particle": expected="f3fd11201bd7b4bcea60afd0a399d65e1bdd26db49d47d06853d3e88b3bf594f"; break;
            case "TextureOffset": expected="661783e58f65e81e6f999d179d5d855cf4c960b630bd5dee7f7de5c681742eb5"; break;
            case "ParticleShader_Fresnel": expected="60e8470a1c982f127a90ba21309cc380cb38500a19b12a13b4cdc1cd6b5c9741"; break;
            default: return;
        }
        string path=AssetDatabase.GetAssetPath(shader);
        if(!path.StartsWith("Assets/",StringComparison.Ordinal) || !File.Exists(path)) return;
        using(var sha=SHA256.Create())
        using(var input=File.OpenRead(path)) {
            var digest=BitConverter.ToString(sha.ComputeHash(input)).Replace("-","").ToLowerInvariant();
            if(digest!=expected) return;
        }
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
