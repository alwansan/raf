using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using RaftAndroid.Editor;

namespace RaftGT {
    // This harness is copied only into a disposable editor project.
    // No Player, original scene, or runtime-route-selection claim.
    public static class Rank2AdapterEditorValidation {
        const string PrivateRoot="/github/workspace/gt-rank2-adapter-private";
        const string ShaderPath="Assets/GTRank2ProductionOriginal.shader";
        const string VariantPath="Assets/GTRank2ProductionVariants.shadervariants";
        const string CanaryPath="Assets/GTAdapterCanary.mat";
        [Serializable] sealed class Config { public string shader_guid; }
        [Serializable] sealed class Receipt {
            public string runId,unityVersion,checkpoint,failureType,bundleSha256;
            public int registeredRoutes,shaderErrors;
            public long bundleBytes;
            public bool adapterMethodEntered,androidVulkanOnly,originalGuidExact,canaryPreloadExact,
                scopePreloadExact,compilerCoverageVerified,scopePreloadRestored,scopeCollectionRemoved,
                originalPreloadRestored,canaryRemoved,privateBundleCompiled;
        }
        static void Need(bool ok,string reason) { if(!ok)throw new InvalidOperationException(reason); }
        static string Hash(string path) {
            using(var f=File.OpenRead(path))
            using(var h=SHA256.Create()) return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));
        }
        public static void Validate() {
            var e=new Receipt { unityVersion=Application.unityVersion, checkpoint="guard", failureType="",shaderErrors=-1 };
            bool canaryCreated=false,priorCaptured=false;
            UnityEngine.Object[] original=null,canaryPreload=null;
            Material canary=null;
            int exit=1;
            string root=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(PrivateRoot,"editor-receipt.json");
            string bundleDir=Path.Combine(PrivateRoot,"compiled");
            try {
                var args=Environment.GetCommandLineArgs();
                int i=Array.IndexOf(args,"-gtMipRunId");
                Need(i>=0&&i+1<args.Length,"RunId");
                e.runId=args[i+1];
                Need(!File.Exists(output)&&!Directory.Exists(bundleDir)&&
                    File.ReadAllText(Path.Combine(PrivateRoot,"editor-output-private")).Trim()==e.runId,
                    "PrivateEditorGuard");
                Need(Application.unityVersion=="2021.3.45f2"&&
                    EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&
                    BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android,BuildTarget.Android),"EditorTarget");
                e.adapterMethodEntered=true;
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                e.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android)
                    .SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
                Need(e.androidVulkanOnly,"VulkanOnly");
                e.checkpoint="original_shader_import";
                string shaderDisk=Path.Combine(root,ShaderPath);
                Need(!File.Exists(shaderDisk)&&!File.Exists(shaderDisk+".meta"),"ShaderCollision");
                File.Copy(Path.Combine(PrivateRoot,"original.shader"),shaderDisk);
                File.Copy(Path.Combine(PrivateRoot,"original.shader.meta"),shaderDisk+".meta");
                AssetDatabase.ImportAsset(ShaderPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var cfg=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(root,"GTPrivateRank2/config.json")));
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath);
                e.originalGuidExact=cfg!=null&&AssetDatabase.GUIDToAssetPath(cfg.shader_guid)==ShaderPath&&
                    AssetDatabase.AssetPathToGUID(ShaderPath)==cfg.shader_guid;
                Need(e.originalGuidExact&&shader!=null&&shader.passCount==4&&shader.GetPropertyCount()==16,"OriginalShaderIdentity");
                e.checkpoint="canary_preload";
                Need(!File.Exists(Path.Combine(root,CanaryPath))&&!File.Exists(Path.Combine(root,CanaryPath)+".meta"),"CanaryCollision");
                original=PlayerSettings.GetPreloadedAssets();Need(original!=null,"PreloadedAssets");priorCaptured=true;
                canary=new Material(shader){enableInstancing=true};
                AssetDatabase.CreateAsset(canary,CanaryPath);canaryCreated=true;
                canaryPreload=original.Concat(new UnityEngine.Object[]{canary}).ToArray();
                PlayerSettings.SetPreloadedAssets(canaryPreload);AssetDatabase.SaveAssets();
                e.canaryPreloadExact=PlayerSettings.GetPreloadedAssets().SequenceEqual(canaryPreload);
                Need(e.canaryPreloadExact,"CanaryPreload");
                e.checkpoint="scope_begin";
                using(var scope=Rank2ProductionScope.Begin()) {
                    var collection=AssetDatabase.LoadAssetAtPath<ShaderVariantCollection>(VariantPath);
                    Need(collection!=null,"CollectionMissing");
                    e.registeredRoutes=collection.variantCount;
                    e.scopePreloadExact=PlayerSettings.GetPreloadedAssets()
                        .SequenceEqual(canaryPreload.Concat(new UnityEngine.Object[]{collection}));
                    Need(e.registeredRoutes==33&&e.scopePreloadExact,"ScopePreload");
                    e.checkpoint="private_bundle_compile";
                    Directory.CreateDirectory(bundleDir);
                    var map=new AssetBundleBuild {assetBundleName="rank2-adapter",assetNames=new[]{ShaderPath,VariantPath,CanaryPath}};
                    var manifest=BuildPipeline.BuildAssetBundles(bundleDir,new[]{map},
                        BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
                    var file=new FileInfo(Path.Combine(bundleDir,"rank2-adapter"));
                    e.shaderErrors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
                    Need(manifest!=null&&file.Exists&&file.Length>0&&file.Length<=512L*1024*1024&&
                        e.shaderErrors==0&&!ShaderUtil.ShaderHasError(shader),"PrivateBundle");
                    e.bundleBytes=file.Length;e.bundleSha256=Hash(file.FullName);
                    e.checkpoint="scope_require_complete";
                    scope.RequireComplete();e.compilerCoverageVerified=true;
                    e.privateBundleCompiled=true;
                    e.checkpoint="scope_dispose";
                }
                e.scopePreloadRestored=PlayerSettings.GetPreloadedAssets().SequenceEqual(canaryPreload);
                e.scopeCollectionRemoved=AssetDatabase.LoadMainAssetAtPath(VariantPath)==null&&
                    !File.Exists(Path.Combine(root,VariantPath))&&!File.Exists(Path.Combine(root,VariantPath)+".meta");
                Need(e.scopePreloadRestored&&e.scopeCollectionRemoved,"ScopeCleanup");
                e.checkpoint="verified";exit=0;
            } catch(Exception ex) {e.failureType=ex.GetType().Name;exit=1;}
            finally {
                try {
                    if(priorCaptured) {
                        PlayerSettings.SetPreloadedAssets(original);
                        e.originalPreloadRestored=PlayerSettings.GetPreloadedAssets().SequenceEqual(original);
                    }
                    if(canaryCreated) {
                        Need(AssetDatabase.LoadMainAssetAtPath(CanaryPath)==canary,"CanaryOwnership");
                        Need(AssetDatabase.DeleteAsset(CanaryPath),"CanaryDelete");
                        e.canaryRemoved=AssetDatabase.LoadMainAssetAtPath(CanaryPath)==null&&
                            !File.Exists(Path.Combine(root,CanaryPath))&&!File.Exists(Path.Combine(root,CanaryPath)+".meta");
                    }
                    AssetDatabase.SaveAssets();
                    if(!e.originalPreloadRestored||!e.canaryRemoved)exit=1;
                } catch(Exception ex) {e.failureType=ex.GetType().Name;exit=1;}
                if(exit!=0)e.privateBundleCompiled=false;
                File.WriteAllText(output,JsonUtility.ToJson(e,true));
                EditorApplication.Exit(exit);
            }
        }
    }
}
