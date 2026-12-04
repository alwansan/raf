#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class WMLevel {public int level,width,height; public float[] samples;}
 [Serializable] public class WMRow {
   public string label,raw_sha256,deleted_guid_lookup; public bool persistent_exact,geometry_exact,sampler_exact,raw_exact,deleted_exact;
   public List<WMLevel> levels=new List<WMLevel>();
 }
 [Serializable] public class WMProgress {
   public string phase="entry",failure_category;
   public int index,format;
   public bool completed,cleanup_exact,persistent_exact,geometry_exact,sampler_exact,raw_exact;
   public bool filter_exact,aniso_exact,bias_exact,wrap_u_exact,wrap_v_exact,wrap_w_exact;
   public string deleted_guid_lookup;
 }
 [Serializable] public class WMReceipt {
   public string status="INCONCLUSIVE",phase="entry",run_id,backend,unity_version,failure_category;
   public bool private_guard,native_assets_removed;
   public List<WMRow> calibration=new List<WMRow>(),native=new List<WMRow>();
   public List<WMProgress> progress=new List<WMProgress>();
 }
 static WMRow WMRead(Item x,Texture2D t,ComputeShader compute){
   var row=new WMRow{label=x.label,raw_sha256=Sha(t.GetRawTextureData<byte>().ToArray())};
   foreach(var l in x.levels)row.levels.Add(new WMLevel{level=l.level,width=l.width,height=l.height,samples=Read(compute,t,l)});
   return row;
 }
 static WMRow WMNative(Item x,string priv,ComputeShader compute,bool save,int index,WMProgress p){
   p.phase="format_support";
   Need((x.format==10||x.format==12)&&SystemInfo.SupportsTextureFormat((TextureFormat)x.format));
   p.phase="input_hash";var raw=File.ReadAllBytes(Path.Combine(priv,x.raw_file));Need(Sha(raw)==x.raw_sha256);
   p.phase="construct";var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,x.mips,!x.srgb);
   string path="Assets/WM01Native"+index+".asset";bool created=false;
   try {
     p.phase="load_raw";t.LoadRawTextureData(raw);
     p.phase="apply_sampler";if(save)ApplySampler(t,x.source_sampler);
     p.phase="apply_texture";t.Apply(false,false);
     p.phase="initial_raw_hash";Need(Sha(t.GetRawTextureData<byte>().ToArray())==x.raw_sha256);
     if(!save)return WMRead(x,t,compute);
     p.phase="fresh_asset";Need(!File.Exists(path)&&!File.Exists(path+".meta"));
     p.phase="save_asset";AssetDatabase.CreateAsset(t,path);created=true;AssetDatabase.SaveAssets();
     p.phase="saved_guid";Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string guid,out long fid)&&fid==2800000&&!String.IsNullOrEmpty(guid));
     p.phase="unload";Resources.UnloadAsset(t);t=null;
     p.phase="reimport";AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     p.phase="reload";var s=AssetDatabase.LoadAssetAtPath<Texture2D>(path);Need(s!=null);
     WMRow row;
     try{
       p.phase="gpu_readback";row=WMRead(x,s,compute);
       p.phase="saved_identity";
       row.persistent_exact=EditorUtility.IsPersistent(s)&&AssetDatabase.IsMainAsset(s)&&AssetDatabase.GetMainAssetTypeAtPath(path)==typeof(Texture2D)&&AssetDatabase.GetAssetPath(s)==path&&
         AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out string g,out long id)&&g==guid&&id==fid;
       row.geometry_exact=s.isReadable&&s.width==x.width&&s.height==x.height&&s.mipmapCount==x.mips&&(int)s.format==x.format&&GraphicsFormatUtility.IsSRGBFormat(s.graphicsFormat)==x.srgb;
       row.sampler_exact=SamplerEqual(s,x.source_sampler);row.raw_exact=row.raw_sha256==x.raw_sha256;
       p.persistent_exact=row.persistent_exact;p.geometry_exact=row.geometry_exact;p.sampler_exact=row.sampler_exact;p.raw_exact=row.raw_exact;
       p.filter_exact=(int)s.filterMode==x.source_sampler.filter_mode;p.aniso_exact=s.anisoLevel==x.source_sampler.aniso;
       p.bias_exact=Bits(s.mipMapBias)==x.source_sampler.mip_bias_bits;
       p.wrap_u_exact=(int)s.wrapModeU==x.source_sampler.wrap_u;p.wrap_v_exact=(int)s.wrapModeV==x.source_sampler.wrap_v;p.wrap_w_exact=(int)s.wrapModeW==x.source_sampler.wrap_w;
       Need(row.persistent_exact&&row.geometry_exact&&row.sampler_exact&&row.raw_exact);
     }finally{Resources.UnloadAsset(s);}
     p.phase="delete_asset";Need(AssetDatabase.DeleteAsset(path));created=false;
     p.phase="refresh_deleted";AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     p.phase="verify_deleted";
     // Unity can retain the deleted GUID-to-path cache until editor exit.
     // No existing asset, no object, no files, and no unexpected GUID path.
     string lookup=AssetDatabase.GUIDToAssetPath(guid);
     p.deleted_guid_lookup=row.deleted_guid_lookup=String.IsNullOrEmpty(lookup)?"empty":lookup==path?"cached_deleted_path":"unexpected_path";
     row.deleted_exact=!File.Exists(path)&&!File.Exists(path+".meta")&&
       String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets))&&
       AssetDatabase.LoadAssetAtPath<Texture2D>(path)==null&&row.deleted_guid_lookup!="unexpected_path";
     Need(row.deleted_exact);p.phase="complete";p.completed=true;return row;
   }finally{
     if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);
     if(created||File.Exists(path)||File.Exists(path+".meta"))AssetDatabase.DeleteAsset(path);
     if(save){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);p.cleanup_exact=!File.Exists(path)&&!File.Exists(path+".meta")&&String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets))&&AssetDatabase.LoadAssetAtPath<Texture2D>(path)==null;}
   }
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new WMReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     r.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var c=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(priv,"input.json")));
     Need(c!=null&&c.run_id==run&&c.items.Length==12&&c.calibration.Length==2);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     r.phase="calibration";for(int i=0;i<c.calibration.Length;i++)r.calibration.Add(WMNative(c.calibration[i],priv,compute,false,i,new WMProgress()));
     r.phase="native";
     for(int i=0;i<c.items.Length;i++){
       var p=new WMProgress{index=i,format=c.items[i].format};r.progress.Add(p);
       try{r.native.Add(WMNative(c.items[i],priv,compute,true,i,p));}
       catch(Exception e){p.failure_category=e.GetType().Name;}
       // Do not proceed after incomplete deletion, even on a failed asset.
       string path="Assets/WM01Native"+i+".asset";
       p.cleanup_exact=!File.Exists(path)&&!File.Exists(path+".meta")&&String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets))&&AssetDatabase.LoadAssetAtPath<Texture2D>(path)==null;
       Need(p.cleanup_exact);
     }
     r.native_assets_removed=Directory.GetFiles(Application.dataPath,"WM01Native*.asset*",SearchOption.AllDirectories).Length==0;Need(r.native_assets_removed);
     Need(r.native.Count==12&&r.progress.Count==12);
     r.phase="complete";r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
