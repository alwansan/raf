// Private guarded source material import; no original data in the repository.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static partial class SelectedArrayUnity {
 [Serializable] public class SharedAsset {
   public string path,blob,meta_blob,guid,sha256,meta_sha256;public long file_id;public bool reuse;
 }
 [Serializable] public class SharedMaterial {
   public string path,guid,before_blob,before_sha,after_blob,after_sha,meta_blob,meta_sha,array_property;
   public long file_id;public bool instancing,selected;public int graph_count;public DrawSlot[] slots;public DrawNumber[] numbers;
 }
 [Serializable] public class SharedConfig {public string run_id,shader_sha,array_guid;public SharedMaterial[] materials;public SharedAsset[] assets;}
 [Serializable] public class SharedPhase {
   public string name;public int materials,material_ids,shader_ids,instancing_matches,array_pointer_expected,yaml_exact,meta_exact,
     serialized_slots_and_uv,texture2d_runtime_exact,declared_numbers,runtime_numbers_exact,keywords_stable;
 }
 [Serializable] public class SharedReceipt {
   public string run_id,phase="initial",failure_category="";public int texture_identities,texture_files_exact,texture_metas_exact;
   public bool native_array_identity,native_array_bytes_exact,native_array_sampler_exact;
   public List<SharedPhase> phases=new List<SharedPhase>();
 }
 static byte[] SharedRead(string priv,string blob,string sha){
   var data=File.ReadAllBytes(Path.Combine(priv,blob));Need(Sha(data)==sha);return data;
 }
 static void SharedImport(string path){AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);}
 static string SharedKeys(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   CaptureAddRoutes(cfg,r,mesh,source,priv);
   var x=JsonUtility.FromJson<SharedConfig>(File.ReadAllText(Path.Combine(priv,"shared-array-config.json")));
   Need(x.run_id==cfg.run_id&&x.array_guid==cfg.array_guid&&x.materials.Length==14&&x.materials.Sum(m=>m.graph_count)==631);
   string root=Directory.GetParent(Application.dataPath).FullName;
   var er=new SharedReceipt{run_id=cfg.run_id};
   var before=new Dictionary<string,byte[]>();var keys=new Dictionary<string,string>();
   try{
     er.phase="source_array";
     var shader=source.shader;Need(shader!=null&&ObjectId(shader,cfg.shader_guid,4800000)&&shader.passCount==4&&ShaderErrors(shader)==0&&
       Sha(File.ReadAllBytes(AssetPath(root,cfg.shader_path)))==x.shader_sha);
     var array=source.GetTexture(cfg.selected_property) as Texture2DArray;
     er.native_array_identity=ObjectId(array,cfg.array_guid,18700000)&&array.width==1024&&array.height==1024&&array.depth==2&&array.mipmapCount==11;
     Need(er.native_array_identity);
     Raw(array,Path.Combine(priv,"shared-array-readback.bytes"));
     er.native_array_bytes_exact=Sha(File.ReadAllBytes(Path.Combine(priv,"shared-array-readback.bytes")))==cfg.array_sha;
     er.native_array_sampler_exact=(int)array.filterMode==cfg.sampler[0]&&array.anisoLevel==cfg.sampler[1]&&
       (int)array.wrapModeU==cfg.sampler[2]&&(int)array.wrapModeV==cfg.sampler[3]&&(int)array.wrapModeW==cfg.sampler[4]&&FloatBits(array.mipMapBias,cfg.mip_bias);
     Need(er.native_array_bytes_exact&&er.native_array_sampler_exact);
     er.phase="texture_import";
     foreach(var t in x.assets){
       string dst=AssetPath(root,t.path);
       if(!t.reuse){
         Need(!File.Exists(dst)&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
         Directory.CreateDirectory(Path.GetDirectoryName(dst));
         File.WriteAllBytes(dst,SharedRead(priv,t.blob,t.sha256));File.WriteAllBytes(dst+".meta",SharedRead(priv,t.meta_blob,t.meta_sha256));
       }
     }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     foreach(var t in x.assets){
       var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(t.path);string dst=AssetPath(root,t.path);
       if(ObjectId(tex,t.guid,t.file_id))er.texture_identities++;
       if(Sha(File.ReadAllBytes(dst))==t.sha256)er.texture_files_exact++;
       if(Sha(File.ReadAllBytes(dst+".meta"))==t.meta_sha256)er.texture_metas_exact++;
     }
     Need(er.texture_identities==x.assets.Length&&er.texture_files_exact==x.assets.Length&&er.texture_metas_exact==x.assets.Length);
     er.phase="material_import";
     foreach(var m in x.materials){
       Need(m.file_id==2100000&&m.slots.Length==6&&m.slots.Count(s=>s.cls==187)==1&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
       string dst=AssetPath(root,m.path);Need(!File.Exists(dst));
       var raw=SharedRead(priv,m.before_blob,m.before_sha);var fixedRaw=SharedRead(priv,m.after_blob,m.after_sha);
       Need(raw.Length==fixedRaw.Length&&raw.Zip(fixedRaw,(a,b)=>a!=b?1:0).Sum()==1);
       before.Add(m.path,raw);Directory.CreateDirectory(Path.GetDirectoryName(dst));
       File.WriteAllBytes(dst,raw);File.WriteAllBytes(dst+".meta",SharedRead(priv,m.meta_blob,m.meta_sha));
     }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     foreach(string phase in new[]{"before","corrected","restored"}){
       er.phase=phase;bool corrected=phase=="corrected";
       var pr=new SharedPhase{name=phase};er.phases.Add(pr);
       foreach(var m in x.materials){
         string dst=AssetPath(root,m.path);string expected=corrected?m.after_sha:m.before_sha;
         if(phase!="before"){
           File.WriteAllBytes(dst,corrected?SharedRead(priv,m.after_blob,m.after_sha):before[m.path]);
           SharedImport(m.path);
         }
         var mat=AssetDatabase.LoadAssetAtPath<Material>(m.path);Need(mat!=null);pr.materials++;
         if(ObjectId(mat,m.guid,m.file_id))pr.material_ids++;
         if(mat.shader==shader)pr.shader_ids++;
         if(mat.enableInstancing==m.instancing)pr.instancing_matches++;
         if(Sha(File.ReadAllBytes(dst))==expected)pr.yaml_exact++;
         if(Sha(File.ReadAllBytes(dst+".meta"))==m.meta_sha)pr.meta_exact++;
         string k=SharedKeys(mat);if(phase=="before")keys.Add(m.path,k);
         if(keys[m.path]==k)pr.keywords_stable++;
         foreach(var slot in m.slots){
           bool isArray=slot.cls==187;bool positive=slot.file_id!=0&&(!isArray||corrected);
           bool serialized=SerializedSlot(mat,slot,positive,out bool uv);
           if(serialized&&uv)pr.serialized_slots_and_uv++;
           bool runtime=mat.HasProperty(slot.name)&&ObjectId(mat.GetTexture(slot.name),slot.guid,slot.file_id);
           if(isArray&&mat.HasProperty(slot.name)&&serialized&&runtime==corrected)pr.array_pointer_expected++;
           if(slot.cls==28&&runtime&&serialized)pr.texture2d_runtime_exact++;
         }
         foreach(var num in m.numbers){
           if(!mat.HasProperty(num.name))continue;
           pr.declared_numbers++;
           if(num.kind=="float"&&FloatBits(mat.GetFloat(num.name),num.value[0]))pr.runtime_numbers_exact++;
           if(num.kind=="color"){
             var c=mat.GetColor(num.name);
             if(FloatBits(c.r,num.value[0])&&FloatBits(c.g,num.value[1])&&FloatBits(c.b,num.value[2])&&FloatBits(c.a,num.value[3]))pr.runtime_numbers_exact++;
           }
         }
       }
     }
     Need(ShaderErrors(shader)==0);er.phase="complete";
   }catch(Exception e){er.failure_category=e.GetType().Name;throw;}
   finally{
     // Private import project is discarded by CI; still restore each
     // original Material byte sequence even when a diagnostic fails.
     foreach(var m in x.materials){
       if(before.TryGetValue(m.path,out byte[] raw)){
         string dst=AssetPath(root,m.path);
         if(File.Exists(dst)&&Sha(File.ReadAllBytes(dst))!=m.before_sha){
           File.WriteAllBytes(dst,raw);SharedImport(m.path);
         }
       }
     }
     File.WriteAllText(Path.Combine(priv,"shared-array-editor.json"),JsonUtility.ToJson(er));
   }
 }
}
#endif
