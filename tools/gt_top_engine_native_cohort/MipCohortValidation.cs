// Full original Texture2D cohort, disposable isolated editor only.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class CohortItem : Item {
   public string source_name,route_class;public bool source_readable;
 }
 [Serializable] public class CohortSlot {
   public string name,guid,target_path;public int cls;public long file_id;public int[] uv_bits;
 }
 [Serializable] public class CohortMaterial : Blob {
   public string label,shader_guid;public long shader_file_id;public CohortSlot[] slots;
 }
 [Serializable] public class CohortInput {
   public string run_id;public CohortItem[] items;public Item[] calibration;
   public Blob shader;public CohortMaterial[] materials;
 }
 [Serializable] public class CohortTextureReceipt {
   public string label,phase="start",asset_sha256,meta_sha256,importer_kind;
   public bool persistent,main_asset,main_type,main_object,path_exact,name_exact,readable,sampler_exact;
   public Sampler saved_sampler;public Row row;
 }
 [Serializable] public class CohortSlotReceipt {
   public int cls,entries;public bool uv_exact;public string pointer="unobserved",runtime="unobserved";
 }
 [Serializable] public class CohortMatReceipt {
   public string label,phase="start";public bool material_identity,shader_identity,file_exact,meta_exact;
   public List<CohortSlotReceipt> slots=new List<CohortSlotReceipt>();
 }
 [Serializable] public class CohortReceipt {
   public string run_id,status="INCONCLUSIVE",phase="start",backend,unity_version,color_space,failure_category;
   public bool private_guard;
   public List<Row> calibration=new List<Row>();
   public List<CohortTextureReceipt> textures=new List<CohortTextureReceipt>();
   public List<CohortMatReceipt> materials=new List<CohortMatReceipt>();
 }
 static void InstallCohortTexture(CohortItem i,string priv,string root,ComputeShader compute,CohortTextureReceipt tr){
   tr.phase="source";Need(i.asset_path.StartsWith("Assets/GTNative/"+i.label+"/",StringComparison.Ordinal)&&i.asset_path.EndsWith(".asset",StringComparison.Ordinal));
   string target=Path.GetFullPath(Path.Combine(root,i.asset_path));
   Need(target.StartsWith(Path.Combine(root,"Assets","GTNative")+Path.DirectorySeparatorChar,StringComparison.Ordinal));
   Need(!File.Exists(target)&&!File.Exists(target+".meta")&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(i.guid)));
   var raw=File.ReadAllBytes(Path.Combine(priv,i.raw_file));
   Need(Sha(raw)==i.raw_sha256&&(i.format==10||i.format==12)&&SystemInfo.SupportsTextureFormat((TextureFormat)i.format));
   tr.phase="create";Directory.CreateDirectory(Path.GetDirectoryName(target));
   var created=new Texture2D(i.width,i.height,(TextureFormat)i.format,i.mips,!i.srgb);
   try{
     created.name=i.source_name;created.LoadRawTextureData(raw);ApplySampler(created,i.source_sampler);created.Apply(false,false);
     Need(Sha(created.GetRawTextureData<byte>().ToArray())==i.raw_sha256);
     tr.phase="save";AssetDatabase.CreateAsset(created,i.asset_path);AssetDatabase.SaveAssets();
     string generated=AssetDatabase.AssetPathToGUID(i.asset_path);
     Need(File.Exists(target)&&File.Exists(target+".meta")&&generated!=i.guid);
     Resources.UnloadAsset(created);created=null;
     tr.phase="rebind";SwapGeneratedMetaGuid(target+".meta",generated,i.guid);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     AssetDatabase.ImportAsset(i.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
     tr.phase="read_saved";
     var saved=LoadIdentity(i.asset_path,i);
     try{
       var imp=AssetImporter.GetAtPath(i.asset_path);
       tr.importer_kind=imp==null?"missing":imp.GetType().FullName=="UnityEditor.NativeFormatImporter"?"native_format":imp.GetType().FullName=="UnityEditor.AssetImporter"?"generic_asset":"other";
       tr.persistent=EditorUtility.IsPersistent(saved);tr.main_asset=AssetDatabase.IsMainAsset(saved);
       tr.main_type=AssetDatabase.GetMainAssetTypeAtPath(i.asset_path)==typeof(Texture2D);
       tr.main_object=AssetDatabase.LoadMainAssetAtPath(i.asset_path)==saved;
       tr.path_exact=AssetDatabase.GetAssetPath(saved)==i.asset_path&&AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets)==i.guid;
       tr.name_exact=saved.name==i.source_name;tr.readable=saved.isReadable;
       tr.sampler_exact=SamplerEqual(saved,i.source_sampler);
       tr.saved_sampler=new Sampler{filter_mode=(int)saved.filterMode,aniso=saved.anisoLevel,mip_bias_bits=Bits(saved.mipMapBias),
          wrap_u=(int)saved.wrapModeU,wrap_v=(int)saved.wrapModeV,wrap_w=(int)saved.wrapModeW};
       Need(tr.readable);
       Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(saved,out string g,out long id));
       var row=new Row{label=i.label,guid=g,file_id=id,raw_sha256=Sha(saved.GetRawTextureData<byte>().ToArray()),
          native_width=saved.width,native_height=saved.height,native_mips=saved.mipmapCount,native_format=(int)saved.format,
          native_srgb=GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)};
       tr.row=row;
       foreach(var l in i.levels){
         Need(l.level>=0&&l.level<saved.mipmapCount&&l.width==Math.Max(1,saved.width>>l.level)&&l.height==Math.Max(1,saved.height>>l.level));
         row.levels.Add(new Samples{level=l.level,width=l.width,height=l.height,native=Read(compute,saved,l)});
       }
       tr.asset_sha256=Sha(File.ReadAllBytes(target));tr.meta_sha256=Sha(File.ReadAllBytes(target+".meta"));
     }finally{Resources.UnloadAsset(saved);}
   }finally{if(created!=null&&!EditorUtility.IsPersistent(created))UnityEngine.Object.DestroyImmediate(created);}
   tr.phase="complete";
 }
 static string CohortPointer(UnityEngine.Object obj,CohortSlot slot){
   if(slot.cls==0)return obj==null?"null":"other";
   if(slot.cls==187)return obj==null?"excluded_unstaged":"other";
   if(slot.cls!=28||!(obj is Texture2D))return "other";
   return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)&&g==slot.guid&&id==slot.file_id&&
     AssetDatabase.GetAssetPath(obj)==slot.target_path?"expected":"other";
 }
 static void ObserveCohortMaterial(CohortMaterial m,string root,CohortMatReceipt receipt){
   receipt.phase="load";
   var mat=AssetDatabase.LoadAssetAtPath<Material>(m.asset_path);Need(mat!=null);
   try{
     receipt.material_identity=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mat,out string g,out long id)&&g==m.guid&&id==m.file_id&&AssetDatabase.GetAssetPath(mat)==m.asset_path;
     receipt.shader_identity=mat.shader!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mat.shader,out string sg,out long sid)&&sg==m.shader_guid&&sid==m.shader_file_id;
     string p=Path.Combine(root,m.asset_path);
     receipt.file_exact=Sha(File.ReadAllBytes(p))==m.sha256;receipt.meta_exact=Sha(File.ReadAllBytes(p+".meta"))==m.meta_sha256;
     var entries=new SerializedObject(mat).FindProperty("m_SavedProperties.m_TexEnvs");
     Need(entries!=null&&entries.isArray&&m.slots.Length==6&&entries.arraySize==6);
     receipt.phase="slots";
     foreach(var slot in m.slots){
       var o=new CohortSlotReceipt{cls=slot.cls};receipt.slots.Add(o);
       for(int j=0;j<entries.arraySize;j++){
         var e=entries.GetArrayElementAtIndex(j);var k=e.FindPropertyRelative("first");
         if(k==null||k.stringValue!=slot.name)continue;
         o.entries++;var ptr=e.FindPropertyRelative("second.m_Texture");
         var scale=e.FindPropertyRelative("second.m_Scale");var offset=e.FindPropertyRelative("second.m_Offset");
         Need(ptr!=null&&scale!=null&&offset!=null&&slot.uv_bits.Length==4);
         var a=scale.vector2Value;var b=offset.vector2Value;
         o.uv_exact=Bits(a.x)==slot.uv_bits[0]&&Bits(a.y)==slot.uv_bits[1]&&Bits(b.x)==slot.uv_bits[2]&&Bits(b.y)==slot.uv_bits[3];
         o.pointer=CohortPointer(ptr.objectReferenceValue,slot);
       }
       if(slot.cls==28){
         if(!mat.HasProperty(slot.name))o.runtime="undeclared";
         else{
           int n=mat.shader.FindPropertyIndex(slot.name);
           o.runtime=n>=0&&mat.shader.GetPropertyType(n)==ShaderPropertyType.Texture?CohortPointer(mat.GetTexture(slot.name),slot):"not_texture_property";
         }
       }
     }
     receipt.phase="complete";
   }finally{Resources.UnloadAsset(mat);}
 }
 public static void RunCohort(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CohortReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   try{
     r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     r.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
     r.private_guard=true;
     var cfg=JsonUtility.FromJson<CohortInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     Need(cfg!=null&&cfg.run_id==run&&cfg.items.Length==124&&cfg.materials.Length==41&&cfg.calibration.Length==2);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     r.phase="calibration";foreach(var item in cfg.calibration)r.calibration.Add(Observe(item,priv,compute,false));
     string root=Directory.GetParent(Application.dataPath).FullName;
     r.phase="native_install";
     foreach(var item in cfg.items){
       var tr=new CohortTextureReceipt{label=item.label};r.textures.Add(tr);
       InstallCohortTexture(item,priv,root,compute,tr);
       // Periodically drop unused resources without unloading the active compute shader.
       if(r.textures.Count%16==0)GC.Collect();
     }
     r.phase="stage_materials";StageBlob(cfg.shader,root,priv);
     foreach(var m in cfg.materials)StageBlob(m,root,priv);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.phase="material_readback";
     foreach(var m in cfg.materials){
       var tr=new CohortMatReceipt{label=m.label};r.materials.Add(tr);ObserveCohortMaterial(m,root,tr);
     }
     r.status="OBSERVED";r.phase="complete";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
