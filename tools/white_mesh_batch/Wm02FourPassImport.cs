// Runner-private import of four exact source pair samples (not complete original routes).
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class Wm02FourPassImport {
    [Serializable] public class Receipt {
        public string runId="",candidateSha="",packetSha="",bundleSha="",phase="start";
        public bool imported=false,shaderError=true,vulkanOnly=false,success=false;
        public int propertyCount=0;
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException("LayoutProbeGate");}
    static string Sha(string path){
        using(var h=SHA256.Create())using(var f=File.OpenRead(path))
            return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));
    }
    public static void Build(){
        var r=new Receipt();int rc=2;
        var root=Directory.GetParent(Application.dataPath).FullName;
        var priv=Path.Combine(Directory.GetParent(root).FullName,"wm02-unity-private");
        var output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
        try {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");
            Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            File.WriteAllText(Path.Combine(priv,"method-entered"),r.runId+"\n");
            var source=Path.Combine(priv,"candidate.shader");var packet=Path.Combine(priv,"packet.json");
            r.candidateSha=Sha(source);r.packetSha=Sha(packet);
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            r.vulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
            Need(r.vulkanOnly);
            r.phase="import";string asset="Assets/Wm02FourPass.shader";
            string absolute=Path.Combine(root,asset);Need(!File.Exists(absolute));
            File.Copy(source,absolute);AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);r.imported=shader!=null;Need(r.imported);
            r.propertyCount=shader.GetPropertyCount();r.shaderError=ShaderUtil.ShaderHasError(shader);Need(!r.shaderError&&r.propertyCount==16);
            r.phase="bundle";var dir=Path.Combine(output,"Private");Directory.CreateDirectory(dir);
            var b=new AssetBundleBuild{assetBundleName="wm02-four-pass",assetNames=new[]{asset},addressableNames=new[]{"layout-probe"}};
            AssetBundleManifest m=null;
            try {m=BuildPipeline.BuildAssetBundles(dir,new[]{b},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);} catch(Exception) {}
            r.shaderError=ShaderUtil.ShaderHasError(shader);Need(m!=null&&!r.shaderError);
            r.bundleSha=Sha(Path.Combine(dir,"wm02-four-pass"));r.phase="complete";r.success=true;rc=0;
        } catch(Exception) { }
        File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");
        EditorApplication.Exit(rc);
    }
}
