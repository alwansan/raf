// Isolated software Vulkan GPU readback; never executes original code or player.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
public static class MipImportValidation {
 [Serializable] public struct Point { public int x,y; }
 [Serializable] public class Level { public int level,width,height; public Point[] points; }
 [Serializable] public class Sampler {
   public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;
 }
 [Serializable] public class Blob {
   public string asset_path,blob,meta_blob,sha256,meta_sha256,guid;
   public long file_id;
 }
 [Serializable] public class Link : Blob {
   public string property_name,fixed_blob,fixed_sha256,shader_guid;
   public long shader_file_id;
   public int[] uv_bits;
 }
 [Serializable] public class LinkObservation {
   public string pointer="unobserved",runtime_pointer="unobserved";
   public bool material_identity,shader_identity,material_file_exact,meta_exact,saved_uv_exact;
   public bool property_declared;
   public int entries;
 }
 [Serializable] public class LinkReceipt {
   public string phase="start";
   public LinkObservation before,uncorrected,corrected,restored;
   public bool one_byte_verified,material_file_rollback;
 }
 [Serializable] public class Item { public string label,raw_file,raw_sha256,png_file,meta_file,asset_path,guid;
   public int format,width,height,mips; public bool srgb,material_link_enabled; public long file_id; public Level[] levels; public Sampler source_sampler; public Link material_link; }
 [Serializable] public class Input {public string run_id;public Item[] items,calibration;public Blob link_shader;}
 [Serializable] public class Samples {public int level,width,height;public float[] native,imported;}
 [Serializable] public class Row {
   public string label,raw_sha256,guid;public long file_id;
   public int native_width,native_height,native_mips,native_format,imported_width,imported_height,imported_mips,imported_format;
   public bool native_srgb,imported_srgb,texture_importer,mipmap_enabled;
   public List<Samples> levels=new List<Samples>();
 }
 [Serializable] public class SavedLevel {
   public int level,width,height; public float[] saved,restored;
 }
 [Serializable] public class Transaction {
   public string label,raw_sha256,guid,phase="start",deleted_guid_lookup="unobserved",importer_kind="unobserved",saved_asset_sha256,saved_meta_sha256;
   public Sampler saved_sampler;
   public LinkReceipt material_link;
   public bool material_link_requested;
   public bool saved_persistent,saved_main_asset,saved_main_type_texture2d,saved_main_object_exact,saved_path_exact;
   public long file_id;
   public int width,height,mips,format;
   public bool srgb,native_importer,readable,source_sampler_exact,png_restored,meta_restored,native_removed,restored_identity,source_guid_only_one_path,rollback_attempted,delete_returned_true,png_files_absent,existing_png_guid_absent,png_object_absent,existing_native_guid_absent_after_rollback;
   public List<SavedLevel> levels=new List<SavedLevel>();
 }
 [Serializable] public class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,color_space,failure_category;
   public bool private_guard;
   public List<Row> items=new List<Row>(),calibration=new List<Row>();
   public List<Transaction> transactions=new List<Transaction>();
   public Row authored_transaction_base;
   public Transaction authored_transaction;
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
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static float FloatBits(int x){return BitConverter.ToSingle(BitConverter.GetBytes(x),0);}
 static void ApplySampler(Texture2D t,Sampler s){
   Need(s!=null&&s.filter_mode>=0&&s.filter_mode<=2&&s.aniso>=0&&s.aniso<=16&&
        s.wrap_u>=0&&s.wrap_u<=3&&s.wrap_v>=0&&s.wrap_v<=3&&s.wrap_w>=0&&s.wrap_w<=3);
   float bias=FloatBits(s.mip_bias_bits);Need(!float.IsNaN(bias)&&!float.IsInfinity(bias));
   t.filterMode=(FilterMode)s.filter_mode;t.anisoLevel=s.aniso;t.mipMapBias=bias;
   t.wrapModeU=(TextureWrapMode)s.wrap_u;t.wrapModeV=(TextureWrapMode)s.wrap_v;t.wrapModeW=(TextureWrapMode)s.wrap_w;
 }
 static bool SamplerEqual(Texture2D t,Sampler s){
   return (int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&
     (int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;
 }
 static Texture2D LoadIdentity(string path,Item i){
   var t=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
   Need(t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&g==i.guid&&id==i.file_id);
   Need(AssetDatabase.GUIDToAssetPath(i.guid)==path);
   return t;
 }
 static void SwapGeneratedMetaGuid(string path,string oldGuid,string wanted){
   // Only generated NativeFormatImporter meta may be edited. Source PNG
   // and meta are copied byte-for-byte back during rollback.
   Need(Regex.IsMatch(oldGuid,"^[0-9a-f]{32}$")&&Regex.IsMatch(wanted,"^[0-9a-f]{32}$")&&oldGuid!=wanted);
   string text=File.ReadAllText(path);
   Need(Regex.Matches(text,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
        Regex.Matches(text,@"(?m)^NativeFormatImporter:\s*$").Count==1);
   string tag="guid: "+oldGuid;Need(text.Contains(tag));
   string next=text.Replace(tag,"guid: "+wanted);Need(next!=text&&next.Length==text.Length);
   File.WriteAllText(path,next,new UTF8Encoding(false));
 }
 static void StageBlob(Blob b,string root,string priv){
   Need(b!=null&&b.asset_path.StartsWith("Assets/GTLink/",StringComparison.Ordinal));
   string p=Path.GetFullPath(Path.Combine(root,b.asset_path));
   Need(p.StartsWith(Path.Combine(root,"Assets","GTLink")+Path.DirectorySeparatorChar,StringComparison.Ordinal));
   var raw=File.ReadAllBytes(Path.Combine(priv,b.blob));var meta=File.ReadAllBytes(Path.Combine(priv,b.meta_blob));
   Need(Sha(raw)==b.sha256&&Sha(meta)==b.meta_sha256);
   if(!File.Exists(p)){
     Need(!File.Exists(p+".meta"));Directory.CreateDirectory(Path.GetDirectoryName(p));
     File.WriteAllBytes(p,raw);File.WriteAllBytes(p+".meta",meta);
   }
   Need(File.Exists(p+".meta")&&Sha(File.ReadAllBytes(p))==b.sha256&&Sha(File.ReadAllBytes(p+".meta"))==b.meta_sha256);
 }
 static string PointerKind(UnityEngine.Object value,Item item,string texturePath){
   if(value==null)return "missing";
   if(!(value is Texture2D))return "other";
   return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(value,out string g,out long id)&&
      g==item.guid&&id==item.file_id&&AssetDatabase.GetAssetPath(value)==texturePath?"expected":"other";
 }
 static LinkObservation ObserveLink(Item i,string root,string texturePath,bool corrected){
   var link=i.material_link;var row=new LinkObservation();
   string path=link.asset_path,p=Path.Combine(root,path);
   AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
   var m=AssetDatabase.LoadAssetAtPath<Material>(path);Need(m!=null);
   row.material_identity=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string mg,out long mid)&&mg==link.guid&&mid==link.file_id&&AssetDatabase.GetAssetPath(m)==path;
   row.shader_identity=m.shader!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m.shader,out string sg,out long sid)&&sg==link.shader_guid&&sid==link.shader_file_id;
   row.material_file_exact=Sha(File.ReadAllBytes(p))==(corrected?link.fixed_sha256:link.sha256);
   row.meta_exact=Sha(File.ReadAllBytes(p+".meta"))==link.meta_sha256;
   var entries=new SerializedObject(m).FindProperty("m_SavedProperties.m_TexEnvs");Need(entries!=null&&entries.isArray&&link.uv_bits.Length==4);
   for(int j=0;j<entries.arraySize;j++){
     var el=entries.GetArrayElementAtIndex(j);var key=el.FindPropertyRelative("first");
     if(key==null||key.stringValue!=link.property_name)continue;
     row.entries++;
     var ptr=el.FindPropertyRelative("second.m_Texture");var scale=el.FindPropertyRelative("second.m_Scale");var offset=el.FindPropertyRelative("second.m_Offset");
     Need(ptr!=null&&scale!=null&&offset!=null);
     row.pointer=PointerKind(ptr.objectReferenceValue,i,texturePath);
     var a=scale.vector2Value;var b=offset.vector2Value;
     row.saved_uv_exact=Bits(a.x)==link.uv_bits[0]&&Bits(a.y)==link.uv_bits[1]&&Bits(b.x)==link.uv_bits[2]&&Bits(b.y)==link.uv_bits[3];
   }
   // Runtime getter is a separate diagnostic, only when the dummy declares
   // this property as a texture. It never stands for original shader parity.
   row.property_declared=m.HasProperty(link.property_name);
   if(row.property_declared){
     int n=m.shader.FindPropertyIndex(link.property_name);
     if(n>=0&&m.shader.GetPropertyType(n)==ShaderPropertyType.Texture)
       row.runtime_pointer=PointerKind(m.GetTexture(link.property_name),i,texturePath);
     else row.runtime_pointer="not_texture_property";
   }else row.runtime_pointer="undeclared";
   Resources.UnloadAsset(m);
   return row;
 }
 static void ObserveNativeLink(Item i,string root,string priv,string nativePath,LinkReceipt r){
   var l=i.material_link;string path=Path.Combine(root,l.asset_path);
   var raw=File.ReadAllBytes(Path.Combine(priv,l.blob));var fixedBytes=File.ReadAllBytes(Path.Combine(priv,l.fixed_blob));
   Need(Sha(raw)==l.sha256&&Sha(fixedBytes)==l.fixed_sha256&&raw.Length==fixedBytes.Length&&Sha(File.ReadAllBytes(path))==l.sha256);
   int count=0;for(int j=0;j<raw.Length;j++)if(raw[j]!=fixedBytes[j]){Need(raw[j]==(byte)'3'&&fixedBytes[j]==(byte)'2');count++;}
   r.one_byte_verified=count==1;Need(r.one_byte_verified);
   r.phase="uncorrected_native";r.uncorrected=ObserveLink(i,root,nativePath,false);
   try{
     r.phase="corrected_native";File.WriteAllBytes(path,fixedBytes);
     r.corrected=ObserveLink(i,root,nativePath,true);
   }finally{
     File.WriteAllBytes(path,raw);
     r.material_file_rollback=Sha(File.ReadAllBytes(path))==l.sha256&&Sha(File.ReadAllBytes(path+".meta"))==l.meta_sha256;
     Need(r.material_file_rollback);
   }
   r.phase="await_png_restore";
 }
 static bool OriginalLinkMode(Item i){
   // Inline serializable reference fields can materialize default objects
   // in Unity. Never use a non-null nested object as a mode discriminator.
   bool original=i.label=="bc1_color"||i.label=="bc3_color"||i.label=="bc3_normal";
   Need((original||i.label=="calibration")&&i.material_link_enabled==original);
   if(original){
     var l=i.material_link;
     Need(l!=null&&!String.IsNullOrEmpty(l.asset_path)&&l.asset_path.StartsWith("Assets/GTLink/Materials/",StringComparison.Ordinal)&&
       !String.IsNullOrEmpty(l.property_name)&&l.uv_bits!=null&&l.uv_bits.Length==4);
   }
   return original;
 }
 static void NativeTransaction(Item i,string priv,string root,ComputeShader compute,Transaction tr){
   bool withLink=OriginalLinkMode(i);
   tr.material_link_requested=withLink;
   string png=Path.Combine(root,i.asset_path),nativePath=Path.ChangeExtension(i.asset_path,".asset").Replace('\\','/');
   string native=Path.Combine(root,nativePath);
   Need(File.Exists(png)&&File.Exists(png+".meta")&&!File.Exists(native)&&!File.Exists(native+".meta"));
   var pngBytes=File.ReadAllBytes(Path.Combine(priv,i.png_file));var metaBytes=File.ReadAllBytes(Path.Combine(priv,i.meta_file));
   Need(Sha(File.ReadAllBytes(png))==Sha(pngBytes)&&Sha(File.ReadAllBytes(png+".meta"))==Sha(metaBytes));
   var raw=File.ReadAllBytes(Path.Combine(priv,i.raw_file));Need(Sha(raw)==i.raw_sha256);
   bool started=false;
   Texture2D created=null;
   try{
     tr.phase="verify_png_identity";Need(LoadIdentity(i.asset_path,i)!=null);
     if(withLink){
       tr.phase="material_before_png";
       tr.material_link=new LinkReceipt{phase="baseline_png"};
       tr.material_link.before=ObserveLink(i,root,i.asset_path,false);
     }
     started=true;
     tr.phase="delete_png";
     tr.delete_returned_true=AssetDatabase.DeleteAsset(i.asset_path);
     Need(tr.delete_returned_true);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     tr.phase="verify_png_files_absent";
     tr.png_files_absent=!File.Exists(png)&&!File.Exists(png+".meta");
     Need(tr.png_files_absent);
     tr.phase="verify_png_existing_guid_absent";
     // AssetDatabase's default GUID lookup can retain deleted assets within
     // the same editor session. Require no existing asset, no object and
     // no unexpected GUID location; distinguish an exact stale old path.
     tr.existing_png_guid_absent=String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets));
     Need(tr.existing_png_guid_absent);
     tr.phase="verify_png_object_absent";
     tr.png_object_absent=AssetDatabase.LoadAssetAtPath<Texture2D>(i.asset_path)==null;
     Need(tr.png_object_absent);
     tr.phase="verify_deleted_guid_lookup";
     string priorPath=AssetDatabase.GUIDToAssetPath(i.guid);
     tr.deleted_guid_lookup=String.IsNullOrEmpty(priorPath)?"empty":priorPath==i.asset_path?"cached_deleted_path":"unexpected_path";
     Need(tr.deleted_guid_lookup=="empty"||tr.deleted_guid_lookup=="cached_deleted_path");
     tr.phase="create_native";
     created=new Texture2D(i.width,i.height,(TextureFormat)i.format,i.mips,!i.srgb);
     created.name=Path.GetFileNameWithoutExtension(i.asset_path);
     created.LoadRawTextureData(raw);ApplySampler(created,i.source_sampler);created.Apply(false,false);
     Need(Sha(created.GetRawTextureData<byte>().ToArray())==i.raw_sha256);
     tr.phase="save_native";
     AssetDatabase.CreateAsset(created,nativePath);AssetDatabase.SaveAssets();
     string generated=AssetDatabase.AssetPathToGUID(nativePath);
     Need(File.Exists(native)&&File.Exists(native+".meta")&&generated!=i.guid);
     // Explicit unload and import after meta identity change. No two live
     // files with the source GUID; verify the observed imported local ID.
     tr.phase="unload_generated_native";
     Resources.UnloadAsset(created);created=null;
     tr.phase="rebind_native_guid";
     SwapGeneratedMetaGuid(native+".meta",generated,i.guid);
     tr.phase="refresh_rebound_native";
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     AssetDatabase.ImportAsset(nativePath,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
     tr.phase="read_saved_native";
     var saved=LoadIdentity(nativePath,i);
     Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(saved,out string g,out long id));
     tr.guid=g;tr.file_id=id;tr.source_guid_only_one_path=AssetDatabase.GUIDToAssetPath(i.guid)==nativePath&&
       AssetDatabase.AssetPathToGUID(nativePath,AssetPathToGUIDOptions.OnlyExistingAssets)==i.guid&&
       String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets))&&
       !File.Exists(png)&&!File.Exists(png+".meta");
     var imp=AssetImporter.GetAtPath(nativePath);
     tr.native_importer=imp!=null&&imp.GetType().FullName=="UnityEditor.NativeFormatImporter";
     tr.importer_kind=tr.native_importer?"native_format":imp==null?"missing":
       imp.GetType().FullName=="UnityEditor.AssetImporter"?"generic_asset":"other";
     tr.saved_persistent=EditorUtility.IsPersistent(saved);
     tr.saved_main_asset=AssetDatabase.IsMainAsset(saved);
     tr.saved_main_type_texture2d=AssetDatabase.GetMainAssetTypeAtPath(nativePath)==typeof(Texture2D);
     tr.saved_main_object_exact=AssetDatabase.LoadMainAssetAtPath(nativePath)==saved;
     tr.saved_path_exact=AssetDatabase.GetAssetPath(saved)==nativePath;
     Need(i.label=="calibration"||i.label=="bc1_color"||i.label=="bc3_color"||i.label=="bc3_normal");
     // Capture the actual persisted file and its generated metadata after
     // unload/reimport, before rollback; only runner-private copies.
     string snapshot=Path.Combine(priv,"saved-"+i.label+".asset.bytes");
     string snapshotMeta=Path.Combine(priv,"saved-"+i.label+".meta.bytes");
     Need(File.Exists(native)&&File.Exists(native+".meta")&&new FileInfo(native).Length>0&&new FileInfo(native).Length<=64L*1024*1024&&new FileInfo(native+".meta").Length<=256*1024);
     File.Copy(native,snapshot,false);File.Copy(native+".meta",snapshotMeta,false);
     tr.saved_asset_sha256=Sha(File.ReadAllBytes(snapshot));tr.saved_meta_sha256=Sha(File.ReadAllBytes(snapshotMeta));
     tr.width=saved.width;tr.height=saved.height;tr.mips=saved.mipmapCount;tr.format=(int)saved.format;
     tr.srgb=GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat);tr.readable=saved.isReadable;
     tr.source_sampler_exact=SamplerEqual(saved,i.source_sampler);
     tr.saved_sampler=new Sampler{filter_mode=(int)saved.filterMode,aniso=saved.anisoLevel,
       mip_bias_bits=Bits(saved.mipMapBias),wrap_u=(int)saved.wrapModeU,wrap_v=(int)saved.wrapModeV,wrap_w=(int)saved.wrapModeW};
     Need(tr.readable);
     tr.raw_sha256=Sha(saved.GetRawTextureData<byte>().ToArray());
     foreach(var l in i.levels)tr.levels.Add(new SavedLevel{level=l.level,width=l.width,height=l.height,saved=Read(compute,saved,l)});
     if(withLink){tr.phase="material_native";ObserveNativeLink(i,root,priv,nativePath,tr.material_link);}
     Resources.UnloadAsset(saved);
   }finally{
     if(started){
       tr.rollback_attempted=true;
       if(File.Exists(native)||File.Exists(native+".meta")){
         // AssetDatabase may still know a previous generated GUID after a
         // failure, so remove only the two known disposable native files.
         if(File.Exists(native))File.Delete(native);
         if(File.Exists(native+".meta"))File.Delete(native+".meta");
       }
       if(!File.Exists(png))File.WriteAllBytes(png,pngBytes);
       if(!File.Exists(png+".meta"))File.WriteAllBytes(png+".meta",metaBytes);
       AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
       AssetDatabase.ImportAsset(i.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
       tr.png_restored=Sha(File.ReadAllBytes(png))==Sha(pngBytes);
       tr.meta_restored=Sha(File.ReadAllBytes(png+".meta"))==Sha(metaBytes);
       tr.native_removed=!File.Exists(native)&&!File.Exists(native+".meta");
       tr.existing_native_guid_absent_after_rollback=String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(nativePath,AssetPathToGUIDOptions.OnlyExistingAssets));
       var restored=LoadIdentity(i.asset_path,i);
       tr.restored_identity=AssetImporter.GetAtPath(i.asset_path) is TextureImporter;
       Need(tr.png_restored&&tr.meta_restored&&tr.native_removed&&tr.restored_identity&&tr.existing_native_guid_absent_after_rollback);
       foreach(var l in tr.levels){
         var spec=i.levels[l.level];
         l.restored=Read(compute,restored,spec);
       }
       if(withLink&&tr.material_link!=null){
         tr.material_link.restored=ObserveLink(i,root,i.asset_path,false);
         if(tr.material_link.phase=="await_png_restore")tr.material_link.phase="complete";
       }
     }
     if(created!=null&&!EditorUtility.IsPersistent(created))UnityEngine.Object.DestroyImmediate(created);
   }
   tr.phase="complete";
 }
 static void AuthoredLifecycle(Item i,string priv,string root,ComputeShader compute,Receipt receipt){
   // Authored calibration only, before any original PNG or meta enters Assets.
   // Reuse the exact lifecycle implementation used for original assets.
   Need(i.label=="calibration"&&i.width==8&&i.height==8&&i.format==10&&i.mips==4&&!i.srgb&&!i.material_link_enabled);
   i.asset_path="Assets/GTSource/Authored/GTAuthored.png";
   i.png_file="authored-lifecycle.png.bytes";i.meta_file="authored-lifecycle.meta.bytes";
   i.source_sampler=new Sampler{filter_mode=0,aniso=1,mip_bias_bits=0,wrap_u=1,wrap_v=1,wrap_w=1};
   string p=Path.Combine(root,i.asset_path);Need(!File.Exists(p)&&!File.Exists(p+".meta"));
   Directory.CreateDirectory(Path.GetDirectoryName(p));
   var tex=new Texture2D(8,8,TextureFormat.RGBA32,false,true);
   try{
     var colors=new Color32[64];
     for(int n=0;n<colors.Length;n++)colors[n]=new Color32(5,17,233,255);
     tex.SetPixels32(colors);tex.Apply(false,false);
     File.WriteAllBytes(p,tex.EncodeToPNG());
   }finally{UnityEngine.Object.DestroyImmediate(tex);}
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   var imp=AssetImporter.GetAtPath(i.asset_path) as TextureImporter;Need(imp!=null);
   imp.sRGBTexture=false;imp.mipmapEnabled=true;imp.isReadable=true;imp.npotScale=TextureImporterNPOTScale.None;
   imp.textureCompression=TextureImporterCompression.Uncompressed;imp.SaveAndReimport();
   var loaded=AssetDatabase.LoadAssetAtPath<Texture2D>(i.asset_path);
   Need(loaded!=null&&loaded.mipmapCount==4);
   Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(loaded,out string guid,out long fid)&&fid==2800000);
   i.guid=guid;i.file_id=fid;
   File.Copy(p,Path.Combine(priv,i.png_file),false);File.Copy(p+".meta",Path.Combine(priv,i.meta_file),false);
   receipt.authored_transaction_base=Observe(i,priv,compute,true);
   var tr=new Transaction{label=i.label};receipt.authored_transaction=tr;
   NativeTransaction(i,priv,root,compute,tr);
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
     foreach(var item in cfg.items)Need(OriginalLinkMode(item));
     foreach(var item in cfg.calibration)Need(!OriginalLinkMode(item));
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     r.phase="calibration";foreach(var item in cfg.calibration)r.calibration.Add(Observe(item,priv,compute,false));
     string root=Directory.GetParent(Application.dataPath).FullName;
     r.phase="authored_lifecycle";AuthoredLifecycle(cfg.calibration[0],priv,root,compute,r);
     r.phase="stage";
     foreach(var item in cfg.items)Stage(item,root,priv);
     StageBlob(cfg.link_shader,root,priv);foreach(var item in cfg.items)StageBlob(item.material_link,root,priv);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.phase="compare";foreach(var item in cfg.items)r.items.Add(Observe(item,priv,compute,true));
     r.phase="native_transaction";
     foreach(var item in cfg.items){
       var tr=new Transaction{label=item.label};r.transactions.Add(tr);
       NativeTransaction(item,priv,root,compute,tr);
     }
     r.status="OBSERVED";r.phase="complete";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
