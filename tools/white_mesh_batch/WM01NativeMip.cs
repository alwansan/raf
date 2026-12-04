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
   public string label,raw_sha256; public bool persistent_exact,geometry_exact,sampler_exact,raw_exact,deleted_exact;
   public List<WMLevel> levels=new List<WMLevel>();
 }
 [Serializable] public class WMReceipt {
   public string status="INCONCLUSIVE",phase="entry",run_id,backend,unity_version,failure_category;
   public bool private_guard,native_assets_removed;
   public List<WMRow> calibration=new List<WMRow>(),native=new List<WMRow>();
 }
 static WMRow WMRead(Item x,Texture2D t,ComputeShader compute){
   var row=new WMRow{label=x.label,raw_sha256=Sha(t.GetRawTextureData<byte>().ToArray())};
   foreach(var l in x.levels)row.levels.Add(new WMLevel{level=l.level,width=l.width,height=l.height,samples=Read(compute,t,l)});
   return row;
 }
 static WMRow WMNative(Item x,string priv,ComputeShader compute,bool save,int index){
   Need((x.format==10||x.format==12)&&SystemInfo.SupportsTextureFormat((TextureFormat)x.format));
   var raw=File.ReadAllBytes(Path.Combine(priv,x.raw_file));Need(Sha(raw)==x.raw_sha256);
   var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,x.mips,!x.srgb);
   string path="Assets/WM01Native"+index+".asset";bool created=false;
   try {
     t.LoadRawTextureData(raw);if(save)ApplySampler(t,x.source_sampler);t.Apply(false,false);
     Need(Sha(t.GetRawTextureData<byte>().ToArray())==x.raw_sha256);
     if(!save)return WMRead(x,t,compute);
     Need(!File.Exists(path)&&!File.Exists(path+".meta"));
     AssetDatabase.CreateAsset(t,path);created=true;AssetDatabase.SaveAssets();
     Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string guid,out long fid)&&fid==2800000&&!String.IsNullOrEmpty(guid));
     Resources.UnloadAsset(t);t=null;
     AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var s=AssetDatabase.LoadAssetAtPath<Texture2D>(path);Need(s!=null);
     WMRow row;
     try{
       row=WMRead(x,s,compute);
       row.persistent_exact=EditorUtility.IsPersistent(s)&&AssetDatabase.IsMainAsset(s)&&AssetDatabase.GetMainAssetTypeAtPath(path)==typeof(Texture2D)&&AssetDatabase.GetAssetPath(s)==path&&
         AssetDatabase.TryGetGUIDAndLocalFileIdentifier(s,out string g,out long id)&&g==guid&&id==fid;
       row.geometry_exact=s.isReadable&&s.width==x.width&&s.height==x.height&&s.mipmapCount==x.mips&&(int)s.format==x.format&&GraphicsFormatUtility.IsSRGBFormat(s.graphicsFormat)==x.srgb;
       row.sampler_exact=SamplerEqual(s,x.source_sampler);row.raw_exact=row.raw_sha256==x.raw_sha256;
       Need(row.persistent_exact&&row.geometry_exact&&row.sampler_exact&&row.raw_exact);
     }finally{Resources.UnloadAsset(s);}
     Need(AssetDatabase.DeleteAsset(path));created=false;
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     row.deleted_exact=!File.Exists(path)&&!File.Exists(path+".meta")&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid));
     Need(row.deleted_exact);return row;
   }finally{
     if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);
     if(created)AssetDatabase.DeleteAsset(path);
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
     r.phase="calibration";for(int i=0;i<c.calibration.Length;i++)r.calibration.Add(WMNative(c.calibration[i],priv,compute,false,i));
     r.phase="native";for(int i=0;i<c.items.Length;i++)r.native.Add(WMNative(c.items[i],priv,compute,true,i));
     r.native_assets_removed=Directory.GetFiles(Application.dataPath,"WM01Native*.asset*",SearchOption.AllDirectories).Length==0;Need(r.native_assets_removed);
     r.phase="complete";r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
