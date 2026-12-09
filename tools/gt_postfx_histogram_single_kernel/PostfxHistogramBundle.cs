using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
    public static class PostfxHistogramBundle {
        const string PathName="Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute";
        const string ResourceName="Shaders/EyeHistogram";
        const string AuthoredGuid="c11bc1c08ec04970a70c2fa2f9e99e41";
        [Serializable] sealed class Input {public string runId,computeSha256,metaSha256;}
        [Serializable] sealed class Result {public string runId,phase;public int preErrors,postErrors,kernelsBefore,kernelsAfter;public bool resourceBefore,resourceAfter,androidVulkanOnly,bundleBuilt,authoredIdentityBefore,authoredIdentityAfter;public long bundleBytes;}
        static void Need(bool v){if(!v)throw new InvalidOperationException("contract");}
        static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
        static string Hash(string p){using(var f=File.OpenRead(p))using(var s=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
        static int CheckKernels(ComputeShader s){
            Need(s!=null&&s.HasKernel("KEyeHistogram")&&!s.HasKernel("KEyeHistogramClear"));
            int a=s.FindKernel("KEyeHistogram");Need(a==0);
            s.GetKernelThreadGroupSizes(a,out uint x,out uint y,out uint z);Need(x==16&&y==16&&z==1);return 1;
        }
        static bool Identity(ComputeShader s,string project,Input input){
            return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out string guid,out long id)
                && guid==AuthoredGuid && id==7200000 && AssetDatabase.GUIDToAssetPath(guid)==PathName
                && Hash(Path.Combine(project,PathName+".meta"))==input.metaSha256;
        }
        static int Errors(ComputeShader s){return ShaderUtil.GetComputeShaderMessages(s).Count(m=>m.severity.ToString()=="Error");}
        public static void Validate(){
            string project=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(project,"ProbeResults");Directory.CreateDirectory(output);
            string priv=Path.Combine(Directory.GetParent(project).FullName,"gt-postfx-histogram-private");
            var r=new Result{phase="entry"};int exit=2;
            try{
                r.runId=Arg("-gtMipRunId");
                Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==r.runId&&Application.unityVersion=="2021.3.45f2");
                var input=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(priv,"input.json")));
                Need(input.runId==r.runId&&Hash(Path.Combine(project,PathName))==input.computeSha256);
                Need(EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.androidVulkanOnly);
                r.phase="import";AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var s=AssetDatabase.LoadAssetAtPath<ComputeShader>(PathName);Need(s!=null&&s.name=="EyeHistogram");
                r.preErrors=Errors(s);Need(r.preErrors==0);
                r.resourceBefore=Resources.Load<ComputeShader>(ResourceName)==s;Need(r.resourceBefore);
                r.kernelsBefore=CheckKernels(s);r.authoredIdentityBefore=Identity(s,project,input);Need(r.authoredIdentityBefore);
                r.phase="bundle";string bundleDir=Path.Combine(output,"Private");Directory.CreateDirectory(bundleDir);
                var build=new AssetBundleBuild{assetBundleName="histogram",assetNames=new[]{PathName}};
                var manifest=BuildPipeline.BuildAssetBundles(bundleDir,new[]{build},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
                var bundle=Path.Combine(bundleDir,"histogram");r.bundleBuilt=manifest!=null&&File.Exists(bundle);
                if(r.bundleBuilt)r.bundleBytes=new FileInfo(bundle).Length;
                Need(r.bundleBuilt&&r.bundleBytes>0);
                r.phase="post";s=AssetDatabase.LoadAssetAtPath<ComputeShader>(PathName);
                Need(s!=null&&s.name=="EyeHistogram"&&Hash(Path.Combine(project,PathName))==input.computeSha256);
                r.postErrors=Errors(s);Need(r.postErrors==0);r.kernelsAfter=CheckKernels(s);
                r.authoredIdentityAfter=Identity(s,project,input);Need(r.authoredIdentityAfter);
                r.resourceAfter=Resources.Load<ComputeShader>(ResourceName)==s;Need(r.resourceAfter);
                r.phase="complete";exit=0;
            }catch(Exception e){Debug.Log("GT_POSTFX_HISTOGRAM_EDITOR_INCONCLUSIVE="+e.GetType().Name);}
            finally{File.WriteAllText(Path.Combine(output,"editor.json"),JsonUtility.ToJson(r));EditorApplication.Exit(exit);}
        }
    }
}
