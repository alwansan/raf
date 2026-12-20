using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using System.IO;

public static class FoamBundle
{
    public static void Validate()
    {
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
        const string asset="Assets/Foam.shader";
        AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
        var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);
        if (!shader || shader.passCount!=2) throw new System.Exception("Foam topology");
        Directory.CreateDirectory("Private");
        var bundle=new AssetBundleBuild {assetBundleName="foam", assetNames=new[]{asset}};
        var result=BuildPipeline.BuildAssetBundles("Private",new[]{bundle},
            BuildAssetBundleOptions.StrictMode | BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
        if (!result || ShaderUtil.ShaderHasError(shader)) throw new System.Exception("Foam compile");
        File.WriteAllText("verified.txt","RAFT_FOAM_BUNDLE_PASS passes=2 errors=0 rendered=false");
        EditorApplication.Exit(0);
    }
}
