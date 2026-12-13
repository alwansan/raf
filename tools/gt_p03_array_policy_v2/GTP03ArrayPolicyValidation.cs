#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
namespace RaftAndroid.Editor
{
    // Authored-only native-array fixture. Storage labels are synthetic.
    public static class GTP03ArrayPolicyValidation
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
            public int arrays,layers,subresources,readableArrays,guardPasses,rejections,unchangedSnapshots,expectedFormat,observedFormat,observedMipCount,formatChecks;
            public long authoredBytes;
            public bool androidTarget,linear,largeControlChanged,smallControlChanged,smallUnaffectedByBudget,largeUnaffectedByCompression;
            public bool sourceFree=true,gamePlayerBuilt,deviceVerified,productionWorkflowExecuted,production,game,XAPK;
        }
        private static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
        private static string Digest(byte[] b)
        {
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(b)).Replace("-","").ToLowerInvariant();
        }
        private static string ContractPath { get{return Path.Combine(Application.dataPath,"Editor/RaftAndroid/GTOriginalArrayImportContract.json");} }
        private static string AssetPath(int i){return "Assets/AuthoredArrays/array-"+i.ToString("D2")+".asset";}
        private static void MakeArrays(Safe q)
        {
            var c=new Contract{arrays=new Row[9]};
            int[] depths={6,6,6,6,6,6,6,8,2};
            Directory.CreateDirectory("Assets/AuthoredArrays");AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            for(int a=0;a<depths.Length;a++)
            {
                bool linear=(a%2)==0;
                // Unity GraphicsFormat BC3 sRGB=100 and UNorm=101.
                // Named enum prevents a second hand-coded reversal.
                var format=linear?GraphicsFormat.RGBA_DXT5_UNorm:GraphicsFormat.RGBA_DXT5_SRGB;
                Need((int)GraphicsFormat.RGBA_DXT5_SRGB==100&&(int)GraphicsFormat.RGBA_DXT5_UNorm==101,"AuthoredEnum");
                q.expectedFormat=(int)format;
                var t=new Texture2DArray(1024,1024,depths[a],TextureFormat.DXT5,true,linear);
                t.filterMode=FilterMode.Bilinear;t.anisoLevel=1;t.mipMapBias=0;
                t.wrapModeU=TextureWrapMode.Repeat;t.wrapModeV=TextureWrapMode.Clamp;t.wrapModeW=TextureWrapMode.Repeat;
                var row=new Row{width=1024,height=1024,depth=depths[a],mipmap_count=11,
                    graphics_format=(int)format,native_file_id=18700000,has_original_source_pixels=true,
                    source_storage=a==8?"inline":"stream",
                    source_sampler=new Sampler{m_FilterMode=1,m_Aniso=1,m_MipBias=0,m_WrapU=0,m_WrapV=1,m_WrapW=0},
                    subresources=new Subresource[depths[a]*11]};
                q.observedFormat=(int)t.graphicsFormat;q.observedMipCount=t.mipmapCount;
                Need(t.graphicsFormat==format&&t.mipmapCount==11,"AuthoredFormat");q.formatChecks++;
                for(int l=0;l<depths[a];l++)for(int m=0;m<11;m++)
                {
                    int d=Math.Max(1,1024>>m),n=((d+3)/4)*((d+3)/4)*16;
                    var b=new byte[n];
                    for(int i=0;i<n;i++)b[i]=(byte)((i*13+(i>>8)+a*17+l*31+m*47)&255);
                    t.SetPixelData<byte>(b,m,l);
                    row.subresources[l*11+m]=new Subresource{layer=l,mip=m,bytes=n,sha256=Digest(b)};
                    row.source_payload_bytes+=n;
                }
                t.Apply(false,false);
                string p=AssetPath(a);AssetDatabase.CreateAsset(t,p);AssetDatabase.SaveAssets();
                AssetDatabase.ImportAsset(p,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                t=AssetDatabase.LoadAssetAtPath<Texture2DArray>(p);
                Need(t!=null&&t.isReadable,"AuthoredReadable");
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&id==18700000,"AuthoredIdentity");
                row.guid=g;c.arrays[a]=row;
                q.arrays++;q.layers+=row.depth;q.subresources+=row.subresources.Length;q.authoredBytes+=row.source_payload_bytes;q.readableArrays++;
            }
            Need(q.arrays==9&&q.layers==52&&q.subresources==572&&q.authoredBytes==72702656,"AuthoredPopulation");
            Directory.CreateDirectory(Path.GetDirectoryName(ContractPath));
            File.WriteAllText(ContractPath,JsonUtility.ToJson(c,true));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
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
            for(int a=0;a<9;a++)Need(AssetDatabase.LoadAssetAtPath<Texture2DArray>(AssetPath(a)).isReadable,"UnreadableAfterPolicy");
            q.unchangedSnapshots++;
        }
        private static void Negative(Safe q,string raw,Action<Contract> change,string code)
        {
            try
            {
                var bad=JsonUtility.FromJson<Contract>(raw);change(bad);File.WriteAllText(ContractPath,JsonUtility.ToJson(bad,true));
                try{OriginalTextureArrayImportGuardV2.Validate();throw new Exception("FalseAcceptance");}
                catch(InvalidOperationException e){Need(e.Message==code,"WrongRejection");q.rejections++;}
            }
            finally{File.WriteAllText(ContractPath,raw);}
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
                q.phase="authored_fixture";MakeArrays(q);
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
                q.phase="fail_closed";string raw=File.ReadAllText(ContractPath);
                Negative(q,raw,c=>c.schema="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V1","Contract");
                Negative(q,raw,c=>c.arrays[0].source_sampler.m_Aniso=4,"Sampler");
                Negative(q,raw,c=>c.arrays[0].subresources[0].sha256=new string('0',64),"ReadableBytes");
                try{File.Delete(ContractPath);try{OriginalTextureArrayImportGuardV2.Validate();throw new Exception("MissingContractAccepted");}catch(FileNotFoundException){q.rejections++;}}
                finally{File.WriteAllText(ContractPath,raw);}
                Check(q,snap);Need(q.guardPasses==5&&q.rejections==4&&q.unchangedSnapshots==5,"EvidenceCounts");
                q.status="OBSERVED_P03_AUTHORED_ARRAY_POLICY_V2";q.phase="complete";exit=0;
            }
            catch(Exception e)
            {
                q.failureType=e.GetType().Name;
                var codes=new HashSet<string>{"Environment","AuthoredEnum","AuthoredFormat","AuthoredReadable","AuthoredIdentity","AuthoredPopulation","PngImporter","SnapshotCount","ArrayOrContractDrift","UnreadableAfterPolicy","WrongRejection","LargeControlAdmission","SmallControlAdmission","BudgetPositiveControl","CompressionPositiveControl","EvidenceCounts","FalseAcceptance","MissingContractAccepted","SourceLinear","Contract","ContractRow","GuidPath","Identity","ShapeFormat","Sampler","SubresourceOrder","SubresourceSize","ReadableBytes","PayloadSize","StorageClass","Population"};
                q.failureCode=codes.Contains(e.Message)?e.Message:"Unclassified";
                Debug.LogError("GT_P03_ARRAY_POLICY_BLOCKED phase="+q.phase+" type="+q.failureType+" reason="+q.failureCode);
            }
            string safe=JsonUtility.ToJson(q,true);File.WriteAllText(result,safe);Debug.Log("GT_P03_ARRAY_POLICY_SAFE "+JsonUtility.ToJson(q));EditorApplication.Exit(exit);
        }
    }
}
#endif
