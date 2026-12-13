#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEditor.Build;
using RaftAndroid.Editor;
    // Original arrays copied from authenticated production-shaped export; authored PNG controls only.
    public static class MipImportValidation
    {
        [Serializable] private sealed class Sampler
        {
            public int m_FilterMode,m_Aniso,m_WrapU,m_WrapV,m_WrapW;
            public float m_MipBias;
        }
        [Serializable] private sealed class Subresource
        {
            public int layer,mip,bytes;
            public string sha256;
        }
        [Serializable] private sealed class Row
        {
            public string guid,source_storage;
            public long native_file_id,source_payload_bytes;
            public int width,height,depth,mipmap_count,graphics_format;
            public bool has_original_source_pixels;
            public Sampler source_sampler;
            public Subresource[] subresources;
        }
        [Serializable] private sealed class Contract
        {
            public string schema="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2";
            public int source_color_space=1;
            public Row[] arrays;
        }
        [Serializable] private sealed class Safe
        {
            public string status="INCONCLUSIVE",phase="admission",failureType,failureCode,unityVersion,graphicsDevice;
            public int arrays,layers,subresources,readableArrays,unreadableArrays,guardPasses,unchangedSnapshots;
            public long sourceBytes,privateBundleBytes;
            public bool androidTarget,linear,largeControlChanged,smallControlChanged,smallUnaffectedByBudget,largeUnaffectedByCompression;
            public bool androidVulkanOnly,gamePlayerBuilt,deviceVerified,productionWorkflowExecuted,production,game,XAPK;
        }
        private static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
        private static string Digest(byte[] b)
        {
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(b)).Replace("-","").ToLowerInvariant();
        }
        private static string ContractPath { get{return Path.Combine(Application.dataPath,"Editor/RaftAndroid/GTOriginalArrayImportContract.json");} }
        private static string AssetPath(int i){return "Assets/Arrays/array-"+i.ToString("D2")+".asset";}
        private static void LoadArrays(Safe q)
        {
            var c=JsonUtility.FromJson<Contract>(File.ReadAllText(ContractPath));
            Need(c!=null&&c.arrays!=null&&c.arrays.Length==9,"Contract");
            for(int a=0;a<9;a++)
            {
                var r=c.arrays[a];var t=AssetDatabase.LoadAssetAtPath<Texture2DArray>(AssetPath(a));
                Need(t!=null&&AssetDatabase.GUIDToAssetPath(r.guid)==AssetPath(a),"GuidPath");
                q.arrays++;q.layers+=r.depth;q.subresources+=r.subresources.Length;q.sourceBytes+=r.source_payload_bytes;
                if(t.isReadable)q.readableArrays++;else q.unreadableArrays++;
            }
            Need(q.arrays==9&&q.layers==52&&q.subresources==572&&q.sourceBytes==72702656&&q.readableArrays==1&&q.unreadableArrays==8,"OriginalPopulation");
        }
        private static TextureImporter Importer(string p)
        {
            var imp=AssetImporter.GetAtPath(p) as TextureImporter;Need(imp!=null,"PngImporter");return imp;
        }
        private static void Png(string path,int w,int h)
        {
            var t=new Texture2D(w,h,TextureFormat.RGBA32,false);
            var pixels=new Color32[w*h];
            for(int i=0;i<pixels.Length;i++)pixels[i]=new Color32((byte)(i%253),(byte)(i*3),(byte)(i*7),(byte)(127+i%127));
            t.SetPixels32(pixels);t.Apply(false,false);File.WriteAllBytes(path,t.EncodeToPNG());UnityEngine.Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var imp=Importer(path);imp.textureType=TextureImporterType.Default;imp.textureShape=TextureImporterShape.Texture2D;
            imp.sRGBTexture=true;imp.npotScale=TextureImporterNPOTScale.None;imp.textureCompression=TextureImporterCompression.Uncompressed;
            imp.mipmapEnabled=false;imp.maxTextureSize=4096;
            var s=imp.GetPlatformTextureSettings("Android");s.overridden=false;s.format=TextureImporterFormat.Automatic;
            imp.SetPlatformTextureSettings(s);imp.SaveAndReimport();
        }
        private static Dictionary<string,string> Snapshot()
        {
            var map=new Dictionary<string,string>(StringComparer.Ordinal);
            for(int a=0;a<9;a++){string p=AssetPath(a);map.Add(p,Digest(File.ReadAllBytes(p)));map.Add(p+".meta",Digest(File.ReadAllBytes(p+".meta")));}
            map.Add(ContractPath,Digest(File.ReadAllBytes(ContractPath)));map.Add(ContractPath+".meta",Digest(File.ReadAllBytes(ContractPath+".meta")));
            return map;
        }
        private static void Check(Safe q,Dictionary<string,string> before)
        {
            OriginalTextureArrayImportGuardV2.Validate();q.guardPasses++;
            var after=Snapshot();Need(after.Count==before.Count,"SnapshotCount");
            foreach(var x in before)Need(after.TryGetValue(x.Key,out string value)&&value==x.Value,"ArrayOrContractDrift");
            int readable=0;for(int a=0;a<9;a++)if(AssetDatabase.LoadAssetAtPath<Texture2DArray>(AssetPath(a)).isReadable)readable++;
            Need(readable==1,"ReadabilityDrift");
            q.unchangedSnapshots++;
        }
        private static void MovePrivateOriginals()
        {
            string project=Directory.GetParent(Application.dataPath).FullName;
            string priv=Path.Combine(project,"PrivateOriginal");
            string arrays=Path.Combine(Application.dataPath,"Arrays");
            Need(Directory.Exists(priv)&&Directory.Exists(Path.Combine(priv,"Arrays"))&&!Directory.Exists(arrays)&&!File.Exists(ContractPath),"PrivateStage");
            Need(File.Exists(Path.Combine(priv,"contract.json"))&&Directory.GetFiles(Path.Combine(priv,"Arrays")).Length==18,"PrivateStage");
            Directory.Move(Path.Combine(priv,"Arrays"),arrays);
            File.Move(Path.Combine(priv,"contract.json"),ContractPath);
            Directory.Delete(priv);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        }
        private static void Preflight(Safe q)
        {
            string project=Directory.GetParent(Application.dataPath).FullName;
            Need(!Directory.Exists(Path.Combine(project,"PrivateOriginal"))&&!Directory.Exists(Path.Combine(Application.dataPath,"Arrays"))&&!File.Exists(ContractPath),"PreflightSourceFree");
            Directory.CreateDirectory("Assets/AuthoredControls");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            const string test="Assets/AuthoredControls/preflight.png";
            Png(test,32,32);
            AndroidTextureBudget.Apply();AndroidTextureBudget.CompressUncompressedColour();
            q.smallControlChanged=Importer(test).GetPlatformTextureSettings("Android").format==TextureImporterFormat.ASTC_4x4;
            Need(q.smallControlChanged,"PreflightPolicy");
            string dir=Path.Combine(project,"ProbeResults/preflight-bundle");
            Directory.CreateDirectory(dir);
            var m=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="gt-preflight",assetNames=new[]{test}}},
                BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
            string file=Path.Combine(dir,"gt-preflight");
            q.privateBundleBytes=File.Exists(file)?new FileInfo(file).Length:0;
            Need(m!=null&&q.privateBundleBytes>0,"PreflightBundle");
            q.status="OBSERVED_P03_ORIGINAL_POLICY_ENTRY_PREFLIGHT";q.phase="complete";
        }
        public static void Run()
        {
            var q=new Safe{unityVersion=Application.unityVersion,graphicsDevice=SystemInfo.graphicsDeviceType.ToString()};int exit=1;
            string result=Path.Combine(Directory.GetParent(Application.dataPath).FullName,"ProbeResults","array-policy-safe.json");
            Directory.CreateDirectory(Path.GetDirectoryName(result));
            try
            {
                q.androidTarget=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android;
                q.linear=(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1;
                Need(q.androidTarget&&q.linear&&q.unityVersion=="2021.3.45f2","Environment");
                EditorUserBuildSettings.androidBuildSubtarget=MobileTextureSubtarget.ASTC;
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                var apis=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
                q.androidVulkanOnly=apis.Length==1&&apis[0]==GraphicsDeviceType.Vulkan;
                Need(q.androidVulkanOnly,"AndroidVulkan");
                if(Array.IndexOf(Environment.GetCommandLineArgs(),"-gtPolicyPreflight")>=0)
                {
                    q.phase="source_free_preflight";Preflight(q);
                    File.WriteAllText(result,JsonUtility.ToJson(q,true));EditorApplication.Exit(0);return;
                }
                q.phase="private_original_import";MovePrivateOriginals();LoadArrays(q);
                Directory.CreateDirectory("Assets/AuthoredControls");AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                const string large="Assets/AuthoredControls/large.png",small="Assets/AuthoredControls/small.png";
                Png(large,4096,32);Png(small,32,32);
                var li=Importer(large);var si=Importer(small);li.GetSourceTextureWidthAndHeight(out int w,out int h);
                Need(w==4096&&h==32&&li.maxTextureSize>2048&&!li.GetPlatformTextureSettings("Android").overridden,"LargeControlAdmission");
                Need(!si.GetPlatformTextureSettings("Android").overridden&&AndroidColourTexturePolicy.ShouldCompress(true,si.sRGBTexture,false,false,".png",si.GetAutomaticFormat("Android").ToString()),"SmallControlAdmission");
                AssetDatabase.SaveAssets();var snap=Snapshot();
                q.phase="baseline";Check(q,snap);
                q.phase="mobile_budget";AndroidTextureBudget.Apply();AssetDatabase.SaveAssets();
                var lp=Importer(large).GetPlatformTextureSettings("Android");
                q.largeControlChanged=lp.overridden&&lp.maxTextureSize==2048&&lp.format==TextureImporterFormat.ASTC_6x6;
                q.smallUnaffectedByBudget=!Importer(small).GetPlatformTextureSettings("Android").overridden;
                Need(q.largeControlChanged&&q.smallUnaffectedByBudget,"BudgetPositiveControl");Check(q,snap);
                q.phase="mobile_compression";AndroidTextureBudget.CompressUncompressedColour();AssetDatabase.SaveAssets();
                var lp2=Importer(large).GetPlatformTextureSettings("Android");var sp=Importer(small).GetPlatformTextureSettings("Android");
                q.largeUnaffectedByCompression=lp2.overridden&&lp2.maxTextureSize==lp.maxTextureSize&&lp2.format==lp.format;
                q.smallControlChanged=sp.overridden&&sp.format==TextureImporterFormat.ASTC_4x4;
                Need(q.largeUnaffectedByCompression&&q.smallControlChanged,"CompressionPositiveControl");Check(q,snap);
                q.phase="final_reimport";for(int a=0;a<9;a++)AssetDatabase.ImportAsset(AssetPath(a),ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                AssetDatabase.SaveAssets();Check(q,snap);
                q.phase="private_android_bundle";
                string target=Path.Combine(Directory.GetParent(Application.dataPath).FullName,"ProbeResults/private-array-bundle");
                Directory.CreateDirectory(target);
                var names=new string[9];for(int a=0;a<9;a++)names[a]=AssetPath(a);
                var manifest=BuildPipeline.BuildAssetBundles(target,new[]{new AssetBundleBuild{assetBundleName="gt-p03-policy-arrays",assetNames=names}},
                    BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
                var bundle=Path.Combine(target,"gt-p03-policy-arrays");
                q.privateBundleBytes=File.Exists(bundle)?new FileInfo(bundle).Length:0;
                Need(manifest!=null&&q.privateBundleBytes>0,"BundleMissing");
                AssetDatabase.SaveAssets();Check(q,snap);Need(q.guardPasses==5&&q.unchangedSnapshots==5,"EvidenceCounts");
                q.status="OBSERVED_P03_ORIGINAL_ARRAY_POLICY_V2";q.phase="complete";exit=0;
            }
            catch(Exception e)
            {
                q.failureType=e.GetType().Name;
                var codes=new HashSet<string>{"PrivateStage","PreflightSourceFree","PreflightPolicy","PreflightBundle","OriginalPopulation","ReadabilityDrift","AndroidVulkan","BundleMissing","Environment","AuthoredEnum","AuthoredFormat","AuthoredReadable","AuthoredIdentity","AuthoredPopulation","PngImporter","SnapshotCount","ArrayOrContractDrift","UnreadableAfterPolicy","WrongRejection","LargeControlAdmission","SmallControlAdmission","BudgetPositiveControl","CompressionPositiveControl","EvidenceCounts","FalseAcceptance","MissingContractAccepted","SourceLinear","Contract","ContractRow","GuidPath","Identity","ShapeFormat","Sampler","SubresourceOrder","SubresourceSize","ReadableBytes","PayloadSize","StorageClass","Population"};
                q.failureCode=codes.Contains(e.Message)?e.Message:"Unclassified";
                Debug.LogError("GT_P03_ARRAY_POLICY_BLOCKED phase="+q.phase+" type="+q.failureType+" reason="+q.failureCode);
            }
            string safe=JsonUtility.ToJson(q,true);File.WriteAllText(result,safe);Debug.Log("GT_P03_ARRAY_POLICY_SAFE "+JsonUtility.ToJson(q));EditorApplication.Exit(exit);
        }
    }
#endif
