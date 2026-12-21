using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class WaterBatch {
    public static void Build() {
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
        PlayerSettings.colorSpace=ColorSpace.Linear;
        var paths=Directory.GetFiles("Assets/Water","*.shader").OrderBy(x=>x).ToArray();
        if(paths.Length!=24)throw new Exception("Unexpected source count");
        foreach(string path in paths){
            Shader shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
            if(!shader || ShaderUtil.ShaderHasError(shader))throw new Exception("Shader import failed");
            AssetDatabase.CreateAsset(new Material(shader),Path.ChangeExtension(path,".mat"));
        }
        AssetDatabase.SaveAssets();
        Directory.CreateDirectory("PrivateWater");
        var item=new AssetBundleBuild{assetBundleName="water24",
            assetNames=paths.Concat(paths.Select(x=>Path.ChangeExtension(x,".mat"))).ToArray()};
        var manifest=BuildPipeline.BuildAssetBundles("PrivateWater",new[]{item},
            BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.UncompressedAssetBundle,
            BuildTarget.Android);
        if(!manifest || !File.Exists("PrivateWater/water24"))throw new Exception("Private bundle failed");
        EditorApplication.Exit(0);
    }
}
