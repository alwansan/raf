using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Point {public int x,y;}
 [Serializable] class Level {public int level,width,height;public Point[] points;}
 [Serializable] class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] class Item {public int case_index,width,height,mips,block,format;public string label,sha256;public Sampler sampler;public Level[] levels;}
 [Serializable] class Input {public string run_id,bundle_sha256;public bool normal_gpu_probe;public Item[] items;}
 [Serializable] class LevelRow {public int level,width,height;public float[] samples;}
 [Serializable] class Row {public string label;public bool geometry_exact,sampler_exact,raw_exact;public List<LevelRow> levels=new List<LevelRow>();}
 [Serializable] class Receipt {public string status="INCONCLUSIVE",phase="entry",run_id,input_sha256,bundle_sha256,unity_version,backend,device_family,failure_category;public bool android_player,linear,graphics_multi_threaded,compute_supported,bundle_unloaded,astc4_texture_supported,astc6_texture_supported,astc4_sample_supported,astc6_sample_supported;public int guest_api;public float[] calibration;public List<Row> items=new List<Row>();}
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 ASTC normal GPU");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static string HashFile(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static void Atomic(string p,string s){Need(!File.Exists(p)&&!File.Exists(p+".tmp"));File.WriteAllText(p+".tmp",s);File.Move(p+".tmp",p);}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool Match(Texture2D t,Sampler s){return (int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;}
 static float[] Read(ComputeShader shader,Texture2D t,Level l){
   Need(l.points!=null&&l.points.Length>0&&l.points.Length<=64&&l.points.All(p=>p.x>=0&&p.x<l.width&&p.y>=0&&p.y<l.height));
   var ps=l.points.Select(p=>new Vector2Int(p.x,p.y)).ToArray();var coords=new ComputeBuffer(ps.Length,8);var output=new ComputeBuffer(ps.Length,16);
   try{coords.SetData(ps);output.SetData(Enumerable.Repeat(new Vector4(-10,-10,-10,-10),ps.Length).ToArray());int k=shader.FindKernel("ReadMip");
     shader.SetTexture(k,"_Input",t);shader.SetBuffer(k,"_Points",coords);shader.SetBuffer(k,"_Output",output);shader.SetInt("_Level",l.level);shader.SetInt("_Count",ps.Length);shader.Dispatch(k,(ps.Length+63)/64,1,1);
     var v=new Vector4[ps.Length];output.GetData(v);var r=new float[v.Length*4];for(int i=0;i<v.Length;i++){r[4*i]=v[i].x;r[4*i+1]=v[i].y;r[4*i+2]=v[i].z;r[4*i+3]=v[i].w;}
     Need(r.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)&&x>=0&&x<=1.00001f));return r;
   }finally{coords.Release();output.Release();}
 }
 static float[] Calibrate(ComputeShader shader){
   var t=new Texture2D(4,4,TextureFormat.RGBA32,1,true);
   try{var raw=new byte[64];var ps=new List<Point>();for(int y=0;y<4;y++)for(int x=0;x<4;x++){ps.Add(new Point{x=x,y=y});for(int c=0;c<4;c++)raw[4*(y*4+x)+c]=(byte)((17+37*x+11*y+53*c)%256);}
     t.LoadRawTextureData(raw);t.Apply(false,false);Need(Hash(t.GetRawTextureData<byte>().ToArray())==Hash(raw));return Read(shader,t,new Level{level=0,width=4,height=4,points=ps.ToArray()});
   }finally{Destroy(t);}
 }
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;string root=null;bool ready=false;
   try{using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-private");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready"),"WM01_READY_V1");ready=true;Debug.Log("WM01_PHASE:ready_written");
   }catch(Exception){Debug.Log("WM01_PHASE:ready_write_failed");}
   if(!ready){Application.Quit(2);yield break;}
   float deadline=Time.realtimeSinceStartup+300;string input=Path.Combine(root,"input.json");while(!File.Exists(input)&&Time.realtimeSinceStartup<deadline)yield return null;
   if(!File.Exists(input)){Application.Quit(2);yield break;}
   var r=new Receipt{unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded,compute_supported=SystemInfo.supportsComputeShaders};
   AssetBundle pack=null;
   try{
     r.phase="environment";using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     string dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&!r.graphics_multi_threaded&&r.compute_supported&&r.backend=="Vulkan"&&r.device_family=="lavapipe"&&r.guest_api==30&&r.unity_version=="2021.3.45f2");
     r.phase="input";Need(new FileInfo(input).Length>0&&new FileInfo(input).Length<=1024*1024);var data=File.ReadAllBytes(input);r.input_sha256=Hash(data);var q=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(data));
     Need(q!=null&&q.normal_gpu_probe&&q.items.Length==8&&!String.IsNullOrEmpty(q.run_id));r.run_id=q.run_id;
     var compute=Resources.Load<ComputeShader>("Wm01ReadMip");Need(compute!=null);r.phase="calibration";r.calibration=Calibrate(compute);
     r.phase="format_support";
     r.astc4_texture_supported=SystemInfo.SupportsTextureFormat(TextureFormat.ASTC_4x4);
     r.astc6_texture_supported=SystemInfo.SupportsTextureFormat(TextureFormat.ASTC_6x6);
     r.astc4_sample_supported=SystemInfo.IsFormatSupported(GraphicsFormat.RGBA_ASTC4X4_UNorm,FormatUsage.Sample);
     r.astc6_sample_supported=SystemInfo.IsFormatSupported(GraphicsFormat.RGBA_ASTC6X6_UNorm,FormatUsage.Sample);
     Need(r.astc4_texture_supported&&r.astc6_texture_supported&&r.astc4_sample_supported&&r.astc6_sample_supported);
     r.phase="bundle";string path=Path.Combine(root,"bundle");Need(new FileInfo(path).Length>0&&new FileInfo(path).Length<=128L*1024*1024);r.bundle_sha256=HashFile(path);Need(r.bundle_sha256==q.bundle_sha256);
     pack=AssetBundle.LoadFromFile(path);Need(pack!=null&&!pack.isStreamedSceneAssetBundle&&pack.GetAllAssetNames().Length==8);
     r.phase="native";var seen=new HashSet<Texture2D>();
     foreach(var x in q.items){
       Need(x.label=="wm01_astc_"+x.case_index+"_"+x.block&&(x.block==4||x.block==6)&&x.case_index>=0&&x.case_index<4&&x.levels.Length==x.mips);
       var format=x.block==4?TextureFormat.ASTC_4x4:TextureFormat.ASTC_6x6;
       var gf=x.block==4?GraphicsFormat.RGBA_ASTC4X4_UNorm:GraphicsFormat.RGBA_ASTC6X6_UNorm;
       Need((int)format==x.format);
       var t=pack.LoadAsset<Texture2D>("assets/"+x.label+".asset");Need(t!=null&&seen.Add(t));
       var row=new Row{label=x.label,geometry_exact=t.isReadable&&t.width==x.width&&t.height==x.height&&t.mipmapCount==x.mips&&t.format==format&&t.graphicsFormat==gf&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat),sampler_exact=Match(t,x.sampler),raw_exact=Hash(t.GetRawTextureData<byte>().ToArray())==x.sha256};r.items.Add(row);Need(row.geometry_exact&&row.sampler_exact&&row.raw_exact);
       for(int i=0;i<x.mips;i++){var level=x.levels[i];Need(level.level==i&&level.width==Math.Max(1,x.width>>i)&&level.height==Math.Max(1,x.height>>i));row.levels.Add(new LevelRow{level=i,width=level.width,height=level.height,samples=Read(compute,t,level)});}
     }
     Need(r.items.Sum(x=>x.levels.Count)==82);pack.Unload(true);pack=null;r.bundle_unloaded=true;r.status="OBSERVED";r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}finally{if(pack!=null)pack.Unload(true);}
   try{Atomic(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));Debug.Log("WM01_PHASE:runtime_direct_raster_receipt");}catch(Exception){}
   deadline=Time.realtimeSinceStartup+180;while(!File.Exists(Path.Combine(root,"authored-pull-ack"))&&Time.realtimeSinceStartup<deadline)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{using(var p=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))using(var a=p.GetStatic<AndroidJavaObject>("currentActivity"))a.Call("finish");}));
 }
}
