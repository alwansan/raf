// Isolated software Vulkan GPU readback; never executes original code or player.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
public static class MipImportValidation {
 [Serializable] public struct Point { public int x,y; }
 [Serializable] public class Level { public int level,width,height; public Point[] points; }
 [Serializable] public class Item { public string label,raw_file,raw_sha256,png_file,meta_file,asset_path,guid;
   public int format,width,height,mips; public bool srgb; public long file_id; public Level[] levels; }
 [Serializable] public class Input {public string run_id;public Item[] items,calibration;}
 [Serializable] public class Samples {public int level,width,height;public float[] native,imported;}
 [Serializable] public class Row {
   public string label,raw_sha256,guid;public long file_id;
   public int native_width,native_height,native_mips,native_format,imported_width,imported_height,imported_mips,imported_format;
   public bool native_srgb,imported_srgb,texture_importer,mipmap_enabled;
   public List<Samples> levels=new List<Samples>();
 }
 [Serializable] public class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,color_space,failure_category;
   public bool private_guard;
   public List<Row> items=new List<Row>(),calibration=new List<Row>();
 }
 static void Need(bool x){if(!x)throw new InvalidOperationException("GT Mip Import");}
 static string Arg(string name){var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);return i>=0&&i+1<args.Length?args[i+1]:"";}
 static string Sha(byte[] bytes){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
 static float[] Read(ComputeShader s,Texture2D t,Level l){
   Need(l.points!=null&&l.points.Length>0&&l.points.Length<=64);
   foreach(var p in l.points)Need(p.x>=0&&p.x<l.width&&p.y>=0&&p.y<l.height);
   var points=new ComputeBuffer(l.points.Length,8);var output=new ComputeBuffer(l.points.Length,16);
   try{
     var gpuPoints=new Vector2Int[l.points.Length];
     for(int i=0;i<gpuPoints.Length;i++)gpuPoints[i]=new Vector2Int(l.points[i].x,l.points[i].y);
     points.SetData(gpuPoints);var sentinel=new Vector4[l.points.Length];
     for(int i=0;i<sentinel.Length;i++)sentinel[i]=new Vector4(-10,-10,-10,-10);
     output.SetData(sentinel);
     int k=s.FindKernel("ReadMip");
     s.SetTexture(k,"_Input",t);s.SetBuffer(k,"_Points",points);s.SetBuffer(k,"_Output",output);
     s.SetInt("_Level",l.level);s.SetInt("_Count",l.points.Length);s.Dispatch(k,(l.points.Length+63)/64,1,1);
     var data=new Vector4[l.points.Length];output.GetData(data);
     var result=new float[data.Length*4];
     for(int i=0;i<data.Length;i++){result[4*i]=data[i].x;result[4*i+1]=data[i].y;result[4*i+2]=data[i].z;result[4*i+3]=data[i].w;}
     return result;
   } finally {points.Release();output.Release();}
 }
 static void Stage(Item i,string root,string privateRoot){
   Need(i.asset_path.StartsWith("Assets/GTSource/",StringComparison.Ordinal));
   string target=Path.GetFullPath(Path.Combine(root,i.asset_path));
   Need(target.StartsWith(Path.Combine(root,"Assets","GTSource")+Path.DirectorySeparatorChar,StringComparison.Ordinal)&&!File.Exists(target)&&!File.Exists(target+".meta"));
   Directory.CreateDirectory(Path.GetDirectoryName(target));
   File.Copy(Path.Combine(privateRoot,i.png_file),target,false);
   File.Copy(Path.Combine(privateRoot,i.meta_file),target+".meta",false);
 }
 static Row Observe(Item i,string privateRoot,ComputeShader compute,bool import){
   var raw=File.ReadAllBytes(Path.Combine(privateRoot,i.raw_file));
   Need(Sha(raw)==i.raw_sha256 && (i.format==10||i.format==12)&&i.mips==i.levels.Length);
   TextureFormat format=(TextureFormat)i.format;
   Need(SystemInfo.SupportsTextureFormat(format));
   var t=new Texture2D(i.width,i.height,format,i.mips,!i.srgb);
   try{
     t.LoadRawTextureData(raw);t.Apply(false,false);
     var r=new Row{label=i.label,raw_sha256=Sha(t.GetRawTextureData<byte>().ToArray()),
       native_width=t.width,native_height=t.height,native_mips=t.mipmapCount,native_format=(int)t.format,native_srgb=GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)};
     Need(r.raw_sha256==i.raw_sha256&&r.native_mips==i.mips&&r.native_format==i.format);
     Texture2D p=null;
     if(import){
       p=AssetDatabase.LoadAssetAtPath<Texture2D>(i.asset_path);Need(p!=null);
       Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(p,out string guid,out long id)&&guid==i.guid&&id==i.file_id);
       var ti=AssetImporter.GetAtPath(i.asset_path) as TextureImporter;Need(ti!=null);
       r.guid=guid;r.file_id=id;r.texture_importer=true;r.mipmap_enabled=ti.mipmapEnabled;
       r.imported_width=p.width;r.imported_height=p.height;r.imported_mips=p.mipmapCount;r.imported_format=(int)p.format;
       r.imported_srgb=GraphicsFormatUtility.IsSRGBFormat(p.graphicsFormat);
     }
     foreach(var l in i.levels){
       Need(l.level>=0&&l.level<t.mipmapCount&&l.width==Math.Max(1,t.width>>l.level)&&l.height==Math.Max(1,t.height>>l.level));
       var q=new Samples{level=l.level,width=l.width,height=l.height,native=Read(compute,t,l)};
       if(p!=null&&p.width==t.width&&p.height==t.height&&p.mipmapCount>l.level)q.imported=Read(compute,p,l);
       r.levels.Add(q);
     }
     return r;
   }finally{UnityEngine.Object.DestroyImmediate(t);}
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new Receipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   try{
     r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     r.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
     r.private_guard=true;
     var cfg=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(priv,"input.json")));
     Need(cfg!=null&&cfg.run_id==run&&cfg.items.Length==3&&cfg.calibration.Length==2);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     r.phase="calibration";foreach(var item in cfg.calibration)r.calibration.Add(Observe(item,priv,compute,false));
     r.phase="stage";string root=Directory.GetParent(Application.dataPath).FullName;
     foreach(var item in cfg.items)Stage(item,root,priv);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.phase="compare";foreach(var item in cfg.items)r.items.Add(Observe(item,priv,compute,true));
     r.status="OBSERVED";r.phase="complete";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
