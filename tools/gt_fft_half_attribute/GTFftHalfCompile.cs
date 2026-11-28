// Compile-only: never dispatch or load the generated AssetBundles.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class GTFftHalfCompile {
    [Serializable] sealed class Config {
        public string run_id,format,source_sha,meta_sha,control_sha,base_sha,same_export_sha;
        public int expected_enum;
    }
    [Serializable] sealed class Receipt {
        public string status="INCONCLUSIVE",run_id="",format="",phase="",exception_category="";
        public bool vulkan_only,same_export_reference,control_registered,source_identity_verified;
        public int registered_kernels,original_compile_errors,control_compile_errors;
        public string[] bundle_sha256=new string[2];
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static string Sha(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
    static void Save(string root,Receipt r){File.WriteAllText(Path.Combine(root,"half-compile-receipt.json"),JsonUtility.ToJson(r));}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    public static void Run(){
        var r=new Receipt();string root=Path.GetDirectoryName(Application.dataPath);
        try{
            r.phase="environment";r.run_id=Arg("-gtFftRunId");
            var m=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(root,"half-compile-private.json")));
            r.format=m.format;Need(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&m.run_id==r.run_id&&File.ReadAllText(Path.Combine(root,"editor-run-marker")).Trim()==r.run_id);
            Need((m.format=="RGHalf"&&m.expected_enum==7)||(m.format=="ARGBHalf"&&m.expected_enum==2));
            const BuildTarget platform=BuildTarget.StandaloneLinux64;
            Need(EditorUserBuildSettings.activeBuildTarget==platform);
            PlayerSettings.SetUseDefaultGraphicsAPIs(platform,false);PlayerSettings.SetGraphicsAPIs(platform,new[]{GraphicsDeviceType.Vulkan});
            var apis=PlayerSettings.GetGraphicsAPIs(platform);Need(apis.Length==1&&apis[0]==GraphicsDeviceType.Vulkan);r.vulkan_only=true;
            const string original="Assets/Original.compute",control="Assets/HalfCanary.compute",witnessPath="Assets/ReferenceWitness.asset";
            Need(Sha(Path.Combine(root,original))==m.source_sha&&Sha(Path.Combine(root,original+".meta"))==m.meta_sha&&Sha(Path.Combine(root,control))==m.control_sha);
            r.phase="import";Save(root,r);
            foreach(var p in new[]{original,control,witnessPath})AssetDatabase.ImportAsset(p,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var o=AssetDatabase.LoadAssetAtPath<ComputeShader>(original);var c=AssetDatabase.LoadAssetAtPath<ComputeShader>(control);
            var witness=AssetDatabase.LoadAssetAtPath<GTFFTReferenceWitness>(witnessPath);
            r.same_export_reference=o!=null&&witness!=null&&witness.selected!=null&&witness.selected.Length==1&&witness.selected[0]==o&&witness.absent!=null&&witness.absent.Length==1&&witness.absent[0]==null;
            r.phase="compile_diagnostics";Save(root,r);
            if(o!=null)r.original_compile_errors=ShaderUtil.GetComputeShaderMessages(o).Count(x=>x.severity.ToString()=="Error");
            if(c!=null)r.control_compile_errors=ShaderUtil.GetComputeShaderMessages(c).Count(x=>x.severity.ToString()=="Error");
            Need(r.same_export_reference&&c!=null&&r.original_compile_errors==0&&r.control_compile_errors==0);
            r.phase="registrations";Save(root,r);
            for(int i=0;i<20;i++){
                var name="RaftFftSlot"+i.ToString("00");
                Need(o.HasKernel(name)&&o.FindKernel(name)==i);
                o.GetKernelThreadGroupSizes(i,out uint x,out uint y,out uint z);Need(x==(64u<<(i%10/2))&&y==1&&z==1);r.registered_kernels++;
            }
            Need(c.HasKernel("HalfCanary"));c.GetKernelThreadGroupSizes(c.FindKernel("HalfCanary"),out uint cx,out uint cy,out uint cz);
            Need(cx==64&&cy==1&&cz==1);r.control_registered=true;
            r.phase="bundle_build_only";Save(root,r);
            var builds=new[]{
                new AssetBundleBuild{assetBundleName="fft-original",assetNames=new[]{original},addressableNames=new[]{"fft-original"}},
                new AssetBundleBuild{assetBundleName="fft-control",assetNames=new[]{control},addressableNames=new[]{"fft-control"}}
            };
            string folder=Path.Combine(root,"compiled-half");Need(!Directory.Exists(folder));Directory.CreateDirectory(folder);
            var manifest=BuildPipeline.BuildAssetBundles(folder,builds,BuildAssetBundleOptions.UncompressedAssetBundle|BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,platform);
            Need(manifest!=null&&manifest.GetAllAssetBundles().Length==2);
            for(int i=0;i<2;i++){
                string name=builds[i].assetBundleName;Need(manifest.GetAllDependencies(name).Length==0);
                var p=Path.Combine(folder,name);Need(File.Exists(p)&&new FileInfo(p).Length>0&&new FileInfo(p).Length<=64*1024*1024);r.bundle_sha256[i]=Sha(p);
            }
            r.source_identity_verified=Sha(Path.Combine(root,original))==m.source_sha&&Sha(Path.Combine(root,original+".meta"))==m.meta_sha&&Sha(Path.Combine(root,control))==m.control_sha;
            Need(r.source_identity_verified);
            r.phase="complete";r.status="BUILT";
        }catch(Exception ex){r.exception_category=ex.GetType().Name;}
        Save(root,r);EditorApplication.Exit(r.status=="BUILT"?0:2);
    }
}
