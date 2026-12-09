// Private, isolated original route + authored control compiler census.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm02AllRouteImport {
    [Serializable] public class Lane {
        public int ordinal,propertyCount,errors;
        public bool imported,shaderError,bundleBuilt;
        public string sourceSha="",assetSha="",bundleSha="";
    }
    [Serializable] public class Receipt {
        public string runId="",packetSha="";
        public bool vulkanOnly,complete;
        public int batchGroups,fallbackGroups;
        public Lane[] lanes=new Lane[0];
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("WM02RouteGate");}
    static string Sha(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));}
    static string Asset(int j){return "Assets/Wm02Lane"+j+".shader";}
    static string Bundle(int j){return "wm02-lane-"+j;}
    static string Dest(string output,int j){return Path.Combine(output,"Private",j.ToString());}
    static void Diagnose(Shader s,Lane l){
        l.imported=s!=null;if(s==null)return;
        l.propertyCount=s.GetPropertyCount();l.errors=ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");
        l.shaderError=ShaderUtil.ShaderHasError(s)||l.errors>0;
    }
    static Lane[] Group(string root,string priv,string output,int first,int count,out bool ok){
        var lanes=new List<Lane>();var shaders=new List<Shader>();var builds=new List<AssetBundleBuild>();
        string dir=Path.Combine(output,"Batch",first.ToString());ok=false;
        try{
            for(int j=first;j<first+count;j++){
                string src=Path.Combine(priv,"lane-"+j+".shader"),dst=Path.Combine(root,Asset(j));
                var l=new Lane{ordinal=j,sourceSha=Sha(src)};lanes.Add(l);
                Need(!File.Exists(dst));File.Copy(src,dst);l.assetSha=Sha(dst);Need(l.assetSha==l.sourceSha);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var l in lanes){
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(Asset(l.ordinal));shaders.Add(shader);Diagnose(shader,l);
                Need(l.imported&&!l.shaderError&&l.propertyCount==(l.ordinal<31?16:27));
                builds.Add(new AssetBundleBuild{assetBundleName=Bundle(l.ordinal),assetNames=new[]{Asset(l.ordinal)},addressableNames=new[]{"route"}});
            }
            Directory.CreateDirectory(dir);
            AssetBundleManifest m=null;
            try{m=BuildPipeline.BuildAssetBundles(dir,builds.ToArray(),BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);}catch(Exception){}
            for(int i=0;i<lanes.Count;i++)Diagnose(shaders[i],lanes[i]);
            Need(m!=null&&lanes.All(l=>!l.shaderError));
            foreach(var l in lanes){
                string path=Path.Combine(root,Asset(l.ordinal));Need(Sha(path)==l.sourceSha);
                string dest=Dest(output,l.ordinal);Directory.CreateDirectory(dest);
                string bundle=Bundle(l.ordinal);File.Copy(Path.Combine(dir,bundle),Path.Combine(dest,bundle));
                l.bundleSha=Sha(Path.Combine(dest,bundle));l.bundleBuilt=true;
            }
            ok=true;
        }catch(Exception){}
        finally{
            for(int j=first;j<first+count;j++){
                if(File.Exists(Path.Combine(root,Asset(j))))AssetDatabase.DeleteAsset(Asset(j));
                if(!ok&&Directory.Exists(Dest(output,j)))Directory.Delete(Dest(output,j),true);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            if(Directory.Exists(dir))Directory.Delete(dir,true);
        }
        if(!ok)foreach(var l in lanes){l.bundleBuilt=false;l.bundleSha="";}
        return lanes.ToArray();
    }
    public static void Build(){
        var r=new Receipt();int rc=2;string root=Directory.GetParent(Application.dataPath).FullName;
        string priv=Path.Combine(Directory.GetParent(root).FullName,"wm02-unity-private");
        string output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
        try{
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            File.WriteAllText(Path.Combine(priv,"method-entered"),r.runId+"\n");
            r.packetSha=Sha(Path.Combine(priv,"packet.json"));
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            r.vulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkanOnly);
            var rows=new List<Lane>();
            for(int first=0;first<33;first+=8){
                int n=Math.Min(8,33-first);bool ok;r.batchGroups++;
                var g=Group(root,priv,output,first,n,out ok);
                if(ok){Need(g.Length==n);rows.AddRange(g);}
                else{
                    r.fallbackGroups++;
                    for(int j=first;j<first+n;j++){
                        bool single;var one=Group(root,priv,output,j,1,out single);Need(one.Length==1);rows.Add(one[0]);
                    }
                }
            }
            r.lanes=rows.ToArray();Need(r.lanes.Length==33&&r.lanes.Select(l=>l.ordinal).SequenceEqual(Enumerable.Range(0,33)));
            r.complete=true;rc=0;
        }catch(Exception){}
        File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");EditorApplication.Exit(rc);
    }
}
