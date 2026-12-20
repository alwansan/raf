using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class ParticleBundle
{
    public static void Validate()
    {
        int exit = 1;
        try
        {
            if (Application.unityVersion != "2021.3.45f2" ||
                EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                throw new InvalidOperationException();
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[] { GraphicsDeviceType.Vulkan });
            if (!PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[] { GraphicsDeviceType.Vulkan }))
                throw new InvalidOperationException();
            var variants = new ShaderVariantCollection();
            var programs = new List<Shader>();
            var files = new List<string>();
            foreach (var id in new[] { "fire", "smoke", "candle", "other" })
            {
                string path = "Assets/" + id + ".shader";
                var names = KeywordNames(File.ReadAllText(path),id=="fire" || id=="other" ? 2 : 1);
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(path);
                if (!shader || programs.Contains(shader)) throw new InvalidOperationException();
                programs.Add(shader);
                files.Add(path);
                for (int mask=0; mask<(1<<names.Length); mask++)
                {
                    var enabled = names.Where((name,i)=>(mask & (1<<i))!=0).ToArray();
                    if (!variants.Add(new ShaderVariantCollection.ShaderVariant(shader,PassType.Normal,enabled)))
                        throw new InvalidOperationException();
                }
            }
            if (variants.variantCount!=12 || variants.shaderCount!=4) throw new InvalidOperationException();
            files.Add("Assets/Matrix.shadervariants");
            AssetDatabase.CreateAsset(variants,files.Last());
            AssetDatabase.SaveAssets();
            Directory.CreateDirectory("PrivateBundle");
            var bundle = new AssetBundleBuild {assetBundleName="matrix",assetNames=files.ToArray()};
            var manifest = BuildPipeline.BuildAssetBundles("PrivateBundle",new[]{bundle},
                BuildAssetBundleOptions.StrictMode | BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
            if (!manifest || new FileInfo("PrivateBundle/matrix").Length==0 ||
                programs.Any(s=>ShaderUtil.ShaderHasError(s) || ShaderUtil.GetShaderMessages(s).Any(m=>m.severity.ToString()=="Error")))
                throw new InvalidOperationException();
            File.WriteAllText("verified.txt","RAFT_BUNDLE_PASS shaders=4 registered_variants=12 errors=0 android_vulkan=true rendered=false");
            exit = 0;
        }
        catch (Exception e) { Debug.LogError("RAFT_BUNDLE_FAILURE "+e.GetType().Name); }
        EditorApplication.Exit(exit);
    }

    private static string[] KeywordNames(string source, int dimensions)
        {
            var names = Regex.Matches(source,
                @"(?m)^[ \t]*#pragma multi_compile __ ([A-Za-z_][A-Za-z_0-9]*)[ \t]*$")
                .Cast<Match>().Select(m => m.Groups[1].Value).ToArray();
            if (names.Length != dimensions || names.Distinct().Count() != dimensions)
                throw new InvalidOperationException("PrivateSourceKeywordDimensionChanged");
            return names;
        }
}
