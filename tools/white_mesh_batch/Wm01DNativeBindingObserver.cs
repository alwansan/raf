// Private source-linked candidate and Material identity A/B/A. No draws.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class RankSlot {public string name,label;public bool is_null;public int[] uv_bits;}
 [Serializable] public class RankVariant {public string[] keywords;}
 [Serializable] public class RankPass {public string mode;public RankVariant[] variants;}
 [Serializable] public class RankInput {public string run_id,fixed_sha256;public Blob shader,material;public Item[] items;public RankSlot[] slots;public string[] saved_keywords;public RankPass[] passes;}
 [Serializable] public class RankPassResult {public string mode;public int requested,admitted,contained,rejected,duplicate;}
 [Serializable] public class RankRow {public bool material_identity,shader_identity,material_file_exact,meta_exact,keywords_exact;public int slots,saved_uv_exact,saved_pointer_exact,runtime_pointer_exact,expected_nonnull;}
 [Serializable] public class RankResult {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category;
   public bool private_guard,shader_identity,shader_supported,native_removed,rollback_files_exact;
   public int shader_passes,shader_properties,shader_errors,native_exact,changed_type_bytes;
   public RankRow a,b,restored;public List<RankPassResult> passes=new List<RankPassResult>();
 }
 static bool RankId(UnityEngine.Object x,Blob b){
   return x!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(x,out string g,out long id)&&g==b.guid&&id==b.file_id&&AssetDatabase.GetAssetPath(x)==b.asset_path;
 }
 static PassType RankPassType(string s){
   switch(s){case "ForwardBase":return PassType.ForwardBase;case "ForwardAdd":return PassType.ForwardAdd;case "Deferred":return PassType.Deferred;case "ShadowCaster":return PassType.ShadowCaster;default:throw new InvalidOperationException();}
 }
 static string RankNativePath(Item i){return Path.ChangeExtension(i.asset_path,".asset").Replace('\\','/');}
 static void RankImport(string path){AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);}
 static RankRow RankObserve(RankInput c,string root,bool native){
   RankImport(c.material.asset_path);
   var m=AssetDatabase.LoadAssetAtPath<Material>(c.material.asset_path);Need(m!=null);
   try{
     string p=Path.Combine(root,c.material.asset_path);
     var rr=new RankRow{material_identity=RankId(m,c.material),shader_identity=RankId(m.shader,c.shader),
       material_file_exact=Sha(File.ReadAllBytes(p))==(native?c.fixed_sha256:c.material.sha256),
       meta_exact=Sha(File.ReadAllBytes(p+".meta"))==c.material.meta_sha256,
       keywords_exact=m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(c.saved_keywords)};
     var arr=new SerializedObject(m).FindProperty("m_SavedProperties.m_TexEnvs");
     Need(arr!=null&&arr.isArray&&arr.arraySize==c.slots.Length&&c.slots.Length>0&&c.slots.Length<=64);
     rr.slots=arr.arraySize;rr.expected_nonnull=c.slots.Count(x=>!x.is_null);
     foreach(var slot in c.slots){
       int count=0;
       for(int j=0;j<arr.arraySize;j++){
         var e=arr.GetArrayElementAtIndex(j);var k=e.FindPropertyRelative("first");
         if(k==null||k.stringValue!=slot.name)continue;
         count++;
         var ptr=e.FindPropertyRelative("second.m_Texture");var scale=e.FindPropertyRelative("second.m_Scale");var offset=e.FindPropertyRelative("second.m_Offset");
         Need(ptr!=null&&scale!=null&&offset!=null&&slot.uv_bits.Length==4);
         var s=scale.vector2Value;var o=offset.vector2Value;
         if(Bits(s.x)==slot.uv_bits[0]&&Bits(s.y)==slot.uv_bits[1]&&Bits(o.x)==slot.uv_bits[2]&&Bits(o.y)==slot.uv_bits[3])rr.saved_uv_exact++;
         if(slot.is_null){if(ptr.objectReferenceValue==null)rr.saved_pointer_exact++;}
         else{
           var i=c.items.Single(x=>x.label==slot.label);string path=native?RankNativePath(i):i.asset_path;
           if(PointerKind(ptr.objectReferenceValue,i,path)=="expected")rr.saved_pointer_exact++;
           int prop=m.shader.FindPropertyIndex(slot.name);
           if(prop>=0&&m.shader.GetPropertyType(prop)==ShaderPropertyType.Texture&&PointerKind(m.GetTexture(slot.name),i,path)=="expected"){
             var su=m.GetTextureScale(slot.name);var ou=m.GetTextureOffset(slot.name);
             if(Bits(su.x)==slot.uv_bits[0]&&Bits(su.y)==slot.uv_bits[1]&&Bits(ou.x)==slot.uv_bits[2]&&Bits(ou.y)==slot.uv_bits[3])rr.runtime_pointer_exact++;
           }
         }
       }Need(count==1);
     }
     return rr;
   }finally{Resources.UnloadAsset(m);}
 }
 static bool RankAccepted(RankRow r){return r!=null&&r.material_identity&&r.shader_identity&&r.material_file_exact&&r.meta_exact&&r.keywords_exact&&r.slots>0&&r.saved_uv_exact==r.slots&&r.saved_pointer_exact==r.slots&&r.runtime_pointer_exact==r.expected_nonnull;}
 static void RankNative(Item i,string priv,string root){
   string np=RankNativePath(i),p=Path.Combine(root,np),png=Path.Combine(root,i.asset_path);
   Need(!File.Exists(p)&&!File.Exists(p+".meta")&&LoadIdentity(i.asset_path,i)!=null);
   Need(AssetDatabase.DeleteAsset(i.asset_path));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   Need(!File.Exists(png)&&!File.Exists(png+".meta")&&AssetDatabase.LoadAssetAtPath<Texture2D>(i.asset_path)==null&&
     String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(i.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets)));
   var raw=File.ReadAllBytes(Path.Combine(priv,i.raw_file));Need(Sha(raw)==i.raw_sha256&&i.format==12&&i.mips==11&&SystemInfo.SupportsTextureFormat(TextureFormat.DXT5));
   var t=new Texture2D(i.width,i.height,TextureFormat.DXT5,i.mips,!i.srgb);
   try{
     t.name=Path.GetFileNameWithoutExtension(i.asset_path);t.LoadRawTextureData(raw);ApplySampler(t,i.source_sampler);t.Apply(false,false);
     Need(Sha(t.GetRawTextureData<byte>().ToArray())==i.raw_sha256);
     AssetDatabase.CreateAsset(t,np);AssetDatabase.SaveAssets();string generated=AssetDatabase.AssetPathToGUID(np);
     Resources.UnloadAsset(t);t=null;
     SwapGeneratedMetaGuid(p+".meta",generated,i.guid);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);RankImport(np);
     var saved=LoadIdentity(np,i);
     try{Need(EditorUtility.IsPersistent(saved)&&AssetDatabase.IsMainAsset(saved)&&saved.isReadable&&saved.width==i.width&&saved.height==i.height&&saved.mipmapCount==i.mips&&
       (int)saved.format==i.format&&GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)==i.srgb&&SamplerEqual(saved,i.source_sampler)&&Sha(saved.GetRawTextureData<byte>().ToArray())==i.raw_sha256);}
     finally{Resources.UnloadAsset(saved);}
   }finally{if(t!=null&&!EditorUtility.IsPersistent(t))UnityEngine.Object.DestroyImmediate(t);}
 }
 static bool RankRestore(RankInput c,string priv,string root){
   foreach(var i in c.items){
     string p=Path.Combine(root,i.asset_path),n=Path.Combine(root,RankNativePath(i));
     if(File.Exists(n))File.Delete(n);if(File.Exists(n+".meta"))File.Delete(n+".meta");
     File.WriteAllBytes(p,File.ReadAllBytes(Path.Combine(priv,i.png_file)));
     File.WriteAllBytes(p+".meta",File.ReadAllBytes(Path.Combine(priv,i.meta_file)));
   }
   string mp=Path.Combine(root,c.material.asset_path);File.WriteAllBytes(mp,File.ReadAllBytes(Path.Combine(priv,c.material.blob)));
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   foreach(var i in c.items)RankImport(i.asset_path);
   RankImport(c.material.asset_path);
   return c.items.All(i=>!File.Exists(Path.Combine(root,RankNativePath(i)))&&!File.Exists(Path.Combine(root,RankNativePath(i))+".meta")&&
     Sha(File.ReadAllBytes(Path.Combine(root,i.asset_path)))==i.png_sha256&&Sha(File.ReadAllBytes(Path.Combine(root,i.asset_path)+".meta"))==i.meta_sha256&&LoadIdentity(i.asset_path,i)!=null)
     &&Sha(File.ReadAllBytes(mp))==c.material.sha256&&Sha(File.ReadAllBytes(mp+".meta"))==c.material.meta_sha256;
 }
 static void RankProbeCheckpoint(string priv,string run,string phase){
   Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
   string p=Path.Combine(priv,"checkpoint-"+phase);
   Need(!File.Exists(p)&&!File.Exists(p+".tmp"));
   File.WriteAllText(p+".tmp",run+"\n"+phase+"\n");File.Move(p+".tmp",p);
 }
 public static void UnusedDMaterialRun(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new RankResult{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     r.phase="environment";Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     r.phase="guard";Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var c=JsonUtility.FromJson<RankInput>(File.ReadAllText(Path.Combine(priv,"binding.json")));
     Need(c!=null&&c.run_id==run&&c.items.Length==3&&c.slots.Length==4&&c.passes.Select(x=>x.variants.Length).SequenceEqual(new[]{8,13,8,4}));
     string root=Directory.GetParent(Application.dataPath).FullName;
     r.phase="shader_import";StageBlob(c.shader,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);r.shader_identity=RankId(sh,c.shader);Need(r.shader_identity);
     r.shader_supported=sh.isSupported;r.shader_passes=sh.passCount;r.shader_properties=sh.GetPropertyCount();
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(r.shader_supported&&r.shader_passes==4&&r.shader_properties==16&&r.shader_errors==0);
     r.phase="variant_registration";var svc=new ShaderVariantCollection();
     try{foreach(var p in c.passes){
       var pr=new RankPassResult{mode=p.mode,requested=p.variants.Length};r.passes.Add(pr);
       foreach(var v in p.variants){try{
         Need(v.keywords!=null&&v.keywords.Distinct().Count()==v.keywords.Length);
         var variant=new ShaderVariantCollection.ShaderVariant(sh,RankPassType(p.mode),v.keywords);
         if(svc.Add(variant)){pr.admitted++;if(svc.Contains(variant))pr.contained++;}else pr.duplicate++;
       }catch(ArgumentException){pr.rejected++;}}
     }}finally{UnityEngine.Object.DestroyImmediate(svc);}
     foreach(var i in c.items)Stage(i,root,priv);
     StageBlob(c.material,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.phase="material_A";r.a=RankObserve(c,root,false);Need(RankAccepted(r.a));
     var old=File.ReadAllBytes(Path.Combine(priv,c.material.blob));var fix=File.ReadAllBytes(Path.Combine(priv,"native-material.bytes"));
     Need(old.Length==fix.Length&&Sha(old)==c.material.sha256&&Sha(fix)==c.fixed_sha256);
     for(int j=0;j<old.Length;j++)if(old[j]!=fix[j]){Need(old[j]==(byte)'3'&&fix[j]==(byte)'2');r.changed_type_bytes++;}
     Need(r.changed_type_bytes==3);
     try{
       r.phase="native_B";foreach(var i in c.items){RankNative(i,priv,root);r.native_exact++;}
       File.WriteAllBytes(Path.Combine(root,c.material.asset_path),fix);
       r.phase="material_B";r.b=RankObserve(c,root,true);Need(RankAccepted(r.b));
     }finally{
       string last=r.phase;r.phase="rollback_A";
       r.rollback_files_exact=RankRestore(c,priv,root);
       r.native_removed=c.items.All(i=>!File.Exists(Path.Combine(root,RankNativePath(i)))&&!File.Exists(Path.Combine(root,RankNativePath(i))+".meta"));
       r.restored=RankObserve(c,root,false);Need(r.rollback_files_exact&&r.native_removed&&RankAccepted(r.restored));r.phase=last;
     }
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");Need(r.shader_errors==0);
     r.status="OBSERVED";r.phase="complete";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
