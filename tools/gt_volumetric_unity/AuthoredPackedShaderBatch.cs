using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
    // Source-free, four distinct assets, one fresh project and one bundle.
    public static class VolumetricHybridDiagnosis {
        [Serializable] sealed class Row {
            public int ordinal,activePassCount=-1,serializedSubshaderCount=-1,serializedPassCount=-1;
            public int initialErrors=-1,finalErrors=-1;
            public bool exactName,sourceExact,shaderErrorChecked,shaderHasError,materialCreated;
        }
        [Serializable] sealed class Receipt {
            public string runId="",unityVersion="",phase="not_started",exceptionCategory="";
            public bool guardVerified,androidVulkanOnly,assetsRemoved,buildCalled,buildReturned,manifestPresent,bundleExists,bundleBuilt,gamePlayerBuilt;
            public long bundleBytes;
            public string bundleSha256="";
            public Row[] rows=Enumerable.Range(0,4).Select(i=>new Row{ordinal=i}).ToArray();
        }
        static string Arg(string key) {
            var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,key);
            if(i<0||i+1>=a.Length)throw new InvalidOperationException();
            return a[i+1];
        }
        static string Sha(string p) {
            using(var s=SHA256.Create())using(var f=File.OpenRead(p))
                return BitConverter.ToString(s.ComputeHash(f)).Replace("-","").ToLowerInvariant();
        }
        static string Category(Exception ex) {
            if(ex is IOException)return "io";
            if(ex is InvalidOperationException)return "invalid_operation";
            if(ex is ArgumentException)return "argument";
            if(ex is UnityEditor.Build.BuildFailedException)return "build_failed";
            return "other";
        }
        public static void Validate() {
            var r=new Receipt{unityVersion=Application.unityVersion};
            string root=Directory.GetParent(Application.dataPath).FullName;
            string scratch=Path.Combine(Directory.GetParent(root).FullName,"gt-volumetric-unity-private");
            string outdir=Path.Combine(scratch,"bundle"),bundle=Path.Combine(outdir,"gtprobe");
            var shaders=new Shader[4];var paths=new string[4];var mats=new string[4];
            var inputs=new string[4];var files=new string[4];var digests=new string[4];
            for(int i=0;i<4;i++) {
                paths[i]="Assets/GTPacked"+i+".shader";mats[i]="Assets/GTPacked"+i+".mat";
                inputs[i]=Path.Combine(scratch,"input-"+i+".shader");files[i]=Path.Combine(root,paths[i]);
            }
            Action<string> snapshot=stage=>{
                string dir=Path.Combine(scratch,"batch-snapshots",stage);
                if(Directory.Exists(dir))throw new InvalidOperationException();
                Directory.CreateDirectory(dir);
                for(int i=0;i<4;i++) {
                    foreach(var pair in new[]{new[]{inputs[i],"input-"+i+".bytes"},new[]{files[i],"asset-"+i+".bytes"}}) {
                        if(!File.Exists(pair[0]))continue;
                        if(new FileInfo(pair[0]).Length>65536)throw new InvalidOperationException();
                        File.Copy(pair[0],Path.Combine(dir,pair[1]),false);
                    }
                }
                File.WriteAllText(Path.Combine(dir,"complete"),"complete");
            };
            try {
                r.runId=Arg("-gtVolumetricRunId");
                r.guardVerified=File.ReadAllText(Path.Combine(scratch,"editor-output-private")).Trim()==r.runId;
                if(!r.guardVerified||Arg("-gtVolumetricArm")!="authored"||r.unityVersion!="2021.3.45f2"||
                    EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android)throw new InvalidOperationException();
                if(Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length!=0||
                   Directory.GetFiles(Application.dataPath,"*.mat",SearchOption.AllDirectories).Length!=0)throw new InvalidOperationException();
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
                if(!r.androidVulkanOnly)throw new InvalidOperationException();
                r.phase="source";
                for(int i=0;i<4;i++){digests[i]=Sha(inputs[i]);File.Copy(inputs[i],files[i],false);}
                snapshot("01-copy");r.phase="import";
                for(int i=0;i<4;i++)AssetDatabase.ImportAsset(paths[i],ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
                snapshot("02-import");
                for(int i=0;i<4;i++) {
                    var row=r.rows[i];var s=AssetDatabase.LoadAssetAtPath<Shader>(paths[i]);shaders[i]=s;
                    if(s==null)continue;
                    row.exactName=s.name=="Hidden/GTPackedBatch"+i;
                    row.activePassCount=s.passCount;
                    var data=ShaderUtil.GetShaderData(s);row.serializedSubshaderCount=data.SerializedSubshaderCount;
                    if(row.serializedSubshaderCount==1)row.serializedPassCount=data.GetSerializedSubshader(0).PassCount;
                    row.initialErrors=ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");
                }
                snapshot("03-load");
                if(r.rows.All(x=>x.exactName&&x.activePassCount==1&&x.serializedSubshaderCount==1&&x.serializedPassCount==1&&x.initialErrors==0)) {
                    r.phase="bundle";
                    for(int i=0;i<4;i++){AssetDatabase.CreateAsset(new Material(shaders[i]),mats[i]);r.rows[i].materialCreated=true;}
                    AssetDatabase.SaveAssets();snapshot("04-save");
                    Directory.CreateDirectory(outdir);r.buildCalled=true;
                    var manifest=BuildPipeline.BuildAssetBundles(outdir,new[]{new AssetBundleBuild{
                        assetBundleName="gtprobe",assetNames=paths.Concat(mats).ToArray()}},
                        BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
                    r.buildReturned=true;r.manifestPresent=manifest!=null;snapshot("05-build-return");
                }
            }catch(Exception ex){r.exceptionCategory=Category(ex);}
            finally {
                try {
                    for(int i=0;i<4;i++){
                        var row=r.rows[i];var s=shaders[i];
                        if(s!=null){row.finalErrors=ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error");
                            row.shaderHasError=ShaderUtil.ShaderHasError(s);row.shaderErrorChecked=true;}
                        row.sourceExact=File.Exists(files[i])&&digests[i]!=null&&Sha(files[i])==digests[i]&&Sha(inputs[i])==digests[i];
                    }
                    snapshot("06-final");r.bundleExists=File.Exists(bundle);r.bundleBytes=r.bundleExists?new FileInfo(bundle).Length:0;
                    r.bundleBuilt=r.buildReturned&&r.manifestPresent&&r.bundleExists&&r.bundleBytes>0&&r.exceptionCategory==""&&
                        r.rows.All(x=>x.exactName&&x.activePassCount==1&&x.serializedSubshaderCount==1&&x.serializedPassCount==1&&
                            x.initialErrors==0&&x.finalErrors==0&&x.sourceExact&&x.shaderErrorChecked&&!x.shaderHasError&&x.materialCreated);
                    if(r.bundleBuilt){r.bundleSha256=Sha(bundle);r.phase="complete";}
                }catch(Exception ex){if(r.exceptionCategory=="")r.exceptionCategory=Category(ex);r.bundleBuilt=false;}
                try{
                    for(int i=0;i<4;i++){AssetDatabase.DeleteAsset(mats[i]);AssetDatabase.DeleteAsset(paths[i]);}
                    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                    r.assetsRemoved=Directory.GetFiles(Application.dataPath,"*.shader",SearchOption.AllDirectories).Length==0&&
                        Directory.GetFiles(Application.dataPath,"*.mat",SearchOption.AllDirectories).Length==0;
                }catch(Exception ex){if(r.exceptionCategory=="")r.exceptionCategory=Category(ex);}
            }
            File.WriteAllText(Path.Combine(scratch,"batch-result.json"),JsonUtility.ToJson(r,true));
            EditorApplication.Exit(r.guardVerified&&r.androidVulkanOnly&&r.assetsRemoved&&r.bundleBuilt?0:1);
        }
    }
}
