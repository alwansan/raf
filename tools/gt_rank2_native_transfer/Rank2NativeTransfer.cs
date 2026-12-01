// Save/reload original-source native assets; host transfers only exact files.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class TransferInput {public string run_id,input_sha;}
 [Serializable] public class TransferNative {
   public string label,raw_sha256,asset_sha256,meta_sha256;
   public bool native_identity_exact,sampler_exact,raw_exact,png_preserved;
 }
 [Serializable] public class TransferReceipt {
   public string status="INCONCLUSIVE",phase="entry",run_id,input_sha,backend,unity_version,folder_meta_sha,failure_type;
   public bool private_guard,serialization_restored;
   public int shader_errors;
   public List<TransferNative> native=new List<TransferNative>();
   public List<RankRow> materials=new List<RankRow>();
 }
 static void TransferPhase(TransferReceipt r,string priv,string run,string p){
   r.phase=p;RankProbeCheckpoint(priv,run,"transfer-"+p);
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new TransferReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   var serialization=EditorSettings.serializationMode;
   try{
     TransferPhase(r,priv,run,"entry");
     Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var data=File.ReadAllBytes(Path.Combine(priv,"input.json"));r.input_sha=Sha(data);
     var w=JsonUtility.FromJson<TransferInput>(File.ReadAllText(Path.Combine(priv,"transfer.json")));
     var c=JsonUtility.FromJson<CloneInput>(Encoding.UTF8.GetString(data));
     Need(w!=null&&c!=null&&w.run_id==run&&c.run_id==run&&w.input_sha==r.input_sha&&c.items.Length==42&&
       c.native_items.Length==42&&c.materials.Length==14&&c.fixed_files.Length==14&&
       c.items.Select(i=>i.guid).Concat(c.native_items.Select(i=>i.guid)).Distinct().Count()==84&&
       c.shader.sha256=="4a4484da1000a79a220e40d0f851b5f8a05c9af7a3fa678eb57a1b489bcdca2b");
     string root=Directory.GetParent(Application.dataPath).FullName;
     TransferPhase(r,priv,run,"stage");
     EditorSettings.serializationMode=SerializationMode.ForceText;
     Need(EditorSettings.serializationMode==SerializationMode.ForceText);
     StageBlob(c.shader,root,priv);foreach(var i in c.items)Stage(i,root,priv);
     foreach(var m in c.materials)StageBlob(m.material,root,priv);
     Directory.CreateDirectory(Path.Combine(root,"Assets","GTNative"));
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);
     Need(RankId(sh,c.shader)&&sh.isSupported&&sh.passCount==4&&sh.GetPropertyCount()==16&&!ShaderUtil.ShaderHasError(sh));
     TransferPhase(r,priv,run,"save_native");
     for(int i=0;i<c.items.Length;i++){
       var x=c.native_items[i];var row=CloneCreate(c.items[i],x,root,priv,null);
       string path=Path.Combine(root,RankNativePath(x));
       r.native.Add(new TransferNative{label=row.label,raw_sha256=row.raw_sha256,native_identity_exact=row.native_identity_exact,
         sampler_exact=row.sampler_exact,raw_exact=row.raw_exact,png_preserved=row.png_preserved,
         asset_sha256=Sha(File.ReadAllBytes(path)),meta_sha256=Sha(File.ReadAllBytes(path+".meta"))});
     }
     r.folder_meta_sha=Sha(File.ReadAllBytes(Path.Combine(root,"Assets","GTNative.meta")));
     TransferPhase(r,priv,run,"import_selected_materials");
     for(int i=0;i<c.materials.Length;i++){
       var m=c.materials[i];var raw=File.ReadAllBytes(Path.Combine(priv,c.fixed_files[i]));
       Need(Sha(raw)==m.fixed_sha256);File.WriteAllBytes(Path.Combine(root,m.material.asset_path),raw);
     }
     r.materials=CloneObserve(c,root,true);
     Need(r.materials.Count==14&&r.materials.All(RankAccepted)&&c.items.All(x=>CloneOriginal(x,root)));
     for(int i=0;i<c.native_items.Length;i++){
       string path=Path.Combine(root,RankNativePath(c.native_items[i]));
       Need(Sha(File.ReadAllBytes(path))==r.native[i].asset_sha256&&Sha(File.ReadAllBytes(path+".meta"))==r.native[i].meta_sha256);
     }
     Need(Sha(File.ReadAllBytes(Path.Combine(root,"Assets","GTNative.meta")))==r.folder_meta_sha);
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(r.shader_errors==0);
     TransferPhase(r,priv,run,"complete");r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_type=e.GetType().Name;}
   finally{EditorSettings.serializationMode=serialization;r.serialization_restored=EditorSettings.serializationMode==serialization;}
   if(!r.serialization_restored)code=2;
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
