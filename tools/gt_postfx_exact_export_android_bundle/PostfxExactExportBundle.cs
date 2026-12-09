using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
    public static class PostfxExactExportBundle {
        [Serializable] sealed class Row { public string path; public string name; public string sha256; public int[] passes; public string guid; public long localId; public string metaSha256; }
        [Serializable] sealed class PayloadFile { public string path; public string sha256; }
        [Serializable] sealed class Input { public Row[] shaders; public PayloadFile[] files; public string runId; public string editorSha256; }
        [Serializable] sealed class Result { public string runId; public string phase; public int imported; public int preErrors; public int postErrors; public int shaderHasError; public bool androidVulkanOnly; public bool bundleBuilt; public long bundleBytes; public int exactGuidsBefore; public int exactGuidsAfter; public int findMatchesBefore; public int findMatchesAfter; }
        static void Need(bool v){if(!v)throw new InvalidOperationException("contract");}
        static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
        static string Hash(string p){using(var f=File.OpenRead(p))using(var s=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
        static string LocalPath(string root,string relative){
            Need(relative.StartsWith("Assets/",StringComparison.Ordinal)&&!relative.Contains("\\")&&!relative.Contains("\r")&&!relative.Contains("\n")&&relative.Split('/').All(s=>s!=""&&s!="."&&s!=".."));
            var full=Path.GetFullPath(Path.Combine(root,relative));
            Need(full.StartsWith(Path.GetFullPath(root)+Path.DirectorySeparatorChar,StringComparison.Ordinal));return full;
        }
        static bool Identity(string project,Row r,Shader s){
            return s!=null&&s.name==r.name&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out string guid,out long local)&&guid==r.guid&&local==r.localId&&local==4800000&&AssetDatabase.GUIDToAssetPath(guid)==r.path&&Hash(LocalPath(project,r.path+".meta"))==r.metaSha256;
        }
        public static void Validate(){
            string project=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(project,"ProbeResults");Directory.CreateDirectory(output);
            string privateDir=Path.Combine(Directory.GetParent(project).FullName,"gt-postfx-exact-private");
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
                result.phase="stage";
                Need(input.files.Length==43&&input.files.Select(f=>f.path.ToLowerInvariant()).Distinct().Count()==43&&input.shaders.Select(r=>r.guid).Distinct().Count()==14);
                Need(Hash(LocalPath(project,"Assets/Editor/PostfxExactExportBundle.cs"))==input.editorSha256);
                string payload=Path.Combine(privateDir,"payload");
                AssetDatabase.StartAssetEditing();
                try {
                    foreach(var f in input.files){
                        string src=LocalPath(payload,f.path),dst=LocalPath(project,f.path);
                        Need(File.Exists(src)&&Hash(src)==f.sha256&&!File.Exists(dst));
                        Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(src,dst,false);
                        Need(Hash(dst)==f.sha256);
                    }
                } finally {AssetDatabase.StopAssetEditing();}
                result.phase="import";AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var shaders=input.shaders.Select(row=>{
                    Need(Hash(LocalPath(project,row.path))==row.sha256);
                    var s=AssetDatabase.LoadAssetAtPath<Shader>(row.path);
                    Need(Identity(project,row,s));result.imported++;result.exactGuidsBefore++;
                    return s;
                }).ToArray();
                result.findMatchesBefore=input.shaders.Count(row=>Shader.Find(row.name)==AssetDatabase.LoadAssetAtPath<Shader>(row.path));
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
                foreach(var row in input.shaders){Need(Identity(project,row,AssetDatabase.LoadAssetAtPath<Shader>(row.path)));result.exactGuidsAfter++;}
                result.findMatchesAfter=input.shaders.Count(row=>Shader.Find(row.name)==AssetDatabase.LoadAssetAtPath<Shader>(row.path));
                Need(input.files.All(f=>Hash(LocalPath(project,f.path))==f.sha256));
                result.phase="complete";exit=0;
            } catch(Exception e){Debug.Log("GT_POSTFX_EXACT_EXPORT_EDITOR_INCONCLUSIVE="+e.GetType().Name);}
            finally {File.WriteAllText(Path.Combine(output,"editor.json"),JsonUtility.ToJson(result));EditorApplication.Exit(exit);}
        }
    }
}
