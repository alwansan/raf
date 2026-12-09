using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
    public static class PostfxVendorBundle {
        [Serializable] sealed class Row { public string path; public string name; public string sha256; public int[] passes; }
        [Serializable] sealed class Input { public Row[] shaders; public string runId; }
        [Serializable] sealed class Result { public string runId; public string phase; public int imported; public int preErrors; public int postErrors; public int shaderHasError; public bool androidVulkanOnly; public bool bundleBuilt; public long bundleBytes; }
        static void Need(bool v){if(!v)throw new InvalidOperationException("contract");}
        static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
        static string Hash(string p){using(var f=File.OpenRead(p))using(var s=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
        public static void Validate(){
            string project=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(project,"ProbeResults");Directory.CreateDirectory(output);
            string privateDir=Path.Combine(Directory.GetParent(project).FullName,"gt-postfx-vendor-private");
            var result=new Result{phase="entry"};int exit=2;
            try {
                result.runId=Arg("-gtMipRunId");
                Need(File.ReadAllText(Path.Combine(privateDir,"editor-output-private")).Trim()==result.runId);
                Need(Application.unityVersion=="2021.3.45f2");
                var input=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(privateDir,"input.json")));
                Need(input.runId==result.runId&&input.shaders.Length==14&&input.shaders.Select(r=>r.name).Distinct().Count()==14);
                Need(EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                result.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
                Need(result.androidVulkanOnly);
                result.phase="import";AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var shaders=input.shaders.Select(row=>{
                    Need(row.path.StartsWith("Assets/PostFX/")&&Hash(Path.Combine(project,row.path))==row.sha256);
                    var s=AssetDatabase.LoadAssetAtPath<Shader>(row.path);
                    Need(s!=null&&s.name==row.name);result.imported++;
                    return s;
                }).ToArray();
                result.preErrors=shaders.Sum(s=>ShaderUtil.GetShaderMessages(s).Count(m=>m.severity.ToString()=="Error"));
                Need(result.imported==14&&result.preErrors==0);
                result.phase="bundle";
                var bundleDir=Path.Combine(output,"Private");Directory.CreateDirectory(bundleDir);
                var build=new AssetBundleBuild{assetBundleName="postfx-vendor",assetNames=input.shaders.Select(r=>r.path).ToArray()};
                var manifest=BuildPipeline.BuildAssetBundles(bundleDir,new[]{build},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
                var bundle=Path.Combine(bundleDir,"postfx-vendor");
                result.bundleBuilt=manifest!=null&&File.Exists(bundle);
                if(result.bundleBuilt)result.bundleBytes=new FileInfo(bundle).Length;
                result.phase="post";
                result.postErrors=shaders.Sum(s=>ShaderUtil.GetShaderMessages(s).Count(m=>m.severity.ToString()=="Error"));
                result.shaderHasError=shaders.Count(s=>ShaderUtil.ShaderHasError(s));
                Need(result.bundleBuilt&&result.bundleBytes>0&&result.postErrors==0&&result.shaderHasError==0);
                Need(input.shaders.All(row=>Hash(Path.Combine(project,row.path))==row.sha256));
                result.phase="complete";exit=0;
            } catch(Exception e){Debug.Log("GT_POSTFX_VENDOR_EDITOR_INCONCLUSIVE="+e.GetType().Name);}
            finally {File.WriteAllText(Path.Combine(output,"editor.json"),JsonUtility.ToJson(result));EditorApplication.Exit(exit);}
        }
    }
}
