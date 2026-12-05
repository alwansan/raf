// Private seven-pass source-pair compile diagnostic. Only fixed categories
// and aggregate metadata enter the receipt. Never emit raw compiler messages.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class Wm01MultiSampleDiagnostics {
    [Serializable] public class ErrorRow { public string categories=""; public int line,count; }
    [Serializable] public class Lane {
        public int ordinal,propertyCount,errors;
        public string sourceSha="",assetSha="",bundleSha="";
        public bool imported,shaderError,bundleBuilt,errorsTruncated;
        public ErrorRow[] errorRows=new ErrorRow[0];
    }
    [Serializable] public class Receipt {
        public string runId="",candidateSha="",packetSha="",bundleSha="",fullAssetSha="",phase="start";
        public bool imported,shaderError=true,vulkanOnly,success,errorsTruncated;
        public int propertyCount,errors;
        public ErrorRow[] errorRows=new ErrorRow[0];
        public Lane[] lanes=new Lane[0];
        public Lane[] oneStageLanes=new Lane[0];
        public Lane[] calibrationLanes=new Lane[0];
        public Lane[] sharedSamplerLanes=new Lane[0];
        public Lane[] materialRouteLanes=new Lane[0];
        public int materialBatchGroups,materialBatchFallbackGroups;
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("SampleDiagnosticGate");}
    static string Sha(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));}
    static readonly string[] Categories={"undeclared identifier","redefinition","already defined","no matching","cannot convert","cannot map","invalid semantic","duplicate","unsupported","unexpected token","syntax error","unrecognized","out of bounds","overlapping","failed to compile","packoffset","constant buffer","cbuffer","overlap","not supported","not allowed","invalid","expected","missing","unimplemented","conflict","sampler","resource","register","binding","spirv","vk::location","internal error"};
    static string Classify(string message){
        var found=Categories.Where(x=>message.IndexOf(x,StringComparison.OrdinalIgnoreCase)>=0)
            .Select(x=>x.Replace(" ","_").Replace("vk::location","vk_location")).ToArray();
        return found.Length==0?"other":String.Join(",",found);
    }
    static void Diagnose(Shader shader,Lane l){
        if(shader==null)return;
        var errors=ShaderUtil.GetShaderMessages(shader).Where(m=>m.severity.ToString()=="Error").ToArray();
        l.errors=errors.Length;l.shaderError=ShaderUtil.ShaderHasError(shader)||l.errors>0;
        var rows=errors.GroupBy(m=>new{category=Classify(m.message),line=m.line})
            .OrderByDescending(g=>g.Count()).ThenBy(g=>g.Key.line).ThenBy(g=>g.Key.category)
            .Select(g=>new ErrorRow{categories=g.Key.category,line=g.Key.line,count=g.Count()}).ToArray();
        l.errorsTruncated=rows.Length>256;l.errorRows=rows.Take(256).ToArray();
    }
    [Serializable] public class PrivateMessage { public string message="",details=""; public int line; }
    [Serializable] public class PrivateMessages { public int count; public bool truncated; public PrivateMessage[] messages; }
    static void WritePrivateMessages(Shader shader,Lane l,string priv){
        var errors=shader==null?new PrivateMessage[0]:ShaderUtil.GetShaderMessages(shader)
            .Where(m=>m.severity.ToString()=="Error").Select(m=>{
                // Compiler API differs between editor versions. Read the
                // optional details field/property privately when present.
                object boxed=m;var t=boxed.GetType();
                var f=t.GetField("messageDetails");var p=t.GetProperty("messageDetails");
                string detail=f!=null?Convert.ToString(f.GetValue(boxed)):p!=null?Convert.ToString(p.GetValue(boxed,null)):"";
                return new PrivateMessage{message=m.message??"",details=detail??"",line=m.line};
            }).ToArray();
        var selected=errors.Take(64).Select(x=>new PrivateMessage{line=x.line,
            message=x.message.Substring(0,Math.Min(16384,x.message.Length)),
            details=x.details.Substring(0,Math.Min(16384,x.details.Length))}).ToArray();
        var receipt=new PrivateMessages{count=errors.Length,truncated=errors.Length>64||errors.Any(x=>x.message.Length>16384||x.details.Length>16384),messages=selected};
        File.WriteAllText(Path.Combine(priv,"compiler-details-"+l.ordinal+".json"),JsonUtility.ToJson(receipt));
    }
    static Lane Compile(string root,string source,string asset,string dir,string bundle,int ordinal,string priv){
        var l=new Lane{ordinal=ordinal};Shader shader=null;
        try {
            l.sourceSha=Sha(source);string absolute=Path.Combine(root,asset);Need(!File.Exists(absolute));
            File.Copy(source,absolute);l.assetSha=Sha(absolute);Need(l.assetSha==l.sourceSha);
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);l.imported=shader!=null;Need(l.imported);
            l.propertyCount=shader.GetPropertyCount();Diagnose(shader,l);
            Need(l.propertyCount==27&&!l.shaderError);
            Directory.CreateDirectory(dir);
            var b=new AssetBundleBuild{assetBundleName=bundle,assetNames=new[]{asset},addressableNames=new[]{"layout-probe"}};
            var m=BuildPipeline.BuildAssetBundles(dir,new[]{b},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
            Diagnose(shader,l);
            Need(m!=null&&!l.shaderError&&Sha(absolute)==l.sourceSha);
            l.bundleSha=Sha(Path.Combine(dir,bundle));l.bundleBuilt=true;
        } catch(Exception) {
            // Unity may throw from BuildAssetBundles. Capture diagnostics
            // even in that case, before deleting the imported shader.
            Diagnose(shader,l);
        }
        WritePrivateMessages(shader,l,priv);
        return l;
    }
    static string RouteAsset(int ordinal){return "Assets/Wm01MaterialRoute"+ordinal+".shader";}
    static string RouteBundle(int ordinal){return "wm01-material-route-"+ordinal;}
    static string RouteDir(string output,int ordinal){return Path.Combine(output,"MaterialRoute",ordinal.ToString());}
    static void RemoveRouteAsset(string root,int ordinal){
        string asset=RouteAsset(ordinal),absolute=Path.Combine(root,asset);
        if(AssetDatabase.LoadAssetAtPath<Shader>(asset)!=null)Need(AssetDatabase.DeleteAsset(asset));
        else {if(File.Exists(absolute))File.Delete(absolute);if(File.Exists(absolute+".meta"))File.Delete(absolute+".meta");}
    }
    static Lane[] CompileRouteBatch(string root,string priv,string output,int first,int count,out bool fallback){
        Need(count>0&&count<=12&&first>=15&&first+count<=230);
        var lanes=new List<Lane>();var shaders=new List<Shader>();var builds=new List<AssetBundleBuild>();
        string dir=Path.Combine(output,"MaterialBatch",first.ToString());
        bool success=false;
        try{
            for(int i=first;i<first+count;i++){
                string source=Path.Combine(priv,"material-route-"+i+".shader"),asset=RouteAsset(i),absolute=Path.Combine(root,asset);
                var l=new Lane{ordinal=i,sourceSha=Sha(source)};lanes.Add(l);
                Need(!File.Exists(absolute));File.Copy(source,absolute);l.assetSha=Sha(absolute);Need(l.assetSha==l.sourceSha);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var l in lanes){
                string asset=RouteAsset(l.ordinal);
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);shaders.Add(shader);l.imported=shader!=null;Need(l.imported);
                l.propertyCount=shader.GetPropertyCount();Diagnose(shader,l);Need(l.propertyCount==27&&!l.shaderError);
                builds.Add(new AssetBundleBuild{assetBundleName=RouteBundle(l.ordinal),assetNames=new[]{asset},addressableNames=new[]{"layout-probe"}});
            }
            Directory.CreateDirectory(dir);
            var manifest=BuildPipeline.BuildAssetBundles(dir,builds.ToArray(),BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
            Need(manifest!=null);
            for(int j=0;j<lanes.Count;j++){
                var l=lanes[j];var shader=shaders[j];string absolute=Path.Combine(root,RouteAsset(l.ordinal));
                Diagnose(shader,l);Need(!l.shaderError&&Sha(absolute)==l.sourceSha);
                var name=RouteBundle(l.ordinal);string dest=RouteDir(output,l.ordinal);
                Directory.CreateDirectory(dest);File.Copy(Path.Combine(dir,name),Path.Combine(dest,name));
                l.bundleSha=Sha(Path.Combine(dest,name));l.bundleBuilt=true;WritePrivateMessages(shader,l,priv);
            }
            success=true;
        }catch(Exception){}
        finally{
            for(int i=first;i<first+count;i++)RemoveRouteAsset(root,i);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            if(Directory.Exists(dir))Directory.Delete(dir,true);
        }
        fallback=!success;
        if(success)return lanes.ToArray();
        // Retry only the affected bounded group individually. No result from
        // a failed batch is treated as a successful lane.
        lanes.Clear();
        for(int i=first;i<first+count;i++){
            string dest=RouteDir(output,i);if(Directory.Exists(dest))Directory.Delete(dest,true);
            var l=Compile(root,Path.Combine(priv,"material-route-"+i+".shader"),RouteAsset(i),dest,RouteBundle(i),i,priv);
            lanes.Add(l);RemoveRouteAsset(root,i);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
        return lanes.ToArray();
    }
    public static void Build(){
        var r=new Receipt();int rc=2;
        var root=Directory.GetParent(Application.dataPath).FullName;
        var priv=Path.Combine(Directory.GetParent(root).FullName,"wm01-multi-layout-private");
        var output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);
        try {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            var source=Path.Combine(priv,"candidate.shader");r.candidateSha=Sha(source);r.packetSha=Sha(Path.Combine(priv,"packet.json"));
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            r.vulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkanOnly);
            const string asset="Assets/Wm01LayoutProbe.shader";r.phase="bundle";
            var full=Compile(root,source,asset,Path.Combine(output,"Private"),"wm01-multi-layout",-1,priv);
            r.fullAssetSha=full.assetSha;r.imported=full.imported;r.propertyCount=full.propertyCount;r.shaderError=full.shaderError;r.errors=full.errors;r.errorRows=full.errorRows;r.errorsTruncated=full.errorsTruncated;r.bundleSha=full.bundleSha;r.success=full.bundleBuilt;
            if(r.success){
                var calibration=new List<Lane>();
                for(int iCal=0;iCal<2;iCal++){
                    int ordinal=11+iCal;string calAsset="Assets/Wm01Calibration"+ordinal+".shader";
                    var l=Compile(root,Path.Combine(priv,"calibration-"+ordinal+".shader"),calAsset,Path.Combine(output,"Calibration",ordinal.ToString()),"wm01-calibration-"+ordinal,ordinal,priv);
                    calibration.Add(l);Need(AssetDatabase.DeleteAsset(calAsset));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.calibrationLanes=calibration.ToArray();
                var shared=new List<Lane>();
                for(int ordinal=13;ordinal<=14;ordinal++){
                    string controlAsset="Assets/Wm01SharedSampler"+ordinal+".shader";
                    var l=Compile(root,Path.Combine(priv,"shared-"+ordinal+".shader"),controlAsset,Path.Combine(output,"SharedSampler",ordinal.ToString()),"wm01-shared-"+ordinal,ordinal,priv);
                    shared.Add(l);Need(AssetDatabase.DeleteAsset(controlAsset));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.sharedSamplerLanes=shared.ToArray();
                var routes=new List<Lane>();
                for(int first=15;first<230;first+=12){
                    bool fallback;routes.AddRange(CompileRouteBatch(root,priv,output,first,Math.Min(12,230-first),out fallback));
                    r.materialBatchGroups++;if(fallback)r.materialBatchFallbackGroups++;
                }
                Need(routes.Count==215&&r.materialBatchGroups==18);
                r.materialRouteLanes=routes.ToArray();r.phase="complete";rc=0;
            }
            else {
                Need(r.imported&&r.propertyCount==27&&r.shaderError&&r.errors>0);
                Need(AssetDatabase.DeleteAsset(asset));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var lanes=new List<Lane>();r.phase="isolation";
                for(int pass=0;pass<7;pass++){
                    string laneAsset="Assets/Wm01Isolation"+pass+".shader";
                    var l=Compile(root,Path.Combine(priv,"lane-"+pass+".shader"),laneAsset,Path.Combine(output,"Isolation",pass.ToString()),"wm01-isolation-"+pass,pass,priv);
                    lanes.Add(l);
                    Need(AssetDatabase.DeleteAsset(laneAsset));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                }
                r.lanes=lanes.ToArray();
                // Nonzero remains accurate for full sample compiler rejection.
                r.phase="isolation-complete";
            }
        } catch(Exception) {}
        File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");EditorApplication.Exit(rc);
    }
}
