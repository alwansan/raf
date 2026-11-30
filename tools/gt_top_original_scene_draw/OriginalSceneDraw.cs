// Private isolated multi-material representative draws. Original content is never committed.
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
using System.Globalization;
public static partial class MipImportValidation {
 [Serializable] public class BatchCase {
   public int case_index,vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride,graph_count;
   public string vertex_sha,index_sha,material_label;public Blob mesh;public bool source_geometry_exact,array_linked;
 }
 [Serializable] public class BatchInput {public string run_id;public Blob candidate;public BatchCase[] cases;public int planned_captures,texture_count;public Blob original_scene;public string renderer_id,filter_id,owner_id;public int source_layer;public float[] source_world;public string[] source_saved_keywords;}
 [Serializable] public class BatchCaseReceipt {
   public int case_index,captures,forward_views;public string phase="start",failure_category,checkpoint="none";
   public bool mesh_identity,mesh_bytes_exact,material_identity,material_unchanged,keywords_unchanged,keyword_final_observed,disk_final_observed;
   public List<BatchKeyStep> key_steps=new List<BatchKeyStep>();
 }
 [Serializable] public class BatchKeyStep {
   public string step;public int view=-1,added,removed,initial_added,initial_removed,count;
   public bool disk_exact,material_identity,shader_identity,read_repeat_exact;public string[] private_names;
 }
 [Serializable] public class BatchReceipt {
   public string run_id,phase="start",failure_category;public bool scene_before_source_load,shader_identity,shader_supported;
   public int shader_passes,shader_errors;public List<BatchCaseReceipt> cases=new List<BatchCaseReceipt>();
   public List<BatchKeywordSpace> private_keyword_space=new List<BatchKeywordSpace>();
 }
 [Serializable] public class BatchKeywordSpace {public string name;public bool overridable;
 }
 static bool BatchId(UnityEngine.Object o,Blob b){
   return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out string g,out long id)&&g==b.guid&&id==b.file_id&&AssetDatabase.GetAssetPath(o)==b.asset_path;
 }
 static string[] BatchKeys(Material m){return m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();}
 static void BatchObserveKeys(BatchCaseReceipt r,Material mat,CohortMaterial m,Shader shader,string path,
                            string step,int view,string[] initial,ref string[] prior){
   r.checkpoint=step;
   var now=BatchKeys(mat);var repeated=BatchKeys(mat);
   Need(now.Distinct().Count()==now.Length);
   var p=prior??now;var origin=initial??now;
   r.key_steps.Add(new BatchKeyStep{step=step,view=view,count=now.Length,private_names=now,read_repeat_exact=now.SequenceEqual(repeated),
      added=now.Except(p,StringComparer.Ordinal).Count(),removed=p.Except(now,StringComparer.Ordinal).Count(),
      initial_added=now.Except(origin,StringComparer.Ordinal).Count(),initial_removed=origin.Except(now,StringComparer.Ordinal).Count(),
      disk_exact=Sha(File.ReadAllBytes(path))==m.sha256&&Sha(File.ReadAllBytes(path+".meta"))==m.meta_sha256,
      material_identity=BatchId(mat,m),shader_identity=mat.shader==shader});
   prior=now;
 }
 static void BatchCapture(Camera cam,MeshRenderer rend,Material mat,RenderTexture rt,string path,bool draw,BatchCaseReceipt r){
   Need(cam!=null&&rend!=null&&rt!=null&&rt.IsCreated()&&(!draw?ReferenceEquals(mat,null):mat!=null&&mat.shader!=null));
   rend.enabled=draw;if(draw)rend.sharedMaterial=mat;cam.Render();
   BatchRead(rt,path,r);
 }
 static void BatchRead(RenderTexture rt,string path,BatchCaseReceipt r){
   var old=RenderTexture.active;RenderTexture.active=rt;var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
   try{
     read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
     using(var writer=new BinaryWriter(new FileStream(path,FileMode.CreateNew,FileAccess.Write)))
       foreach(var c in read.GetPixels()){writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
   }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
   r.captures++;
 }

 [Serializable] public class OriginalSceneReceipt {
   public string run_id,phase="start",failure_category;
   public int captures,forward_views,isolated_renderers,isolated_lights,isolated_other,shader_passes,shader_errors;
   public bool scene_identity,renderer_identity,filter_identity,owner_identity,world_exact,layer_exact,source_active;
   public bool mesh_identity,mesh_bytes_exact,material_identity,initial_keywords_exact,source_links_unassigned,runtime_keywords_unchanged;
   public bool source_scene_disk_exact,component_restored,isolation_restored,shader_identity,shader_supported,control_supported;
 }
 static string SceneId(UnityEngine.Object o,string guid){
   if(o==null)return null;var id=GlobalObjectId.GetGlobalObjectIdSlow(o);
   return id.assetGUID.ToString()==guid&&id.targetPrefabId==0&&id.targetObjectId!=0?unchecked((long)id.targetObjectId).ToString(CultureInfo.InvariantCulture):null;
 }
 static bool SameWorld(Matrix4x4 m,float[] expect){
   if(expect==null||expect.Length!=16)return false;
   for(int y=0;y<4;y++)for(int x=0;x<4;x++){float a=m[y,x],b=expect[y*4+x];if(Single.IsNaN(a)||Single.IsInfinity(a)||Mathf.Abs(a-b)>Mathf.Max(.00002f,.000002f*Mathf.Max(Mathf.Abs(a),Mathf.Abs(b))))return false;}
   return true;
 }
 static bool ExactBlob(Blob b,string root){
   string p=Path.Combine(root,b.asset_path);
   return Sha(File.ReadAllBytes(p))==b.sha256&&Sha(File.ReadAllBytes(p+".meta"))==b.meta_sha256;
 }
 static void SceneCapture(Camera cam,RenderTexture rt,string priv,int view,string label,OriginalSceneReceipt r){
   var cr=new BatchCaseReceipt();cam.Render();BatchRead(rt,Path.Combine(priv,"original-view-"+view+"-"+label+".f32"),cr);r.captures+=cr.captures;
 }
 static void DrawScene(BatchInput spec,CohortInput cfg,CohortReceipt all,OriginalSceneReceipt r,Shader sh,string root,string priv){
   var sp=spec.cases[0];var m=cfg.materials[0];
   r.phase="identity";
   var scene=SceneManager.GetSceneByPath(spec.original_scene.asset_path);
   Need(scene.IsValid()&&scene.isLoaded&&SceneManager.SetActiveScene(scene));
   r.scene_identity=AssetDatabase.AssetPathToGUID(scene.path)==spec.original_scene.guid&&ExactBlob(spec.original_scene,root);
   Need(r.scene_identity);
   var roots=scene.GetRootGameObjects();
   var rend=roots.SelectMany(g=>g.GetComponentsInChildren<MeshRenderer>(true)).Single(x=>SceneId(x,spec.original_scene.guid)==spec.renderer_id);
   r.renderer_identity=SceneId(rend,spec.original_scene.guid)==spec.renderer_id;
   var mf=rend.GetComponent<MeshFilter>();r.filter_identity=SceneId(mf,spec.original_scene.guid)==spec.filter_id;
   r.owner_identity=SceneId(rend.gameObject,spec.original_scene.guid)==spec.owner_id&&mf!=null&&mf.gameObject==rend.gameObject;
   var mesh=mf.sharedMesh;var mats=rend.sharedMaterials;
   var mat=mats.Length==1?mats[0]:null;
   r.mesh_identity=BatchId(mesh,sp.mesh);r.material_identity=BatchId(mat,m)&&mat.shader==sh;
   r.world_exact=SameWorld(rend.transform.localToWorldMatrix,spec.source_world);r.layer_exact=rend.gameObject.layer==spec.source_layer;
   r.source_active=rend.enabled&&rend.gameObject.activeInHierarchy;
   Need(r.renderer_identity&&r.filter_identity&&r.owner_identity&&r.mesh_identity&&r.material_identity&&r.world_exact&&r.layer_exact&&r.source_active);
   Need(mesh.vertexCount==sp.vertex_count&&mesh.subMeshCount==1&&mesh.vertexBufferCount==1&&mesh.GetVertexBufferStride(0)==sp.mesh_stride&&(int)mesh.indexFormat==sp.index_format);
   using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
     var d=data[0];byte[] v=d.GetVertexData<byte>(0).ToArray();byte[] idx;
     if(mesh.indexFormat==IndexFormat.UInt16){var q=d.GetIndexData<ushort>().ToArray();idx=new byte[q.Length*2];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     else{var q=d.GetIndexData<uint>().ToArray();idx=new byte[q.Length*4];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     r.mesh_bytes_exact=v.Length==sp.vertex_bytes&&Sha(v)==sp.vertex_sha&&idx.Length==sp.index_bytes&&Sha(idx)==sp.index_sha;
   }
   Need(r.mesh_bytes_exact);
   var keys=BatchKeys(mat);r.initial_keywords_exact=keys.SequenceEqual(spec.source_saved_keywords.OrderBy(x=>x,StringComparer.Ordinal));Need(r.initial_keywords_exact);
   var mr=new CohortMatReceipt{label=m.label};all.materials.Add(mr);ObserveCohortMaterial(m,root,mr);
   Need(rend.sharedMaterials.Length==1&&rend.sharedMaterial==mat&&mf.sharedMesh==mesh&&BatchKeys(mat).SequenceEqual(keys));
   var oldJson=EditorJsonUtility.ToJson(rend);var oldFilter=EditorJsonUtility.ToJson(mf);var oldWorld=rend.transform.localToWorldMatrix;
   var restore=new List<Action>();var checks=new List<Func<bool>>();
   GameObject cameraObject=null,lightObject=null;Material control=null;RenderTexture rt=null;
   var oldSun=RenderSettings.sun;var oldFog=RenderSettings.fog;var oldLights=QualitySettings.pixelLightCount;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;float oldReflection=RenderSettings.reflectionIntensity;
   try{
     r.phase="isolate";
     foreach(var g in roots){
       foreach(var q in g.GetComponentsInChildren<Renderer>(true)){
         if(q==rend)continue;bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);
         if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_renderers++;}
       }
       foreach(var q in g.GetComponentsInChildren<Light>(true)){
         bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);
         if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_lights++;}
       }
       foreach(var q in g.GetComponentsInChildren<Terrain>(true)){
         bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);
         if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other++;}
       }
       foreach(var q in g.GetComponentsInChildren<Canvas>(true)){
         bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);
         if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other++;}
       }
       foreach(var q in g.GetComponentsInChildren<Projector>(true)){
         bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);
         if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;r.isolated_other++;}
       }
     }
     int mask=unchecked(1<<spec.source_layer);
     QualitySettings.pixelLightCount=1;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
     lightObject=new GameObject("GT diagnostic light");var sun=lightObject.AddComponent<Light>();sun.type=LightType.Directional;
     sun.intensity=2;sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=mask;sun.shadows=LightShadows.None;
     sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     cameraObject=new GameObject("GT diagnostic camera");var cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=mask;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     var bound=rend.bounds;float radius=bound.extents.magnitude;Need(radius>.001f&&!Single.IsNaN(radius)&&!Single.IsInfinity(radius)&&radius<1e5f);
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     var ctrl=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");r.control_supported=ctrl!=null&&ctrl.isSupported;Need(r.control_supported);
     control=new Material(ctrl);r.source_links_unassigned=true;r.runtime_keywords_unchanged=true;
     r.phase="draw";
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,1,1)};
     for(int v=0;v<views.Length;v++){
       cam.transform.position=bound.center+views[v].normalized*(radius*3+1);cam.transform.LookAt(bound.center,Vector3.up);
       rend.enabled=false;SceneCapture(cam,rt,priv,v,"clear",r);
       rend.enabled=true;
       Need(rend.sharedMaterial==mat&&mf.sharedMesh==mesh&&SceneId(rend,spec.original_scene.guid)==spec.renderer_id);
       SceneCapture(cam,rt,priv,v,"source",r);
       r.runtime_keywords_unchanged&=keys.SequenceEqual(BatchKeys(mat));
       SceneCapture(cam,rt,priv,v,"repeat",r);
       r.runtime_keywords_unchanged&=keys.SequenceEqual(BatchKeys(mat));
       rend.sharedMaterial=control;SceneCapture(cam,rt,priv,v,"control",r);
       rend.sharedMaterial=mat;SceneCapture(cam,rt,priv,v,"restored",r);
       r.runtime_keywords_unchanged&=keys.SequenceEqual(BatchKeys(mat));
       Need(cam.actualRenderingPath==RenderingPath.Forward&&rend.sharedMaterial==mat&&mf.sharedMesh==mesh&&rend.transform.localToWorldMatrix.Equals(oldWorld));
       r.forward_views++;
     }
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     r.phase="restore";
   }finally{
     if(rend!=null){rend.sharedMaterials=mats;rend.enabled=true;}
     if(cameraObject!=null)UnityEngine.Object.DestroyImmediate(cameraObject);
     if(lightObject!=null)UnityEngine.Object.DestroyImmediate(lightObject);
     if(control!=null)UnityEngine.Object.DestroyImmediate(control);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;QualitySettings.pixelLightCount=oldLights;
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
     RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;
     for(int i=restore.Count-1;i>=0;i--)restore[i]();
     r.isolation_restored=checks.All(q=>q());
     r.component_restored=EditorJsonUtility.ToJson(rend)==oldJson&&EditorJsonUtility.ToJson(mf)==oldFilter&&rend.transform.localToWorldMatrix.Equals(oldWorld)&&rend.sharedMaterial==mat&&mf.sharedMesh==mesh;
     r.source_scene_disk_exact=ExactBlob(spec.original_scene,root)&&ExactBlob(sp.mesh,root)&&ExactBlob(m,root)&&ExactBlob(spec.candidate,root);
   }
   Need(r.captures==10&&r.forward_views==2&&r.runtime_keywords_unchanged&&r.isolation_restored&&r.component_restored&&r.source_scene_disk_exact&&r.shader_errors==0);
 }
 public static void RunConsumer(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CohortReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   var b=new OriginalSceneReceipt{run_id=run};
   try{
     b.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     b.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var cfg=JsonUtility.FromJson<CohortInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     var spec=JsonUtility.FromJson<BatchInput>(File.ReadAllText(Path.Combine(priv,"batch.json")));
     Need(cfg!=null&&spec!=null&&cfg.run_id==run&&spec.run_id==run&&cfg.items.Length==spec.texture_count&&cfg.materials.Length==1&&spec.cases.Length==1&&spec.planned_captures==10);
     var blank=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(blank.IsValid()&&blank.isLoaded);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
     string root=Directory.GetParent(Application.dataPath).FullName;
     b.phase="native_dependencies";
     foreach(var item in cfg.items){var tr=new CohortTextureReceipt{label=item.label};r.textures.Add(tr);InstallCohortTexture(item,priv,root,compute,tr);}
     b.phase="stage";StageBlob(spec.candidate,root,priv);StageBlob(spec.cases[0].mesh,root,priv);StageBlob(cfg.materials[0],root,priv);
     // All SaveAssets operations finish before original scene import/open.
     StageBlob(spec.original_scene,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     b.phase="scene_open";var scene=EditorSceneManager.OpenScene(spec.original_scene.asset_path,OpenSceneMode.Additive);Need(scene.IsValid()&&scene.isLoaded);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(spec.candidate.asset_path);b.shader_identity=BatchId(sh,spec.candidate);
     Need(b.shader_identity);b.shader_supported=sh.isSupported;b.shader_passes=sh.passCount;
     Need(b.shader_supported&&b.shader_passes==4);
     DrawScene(spec,cfg,r,b,sh,root,priv);
     r.status="OBSERVED";r.phase="complete";b.phase="complete";code=0;
   }catch(Exception e){b.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");
       File.WriteAllText(Path.Combine(priv,"original-scene-receipt.json"),JsonUtility.ToJson(b,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
