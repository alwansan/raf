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
 [Serializable] public class ArrayLevel : Level { public int layer; }
 [Serializable] public class CohortArray : Item {
   public int depth,graphics_format;public ArrayLevel[] array_levels;public string source_name;public bool source_readable,source_readable_known;
 }
 [Serializable] public class ArraySamples {
   public int layer,level,width,height;public float[] values;
 }
 [Serializable] public class ArrayReceipt {
   public string label,phase="start",guid,raw_sha256,asset_sha256,meta_sha256,importer_kind;
   public long file_id;public int width,height,depth,mips,graphics_format;public bool srgb,persistent,main_asset,main_type,main_object,path_exact,name_exact,readable,sampler_exact;
   public Sampler saved_sampler;public List<ArraySamples> levels=new List<ArraySamples>();
 }
 [Serializable] public class CohortInput {
   public string run_id;public CohortItem[] items;public Item[] calibration;
   public Blob shader;public CohortMaterial[] materials;public CohortArray array,array_calibration;
 }
 [Serializable] public class CohortTextureReceipt {
   public string label,phase="start",asset_sha256,meta_sha256,importer_kind;
   public bool persistent,main_asset,main_type,main_object,path_exact,name_exact,readable,sampler_exact;
   public Sampler saved_sampler;public Row row;
   public string guid;public FinalReadability final_readability;
 }
 [Serializable] public class FinalReadability {
   public string phase="start",asset_sha256,meta_sha256;
   public bool serialized_flag_changed,serialized_flag_false_reloaded,asset_identity,descriptor_exact,sampler_exact,name_exact,meta_unchanged,readable;
   public Sampler saved_sampler;
   public List<Samples> levels=new List<Samples>();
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
   public List<CohortTextureReceipt> authored_readability=new List<CohortTextureReceipt>();
   public List<CohortMatReceipt> materials=new List<CohortMatReceipt>();
   public ArrayReceipt array,array_calibration;
 }
 static void FinalizeReadability(Item i,string sourceName,string root,ComputeShader compute,CohortTextureReceipt tr){
   var f=new FinalReadability();tr.final_readability=f;
   string p=Path.Combine(root,i.asset_path);
   f.phase="serialized_flag";
   var t=LoadIdentity(i.asset_path,i);
   try{
     Need(t.isReadable&&Sha(File.ReadAllBytes(p))==tr.asset_sha256&&Sha(File.ReadAllBytes(p+".meta"))==tr.meta_sha256);
     // Edit the actual saved serialized flag, not Apply(false,true), which
     // may discard the only CPU buffer before serialization.
     var so=new SerializedObject(t);var prop=so.FindProperty("m_IsReadable");
     Need(prop!=null&&prop.propertyType==SerializedPropertyType.Boolean&&prop.boolValue);
     prop.boolValue=false;
     f.serialized_flag_changed=so.ApplyModifiedPropertiesWithoutUndo();
     Need(f.serialized_flag_changed);
     EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();
   }finally{Resources.UnloadAsset(t);}
   f.phase="reload";
   AssetDatabase.ImportAsset(i.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
   var reloaded=LoadIdentity(i.asset_path,i);
   try{
     var so=new SerializedObject(reloaded);var prop=so.FindProperty("m_IsReadable");
     f.serialized_flag_false_reloaded=prop!=null&&prop.propertyType==SerializedPropertyType.Boolean&&!prop.boolValue;
     f.readable=reloaded.isReadable;
     f.asset_identity=EditorUtility.IsPersistent(reloaded)&&AssetDatabase.IsMainAsset(reloaded)&&AssetDatabase.GetMainAssetTypeAtPath(i.asset_path)==typeof(Texture2D)&&
       AssetDatabase.LoadMainAssetAtPath(i.asset_path)==reloaded&&AssetDatabase.GetAssetPath(reloaded)==i.asset_path&&AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets)==i.guid;
     f.descriptor_exact=reloaded.width==i.width&&reloaded.height==i.height&&reloaded.mipmapCount==i.mips&&(int)reloaded.format==i.format&&GraphicsFormatUtility.IsSRGBFormat(reloaded.graphicsFormat)==i.srgb;
     f.sampler_exact=SamplerEqual(reloaded,i.source_sampler);f.name_exact=reloaded.name==sourceName;
     f.saved_sampler=new Sampler{filter_mode=(int)reloaded.filterMode,aniso=reloaded.anisoLevel,mip_bias_bits=Bits(reloaded.mipMapBias),wrap_u=(int)reloaded.wrapModeU,wrap_v=(int)reloaded.wrapModeV,wrap_w=(int)reloaded.wrapModeW};
     f.asset_sha256=Sha(File.ReadAllBytes(p));f.meta_sha256=Sha(File.ReadAllBytes(p+".meta"));f.meta_unchanged=f.meta_sha256==tr.meta_sha256;
     Need(f.serialized_flag_false_reloaded&&!f.readable&&f.asset_identity&&f.descriptor_exact&&f.sampler_exact&&f.name_exact&&f.meta_unchanged&&f.asset_sha256!=tr.asset_sha256);
     f.phase="gpu";
     // GPU explicit mip loads remain available after CPU readability is off.
     foreach(var l in i.levels)f.levels.Add(new Samples{level=l.level,width=l.width,height=l.height,native=Read(compute,reloaded,l)});
   }finally{Resources.UnloadAsset(reloaded);}
   f.phase="complete";
 }
 static void AuthoredReadability(Item i,int index,string priv,string root,ComputeShader compute,CohortTextureReceipt tr){
   tr.phase="authored_create";
   i.asset_path="Assets/GTReadability/Authored"+index+".asset";string p=Path.Combine(root,i.asset_path);
   Need(i.label=="calibration"&&!File.Exists(p)&&!File.Exists(p+".meta"));
   i.source_sampler=new Sampler{filter_mode=0,aniso=1,mip_bias_bits=0,wrap_u=1,wrap_v=1,wrap_w=1};
   var raw=File.ReadAllBytes(Path.Combine(priv,i.raw_file));Need(Sha(raw)==i.raw_sha256);
   Directory.CreateDirectory(Path.GetDirectoryName(p));
   var made=new Texture2D(i.width,i.height,(TextureFormat)i.format,i.mips,!i.srgb);
   string name="GTAuthoredReadability"+index;
   try{
     made.name=name;made.LoadRawTextureData(raw);ApplySampler(made,i.source_sampler);made.Apply(false,false);
     Need(Sha(made.GetRawTextureData<byte>().ToArray())==i.raw_sha256);
     AssetDatabase.CreateAsset(made,i.asset_path);made.name=name;EditorUtility.SetDirty(made);AssetDatabase.SaveAssets();
     Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(made,out string g,out long id)&&id==2800000);
     i.guid=g;i.file_id=id;tr.guid=g;
     Resources.UnloadAsset(made);made=null;
     AssetDatabase.ImportAsset(i.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
     var saved=LoadIdentity(i.asset_path,i);
     try{
       Need(saved.isReadable&&saved.name==name&&SamplerEqual(saved,i.source_sampler));
       var row=new Row{label=tr.label,guid=i.guid,file_id=i.file_id,raw_sha256=Sha(saved.GetRawTextureData<byte>().ToArray()),
          native_width=saved.width,native_height=saved.height,native_mips=saved.mipmapCount,native_format=(int)saved.format,native_srgb=GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)};
       tr.row=row;
       foreach(var l in i.levels)row.levels.Add(new Samples{level=l.level,width=l.width,height=l.height,native=Read(compute,saved,l)});
       tr.asset_sha256=Sha(File.ReadAllBytes(p));tr.meta_sha256=Sha(File.ReadAllBytes(p+".meta"));
     }finally{Resources.UnloadAsset(saved);}
     tr.phase="readability_finalize";FinalizeReadability(i,name,root,compute,tr);
   }finally{if(made!=null&&!EditorUtility.IsPersistent(made))UnityEngine.Object.DestroyImmediate(made);}
   tr.phase="complete";
 }
 static void InstallCohortTexture(CohortItem i,string priv,string root,ComputeShader compute,CohortTextureReceipt tr){
   tr.phase="source";Need(!i.source_readable&&i.asset_path.StartsWith("Assets/GTNative/"+i.label+"/",StringComparison.Ordinal)&&i.asset_path.EndsWith(".asset",StringComparison.Ordinal));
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
   tr.phase="readability_finalize";FinalizeReadability(i,i.source_name,root,compute,tr);
   tr.phase="complete";
 }
 static int ArrayMipBytes(int w,int h,int level){
   return checked(((Math.Max(1,w>>level)+3)/4)*((Math.Max(1,h>>level)+3)/4)*16);
 }
 static Texture2DArray MakeCohortArray(CohortArray i,string priv){
   var raw=File.ReadAllBytes(Path.Combine(priv,i.raw_file));
   Need(Sha(raw)==i.raw_sha256&&i.depth==2&&i.graphics_format==100&&i.srgb&&SystemInfo.supports2DArrayTextures&&SystemInfo.SupportsTextureFormat(TextureFormat.DXT5));
   var t=new Texture2DArray(i.width,i.height,i.depth,TextureFormat.DXT5,true,false);
   Need(t.mipmapCount==i.mips&&(int)t.graphicsFormat==i.graphics_format&&t.isReadable);
   int cursor=0;
   for(int l=0;l<i.depth;l++)for(int m=0;m<i.mips;m++){
     int n=ArrayMipBytes(i.width,i.height,m);
     Need(cursor+n<=raw.Length&&t.GetPixelData<byte>(m,l).Length==n);
     t.SetPixelData(raw,m,l,cursor);cursor+=n;
   }
   Need(cursor==raw.Length);t.Apply(false,false);
   return t;
 }
 static string ArrayRawSha(Texture2DArray t){
   using(var stream=new MemoryStream()){
     for(int l=0;l<t.depth;l++)for(int m=0;m<t.mipmapCount;m++){
       var data=t.GetPixelData<byte>(m,l).ToArray();
       Need(data.Length==ArrayMipBytes(t.width,t.height,m));
       stream.Write(data,0,data.Length);
     }
     return Sha(stream.ToArray());
   }
 }
 static float[] ReadArraySamples(ComputeShader cs,Texture2DArray t,ArrayLevel l){
   Need(l.layer>=0&&l.layer<t.depth&&l.level>=0&&l.level<t.mipmapCount&&l.width==Math.Max(1,t.width>>l.level)&&l.height==Math.Max(1,t.height>>l.level)&&l.points!=null&&l.points.Length>0&&l.points.Length<=64);
   var xy=new Vector2Int[l.points.Length];
   for(int j=0;j<xy.Length;j++){
     var p=l.points[j];Need(p.x>=0&&p.x<l.width&&p.y>=0&&p.y<l.height);xy[j]=new Vector2Int(p.x,p.y);
   }
   int k=cs.FindKernel("ReadArraySamples");
   using(var points=new ComputeBuffer(xy.Length,8))using(var result=new ComputeBuffer(xy.Length,16)){
     points.SetData(xy);cs.SetTexture(k,"_Array",t);cs.SetBuffer(k,"_Points",points);cs.SetBuffer(k,"_Output",result);
     cs.SetInt("_Layer",l.layer);cs.SetInt("_Level",l.level);cs.SetInt("_Count",xy.Length);cs.Dispatch(k,(xy.Length+63)/64,1,1);
     var values=new Vector4[xy.Length];result.GetData(values);var outp=new float[xy.Length*4];
     for(int j=0;j<xy.Length;j++){outp[4*j]=values[j].x;outp[4*j+1]=values[j].y;outp[4*j+2]=values[j].z;outp[4*j+3]=values[j].w;}
     return outp;
   }
 }
 static void ObserveArray(CohortArray i,Texture2DArray t,ComputeShader cs,ArrayReceipt tr){
   tr.width=t.width;tr.height=t.height;tr.depth=t.depth;tr.mips=t.mipmapCount;tr.graphics_format=(int)t.graphicsFormat;
   tr.srgb=GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat);tr.readable=t.isReadable;
   Need(tr.readable&&i.array_levels.Length==i.depth*i.mips);tr.raw_sha256=ArrayRawSha(t);
   foreach(var l in i.array_levels)tr.levels.Add(new ArraySamples{layer=l.layer,level=l.level,width=l.width,height=l.height,values=ReadArraySamples(cs,t,l)});
 }
 static void InstallCohortArray(CohortArray i,string priv,string root,ComputeShader cs,ArrayReceipt tr){
   tr.phase="source";Need(i.source_readable_known&&i.source_readable&&i.label=="array"&&i.file_id==18700000&&i.width==1024&&i.height==1024&&i.depth==2&&i.mips==11&&i.asset_path.StartsWith("Assets/GTNative/Array/",StringComparison.Ordinal)&&i.asset_path.EndsWith(".asset",StringComparison.Ordinal));
   string path=Path.GetFullPath(Path.Combine(root,i.asset_path));
   Need(path.StartsWith(Path.Combine(root,"Assets","GTNative","Array")+Path.DirectorySeparatorChar,StringComparison.Ordinal)&&!File.Exists(path)&&!File.Exists(path+".meta")&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(i.guid)));
   var created=MakeCohortArray(i,priv);
   try{
     tr.phase="create";
     var s=i.source_sampler;Need(s!=null);
     created.name=i.source_name;created.filterMode=(FilterMode)s.filter_mode;created.anisoLevel=s.aniso;created.mipMapBias=FloatBits(s.mip_bias_bits);
     created.wrapModeU=(TextureWrapMode)s.wrap_u;created.wrapModeV=(TextureWrapMode)s.wrap_v;created.wrapModeW=(TextureWrapMode)s.wrap_w;
     Need(ArrayRawSha(created)==i.raw_sha256);
     Directory.CreateDirectory(Path.GetDirectoryName(path));
     tr.phase="save";AssetDatabase.CreateAsset(created,i.asset_path);created.name=i.source_name;EditorUtility.SetDirty(created);AssetDatabase.SaveAssets();
     string generated=AssetDatabase.AssetPathToGUID(i.asset_path);
     Need(File.Exists(path)&&File.Exists(path+".meta")&&generated!=i.guid);
     Resources.UnloadAsset(created);created=null;
     tr.phase="rebind";SwapGeneratedMetaGuid(path+".meta",generated,i.guid);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     AssetDatabase.ImportAsset(i.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
     tr.phase="read_saved";var saved=AssetDatabase.LoadAssetAtPath<Texture2DArray>(i.asset_path);Need(saved!=null);
     try{
       Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(saved,out string g,out long id));tr.guid=g;tr.file_id=id;
       var imp=AssetImporter.GetAtPath(i.asset_path);
       tr.importer_kind=imp==null?"missing":imp.GetType().FullName=="UnityEditor.NativeFormatImporter"?"native_format":imp.GetType().FullName=="UnityEditor.AssetImporter"?"generic_asset":"other";
       tr.persistent=EditorUtility.IsPersistent(saved);tr.main_asset=AssetDatabase.IsMainAsset(saved);
       tr.main_type=AssetDatabase.GetMainAssetTypeAtPath(i.asset_path)==typeof(Texture2DArray);
       tr.main_object=AssetDatabase.LoadMainAssetAtPath(i.asset_path)==saved;
       tr.path_exact=AssetDatabase.GetAssetPath(saved)==i.asset_path&&AssetDatabase.GUIDToAssetPath(i.guid)==i.asset_path&&AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets)==i.guid;
       tr.name_exact=saved.name==i.source_name;
       tr.saved_sampler=new Sampler{filter_mode=(int)saved.filterMode,aniso=saved.anisoLevel,mip_bias_bits=Bits(saved.mipMapBias),wrap_u=(int)saved.wrapModeU,wrap_v=(int)saved.wrapModeV,wrap_w=(int)saved.wrapModeW};
       tr.sampler_exact=tr.saved_sampler.filter_mode==s.filter_mode&&tr.saved_sampler.aniso==s.aniso&&tr.saved_sampler.mip_bias_bits==s.mip_bias_bits&&tr.saved_sampler.wrap_u==s.wrap_u&&tr.saved_sampler.wrap_v==s.wrap_v&&tr.saved_sampler.wrap_w==s.wrap_w;
       ObserveArray(i,saved,cs,tr);tr.asset_sha256=Sha(File.ReadAllBytes(path));tr.meta_sha256=Sha(File.ReadAllBytes(path+".meta"));
     }finally{Resources.UnloadAsset(saved);}
   }finally{if(created!=null&&!EditorUtility.IsPersistent(created))UnityEngine.Object.DestroyImmediate(created);}
   tr.phase="complete";
 }
 static string CohortPointer(UnityEngine.Object obj,CohortSlot slot){
   if(slot.cls==0)return obj==null?"null":"other";
   if(slot.cls==187&&!(obj is Texture2DArray))return "other";
   if(slot.cls==28&&!(obj is Texture2D))return "other";
   if(slot.cls!=187&&slot.cls!=28)return "other";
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
       if(slot.cls==28||slot.cls==187){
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
     var ac=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipArrayRead.compute");Need(ac!=null);
     r.phase="array_calibration";r.array_calibration=new ArrayReceipt{label="array_calibration"};
     var cal=MakeCohortArray(cfg.array_calibration,priv);
     try{ObserveArray(cfg.array_calibration,cal,ac,r.array_calibration);r.array_calibration.phase="complete";}finally{UnityEngine.Object.DestroyImmediate(cal);}
     string root=Directory.GetParent(Application.dataPath).FullName;
     r.phase="readability_calibration";
     for(int j=0;j<cfg.calibration.Length;j++){
       var tr=new CohortTextureReceipt{label="authored_readability_"+j};r.authored_readability.Add(tr);
       AuthoredReadability(cfg.calibration[j],j,priv,root,compute,tr);
     }
     r.phase="native_install";
     foreach(var item in cfg.items){
       var tr=new CohortTextureReceipt{label=item.label};r.textures.Add(tr);
       InstallCohortTexture(item,priv,root,compute,tr);
       // Periodically drop unused resources without unloading the active compute shader.
       if(r.textures.Count%16==0)GC.Collect();
     }
     r.phase="array_install";r.array=new ArrayReceipt{label="array"};InstallCohortArray(cfg.array,priv,root,ac,r.array);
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
