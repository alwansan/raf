using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using System.Linq;

public static class Verify
{
    public static void Build()
    {
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
        PlayerSettings.colorSpace=ColorSpace.Linear;
        string[] paths=Directory.GetFiles("Assets/Water","*.shader");
        if(paths.Length!=22) throw new Exception("Unexpected shader population");
        Directory.CreateDirectory("Private");
        var build=new AssetBundleBuild{assetBundleName="water",assetNames=paths};
        var result=BuildPipeline.BuildAssetBundles("Private",new[]{build},
           BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,
           BuildTarget.Android);
        int errors=0;
        foreach(string path in paths){
            Shader s=AssetDatabase.LoadAssetAtPath<Shader>(path);
            int count=s==null?1:ShaderUtil.GetShaderMessages(s).Count(m=>m.severity.ToString()=="Error");
            errors+=count;
            Debug.Log("RAFT_BUNDLE_SHADER "+Path.GetFileNameWithoutExtension(path)+" errors="+count);
        }
        if(result==null||errors!=0||!File.Exists("Private/water"))throw new Exception("Android water bundle failed");
        Debug.Log("RAFT_WATER_BUNDLE_PASS 22");
        EditorApplication.Exit(0);
    }
}
