using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
    // Keep the private editor wrapper's exact entrypoint, but only import; never build a bundle or player.
    public static class VolumetricHybridDiagnosis {
        [Serializable] private sealed class Result {
            public string runId, unityVersion, arm, phase = "not_started", exceptionCategory = "";
            public bool guardVerified, androidVulkanOnly, assetsRemoved, bundleBuilt, gamePlayerBuilt;
            public int[] passCounts = {-1,-1};
            public int[] compilerErrors = {-1,-1};
        }
        static string Arg(string name) {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);
            if(i<0||i+1>=args.Length)throw new InvalidOperationException();
            return args[i+1];
        }
        static void Snapshot(string scratch,string stage,string input,string asset) {
            string d=Path.Combine(scratch,"byte-snapshots",stage);
            if(Directory.Exists(d))throw new InvalidOperationException();
            Directory.CreateDirectory(d);
            foreach(var pair in new[]{new[]{input,"input.bytes"},new[]{asset,"asset.bytes"}}) {
                if(File.Exists(pair[0])) {
                    if(new FileInfo(pair[0]).Length>4L*1024*1024)throw new InvalidOperationException();
                    File.Copy(pair[0],Path.Combine(d,pair[1]),false);
                }
            }
            File.WriteAllText(Path.Combine(d,"complete"),"complete");
        }
        public static void Validate() {
            var r=new Result {unityVersion=Application.unityVersion};
            string root=Directory.GetParent(Application.dataPath).FullName;
            string scratch=Path.Combine(Directory.GetParent(root).FullName,"gt-volumetric-unity-private");
            const string path="Assets/GTOrdinalDiagnosis.shader";
            string file=Path.Combine(Application.dataPath,"GTOrdinalDiagnosis.shader");
            string input=Path.Combine(scratch,"input-private.shader");
            try {
                r.runId=Arg("-gtVolumetricRunId");r.arm=Arg("-gtVolumetricArm");
                r.guardVerified=File.ReadAllText(Path.Combine(scratch,"editor-output-private")).Trim()==r.runId;
                if(!r.guardVerified||r.arm!="vendor"||r.unityVersion!="2021.3.45f2"||
                   EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android||
                   Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length!=0)
                    throw new InvalidOperationException();
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
                if(!r.androidVulkanOnly)throw new InvalidOperationException();
                r.phase="copy";File.Copy(input,file,false);Snapshot(scratch,"01-copy",input,file);
                Debug.Log("GT_DIAG_PRIVATE_ARM_BEGIN");
                for(int i=0;i<2;i++) {
                    r.phase=i==0?"import":"reimport";
                    AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
                    Snapshot(scratch,i==0?"02-import":"03-reimport",input,file);
                    var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
                    if(shader==null)throw new InvalidOperationException();
                    r.passCounts[i]=shader.passCount;
                    r.compilerErrors[i]=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");
                }
                r.phase="complete";
            } catch(Exception ex) {
                r.exceptionCategory=ex is IOException?"io":ex is InvalidOperationException?"invalid_operation":"other";
            } finally {
                Debug.Log("GT_DIAG_PRIVATE_ARM_END");
                try {
                    AssetDatabase.DeleteAsset(path);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                    r.assetsRemoved=Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length==0&&
                       Directory.GetFiles(Application.dataPath,"*.mat",SearchOption.AllDirectories).Length==0;
                } catch(Exception) {r.exceptionCategory="cleanup";}
            }
            File.WriteAllText(Path.Combine(scratch,"upgrade-private.json"),JsonUtility.ToJson(r,true));
            EditorApplication.Exit(r.phase=="complete"&&r.assetsRemoved&&r.guardVerified&&r.androidVulkanOnly&&r.exceptionCategory==""?0:1);
        }
    }
}
