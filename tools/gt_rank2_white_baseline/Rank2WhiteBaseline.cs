// Private source-export Dummy vs exact admitted shader; no Player.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
public static partial class MipImportValidation {
 static bool WhiteDummy;
 [Serializable] public class WhiteInput {
   public string run_id,dummy_sha,candidate_sha,marker_sha,binding_sha,cohort_sha;
 }
 [Serializable] public class WhiteResult {
   public string status="INCONCLUSIVE",phase="entry",run_id,backend,unity_version,marker_failure,failure_type;
   public bool private_guard,baseline_material_disk_exact,rollback_files_exact,marker_complete;
   public RankRow b;
   public List<RankSceneRow> rows=new List<RankSceneRow>();
 }
 static void WhitePhase(WhiteResult r,string priv,string run,string label){
   r.phase=label;RankProbeCheckpoint(priv,run,"white-"+label);
 }
 static Shader WhiteLoad(RankInput c,string root,string priv,string name,string sha,bool dummy){
   var p=Path.Combine(root,c.shader.asset_path);
   var raw=File.ReadAllBytes(Path.Combine(priv,name));Need(Sha(raw)==sha);
   Need(Sha(File.ReadAllBytes(p+".meta"))==c.shader.meta_sha256);
   // All three versions retain the same original ShaderImporter GUID.
   File.WriteAllBytes(p,raw);c.shader.sha256=sha;
   RankImport(c.shader.asset_path);RankImport(c.material.asset_path);
   var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);
   WhiteDummy=dummy;
   Need(RankId(sh,c.shader)&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh)&&RSceneBlob(c.shader,root));
   if(!dummy)Need(sh.passCount==4&&sh.GetPropertyCount()==16);
   return sh;
 }
 static void WhiteDraw(RankInput c,ExpandedInput sp,WhiteResult r,Shader sh,string root,string priv,string label){
   var graph=sp.graphs[0];var m=sp.meshes[sp.mesh_indices[0]];
   m.scenes=sp.scenes;m.lod_contract=sp.lod_contract;
   var row=new RankSceneRow{graph_index=0,state=label};r.rows.Add(row);
   RSceneOne(c,m,graph,row,sh,root,priv,false);
 }
 static bool WhiteFiles(RankInput c,ExpandedInput sp,string root){
   return RSceneBlob(c.shader,root)&&RSceneBlob(c.material,root)&&
     sp.meshes.All(m=>RSceneBlob(m.mesh,root))&&sp.scenes.All(s=>RSceneBlob(s,root))&&
     c.items.All(i=>{
       string p=Path.Combine(root,i.asset_path);
       return File.Exists(p)&&File.Exists(p+".meta")&&Sha(File.ReadAllBytes(p))==i.png_sha256&&
          Sha(File.ReadAllBytes(p+".meta"))==i.meta_sha256&&!File.Exists(Path.Combine(root,RankNativePath(i)));
     });
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new WhiteResult{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     WhitePhase(r,priv,run,"entry");
     Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var bind=File.ReadAllBytes(Path.Combine(priv,"binding.json"));var cohort=File.ReadAllBytes(Path.Combine(priv,"cohort.json"));
     var w=JsonUtility.FromJson<WhiteInput>(File.ReadAllText(Path.Combine(priv,"white.json")));
     var c=JsonUtility.FromJson<RankInput>(System.Text.Encoding.UTF8.GetString(bind));
     var sp=JsonUtility.FromJson<ExpandedInput>(System.Text.Encoding.UTF8.GetString(cohort));
     Need(w!=null&&c!=null&&sp!=null&&w.run_id==run&&c.run_id==run&&sp.run_id==run&&Sha(bind)==w.binding_sha&&Sha(cohort)==w.cohort_sha&&
       c.shader.sha256==w.candidate_sha&&w.candidate_sha=="4a4484da1000a79a220e40d0f851b5f8a05c9af7a3fa678eb57a1b489bcdca2b"&&
       c.items.Length==3&&sp.meshes.Length==12&&sp.graphs.Length==92&&sp.graphs[0].graph_index==0&&sp.lod_contract.target_level==1);
     var blank=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(blank.IsValid()&&blank.isLoaded);
     string root=Directory.GetParent(Application.dataPath).FullName;
     WhitePhase(r,priv,run,"stage");
     var candidateBlob=c.shader.blob;
     c.shader.blob="dummy.bytes";c.shader.sha256=w.dummy_sha;
     StageBlob(c.shader,root,priv);
     foreach(var i in c.items)Stage(i,root,priv);
     StageBlob(c.material,root,priv);
     foreach(var m in sp.meshes)StageBlob(m.mesh,root,priv);
     foreach(var s in sp.scenes)StageBlob(s,root,priv);
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     WhitePhase(r,priv,run,"A");
     var sh=WhiteLoad(c,root,priv,"dummy.bytes",w.dummy_sha,true);
     Need(WhiteFiles(c,sp,root));
     WhiteDraw(c,sp,r,sh,root,priv,"A");
     r.baseline_material_disk_exact=WhiteFiles(c,sp,root);Need(r.baseline_material_disk_exact);
     try{
       WhitePhase(r,priv,run,"B");
       sh=WhiteLoad(c,root,priv,candidateBlob,w.candidate_sha,false);
       r.b=RankObserve(c,root,false);Need(RankAccepted(r.b)&&WhiteFiles(c,sp,root));
       WhiteDraw(c,sp,r,sh,root,priv,"B");Need(WhiteFiles(c,sp,root));
       if(!String.IsNullOrEmpty(w.marker_sha)){
         // Optional instrumented comparison, not the actual unmodified shader.
         try{
           WhitePhase(r,priv,run,"marker");
           sh=WhiteLoad(c,root,priv,"marker.bytes",w.marker_sha,false);
           Need(RankAccepted(RankObserve(c,root,false)));
           WhiteDraw(c,sp,r,sh,root,priv,"M");
           WhitePhase(r,priv,run,"B2");
           sh=WhiteLoad(c,root,priv,candidateBlob,w.candidate_sha,false);
           Need(RankAccepted(RankObserve(c,root,false)));
           WhiteDraw(c,sp,r,sh,root,priv,"B2");Need(WhiteFiles(c,sp,root));
           r.marker_complete=true;
         }catch(Exception e){r.marker_failure=e.GetType().Name;}
       }
     }finally{
       WhitePhase(r,priv,run,"restored");
       sh=WhiteLoad(c,root,priv,"dummy.bytes",w.dummy_sha,true);
       WhiteDraw(c,sp,r,sh,root,priv,"restored");
       r.rollback_files_exact=WhiteFiles(c,sp,root);Need(r.rollback_files_exact);
     }
     WhitePhase(r,priv,run,"complete");r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_type=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
