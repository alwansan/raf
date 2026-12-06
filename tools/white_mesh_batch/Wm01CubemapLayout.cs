// Source-free BC6H face/mip storage calibration. No original source assets.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class Wm01CubemapLayout {
 [Serializable] class Receipt {
   public string run_id,unity_version,status="INCONCLUSIVE",phase="entry",failure_category,graphics_format;
   public bool android_target,private_guard,format_supported,format_unsigned,linear_format,native_asset_removed,bundle_built;
   public int initial_slices,reloaded_slices;public long bundle_bytes;
 }
 const int W=128,Mips=8;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 cubemap layout");}
 static byte[] Pattern(int face,int mip){
   int w=Math.Max(1,W>>mip);var b=new byte[((w+3)/4)*((w+3)/4)*16];
   uint state=(uint)(1+face*Mips+mip);
   for(int i=0;i<b.Length;i++){state=unchecked(state*1664525u+1013904223u);b[i]=(byte)(state>>24);if(i%16==0)b[i]&=252;}
   return b;
 }
 static int Verify(Cubemap c){
   Need(c!=null&&c.isReadable&&c.width==W&&c.height==W&&c.mipmapCount==Mips&&c.format==TextureFormat.BC6H&&c.graphicsFormat==GraphicsFormat.RGB_BC6H_UFloat);
   int n=0;for(int f=0;f<6;f++)for(int m=0;m<Mips;m++){
     Need(c.GetPixelData<byte>(m,(CubemapFace)f).ToArray().SequenceEqual(Pattern(f,m)));n++;
   }
   return n;
 }
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
   string root=Path.GetFullPath(Path.Combine(project,"../wm01-cubemap-layout-private"));
   string[] args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android};
   const string asset="Assets/wm01-cubemap-layout.asset",bundle="wm01-cubemap-layout";int rc=2;
   try{
     Need(Application.isBatchMode&&r.android_target&&r.unity_version=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     r.phase="format_mapping";var fmt=GraphicsFormatUtility.GetGraphicsFormat(TextureFormat.BC6H,false);
     r.graphics_format=fmt.ToString();r.format_unsigned=fmt==GraphicsFormat.RGB_BC6H_UFloat;r.linear_format=!GraphicsFormatUtility.IsSRGBFormat(fmt);
     Need(r.format_unsigned&&r.linear_format);
     r.phase="format_support";r.format_supported=SystemInfo.SupportsTextureFormat(TextureFormat.BC6H);
     Need(r.format_supported);
     r.phase="native_creation";Need(!File.Exists(asset)&&!File.Exists(asset+".meta"));
     // Disposable calibration project: require binary .asset serialization for the independent parser.
     EditorSettings.serializationMode=SerializationMode.ForceBinary;Need(EditorSettings.serializationMode==SerializationMode.ForceBinary);
     var c=new Cubemap(W,TextureFormat.BC6H,Mips);c.name=bundle;
     for(int f=0;f<6;f++)for(int m=0;m<Mips;m++)c.SetPixelData(Pattern(f,m),m,(CubemapFace)f,0);
     c.Apply(false,false);r.initial_slices=Verify(c);
     r.phase="persist";AssetDatabase.CreateAsset(c,asset);AssetDatabase.SaveAssets();
     Need(EditorUtility.IsPersistent(c)&&AssetDatabase.IsMainAsset(c));
     File.Copy(Path.GetFullPath(asset),Path.Combine(root,"authored.asset"));
     Resources.UnloadAsset(c);AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var u=AssetDatabase.LoadAssetAtPath<Cubemap>(asset);r.reloaded_slices=Verify(u);Resources.UnloadAsset(u);
     r.phase="android_bundle";string dir=Path.Combine(root,"bundle");Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=new[]{asset}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     string p=Path.Combine(dir,bundle);
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{bundle})&&manifest.GetAllDependencies(bundle).Length==0&&File.Exists(p));
     r.bundle_bytes=new FileInfo(p).Length;r.bundle_built=r.bundle_bytes>0&&r.bundle_bytes<=8L*1024*1024;Need(r.bundle_built);
     r.phase="cleanup";Need(AssetDatabase.DeleteAsset(asset));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.native_asset_removed=!File.Exists(asset)&&!File.Exists(asset+".meta")&&AssetDatabase.LoadAssetAtPath<Cubemap>(asset)==null;Need(r.native_asset_removed);
     r.phase="complete";r.status="OBSERVED";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;AssetDatabase.DeleteAsset(asset);}
   try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
 }
}
