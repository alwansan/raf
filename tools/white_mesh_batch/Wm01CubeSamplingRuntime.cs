// Source-free player; the authenticated cube bundle arrives only via private ADB.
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
 [Serializable] class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] class Item {public string label,sha256;public int format,bytes;public int[] slices;}
 [Serializable] class Input {public string run_id,bundle_sha256;public Sampler sampler;public Item[] items;}
 [Serializable] class Row {public string label,raw_base64;public bool raw_storage_exact,sampler_restored,format_exact;}
 [Serializable] class Receipt {public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category,input_sha256;public int guest_api;public bool android_player,linear,bc6h_supported,half_supported,graphics_multi_threaded,authored_control_pass,bundle_sha_exact;public List<Row> rows=new List<Row>();}
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 cube sample");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool Match(Cubemap c,Sampler s){return (int)c.filterMode==s.filter_mode&&c.anisoLevel==s.aniso&&Bits(c.mipMapBias)==s.mip_bias_bits&&(int)c.wrapModeU==s.wrap_u&&(int)c.wrapModeV==s.wrap_v&&(int)c.wrapModeW==s.wrap_w;}
 static byte[] Capture(Cubemap c,Material mat,int mips){
   int w=6*mips;var rt=new RenderTexture(w,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);rt.filterMode=FilterMode.Point;
   var cpu=new Texture2D(w,1,TextureFormat.RGBAFloat,false,true);var prev=RenderTexture.active;
   try{
     Need(rt.Create()&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);
     mat.SetTexture("_Cube",c);mat.SetFloat("_MipCount",mips);Graphics.Blit(Texture2D.blackTexture,rt,mat,0);
     RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,w,1),0,0,false);cpu.Apply(false,false);
     var raw=cpu.GetRawTextureData<byte>().ToArray();Need(raw.Length==w*16);return raw;
   }finally{RenderTexture.active=prev;mat.SetTexture("_Cube",null);rt.Release();Destroy(rt);Destroy(cpu);}
 }
 static bool Calibration(Material mat){
   var c=new Cubemap(4,TextureFormat.RGBAHalf,3);c.filterMode=FilterMode.Point;c.anisoLevel=0;
   try{
     // Every face and mip receives a distinct exactly representable half-float red.
     for(int f=0;f<6;f++)for(int m=0;m<3;m++){
       int w=Math.Max(1,4>>m);var data=new ushort[w*w*4];
       ushort v=(ushort)(0x3c00+16*(f*3+m));
       for(int i=0;i<w*w;i++){data[4*i]=v;data[4*i+1]=0x3800;data[4*i+2]=0x4000;data[4*i+3]=0x3c00;}
       c.SetPixelData(data,m,(CubemapFace)f,0);
     }
     c.Apply(false,false);var a=Capture(c,mat,3);Need(a.SequenceEqual(Capture(c,mat,3)));
     for(int j=0;j<18;j++)Need(BitConverter.ToSingle(a,j*16)==1f+j/64f&&BitConverter.ToSingle(a,j*16+4)==.5f&&BitConverter.ToSingle(a,j*16+8)==2f&&BitConverter.ToSingle(a,j*16+12)==1f);
     return true;
   }finally{Destroy(c);}
 }
 static Row Observe(Cubemap c,Item x,Sampler sampler,Material mat,string label){
   Need(c!=null&&c.isReadable&&c.width==128&&c.height==128&&c.mipmapCount==8&&(int)c.format==x.format&&Match(c,sampler)&&x.slices.Length==48);
   Need(c.graphicsFormat==(x.format==24?GraphicsFormat.RGB_BC6H_UFloat:GraphicsFormat.R16G16B16A16_SFloat));
   using(var ms=new MemoryStream()){
     for(int f=0;f<6;f++)for(int m=0;m<8;m++){var b=c.GetPixelData<byte>(m,(CubemapFace)f).ToArray();Need(b.Length==x.slices[f*8+m]);ms.Write(b,0,b.Length);}
     Need(ms.Length==x.bytes&&Hash(ms.ToArray())==x.sha256);
   }
   var old=c.filterMode;var aniso=c.anisoLevel;var bias=c.mipMapBias;byte[] raw;
   try{c.filterMode=FilterMode.Point;c.anisoLevel=0;c.mipMapBias=0;Need(c.filterMode==FilterMode.Point);raw=Capture(c,mat,8);Need(raw.SequenceEqual(Capture(c,mat,8)));}
   finally{c.filterMode=old;c.anisoLevel=aniso;c.mipMapBias=bias;}
   Need(Match(c,sampler));return new Row{label=label,raw_base64=Convert.ToBase64String(raw),raw_storage_exact=true,sampler_restored=true,format_exact=true};
 }
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;AssetBundle bundle=null;Material mat=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var boot=Resources.Load<TextAsset>("Wm01BootInput");Need(boot!=null);
     var q=JsonUtility.FromJson<BootInput>(boot.text);Need(q!=null&&!String.IsNullOrEmpty(q.run_id)&&q.expected_backend=="Vulkan");r.run_id=q.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";
     r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&!r.graphics_multi_threaded);
     foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;
     r.phase="capability";r.bc6h_supported=SystemInfo.SupportsTextureFormat(TextureFormat.BC6H)&&SystemInfo.IsFormatSupported(GraphicsFormat.RGB_BC6H_UFloat,FormatUsage.Sample);
     r.half_supported=SystemInfo.SupportsTextureFormat(TextureFormat.RGBAHalf)&&SystemInfo.IsFormatSupported(GraphicsFormat.R16G16B16A16_SFloat,FormatUsage.Sample);
     Need(r.half_supported&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat));
     var shader=Resources.Load<Shader>("Wm01CubeProbe");Need(shader!=null&&shader.isSupported);mat=new Material(shader);
     r.phase="calibration";r.authored_control_pass=Calibration(mat);Need(r.authored_control_pass);
     r.phase="bundle";string dirPath=Path.Combine(Path.GetDirectoryName(root),"wm01-cube-input");
     var input=File.ReadAllBytes(Path.Combine(dirPath,"input.json"));r.input_sha256=Hash(input);var p=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(input));
     Need(p!=null&&p.run_id==r.run_id&&p.sampler!=null&&p.items.Length==2&&p.items[0].format==24&&p.items[1].format==17);
     var raw=File.ReadAllBytes(Path.Combine(dirPath,"bundle"));Need(raw.Length>0&&raw.Length<=8*1024*1024&&Hash(raw)==p.bundle_sha256);r.bundle_sha_exact=true;
     bundle=AssetBundle.LoadFromMemory(raw);Need(bundle!=null);
     var h=bundle.LoadAsset<Cubemap>("Assets/wm01_cube_rgba_half.asset");Need(h!=null);r.phase="sample";
     r.rows.Add(Observe(h,p.items[1],p.sampler,mat,"half_a"));
     if(r.bc6h_supported){var b=bundle.LoadAsset<Cubemap>("Assets/wm01_cube_bc6h.asset");Need(b!=null);r.rows.Add(Observe(b,p.items[0],p.sampler,mat,"bc6h_b"));}
     r.rows.Add(Observe(h,p.items[1],p.sampler,mat,"half_a2"));Need(r.rows.First().raw_base64==r.rows.Last().raw_base64);
     r.status="OBSERVED";r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{if(mat!=null)Destroy(mat);if(bundle!=null)bundle.Unload(true);}
   if(root!=null&&Directory.Exists(root)){try{File.WriteAllText(Path.Combine(root,"receipt.json.tmp"),JsonUtility.ToJson(r));File.Move(Path.Combine(root,"receipt.json.tmp"),Path.Combine(root,"receipt.json"));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;
   while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }
 }
}
