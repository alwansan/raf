using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
public static class Wm01AstcNormalBundle {
 [Serializable] public class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] public class Item {public int case_index,width,height,mips,bytes,block,format;public string label,file,sha256;public Sampler sampler;public int[] level_bytes;}
 [Serializable] public class Input {public string run_id;public Item[] items;}
 [Serializable] public class Row {public string label;public bool persistent_exact,geometry_exact,sampler_exact,raw_exact;}
 [Serializable] public class Receipt {public string run_id,input_sha256,unity_version,status="INCONCLUSIVE",phase="entry",failure_category,bundle_sha256;public bool android_target,private_guard,native_assets_removed,bundle_built;public long bundle_bytes;public List<Row> items=new List<Row>();}
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 normal chain");}
 static string Hash(byte[] data){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
 static string Hash(string p){return Hash(File.ReadAllBytes(p));}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool Match(Texture2D t,Sampler s){return (int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;}
 static void Apply(Texture2D t,Sampler s){t.filterMode=(FilterMode)s.filter_mode;t.anisoLevel=s.aniso;t.mipMapBias=BitConverter.ToSingle(BitConverter.GetBytes(s.mip_bias_bits),0);t.wrapModeU=(TextureWrapMode)s.wrap_u;t.wrapModeV=(TextureWrapMode)s.wrap_v;t.wrapModeW=(TextureWrapMode)s.wrap_w;}
 static string Asset(Item x){return "Assets/"+x.label+".asset";}
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));string root=Path.GetFullPath(Path.Combine(project,"../wm01-normal-astc-private"));
   string[] args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android};int rc=2;var paths=new List<string>();
   try{
     Need(Application.isBatchMode&&r.android_target&&r.unity_version=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     string input=Path.Combine(root,"input.json");r.input_sha256=Hash(input);var p=JsonUtility.FromJson<Input>(File.ReadAllText(input));Need(p!=null&&p.run_id==run&&p.items.Length==8&&p.items.Select(x=>x.label).Distinct().Count()==8);
     r.phase="native_creation";
     foreach(var x in p.items){
       Need(x.case_index>=0&&x.case_index<4&&(x.block==4||x.block==6)&&x.label=="wm01_astc_"+x.case_index+"_"+x.block&&x.file==x.label+".astcbin");
       var format=x.block==4?TextureFormat.ASTC_4x4:TextureFormat.ASTC_6x6;Need((int)format==x.format);
       Need(x.width>0&&x.height>0&&x.width<=4096&&x.height<=4096&&x.mips>0&&x.mips<=13&&x.mips==x.level_bytes.Length&&x.bytes==x.level_bytes.Sum()&&x.bytes>0&&x.bytes<=32*1024*1024);
       for(int j=0;j<x.mips;j++){int w=Math.Max(1,x.width>>j),h=Math.Max(1,x.height>>j);Need(x.level_bytes[j]==((w+x.block-1)/x.block)*((h+x.block-1)/x.block)*16); }
       var raw=File.ReadAllBytes(Path.Combine(root,x.file));Need(raw.Length==x.bytes&&Hash(raw)==x.sha256);
       string path=Asset(x);Need(!File.Exists(path)&&!File.Exists(path+".meta"));var t=new Texture2D(x.width,x.height,format,x.mips,true);Need(t.format==format&&t.mipmapCount==x.mips&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat));t.name=x.label;t.LoadRawTextureData(raw);Apply(t,x.sampler);t.Apply(false,false);Need(Hash(t.GetRawTextureData<byte>().ToArray())==x.sha256);
       AssetDatabase.CreateAsset(t,path);paths.Add(path);AssetDatabase.SaveAssets();Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string guid,out long id)&&id==2800000);
       Resources.UnloadAsset(t);AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
       var u=AssetDatabase.LoadAssetAtPath<Texture2D>(path);Need(u!=null);
       var row=new Row{label=x.label,persistent_exact=EditorUtility.IsPersistent(u)&&AssetDatabase.IsMainAsset(u)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(u,out string g,out long n)&&g==guid&&n==id,geometry_exact=u.isReadable&&u.width==x.width&&u.height==x.height&&u.mipmapCount==x.mips&&u.format==format&&!GraphicsFormatUtility.IsSRGBFormat(u.graphicsFormat),sampler_exact=Match(u,x.sampler),raw_exact=Hash(u.GetRawTextureData<byte>().ToArray())==x.sha256};
       r.items.Add(row);Need(row.persistent_exact&&row.geometry_exact&&row.sampler_exact&&row.raw_exact);Resources.UnloadAsset(u);
     }
     r.phase="android_bundle";string dir=Path.Combine(root,"bundle");Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);const string name="wm01-astc-controls";
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths.ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     string bundle=Path.Combine(dir,name);Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&File.Exists(bundle));
     r.bundle_bytes=new FileInfo(bundle).Length;r.bundle_sha256=Hash(bundle);r.bundle_built=r.bundle_bytes>0&&r.bundle_bytes<=128L*1024*1024;Need(r.bundle_built);
     r.phase="cleanup";foreach(var path in paths)Need(AssetDatabase.DeleteAsset(path));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.native_assets_removed=paths.All(path=>!File.Exists(path)&&!File.Exists(path+".meta")&&AssetDatabase.LoadAssetAtPath<Texture2D>(path)==null);Need(r.native_assets_removed);r.phase="complete";r.status="OBSERVED";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;foreach(var path in paths)AssetDatabase.DeleteAsset(path);}
   try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
 }
}
