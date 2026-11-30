// Private shader-only bundles. No BuildPlayer or original resource upload.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Fire34CompiledBundle {
    [Serializable] sealed class Arm {public string name,sha;}
    [Serializable] sealed class Packet {public string runId,shaderName,keyword;public bool active;public Arm[] arms,calibrations;}
    [Serializable] sealed class Row {public string name,sourceSha,bundleSha;public int errors,registered;public bool built;}
    [Serializable] sealed class Result {public string runId,unityVersion;public bool standaloneVulkanOnly,editorVulkan,completed;public List<Row> arms=new List<Row>(),calibrations=new List<Row>();}
    static string Sha(string p){using(var s=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
    static void Need(bool b){if(!b)throw new InvalidOperationException("Fire34CompilerPrivateContract");}
    static void Calibrate(string root,string priv,Packet p,Result r){
        Need(p.calibrations!=null&&p.calibrations.Select(x=>x.name).SequenceEqual(new[]{"calibration_a","calibration_b"}));
        const string asset="Assets/GTAuthoredBindingCalibration.shader";string dst=Path.Combine(root,asset);
        Need(!File.Exists(dst)&&!File.Exists(dst+".meta"));
        try{
            foreach(var arm in p.calibrations){
                var row=new Row{name=arm.name};r.calibrations.Add(row);
                string src=Path.Combine(priv,arm.name+".shader");Need(Sha(src)==arm.sha);
                File.Copy(src,dst,true);row.sourceSha=Sha(dst);Need(row.sourceSha==arm.sha);
                AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);
                Need(shader!=null&&shader.name=="Hidden/GTStageProbe/"+arm.name&&shader.isSupported&&shader.passCount==1);
                string dir=Path.Combine(priv,"bundles",arm.name);Directory.CreateDirectory(dir);
                var built=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="probe",assetNames=new[]{asset}}},
                    BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.StandaloneLinux64);
                string file=Path.Combine(dir,"probe");
                row.errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
                Need(built!=null&&built.GetAllAssetBundles().SequenceEqual(new[]{"probe"})&&File.Exists(file)&&new FileInfo(file).Length>0
                     &&new FileInfo(file).Length<=16*1024*1024&&row.errors==0&&!ShaderUtil.ShaderHasError(shader)&&Sha(dst)==arm.sha);
                row.bundleSha=Sha(file);row.built=true;
            }
        } finally {AssetDatabase.DeleteAsset(asset);Need(!File.Exists(dst)&&!File.Exists(dst+".meta"));}
    }
    public static void Run(){
        string root=Directory.GetParent(Application.dataPath).FullName;
        string priv=Path.Combine(Directory.GetParent(root).FullName,"gt-fire34-unity-private");
        const string asset="Assets/Fire34Private.shader",svc="Assets/Fire34Private.shadervariants";
        string dst=Path.Combine(root,asset);
        var r=new Result();int exit=2;bool prior=ShaderUtil.allowAsyncCompilation;
        ShaderVariantCollection collection=null;
        try{
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtFireRunId");
            Need(i>=0&&i+1<args.Length);r.runId=args[i+1];
            Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId);
            var p=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(priv,"bundle-packet.json")));
            string[] names={"fixed_corrected","fixed_reemit","fixed_restored","fixed_source","fixed_interstage"};
            Need(p!=null&&p.runId==r.runId&&p.arms.Select(x=>x.name).SequenceEqual(names));
            r.unityVersion=Application.unityVersion;r.editorVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.unityVersion=="2021.3.45f2"&&r.editorVulkan&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64);
            ShaderUtil.allowAsyncCompilation=false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64,new[]{GraphicsDeviceType.Vulkan});
            r.standaloneVulkanOnly=!PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64)&&PlayerSettings.GetGraphicsAPIs(BuildTarget.StandaloneLinux64).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
            Need(r.standaloneVulkanOnly&&!File.Exists(dst)&&!File.Exists(dst+".meta"));
            Calibrate(root,priv,p,r);
            foreach(var arm in p.arms){
                var row=new Row{name=arm.name};r.arms.Add(row);
                string src=Path.Combine(priv,arm.name+".shader");
                Need(Sha(src)==arm.sha);File.Copy(src,dst,true);row.sourceSha=Sha(dst);Need(row.sourceSha==arm.sha);
                AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);
                Need(shader!=null&&shader.name==p.shaderName&&shader.isSupported&&shader.passCount==1&&shader.keywordSpace.FindKeyword(p.keyword).isValid);
                if(collection==null){collection=new ShaderVariantCollection();AssetDatabase.CreateAsset(collection,svc);}
                collection.Clear();
                foreach(var keys in new[]{new string[0],new[]{p.keyword}}){
                    var v=new ShaderVariantCollection.ShaderVariant(shader,PassType.Normal,keys);
                    Need(collection.Add(v)&&collection.Contains(v));row.registered++;
                }
                Need(collection.variantCount==2);EditorUtility.SetDirty(collection);AssetDatabase.SaveAssets();
                string dir=Path.Combine(priv,"bundles",arm.name);Directory.CreateDirectory(dir);
                var built=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="probe",assetNames=new[]{asset,svc}}},
                    BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.StandaloneLinux64);
                string file=Path.Combine(dir,"probe");
                row.errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
                Need(built!=null&&built.GetAllAssetBundles().SequenceEqual(new[]{"probe"})&&File.Exists(file)&&new FileInfo(file).Length<=16*1024*1024
                     &&new FileInfo(file).Length>0&&row.errors==0&&!ShaderUtil.ShaderHasError(shader)&&Sha(dst)==arm.sha);
                row.bundleSha=Sha(file);row.built=true;
            }
            r.completed=true;exit=0;
        }catch(Exception){exit=2;}
        finally{
            ShaderUtil.allowAsyncCompilation=prior;
            try{AssetDatabase.DeleteAsset(svc);AssetDatabase.DeleteAsset(asset);Need(!File.Exists(dst)&&!File.Exists(dst+".meta"));}
            catch(Exception){r.completed=false;exit=2;}
            File.WriteAllText(Path.Combine(priv,"bundle-result.json"),JsonUtility.ToJson(r,true));EditorApplication.Exit(exit);
        }
    }
}
