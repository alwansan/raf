// Expanded exact source-linked cohort; reuse previously proved native and scene methods.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
public static partial class MipImportValidation {
 [Serializable] public class ExpandedInput {
   public string run_id;public RankSceneInput[] meshes;public Blob[] scenes;public RankSceneGraph[] graphs;
   public int[] mesh_indices,representatives;
 }
 [Serializable] public class ExpandedResult {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category;
   public bool private_guard,shader_identity,shader_supported,rollback_files_exact;
   public int native_exact,native_graphs,native_meshes,restored_graphs,restored_meshes,shader_errors;
   public RankRow a,b,restored;public List<RankSceneRow> rows=new List<RankSceneRow>();
 }
 static void ExpandedPhase(ExpandedResult r,string priv,string run,string p){r.phase=p;RankProbeCheckpoint(priv,run,"cohort-"+p);}
 static void ExpandedCensus(RankInput cfg,ExpandedInput sp,ExpandedResult r,Shader sh,string root,bool native){
   var tested=new HashSet<int>();
   for(int si=0;si<sp.scenes.Length;si++){
     var sb=sp.scenes[si];var blank=SceneManager.GetActiveScene();Need(blank.IsValid()&&blank.isLoaded&&String.IsNullOrEmpty(blank.path));
     var scene=EditorSceneManager.OpenScene(sb.asset_path,OpenSceneMode.Additive);
     Need(scene.IsValid()&&scene.isLoaded&&SceneManager.SetActiveScene(scene));
     try{
       Need(AssetDatabase.AssetPathToGUID(scene.path)==sb.guid&&RSceneBlob(sb,root));
       var renderers=new Dictionary<string,MeshRenderer>();
       foreach(var go in scene.GetRootGameObjects())foreach(var q in go.GetComponentsInChildren<MeshRenderer>(true)){
         var id=RSceneId(q,sb.guid);if(id!=null)renderers.Add(id,q);
       }
       foreach(var g in sp.graphs.Where(x=>x.scene_index==si)){
         Need(renderers.TryGetValue(g.renderer_id,out var rend));var mf=rend.GetComponent<MeshFilter>();
         Need(RSceneId(mf,sb.guid)==g.filter_id&&RSceneId(rend.gameObject,sb.guid)==g.owner_id&&mf!=null&&mf.gameObject==rend.gameObject);
         Need(rend.enabled&&rend.gameObject.activeInHierarchy&&RSceneWorld(rend.transform.localToWorldMatrix,g.source_world)&&rend.gameObject.layer==g.source_layer);
         int mi=sp.mesh_indices[g.graph_index];var spec=sp.meshes[mi];var mesh=mf.sharedMesh;
         var mats=rend.sharedMaterials;var mat=mats.Length==1?mats[0]:null;
         Need(RankId(mesh,spec.mesh)&&RankId(mat,cfg.material)&&RSceneLinks(rend,mf,mesh,mat,cfg,sh,native));
         if(tested.Add(mi)){Need(RSceneMesh(mesh,spec));if(native)r.native_meshes++;else r.restored_meshes++;}
         if(native)r.native_graphs++;else r.restored_graphs++;
       }
       Need(RSceneBlob(sb,root));
     }finally{Need(SceneManager.SetActiveScene(blank));Need(EditorSceneManager.CloseScene(scene,true));}
   }
   Need(tested.Count==12&&(native?r.native_graphs:r.restored_graphs)==92);
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new ExpandedResult{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     ExpandedPhase(r,priv,run,"entry");ExpandedPhase(r,priv,run,"environment");
     Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     ExpandedPhase(r,priv,run,"guard");Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var c=JsonUtility.FromJson<RankInput>(File.ReadAllText(Path.Combine(priv,"binding.json")));
     var sp=JsonUtility.FromJson<ExpandedInput>(File.ReadAllText(Path.Combine(priv,"cohort.json")));
     Need(c!=null&&sp!=null&&c.run_id==run&&sp.run_id==run&&c.items.Length==3&&c.slots.Length==4&&sp.meshes.Length==12&&sp.graphs.Length==92&&sp.mesh_indices.Length==92&&sp.representatives.Length==11&&sp.scenes.Length>=1&&sp.scenes.Length<=6);
     Need(sp.graphs.Select(g=>g.graph_index).SequenceEqual(Enumerable.Range(0,92))&&sp.graphs.All(g=>g.scene_index>=0&&g.scene_index<sp.scenes.Length)
          &&sp.mesh_indices.All(i=>i>=0&&i<12)&&sp.mesh_indices.Distinct().Count()==12
          &&sp.representatives.All(i=>i>=0&&i<92)&&sp.representatives.Select(i=>sp.mesh_indices[i]).Distinct().Count()==11);
     var blank=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(blank.IsValid()&&blank.isLoaded);
     string root=Directory.GetParent(Application.dataPath).FullName;
     ExpandedPhase(r,priv,run,"stage");
     StageBlob(c.shader,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);r.shader_identity=RankId(sh,c.shader);Need(r.shader_identity);
     r.shader_supported=sh.isSupported;r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(r.shader_supported&&sh.passCount==4&&sh.GetPropertyCount()==16&&r.shader_errors==0);
     foreach(var i in c.items)Stage(i,root,priv);StageBlob(c.material,root,priv);
     foreach(var m in sp.meshes)StageBlob(m.mesh,root,priv);
     foreach(var s in sp.scenes)StageBlob(s,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.a=RankObserve(c,root,false);Need(RankAccepted(r.a));
     var old=File.ReadAllBytes(Path.Combine(priv,c.material.blob));var fix=File.ReadAllBytes(Path.Combine(priv,"native-material.bytes"));
     Need(old.Length==fix.Length&&Sha(old)==c.material.sha256&&Sha(fix)==c.fixed_sha256);
     int changes=0;for(int j=0;j<old.Length;j++)if(old[j]!=fix[j]){Need(old[j]==(byte)'3'&&fix[j]==(byte)'2');changes++;}Need(changes==3);
     try{
       ExpandedPhase(r,priv,run,"native_B");
       foreach(var i in c.items){RankNative(i,priv,root);r.native_exact++;}
       File.WriteAllBytes(Path.Combine(root,c.material.asset_path),fix);
       r.b=RankObserve(c,root,true);Need(RankAccepted(r.b));
       ExpandedPhase(r,priv,run,"census_B");ExpandedCensus(c,sp,r,sh,root,true);
       ExpandedPhase(r,priv,run,"draw_B");
       foreach(int gi in sp.representatives){
         var g=sp.graphs[gi];var m=sp.meshes[sp.mesh_indices[gi]];m.scenes=sp.scenes;
         var row=new RankSceneRow{graph_index=gi,state="B"};r.rows.Add(row);
         RSceneOne(c,m,g,row,sh,root,priv,true);
       }
     }finally{
       string last=r.phase;ExpandedPhase(r,priv,run,"rollback_A");
       r.rollback_files_exact=RankRestore(c,priv,root);Need(r.rollback_files_exact);r.phase=last;
     }
     ExpandedPhase(r,priv,run,"census_A");
     r.restored=RankObserve(c,root,false);Need(RankAccepted(r.restored));
     ExpandedCensus(c,sp,r,sh,root,false);
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(r.shader_errors==0&&r.rows.Count==11&&sp.scenes.All(s=>RSceneBlob(s,root))&&sp.meshes.All(m=>RSceneBlob(m.mesh,root))&&RSceneBlob(c.shader,root));
     ExpandedPhase(r,priv,run,"complete");r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
