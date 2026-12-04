// Isolated non-destructive clone transaction; original PNGs remain imported.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class CloneInput {
   public string run_id;public Item[] items,native_items,calibration;public Blob shader;
   public RankInput[] materials;public string[] fixed_files;
 }
 [Serializable] public class CloneLevel {public int level,width,height;public float[] samples;}
 [Serializable] public class CloneRow {
   public string label,raw_sha256,asset_sha256,meta_sha256;public bool native_identity_exact,sampler_exact,raw_exact,png_preserved;
   public List<CloneLevel> levels=new List<CloneLevel>();
 }
 [Serializable] public class CloneReceipt {
   public string status="INCONCLUSIVE",phase="entry",run_id,backend,unity_version,failure_category;
   public bool private_guard,rollback_files_exact,native_clones_removed,original_pngs_preserved,transfer_serialization_restored;
   public string transfer_folder_meta_sha;
   public int shader_errors;
   public List<RankRow> a=new List<RankRow>(),b=new List<RankRow>(),restored=new List<RankRow>();
   public List<CloneRow> native=new List<CloneRow>(),calibration=new List<CloneRow>();
 }
 static void ClonePhase(CloneReceipt r,string priv,string run,string p){r.phase=p;RankProbeCheckpoint(priv,run,"clone-"+p);}
 static bool CloneOriginal(Item x,string root){
   string p=Path.Combine(root,x.asset_path);
   var t=LoadIdentity(x.asset_path,x);
   bool exact=Sha(File.ReadAllBytes(p))==x.png_sha256&&Sha(File.ReadAllBytes(p+".meta"))==x.meta_sha256;
   Resources.UnloadAsset(t);return exact;
 }
 static CloneRow CloneRead(Item x,Texture2D t,ComputeShader compute){
   var row=new CloneRow{label=x.label,raw_sha256=Sha(t.GetRawTextureData<byte>().ToArray())};
   foreach(var l in x.levels)row.levels.Add(new CloneLevel{level=l.level,width=l.width,height=l.height,samples=Read(compute,t,l)});
   return row;
 }
 static CloneRow CloneCalibration(Item x,string priv,ComputeShader compute){
   var raw=File.ReadAllBytes(Path.Combine(priv,x.raw_file));Need(Sha(raw)==x.raw_sha256);
   var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,x.mips,!x.srgb);
   try{t.LoadRawTextureData(raw);t.Apply(false,false);return CloneRead(x,t,compute);}
   finally{UnityEngine.Object.DestroyImmediate(t);}
 }
 static CloneRow CloneCreate(Item original,Item x,string root,string priv,ComputeShader compute){
   Need(original.guid!=x.guid&&original.label==x.label&&CloneOriginal(original,root));
   string np=RankNativePath(x),p=Path.Combine(root,np);
   Need(np.StartsWith("Assets/GTNative/",StringComparison.Ordinal)&&!File.Exists(p)&&!File.Exists(p+".meta")&&
     String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid))&&(x.format==10||x.format==12)&&x.mips>=1&&SystemInfo.SupportsTextureFormat((TextureFormat)x.format));
   var raw=File.ReadAllBytes(Path.Combine(priv,x.raw_file));Need(Sha(raw)==x.raw_sha256);
   var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,x.mips,!x.srgb);
   try{
     t.name="NativeTexture";t.LoadRawTextureData(raw);ApplySampler(t,x.source_sampler);t.Apply(false,false);
     Need(Sha(t.GetRawTextureData<byte>().ToArray())==x.raw_sha256);
     AssetDatabase.CreateAsset(t,np);AssetDatabase.SaveAssets();
     string generated=AssetDatabase.AssetPathToGUID(np);
     Need(generated!=original.guid&&generated!=x.guid);
     Resources.UnloadAsset(t);t=null;
     SwapGeneratedMetaGuid(p+".meta",generated,x.guid);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);RankImport(np);
     var saved=LoadIdentity(np,x);
     try{
       var row=CloneRead(x,saved,compute);
       row.native_identity_exact=EditorUtility.IsPersistent(saved)&&AssetDatabase.IsMainAsset(saved)&&
         AssetDatabase.GetMainAssetTypeAtPath(np)==typeof(Texture2D)&&AssetDatabase.GetAssetPath(saved)==np&&saved.isReadable&&
         saved.width==x.width&&saved.height==x.height&&saved.mipmapCount==x.mips&&(int)saved.format==x.format&&
         GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)==x.srgb;
       row.sampler_exact=SamplerEqual(saved,x.source_sampler);row.raw_exact=row.raw_sha256==x.raw_sha256;
       row.png_preserved=CloneOriginal(original,root);
       Need(row.native_identity_exact&&row.sampler_exact&&row.raw_exact&&row.png_preserved);
       return row;
     }finally{Resources.UnloadAsset(saved);}
   }finally{if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);}
 }
 static void TransferCapture(CloneInput cfg,CloneReceipt r,string root,string priv){
   string dir=Path.Combine(priv,"transfer-native");Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
   string folder=Path.Combine(root,"Assets/GTNative.meta");Need(File.Exists(folder));
   byte[] fb=File.ReadAllBytes(folder);Need(fb.Length>0&&fb.Length<=4194304);
   File.WriteAllBytes(Path.Combine(dir,"folder.meta"),fb);r.transfer_folder_meta_sha=Sha(fb);
   Need(r.native.Count==cfg.native_items.Length);
   for(int i=0;i<cfg.native_items.Length;i++){
     var x=cfg.native_items[i];var row=r.native[i];string path=RankNativePath(x),p=Path.Combine(root,path);
     Need(row.label==x.label&&row.raw_exact&&row.sampler_exact&&row.native_identity_exact&&row.png_preserved);
     var t=LoadIdentity(path,x);
     try{Need(EditorUtility.IsPersistent(t)&&AssetDatabase.IsMainAsset(t)&&Sha(t.GetRawTextureData<byte>().ToArray())==x.raw_sha256&&SamplerEqual(t,x.source_sampler));}
     finally{Resources.UnloadAsset(t);}
     byte[] raw=File.ReadAllBytes(p),mb=File.ReadAllBytes(p+".meta");
     Need(raw.Length>0&&raw.Length<=16777216&&mb.Length>0&&mb.Length<=4194304);
     File.WriteAllBytes(Path.Combine(dir,i+".asset"),raw);File.WriteAllBytes(Path.Combine(dir,i+".asset.meta"),mb);
     row.asset_sha256=Sha(raw);row.meta_sha256=Sha(mb);
   }
 }
 static List<RankRow> CloneObserve(CloneInput cfg,string root,bool native){
   var rows=new List<RankRow>();
   foreach(var m in cfg.materials){
     m.shader=cfg.shader;m.items=native?cfg.native_items:cfg.items;
     rows.Add(RankObserve(m,root,native));
   }return rows;
 }
 static bool CloneMaterialFiles(CloneInput c,string root){
   return c.materials.All(m=>Sha(File.ReadAllBytes(Path.Combine(root,m.material.asset_path)))==m.material.sha256&&
     Sha(File.ReadAllBytes(Path.Combine(root,m.material.asset_path)+".meta"))==m.material.meta_sha256);
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CloneReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     ClonePhase(r,priv,run,"entry");ClonePhase(r,priv,run,"environment");
     Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     ClonePhase(r,priv,run,"guard");Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var c=JsonUtility.FromJson<CloneInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     Need(c!=null&&c.run_id==run&&c.items.Length==12&&c.native_items.Length==12&&c.materials.Length==5&&c.fixed_files.Length==5&&c.calibration.Length==2);
     Need(c.items.Select(i=>i.guid).Concat(c.native_items.Select(i=>i.guid)).Distinct().Count()==24);
     string root=Directory.GetParent(Application.dataPath).FullName;
     ClonePhase(r,priv,run,"stage");
     StageBlob(c.shader,root,priv);foreach(var i in c.items)Stage(i,root,priv);
     foreach(var m in c.materials)StageBlob(m.material,root,priv);
     Directory.CreateDirectory(Path.Combine(root,"Assets","GTNative"));
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);
     Need(RankId(sh,c.shader)&&sh.isSupported&&sh.passCount==4&&sh.GetPropertyCount()==16);
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");Need(r.shader_errors==0);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     foreach(var cal in c.calibration)r.calibration.Add(CloneCalibration(cal,priv,compute));
     ClonePhase(r,priv,run,"material_A");
     r.a=CloneObserve(c,root,false);Need(r.a.All(RankAccepted)&&c.items.All(x=>CloneOriginal(x,root)));
     var serialization=EditorSettings.serializationMode;
     try{
       EditorSettings.serializationMode=SerializationMode.ForceText;
       ClonePhase(r,priv,run,"native_B");
       for(int i=0;i<c.items.Length;i++)r.native.Add(CloneCreate(c.items[i],c.native_items[i],root,priv,compute));
       for(int i=0;i<c.materials.Length;i++){
         var m=c.materials[i];var fix=File.ReadAllBytes(Path.Combine(priv,c.fixed_files[i]));
         Need(Sha(fix)==m.fixed_sha256);File.WriteAllBytes(Path.Combine(root,m.material.asset_path),fix);
       }
       ClonePhase(r,priv,run,"material_B");r.b=CloneObserve(c,root,true);
       r.original_pngs_preserved=c.items.All(x=>CloneOriginal(x,root));
       Need(r.b.All(RankAccepted)&&r.original_pngs_preserved);
       TransferCapture(c,r,root,priv);
     }finally{
       EditorSettings.serializationMode=serialization;r.transfer_serialization_restored=EditorSettings.serializationMode==serialization;
       string last=r.phase;ClonePhase(r,priv,run,"rollback_A");
       foreach(var m in c.materials)File.WriteAllBytes(Path.Combine(root,m.material.asset_path),File.ReadAllBytes(Path.Combine(priv,m.material.blob)));
       AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
       foreach(var x in c.native_items){
         string np=RankNativePath(x);if(File.Exists(Path.Combine(root,np)))Need(AssetDatabase.DeleteAsset(np));
       }
       AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
       r.native_clones_removed=c.native_items.All(x=>!File.Exists(Path.Combine(root,RankNativePath(x)))&&
         !File.Exists(Path.Combine(root,RankNativePath(x))+".meta")&&
         String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(RankNativePath(x),AssetPathToGUIDOptions.OnlyExistingAssets))&&AssetDatabase.LoadAssetAtPath<Texture2D>(RankNativePath(x))==null&&(String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(x.guid))||AssetDatabase.GUIDToAssetPath(x.guid)==RankNativePath(x)));
       r.rollback_files_exact=CloneMaterialFiles(c,root)&&c.items.All(x=>CloneOriginal(x,root));
       ClonePhase(r,priv,run,"material_restored");r.restored=CloneObserve(c,root,false);
       Need(r.native_clones_removed&&r.rollback_files_exact&&r.restored.All(RankAccepted)&&r.transfer_serialization_restored);r.phase=last;
     }
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");Need(r.shader_errors==0);
     ClonePhase(r,priv,run,"complete");r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
