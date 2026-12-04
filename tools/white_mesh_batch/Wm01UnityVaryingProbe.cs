using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm01UnityVaryingProbe {
    [Serializable] public class Receipt {
        public string runId="",shaderSha="",bundleSha="";
        public bool imported=false,shaderError=false,vulkanOnly=false,bundleBuilt=false;
        public int errors=0;
    }
    static string Sha(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));}
    static void Need(bool x){if(!x)throw new InvalidOperationException("AuthoredProbeGate");}
    public static void Build(){
        var r=new Receipt();int rc=2;
        var root=Directory.GetParent(Application.dataPath).FullName;
        var priv=Path.Combine(Directory.GetParent(root).FullName,"wm01-varying-private");
        var output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
        try {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            const string asset="Assets/VaryingProbe.shader";r.shaderSha=Sha(Path.Combine(root,asset));
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            r.vulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkanOnly);
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var s=AssetDatabase.LoadAssetAtPath<Shader>(asset);r.imported=s!=null;Need(r.imported);
            var dir=Path.Combine(output,"Private");Directory.CreateDirectory(dir);
            var b=new AssetBundleBuild{assetBundleName="wm01-varying",assetNames=new[]{asset}};
            AssetBundleManifest m=null;
            try {m=BuildPipeline.BuildAssetBundles(dir,new[]{b},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);} catch(Exception) {}
            r.errors=ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");
            r.shaderError=ShaderUtil.ShaderHasError(s)||r.errors>0;
            if(r.shaderError&&r.errors>0){rc=0;}
            else {
                var path=Path.Combine(dir,"wm01-varying");Need(m!=null&&File.Exists(path)&&!r.shaderError);
                r.bundleSha=Sha(path);r.bundleBuilt=true;rc=0;
            }
        } catch(Exception) {}
        File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");
        EditorApplication.Exit(rc);
    }
}
