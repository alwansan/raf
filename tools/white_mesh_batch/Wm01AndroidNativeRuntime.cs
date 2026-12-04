// Runtime-only diagnostic; the input and bundle are private same-job files.
// Never emit original identifiers, sample values or asset bytes to logcat.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public sealed partial class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class Point { public int x,y; }
 [Serializable] public class Level { public int level,width,height;public Point[] points; }
 [Serializable] public class Sampler { public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w; }
 [Serializable] public class Item { public string label,raw_sha256,raw_hex;public int width,height,mips,format;public bool srgb;public Sampler source_sampler;public Level[] levels; }
 [Serializable] public class Slot { public string name,label;public bool is_null;public int[] uv_bits; }
 [Serializable] public class Mat { public string[] saved_keywords;public Slot[] slots; }
 [Serializable] public class BootInput { public string run_id,expected_backend; }
 [Serializable] public class BootReceipt { public string status="INCONCLUSIVE",phase="entry",run_id,input_sha256,unity_version,backend,failure_category,device_family;public bool android_player,linear,compute_supported,bc1_supported,bc3_supported,readback_exact; }
 [Serializable] public class DirectBinding {public int mesh,material,source_instances;}
 [Serializable] public class Input {public bool direct_source_raster;public DirectBinding[] direct_bindings; public string run_id,bundle_sha256,mesh_bundle_sha256,authored_loaded_mesh_sha256;public bool transport_control,mesh_probe,mesh_gpu_probe,mesh_raster_probe,mesh_raster_measurement,authored_mesh_calibration,authored_gpu_mesh,authored_loaded_mesh_draw,authored_original_helper;public int transport_bytes;public int[] mesh_ordinals;public Item[] items,calibration;public Mat[] materials; }
 [Serializable] public class LevelRow { public int level,width,height;public float[] samples; }
 [Serializable] public class TextureRow {
   public string label,raw_sha256;public int width,height,mips,format;public bool srgb,readable,device_format_supported,sampler_exact;
   public List<LevelRow> levels=new List<LevelRow>();
 }
 [Serializable] public class MatRow {public int ordinal,nonnull,declared_texture_slots,runtime_pointer_uv_exact;public bool shader_identity,keywords_exact;}
 [Serializable] public class Receipt {
   public string direct_raster_receipt_json;
   public string status="INCONCLUSIVE",phase="start",run_id,input_sha256,bundle_sha256,unity_version,backend,failure_category,device_family,mesh_receipt_json,raster_receipt_json,authored_mesh_receipt_json,authored_gpu_mesh_json,authored_loaded_mesh_json,authored_original_helper_json,authored_original_texture_route_json;
   public bool android_player,linear,compute_supported,shader_supported,bc1_supported,bc3_supported,transport_control;public int shader_passes,shader_properties,transport_bytes;
   public List<TextureRow> textures=new List<TextureRow>(),calibration=new List<TextureRow>();public List<MatRow> materials=new List<MatRow>();
 }
 // Missing partial implementation is fail-closed: mesh_receipt_json stays empty.
 partial void RunDirectRaster(string root,Input c,Receipt r,AssetBundle pack,Material[] materials,Shader shader);
 partial void RunMeshProbe(string root,Input c,Receipt r,Material[] materials,Shader shader);
 partial void RunOriginalRaster(string root,Receipt r,string meshSha,Mesh[] meshes,Material[] materials,Shader shader);
 partial void RunAuthoredMeshCalibration(Receipt r);
 partial void RunAuthoredGpuMesh(Receipt r);
 partial void RunAuthoredOriginalHelper(Receipt r,string root);
 partial void RunAuthoredLoadedMesh(Receipt r,string expectedSha,bool drawProbe,string privateRoot);
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 runtime gate");}
 static string Hash(byte[] data){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
 static string HashFile(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool SamplerExact(Texture2D t,Sampler s){return s!=null&&(int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;}
 static float[] ReadMip(ComputeShader s,Texture2D t,Level l){
   Need(l.points!=null&&l.points.Length>0&&l.points.Length<=64);
   var ps=l.points.Select(p=>new Vector2Int(p.x,p.y)).ToArray();
   Need(ps.All(p=>p.x>=0&&p.y>=0&&p.x<l.width&&p.y<l.height));
   var coords=new ComputeBuffer(ps.Length,8);var output=new ComputeBuffer(ps.Length,16);
   try{
     coords.SetData(ps);output.SetData(Enumerable.Repeat(new Vector4(-10,-10,-10,-10),ps.Length).ToArray());
     int k=s.FindKernel("ReadMip");s.SetTexture(k,"_Input",t);s.SetBuffer(k,"_Points",coords);s.SetBuffer(k,"_Output",output);
     s.SetInt("_Level",l.level);s.SetInt("_Count",ps.Length);s.Dispatch(k,(ps.Length+63)/64,1,1);
     var v=new Vector4[ps.Length];output.GetData(v);var result=new float[v.Length*4];
     for(int i=0;i<v.Length;i++){result[i*4]=v[i].x;result[i*4+1]=v[i].y;result[i*4+2]=v[i].z;result[i*4+3]=v[i].w;}
     Need(result.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)&&x>=0&&x<=1.0001f));
     return result;
   }finally{coords.Release();output.Release();}
 }
 static TextureRow Calibrate(ComputeShader compute,Item x,int ordinal){
   Need(x.label==(ordinal==0?"authored_bc1":"authored_bc3")&&x.format==(ordinal==0?10:12)&&x.srgb==(ordinal==1)&&x.width==8&&x.height==8&&x.mips==4&&x.levels.Length==4);
   Need(x.raw_hex!=null&&x.raw_hex.Length==(ordinal==0?112:224));
   var raw=new byte[x.raw_hex.Length/2];for(int n=0;n<raw.Length;n++)raw[n]=Convert.ToByte(x.raw_hex.Substring(n*2,2),16);
   Need(Hash(raw)==x.raw_sha256&&SystemInfo.SupportsTextureFormat((TextureFormat)x.format));
   var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,true,!x.srgb);
   try{
     t.LoadRawTextureData(raw);t.Apply(false,false);
     var row=new TextureRow{label=x.label,width=t.width,height=t.height,mips=t.mipmapCount,format=(int)t.format,srgb=GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat),readable=t.isReadable,device_format_supported=SystemInfo.SupportsTextureFormat((TextureFormat)x.format)};
     Need(row.readable&&row.device_format_supported&&row.width==8&&row.height==8&&row.mips==4&&row.format==x.format&&row.srgb==x.srgb);
     row.raw_sha256=Hash(t.GetRawTextureData<byte>().ToArray());Need(row.raw_sha256==x.raw_sha256);
     for(int i=0;i<x.levels.Length;i++){
       var l=x.levels[i];Need(l.level==i&&l.width==(8>>i)&&l.height==(8>>i)&&l.points.Length==l.width*l.height);
       row.levels.Add(new LevelRow{level=l.level,width=l.width,height=l.height,samples=ReadMip(compute,t,l)});
     }
     return row;
   }finally{Destroy(t);}
 }
 static void Mark(string s){Debug.Log("WM01_PHASE:"+s);}
 // Only the source-free preflight builder includes this TextAsset.
 // Original bundle mode has no embedded boot input and retains its host handshake.
 bool autonomousRequested;
 string autonomousRoot,autonomousInputHash;
 static void AtomicText(string path,string text){
   Need(!File.Exists(path)&&!File.Exists(path+".tmp"));
   File.WriteAllText(path+".tmp",text);File.Move(path+".tmp",path);
 }
 [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
 static void AuthoredBeforeScene(){
   var input=Resources.Load<TextAsset>("Wm01BootInput");
   if(input==null)return; // No source-free input in actual bundle mode.
   Mark("autonomous_before_scene");
   try{
     Need(Application.platform==RuntimePlatform.Android&&input.bytes.Length>0&&input.bytes.Length<=1024);
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir")){
       AtomicText(Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-before-scene"),Hash(input.bytes));
     }
     Mark("autonomous_before_scene_written");
   }catch(Exception){Mark("autonomous_before_scene_failed");}
 }
 void Awake(){
   Mark("component_awake");
   var input=Resources.Load<TextAsset>("Wm01BootInput");
   if(input==null)return;
   autonomousRequested=true;Mark("autonomous_selected");
   try{
     Need(Application.platform==RuntimePlatform.Android&&input.bytes.Length>0&&input.bytes.Length<=1024);
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir")){
       autonomousRoot=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-boot-autonomous");
     }
     Need(!Directory.Exists(autonomousRoot));Directory.CreateDirectory(autonomousRoot);
     var raw=input.bytes;autonomousInputHash=Hash(raw);
     var spec=JsonUtility.FromJson<BootInput>(System.Text.Encoding.UTF8.GetString(raw));
     Need(spec!=null&&!String.IsNullOrEmpty(spec.run_id));
     File.WriteAllBytes(Path.Combine(autonomousRoot,"boot-input.json"),raw);
     AtomicText(Path.Combine(autonomousRoot,"awake"),autonomousInputHash);
     Mark("autonomous_awake_written");
   }catch(Exception){autonomousRoot=null;Mark("autonomous_awake_failed");}
 }
 static string DeviceFamily(){
   var n=SystemInfo.graphicsDeviceName??"";
   if(n.IndexOf("SwiftShader",StringComparison.OrdinalIgnoreCase)>=0)return "swiftshader";
   if(n.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||n.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0)return "lavapipe";
   return "other_or_unknown";
 }
 static void BootOnly(string root,bool autonomous=false){
   Mark("boot_enter");
   var r=new BootReceipt{unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),
      android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,compute_supported=SystemInfo.supportsComputeShaders,
      bc1_supported=SystemInfo.SupportsTextureFormat(TextureFormat.DXT1),bc3_supported=SystemInfo.SupportsTextureFormat(TextureFormat.DXT5)};
   r.device_family=DeviceFamily();string target=Path.Combine(root,"boot-receipt.json");Texture2D t=null;
   try{
     Need(!File.Exists(target)&&!File.Exists(target+".tmp")&&!File.Exists(Path.Combine(root,"input.json"))&&!File.Exists(Path.Combine(root,"bundle")));
     r.phase="boot_input";Mark("boot_input");var path=Path.Combine(root,"boot-input.json");Need(new FileInfo(path).Length<=1024);
     var raw=File.ReadAllBytes(path);r.input_sha256=Hash(raw);var c=JsonUtility.FromJson<BootInput>(System.Text.Encoding.UTF8.GetString(raw));Need(c!=null&&!String.IsNullOrEmpty(c.run_id));r.run_id=c.run_id;
     Need(r.android_player&&r.unity_version=="2021.3.45f2"&&r.linear);
     // GLES is only a diagnostic lifecycle control. It never admits Vulkan
     // compute, BC payloads, source assets or the original runtime path.
     if(autonomous&&c.expected_backend=="OpenGLES3"){
       Need(r.backend=="OpenGLES3");
       r.status="OBSERVED_GLES3_LIFECYCLE_ONLY";r.phase="complete";Mark("gles3_lifecycle_observed");
     }else{
     Need((String.IsNullOrEmpty(c.expected_backend)||c.expected_backend=="Vulkan")&&r.backend=="Vulkan"&&r.compute_supported);
     r.phase="boot_compute";Mark("boot_compute");var compute=Resources.Load<ComputeShader>("Wm01ReadMip");Need(compute!=null);
     t=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
     t.SetPixels32(new[]{new Color32(255,0,0,255),new Color32(0,255,0,255),new Color32(0,0,255,255),new Color32(255,255,255,255)});t.Apply(false,false);
     var result=ReadMip(compute,t,new Level{level=0,width=2,height=2,points=new[]{new Point{x=0,y=0},new Point{x=1,y=0},new Point{x=0,y=1},new Point{x=1,y=1}}});
     var expected=new float[]{1,0,0,1,0,1,0,1,0,0,1,1,1,1,1,1};r.readback_exact=result.SequenceEqual(expected);Need(r.readback_exact);
     r.status="OBSERVED_BOOT_ONLY";r.phase="complete";Mark("boot_compute_exact");
     }
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{if(t!=null)Destroy(t);}
   try{Need(!File.Exists(target)&&!File.Exists(target+".tmp"));File.WriteAllText(target+".tmp",JsonUtility.ToJson(r));File.Move(target+".tmp",target);Mark("boot_receipt_written");}catch(Exception){Mark("boot_receipt_write_failed");}
   Application.Quit(r.status=="OBSERVED_BOOT_ONLY"||r.status=="OBSERVED_GLES3_LIFECYCLE_ONLY"?0:2);
 }
 IEnumerator Start(){
   Mark("start_enter");Application.runInBackground=true;
   yield return null;
   Mark("first_frame");
   if(autonomousRequested){
     if(String.IsNullOrEmpty(autonomousRoot)){Application.Quit(2);yield break;}
     try{AtomicText(Path.Combine(autonomousRoot,"first-frame"),autonomousInputHash);Mark("autonomous_first_frame_written");}
     catch(Exception){Mark("autonomous_first_frame_failed");Application.Quit(2);yield break;}
     BootOnly(autonomousRoot,true);yield break;
   }
   string root=null;
   bool ready=false;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir")){
       root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-private");
     }
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     string f=Path.Combine(root,"ready");
     Need(!File.Exists(f)&&!File.Exists(f+".tmp")&&!File.Exists(Path.Combine(root,"boot-input.json"))&&!File.Exists(Path.Combine(root,"input.json")));
     File.WriteAllText(f+".tmp","WM01_READY_V1");File.Move(f+".tmp",f);
     ready=true;Mark("ready_written");
   }catch(Exception){Mark("ready_write_failed");}
   if(!ready){Application.Quit(2);yield break;}
   float deadline=Time.realtimeSinceStartup+300;
   while(!File.Exists(Path.Combine(root,"boot-input.json"))&&!File.Exists(Path.Combine(root,"input.json"))&&Time.realtimeSinceStartup<deadline)yield return null;
   bool boot=File.Exists(Path.Combine(root,"boot-input.json")),actual=File.Exists(Path.Combine(root,"input.json"));
   if(boot==actual){Mark("input_missing_or_ambiguous");Application.Quit(2);yield break;}
   Mark("input_seen");
   if(boot){BootOnly(root);yield break;}
   string dest=Path.Combine(root,"receipt.json");var r=new Receipt{unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),device_family=DeviceFamily(),
     android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,compute_supported=SystemInfo.supportsComputeShaders,
     bc1_supported=SystemInfo.SupportsTextureFormat(TextureFormat.DXT1),bc3_supported=SystemInfo.SupportsTextureFormat(TextureFormat.DXT5)};
   AssetBundle pack=null;
   try{
     Need(Directory.Exists(root)&&!File.Exists(dest)&&!File.Exists(dest+".tmp"));
     r.phase="input";var inputPath=Path.Combine(root,"input.json");var bundlePath=Path.Combine(root,"bundle");
     var info=new FileInfo(inputPath);Need(info.Exists&&info.Length>0&&info.Length<=2*1024*1024);
     var raw=File.ReadAllBytes(inputPath);r.input_sha256=Hash(raw);var c=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(raw));
     Need(c!=null&&!String.IsNullOrEmpty(c.run_id));r.run_id=c.run_id;
     Need(!c.direct_source_raster||(!c.transport_control&&!c.mesh_probe&&c.direct_bindings!=null&&c.direct_bindings.Length==17));
     Need(!c.mesh_gpu_probe||c.mesh_probe);
     Need(!c.mesh_raster_probe||c.mesh_gpu_probe);
     Need(!c.mesh_raster_measurement||(c.mesh_gpu_probe&&!c.mesh_raster_probe));
     Need(c.mesh_probe?(!c.transport_control&&c.mesh_ordinals!=null&&c.mesh_ordinals.Length==4&&!String.IsNullOrEmpty(c.mesh_bundle_sha256)):(String.IsNullOrEmpty(c.mesh_bundle_sha256)&&(c.mesh_ordinals==null||c.mesh_ordinals.Length==0)&&!File.Exists(Path.Combine(root,"mesh-bundle"))));
     Need((!c.authored_mesh_calibration&&!c.authored_gpu_mesh&&String.IsNullOrEmpty(c.authored_loaded_mesh_sha256))||c.transport_control);
     Need(String.IsNullOrEmpty(c.authored_loaded_mesh_sha256)||c.authored_gpu_mesh);
     Need(!c.authored_loaded_mesh_draw||!String.IsNullOrEmpty(c.authored_loaded_mesh_sha256));
     Need(!c.authored_original_helper||c.transport_control);
     var bi=new FileInfo(bundlePath);Need(bi.Exists&&bi.Length>0&&bi.Length<=512L*1024*1024);
     r.bundle_sha256=HashFile(bundlePath);Need(r.bundle_sha256==c.bundle_sha256);
     r.phase="environment";Need(r.android_player&&r.unity_version=="2021.3.45f2"&&r.backend=="Vulkan"&&r.linear&&r.compute_supported);
     if(c.transport_control){
       // Source-free byte-transfer control. Never load payload as AssetBundle
       // or grant any original material, GPU oracle or renderer credit.
       r.phase="transport_control";
       Need(c.transport_bytes==5500000&&bi.Length==c.transport_bytes&&
            c.items!=null&&c.items.Length==0&&c.materials!=null&&c.materials.Length==0&&
            c.calibration!=null&&c.calibration.Length==0);
       r.transport_control=true;r.transport_bytes=c.transport_bytes;
       if(c.authored_mesh_calibration){r.phase="authored_mesh_calibration";Mark("authored_mesh_calibration");RunAuthoredMeshCalibration(r);Need(!String.IsNullOrEmpty(r.authored_mesh_receipt_json));}
       if(c.authored_gpu_mesh){r.phase="authored_gpu_mesh";Mark("authored_gpu_mesh");RunAuthoredGpuMesh(r);Need(!String.IsNullOrEmpty(r.authored_gpu_mesh_json));}
       if(c.authored_original_helper){Mark("authored_original_helper");RunAuthoredOriginalHelper(r,root);Need(!String.IsNullOrEmpty(r.authored_original_helper_json));}
       if(!String.IsNullOrEmpty(c.authored_loaded_mesh_sha256)){r.phase="authored_loaded_mesh";Mark("authored_loaded_mesh");RunAuthoredLoadedMesh(r,c.authored_loaded_mesh_sha256,c.authored_loaded_mesh_draw,root);Need(!String.IsNullOrEmpty(r.authored_loaded_mesh_json));}
       r.status="OBSERVED_TRANSPORT_ONLY";r.phase="complete";Mark("runtime_transport_control_exact");
     }else{
     Need(c.transport_bytes==0);
     Need(c.items!=null&&c.items.Length==12&&c.materials!=null&&c.materials.Length==5&&c.items.Select(x=>x.label).Distinct().Count()==12);
     Need(r.bc1_supported&&r.bc3_supported);
     r.phase="calibration";Mark("runtime_calibration");Need(c.calibration!=null&&c.calibration.Length==2);
     var compute=Resources.Load<ComputeShader>("Wm01ReadMip");Need(compute!=null);
     for(int i=0;i<2;i++)r.calibration.Add(Calibrate(compute,c.calibration[i],i));
     r.phase="bundle_load";Mark("runtime_bundle_load");pack=AssetBundle.LoadFromFile(bundlePath);Need(pack!=null);Mark("runtime_bundle_loaded");
     var sh=pack.LoadAsset<Shader>("wm01_shader");Need(sh!=null);
     r.shader_supported=sh.isSupported;r.shader_passes=sh.passCount;r.shader_properties=sh.GetPropertyCount();
     Need(r.shader_supported&&r.shader_passes==4&&r.shader_properties==16);
     var byLabel=new Dictionary<string,Texture2D>();
     r.phase="native_texture";Mark("runtime_native_texture");
     for(int i=0;i<c.items.Length;i++){
       var x=c.items[i];Need(x.format==10||x.format==12);var t=pack.LoadAsset<Texture2D>("wm01_native"+i);Need(t!=null&&!byLabel.ContainsValue(t));byLabel.Add(x.label,t);
       var row=new TextureRow{label=x.label,width=t.width,height=t.height,mips=t.mipmapCount,format=(int)t.format,srgb=GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat),
         readable=t.isReadable,device_format_supported=SystemInfo.SupportsTextureFormat((TextureFormat)x.format),sampler_exact=SamplerExact(t,x.source_sampler)};
       r.textures.Add(row);
       Need(row.device_format_supported&&row.readable&&row.width==x.width&&row.height==x.height&&row.mips==x.mips&&row.format==x.format&&row.srgb==x.srgb&&row.sampler_exact);
       row.raw_sha256=Hash(t.GetRawTextureData<byte>().ToArray());Need(row.raw_sha256==x.raw_sha256&&x.levels.Length==x.mips);
       foreach(var l in x.levels)row.levels.Add(new LevelRow{level=l.level,width=l.width,height=l.height,samples=ReadMip(compute,t,l)});
     }
     r.phase="materials";Mark("runtime_materials");
     var seen=new HashSet<Material>();var admittedMaterials=new Material[c.materials.Length];
     for(int i=0;i<c.materials.Length;i++){
       var spec=c.materials[i];var m=pack.LoadAsset<Material>("wm01_material"+i);Need(m!=null&&seen.Add(m));admittedMaterials[i]=m;
       var row=new MatRow{ordinal=i,shader_identity=m.shader==sh,keywords_exact=m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(spec.saved_keywords)};
       r.materials.Add(row);Need(row.shader_identity&&row.keywords_exact);
       foreach(var slot in spec.slots){
         if(slot.is_null)continue; // Runtime defaults are not proof of saved null PPtr.
         row.nonnull++;int p=sh.FindPropertyIndex(slot.name);
         Need(p>=0&&sh.GetPropertyType(p)==ShaderPropertyType.Texture);row.declared_texture_slots++;
         var scale=m.GetTextureScale(slot.name);var offset=m.GetTextureOffset(slot.name);
         Need(slot.uv_bits.Length==4&&m.GetTexture(slot.name)==byLabel[slot.label]&&Bits(scale.x)==slot.uv_bits[0]&&Bits(scale.y)==slot.uv_bits[1]&&Bits(offset.x)==slot.uv_bits[2]&&Bits(offset.y)==slot.uv_bits[3]);
         row.runtime_pointer_uv_exact++;
       }
     }
     Need(r.textures.Count==12&&r.materials.Count==5&&r.materials.Sum(x=>x.runtime_pointer_uv_exact)==29);
     if(c.direct_source_raster){r.phase="direct_raster";Mark("runtime_direct_raster");RunDirectRaster(root,c,r,pack,admittedMaterials,sh);Need(!String.IsNullOrEmpty(r.direct_raster_receipt_json));}
     if(c.mesh_probe){r.phase="mesh_readback";Mark("runtime_mesh_readback");RunMeshProbe(root,c,r,admittedMaterials,sh);Need(!String.IsNullOrEmpty(r.mesh_receipt_json));}
     r.phase="complete";r.status="OBSERVED";
     }
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{if(pack!=null&&String.IsNullOrEmpty(r.direct_raster_receipt_json))pack.Unload(true);}
   try{if(Directory.Exists(root)&&!File.Exists(dest)&&!File.Exists(dest+".tmp")){File.WriteAllText(dest+".tmp",JsonUtility.ToJson(r));File.Move(dest+".tmp",dest);}}
   catch(Exception){}
   // Keep authored file-transfer controls alive until the bounded host acknowledgement.
   // Original raster captures use the same bounded acknowledgement; non-raster shutdown unchanged.
   if((r.transport_control&&(!String.IsNullOrEmpty(r.authored_loaded_mesh_json)||!String.IsNullOrEmpty(r.authored_original_helper_json)))||!String.IsNullOrEmpty(r.raster_receipt_json)||!String.IsNullOrEmpty(r.direct_raster_receipt_json)){
     float pullDeadline=Time.realtimeSinceStartup+45;
     string ack=Path.Combine(root,"authored-pull-ack");
     while(!File.Exists(ack)&&Time.realtimeSinceStartup<pullDeadline)yield return null;
   }
   if(pack!=null&&!String.IsNullOrEmpty(r.direct_raster_receipt_json))pack.Unload(true);
   Application.Quit(r.status=="OBSERVED"||r.status=="OBSERVED_TRANSPORT_ONLY"?0:2);
 }
}
