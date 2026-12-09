using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
    // Hybrid-only private lifecycle snapshots; retain the A/B acceptance expression.
    public static class VolumetricHybridDiagnosis {
        static readonly string[] Categories = {
            "couldn't open include file", "failed to open source file", "redefinition",
            "undeclared identifier", "no matching", "shader error", "compilation failed",
            "failed to build assetbundle", "building assetbundle failed", "not supported",
            "internal error", "out of memory", "failed to write", "packoffset",
            "invalid semantic", "entry point", "other"
        };
        [Serializable] private sealed class Result {
            public string runId, arm, unityVersion;
            public string phase = "not_started";
            public bool guardVerified, androidVulkanOnly, assetsRemoved, sourceUnchanged;
            public int passCount, compilerErrors = -1, initialCompilerErrors = -1;
            public bool buildCalled, buildReturned, manifestPresent, bundleExists, shaderErrorChecked, shaderHasError;
            public long bundleBytes;
            public bool bundleBuilt, gamePlayerBuilt;
            public string sourceSha256 = "", bundleSha256 = "", exceptionCategory = "";
            public int[] errorCounts = new int[Categories.Length];
        }
        static string Arg(string name) {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, name);
            if (i < 0 || i+1 >= args.Length) throw new InvalidOperationException();
            return args[i+1];
        }
        static string Sha(string p) {
            using(var s=SHA256.Create()) using(var f=File.OpenRead(p))
                return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();
        }
        static string ExceptionCategory(Exception ex) {
            if (ex is IOException) return "io";
            if (ex is InvalidOperationException) return "invalid_operation";
            if (ex is ArgumentException) return "argument";
            if (ex is UnityEditor.Build.BuildFailedException) return "build_failed";
            return "other";
        }
        public static void Validate() {
            var r = new Result { unityVersion = Application.unityVersion };
            var gate = new object();
            string root = Directory.GetParent(Application.dataPath).FullName;
            string scratch = Path.Combine(Directory.GetParent(root).FullName,"gt-volumetric-unity-private");
            string path = "Assets/GTOrdinalDiagnosis.shader", mat = "Assets/GTOrdinalDiagnosis.mat";
            string file = Path.Combine(Application.dataPath,"GTOrdinalDiagnosis.shader");
            string input = Path.Combine(scratch,"input-private.shader");
            string outdir = Path.Combine(scratch,"bundle"), bundle = Path.Combine(outdir,"gtprobe");
            Shader shader = null;
            bool subscribed = false;
            Application.LogCallback logger = (message,stack,type) => {
                if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
                int n = Array.FindIndex(Categories, 0, Categories.Length-1,
                    x => message.IndexOf(x,StringComparison.OrdinalIgnoreCase)>=0);
                if(n<0)n=Categories.Length-1;
                lock(gate) { if(r.errorCounts[n]<1000000)r.errorCounts[n]++; }
            };
            // Snapshot files are outside Assets and are scrubbed before publication.
            Action<string> snapshot = stage => {
                string dir=Path.Combine(scratch,"byte-snapshots",stage);
                if(Directory.Exists(dir))throw new InvalidOperationException();
                Directory.CreateDirectory(dir);
                foreach(var pair in new[]{new[]{input,"input.bytes"},new[]{file,"asset.bytes"}}) {
                    if(File.Exists(pair[0])) {
                        if(new FileInfo(pair[0]).Length>4L*1024*1024)throw new InvalidOperationException();
                        File.Copy(pair[0],Path.Combine(dir,pair[1]),false);
                    }
                }
                File.WriteAllText(Path.Combine(dir,"complete"),"complete");
            };
            int exit = 2;
            try {
                r.runId=Arg("-gtVolumetricRunId");r.arm=Arg("-gtVolumetricArm");
                r.guardVerified=File.ReadAllText(Path.Combine(scratch,"editor-output-private")).Trim()==r.runId;
                if(!r.guardVerified || r.arm!="hybrid" || r.unityVersion!="2021.3.45f2" ||
                    EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android) throw new InvalidOperationException();
                if(Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length!=0)throw new InvalidOperationException();
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
                if(!r.androidVulkanOnly)throw new InvalidOperationException();
                r.phase="source";r.sourceSha256=Sha(input);File.Copy(input,file,false);snapshot("01-copy");
                r.phase="import";
                Debug.Log("GT_DIAG_PRIVATE_ARM_BEGIN");
                Application.logMessageReceivedThreaded+=logger;subscribed=true;
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);snapshot("02-import");
                shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
                if(shader==null)throw new InvalidOperationException();
                r.passCount=shader.passCount;
                r.initialCompilerErrors=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");snapshot("03-load");
                if(r.passCount==13 && r.initialCompilerErrors==0) {
                    r.phase="bundle";
                    AssetDatabase.CreateAsset(new Material(shader),mat);AssetDatabase.SaveAssets();snapshot("04-save");
                    Directory.CreateDirectory(outdir);
                    r.buildCalled=true;
                    var manifest=BuildPipeline.BuildAssetBundles(outdir,new[]{new AssetBundleBuild {
                        assetBundleName="gtprobe",assetNames=new[]{path,mat}}},
                        BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
                    r.buildReturned=true;r.manifestPresent=manifest!=null;snapshot("05-build-return");
                }
            } catch(Exception ex) { r.exceptionCategory=ExceptionCategory(ex); }
            finally {
                try {
                    if(shader!=null) {
                        r.compilerErrors=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");
                        r.shaderHasError=ShaderUtil.ShaderHasError(shader);r.shaderErrorChecked=true;
                    }
                    r.bundleExists=File.Exists(bundle);r.bundleBytes=r.bundleExists?new FileInfo(bundle).Length:0;
                    snapshot("06-final");r.sourceUnchanged=File.Exists(file)&&Sha(file)==r.sourceSha256&&Sha(input)==r.sourceSha256;
                    r.bundleBuilt=r.buildReturned&&r.manifestPresent&&r.bundleExists&&r.bundleBytes>0&&
                        r.shaderErrorChecked&&!r.shaderHasError&&r.compilerErrors==0&&r.sourceUnchanged&&r.passCount==13;
                    if(r.bundleBuilt){r.bundleSha256=Sha(bundle);r.phase="complete";}
                } catch(Exception ex) { if(r.exceptionCategory=="")r.exceptionCategory=ExceptionCategory(ex);r.bundleBuilt=false; }
                if(subscribed)Application.logMessageReceivedThreaded-=logger;
                Debug.Log("GT_DIAG_PRIVATE_ARM_END");
                try {
                    AssetDatabase.DeleteAsset(mat);AssetDatabase.DeleteAsset(path);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                    r.assetsRemoved=Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length==0&&
                        Directory.GetFiles(Application.dataPath,"*.mat",SearchOption.AllDirectories).Length==0;
                } catch(Exception ex) { if(r.exceptionCategory=="")r.exceptionCategory=ExceptionCategory(ex); }
                exit=r.guardVerified&&r.androidVulkanOnly&&r.assetsRemoved&&r.bundleBuilt?0:1;
            }
            File.WriteAllText(Path.Combine(scratch,"diagnostic-private.json"),JsonUtility.ToJson(r,true));
            EditorApplication.Exit(exit);
        }
    }
}
