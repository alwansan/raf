// Private original-derived storage candidates; no original runtime sampling claim.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
public static class Wm01CubemapNativeCandidates {
 [Serializable] class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] class Item {public string label,file,sha256;public int format,bytes;public int[] slices;}
 [Serializable] class Input {public string run_id;public bool sampler_observed;public Sampler sampler;public Item[] items;}
 [Serializable] class Row {public string label;public int initial_slices,reloaded_slices;public bool sampler_exact;}
 [Serializable] class Receipt {public string run_id,input_sha256,unity_version,status="INCONCLUSIVE",phase="entry",failure_category;public bool android_target,private_guard,native_assets_removed;public long bundle_bytes;public List<Row> items=new List<Row>();}
 const int W=128,N=8;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 cubemap native");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static void Apply(Cubemap c,Sampler s){c.filterMode=(FilterMode)s.filter_mode;c.anisoLevel=s.aniso;c.mipMapBias=BitConverter.ToSingle(BitConverter.GetBytes(s.mip_bias_bits),0);c.wrapModeU=(TextureWrapMode)s.wrap_u;c.wrapModeV=(TextureWrapMode)s.wrap_v;c.wrapModeW=(TextureWrapMode)s.wrap_w;}
 static bool Match(Cubemap c,Sampler s){return s==null||((int)c.filterMode==s.filter_mode&&c.anisoLevel==s.aniso&&Bits(c.mipMapBias)==s.mip_bias_bits&&(int)c.wrapModeU==s.wrap_u&&(int)c.wrapModeV==s.wrap_v&&(int)c.wrapModeW==s.wrap_w);}
 static int Verify(Cubemap c,Item x,byte[] data,Sampler sampler){
   Need(c!=null&&c.isReadable&&c.width==W&&c.height==W&&c.mipmapCount==N&&(int)c.format==x.format&&!GraphicsFormatUtility.IsSRGBFormat(c.graphicsFormat)&&Match(c,sampler));
   Need(c.graphicsFormat==(x.format==24?GraphicsFormat.RGB_BC6H_UFloat:GraphicsFormat.R16G16B16A16_SFloat));
   int off=0,count=0;
   for(int f=0;f<6;f++)for(int m=0;m<N;m++){
     var b=c.GetPixelData<byte>(m,(CubemapFace)f).ToArray();int n=x.slices[f*N+m];
     Need(b.Length==n&&b.SequenceEqual(data.Skip(off).Take(n)));off+=n;count++;
   }
   Need(off==data.Length);return count;
 }
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,"..")),root=Path.GetFullPath(Path.Combine(project,"../wm01-cubemap-native-private"));
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android};var paths=new List<string>();int rc=2;
   try{
     Need(Application.isBatchMode&&r.android_target&&r.unity_version=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     string input=Path.Combine(root,"input.json");r.input_sha256=Hash(File.ReadAllBytes(input));var p=JsonUtility.FromJson<Input>(File.ReadAllText(input));
     Need(p!=null&&p.run_id==run&&p.items.Length==2&&p.items.Select(x=>x.format).SequenceEqual(new[]{24,17})&&p.sampler_observed==(p.sampler!=null));
     EditorSettings.serializationMode=SerializationMode.ForceBinary;Need(EditorSettings.serializationMode==SerializationMode.ForceBinary);
     foreach(var x in p.items){
       r.phase="create";Need(x.label==(x.format==24?"wm01_cube_bc6h":"wm01_cube_rgba_half")&&x.file==x.label+".raw"&&x.slices.Length==48&&x.bytes==x.slices.Sum()&&x.bytes>0&&x.bytes<=2*1024*1024);
       var data=File.ReadAllBytes(Path.Combine(root,x.file));Need(data.Length==x.bytes&&Hash(data)==x.sha256&&SystemInfo.SupportsTextureFormat((TextureFormat)x.format));
       var c=new Cubemap(W,(TextureFormat)x.format,N);c.name=x.label;if(p.sampler_observed)Apply(c,p.sampler);
       int off=0;
       for(int f=0;f<6;f++)for(int m=0;m<N;m++){
         int w=Math.Max(1,W>>m),n=x.slices[f*N+m];Need(n==(x.format==24?((w+3)/4)*((w+3)/4)*16:w*w*8));
         c.SetPixelData(data.Skip(off).Take(n).ToArray(),m,(CubemapFace)f,0);off+=n;
       }
       Need(off==data.Length);c.Apply(false,false);
       var row=new Row{label=x.label,initial_slices=Verify(c,x,data,p.sampler)};
       r.phase="persist";string asset="Assets/"+x.label+".asset";Need(!File.Exists(asset)&&!File.Exists(asset+".meta"));AssetDatabase.CreateAsset(c,asset);paths.Add(asset);AssetDatabase.SaveAssets();
       File.Copy(Path.GetFullPath(asset),Path.Combine(root,x.label+".asset"));
       Resources.UnloadAsset(c);AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
       var u=AssetDatabase.LoadAssetAtPath<Cubemap>(asset);row.reloaded_slices=Verify(u,x,data,p.sampler);row.sampler_exact=Match(u,p.sampler);r.items.Add(row);Resources.UnloadAsset(u);
     }
     r.phase="bundle";string dir=Path.Combine(root,"bundle");Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);const string name="wm01-cube-candidates";
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths.ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     string file=Path.Combine(dir,name);Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&File.Exists(file));r.bundle_bytes=new FileInfo(file).Length;Need(r.bundle_bytes>0&&r.bundle_bytes<=8*1024*1024);
     r.phase="cleanup";foreach(var path in paths)Need(AssetDatabase.DeleteAsset(path));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.native_assets_removed=paths.All(path=>!File.Exists(path)&&!File.Exists(path+".meta")&&AssetDatabase.LoadAssetAtPath<Cubemap>(path)==null);Need(r.native_assets_removed);
     r.phase="complete";r.status="OBSERVED";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;foreach(var path in paths)AssetDatabase.DeleteAsset(path);}
   try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
 }
}
