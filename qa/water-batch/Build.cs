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
        const string dest="PrivateWater";
        Directory.CreateDirectory(dest);
        int ok=0;
        var paths=Directory.GetFiles("Assets/Water","*.shader").OrderBy(x=>x).ToArray();
        if(paths.Length!=22) throw new Exception("Unexpected water source count");
        foreach(string path in paths) {
            string id=Path.GetFileNameWithoutExtension(path);
            Shader shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
            bool valid=false;
            try {
                var item=new AssetBundleBuild{assetBundleName=id.ToLowerInvariant(),assetNames=new[]{path}};
                var manifest=BuildPipeline.BuildAssetBundles(dest,new[]{item},
                    BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.UncompressedAssetBundle,
                    BuildTarget.Android);
                valid=shader && !ShaderUtil.ShaderHasError(shader) && manifest &&
                      File.Exists(Path.Combine(dest,item.assetBundleName));
            } catch(Exception ex) {
                Debug.Log("RAFT_WATER_EXCEPTION "+id+" "+ex.GetType().Name);
            }
            Debug.Log("RAFT_WATER_COMPILE "+id+" "+valid);
            if(valid) ok++;
        }
        Debug.Log("RAFT_WATER_BATCH_COUNT "+ok);
        if(ok!=22) throw new Exception("Water shader Android compilation incomplete");
        File.WriteAllText("WaterAudit.txt",ok.ToString());
        EditorApplication.Exit(0);
    }
}
