// Original scene consumer, privately staged exact graph; diagnostic light/camera.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
public static partial class MipImportValidation {
 [Serializable] public class RankSceneGraph {
   public int graph_index,scene_index,source_layer,source_chain_depth;
   public string renderer_id,filter_id,owner_id;public float[] source_world;
 }
 [Serializable] public class RankSceneInput {
   public string run_id,vertex_sha,index_sha;
   public int planned_captures,vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride;
   public Blob mesh;public Blob[] scenes;public RankSceneGraph[] graphs;
 }
 [Serializable] public class RankSceneRow {
   public int graph_index,captures;public string state;
   public bool scene_identity,renderer_identity,filter_identity,owner_identity,natural_active,world_exact,layer_exact,mesh_identity,mesh_bytes_exact,material_identity,keywords_exact,links_unassigned,component_restored,isolation_restored,disk_scene_exact,forward_path;
 }
 [Serializable] public class RankSceneResult {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category;
   public bool private_guard,shader_identity,shader_supported,rollback_files_exact;
   public int native_exact,shader_errors;
   public RankRow a,b,restored;public List<RankSceneRow> rows=new List<RankSceneRow>();
 }
 static string RSceneId(UnityEngine.Object o,string guid){
   if(o==null)return null;var id=GlobalObjectId.GetGlobalObjectIdSlow(o);
   return id.assetGUID.ToString()==guid&&id.targetPrefabId==0&&id.targetObjectId!=0?unchecked((long)id.targetObjectId).ToString(CultureInfo.InvariantCulture):null;
 }
 static bool RSceneWorld(Matrix4x4 m,float[] e){
   if(e==null||e.Length!=16)return false;
   for(int y=0;y<4;y++)for(int x=0;x<4;x++){float a=m[y,x],b=e[y*4+x];if(Single.IsNaN(a)||Single.IsInfinity(a)||Mathf.Abs(a-b)>Mathf.Max(.00002f,.000002f*Mathf.Max(Mathf.Abs(a),Mathf.Abs(b))))return false;}
   return true;
 }
 static bool RSceneBlob(Blob b,string root){
   string p=Path.Combine(root,b.asset_path);
   return Sha(File.ReadAllBytes(p))==b.sha256&&Sha(File.ReadAllBytes(p+".meta"))==b.meta_sha256;
 }
 static void RScenePhase(RankSceneResult r,string priv,string run,string phase){
   r.phase=phase;RankProbeCheckpoint(priv,run,"scene-"+phase);
 }
 static bool RSceneMesh(Mesh mesh,RankSceneInput sp){
   if(mesh==null||mesh.vertexCount!=sp.vertex_count||mesh.subMeshCount!=1||mesh.vertexBufferCount!=1||mesh.GetVertexBufferStride(0)!=sp.mesh_stride||(int)mesh.indexFormat!=sp.index_format)return false;
   using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
     var d=data[0];byte[] v=d.GetVertexData<byte>(0).ToArray();byte[] idx;
     if(mesh.indexFormat==IndexFormat.UInt16){var q=d.GetIndexData<ushort>().ToArray();idx=new byte[q.Length*2];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     else{var q=d.GetIndexData<uint>().ToArray();idx=new byte[q.Length*4];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     return v.Length==sp.vertex_bytes&&Sha(v)==sp.vertex_sha&&idx.Length==sp.index_bytes&&Sha(idx)==sp.index_sha;
   }
 }
 static void RSceneCapture(Camera cam,RenderTexture rt,string priv,RankSceneRow row,int view,string label){
   cam.Render();var old=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
   try{
     read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
     using(var writer=new BinaryWriter(new FileStream(Path.Combine(priv,"scene-"+row.graph_index+"-"+row.state+"-"+view+"-"+label+".f32"),FileMode.CreateNew,FileAccess.Write)))
       foreach(var c in read.GetPixels()){writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
   }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
   row.captures++;
 }
 static bool RSceneLinks(MeshRenderer rend,MeshFilter mf,Mesh mesh,Material mat,RankInput cfg,Shader sh,bool native){
   if(rend.sharedMaterials.Length!=1||rend.sharedMaterial!=mat||mf.sharedMesh!=mesh||mat.shader!=sh||!mat.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(cfg.saved_keywords))return false;
   foreach(var slot in cfg.slots){
     if(slot.is_null)continue;
     var i=cfg.items.Single(x=>x.label==slot.label);var path=native?RankNativePath(i):i.asset_path;
     if(PointerKind(mat.GetTexture(slot.name),i,path)!="expected")return false;
     var s=mat.GetTextureScale(slot.name);var o=mat.GetTextureOffset(slot.name);
     if(Bits(s.x)!=slot.uv_bits[0]||Bits(s.y)!=slot.uv_bits[1]||Bits(o.x)!=slot.uv_bits[2]||Bits(o.y)!=slot.uv_bits[3])return false;
   }return true;
 }
 static void RSceneOne(RankInput cfg,RankSceneInput sp,RankSceneGraph g,RankSceneRow r,Shader sh,string root,string priv,bool native){
   var sb=sp.scenes[g.scene_index];
   var blank=SceneManager.GetActiveScene();Need(blank.IsValid()&&blank.isLoaded&&String.IsNullOrEmpty(blank.path));
   var scene=EditorSceneManager.OpenScene(sb.asset_path,OpenSceneMode.Additive);
   Need(scene.IsValid()&&scene.isLoaded&&SceneManager.SetActiveScene(scene));
   try{
     r.scene_identity=AssetDatabase.AssetPathToGUID(scene.path)==sb.guid&&RSceneBlob(sb,root);
     var roots=scene.GetRootGameObjects();
     var rend=roots.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).Single(x=>RSceneId(x,sb.guid)==g.renderer_id);
     var mf=rend.GetComponent<MeshFilter>();
     r.renderer_identity=RSceneId(rend,sb.guid)==g.renderer_id;r.filter_identity=RSceneId(mf,sb.guid)==g.filter_id;
     r.owner_identity=RSceneId(rend.gameObject,sb.guid)==g.owner_id&&mf!=null&&mf.gameObject==rend.gameObject;
     Need(r.scene_identity&&r.renderer_identity&&r.filter_identity&&r.owner_identity);
     r.natural_active=rend.enabled&&rend.gameObject.activeInHierarchy;
     r.world_exact=RSceneWorld(rend.transform.localToWorldMatrix,g.source_world);r.layer_exact=rend.gameObject.layer==g.source_layer;
     var mesh=mf.sharedMesh;var mats=rend.sharedMaterials;var mat=mats.Length==1?mats[0]:null;
     r.mesh_identity=RankId(mesh,sp.mesh);r.material_identity=RankId(mat,cfg.material)&&mat.shader==sh;
     r.mesh_bytes_exact=r.mesh_identity&&RSceneMesh(mesh,sp);
     r.keywords_exact=r.material_identity&&mat.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(cfg.saved_keywords);
     r.links_unassigned=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
     Need(r.natural_active&&r.world_exact&&r.layer_exact&&r.mesh_identity&&r.material_identity&&r.mesh_bytes_exact&&r.keywords_exact&&r.links_unassigned);
     string oldR=EditorJsonUtility.ToJson(rend),oldF=EditorJsonUtility.ToJson(mf);var oldWorld=rend.transform.localToWorldMatrix;
     var restore=new List<Action>();var checks=new List<Func<bool>>();
     GameObject cameraObject=null,lightObject=null;RenderTexture rt=null;
     var oldSun=RenderSettings.sun;var oldFog=RenderSettings.fog;var oldLights=QualitySettings.pixelLightCount;
     var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
     var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;float oldReflection=RenderSettings.reflectionIntensity;
     try{
       foreach(var go in roots){
         foreach(var q in go.GetComponentsInChildren<Renderer>(true)){
           if(q==rend)continue;bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}
         }
         foreach(var q in go.GetComponentsInChildren<Light>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Terrain>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Canvas>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Projector>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
       }
       // Fixed diagnostic directional context, NOT original game lights.
       // Target's own original mesh/material, activation, transforms and
       // saved keywords remain unchanged; no substitute material assigned.
       int mask=unchecked(1<<g.source_layer);
       QualitySettings.pixelLightCount=1;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
       RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
       lightObject=new GameObject("GT diagnostic light");var sun=lightObject.AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;sun.renderMode=LightRenderMode.ForcePixel;
       sun.color=Color.white;sun.cullingMask=mask;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
       cameraObject=new GameObject("GT diagnostic camera");var cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
       rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
       cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
       cam.orthographic=true;cam.aspect=1;cam.cullingMask=mask;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
       var bound=rend.bounds;float rad=bound.extents.magnitude;Need(rad>.001f&&!Single.IsNaN(rad)&&!Single.IsInfinity(rad)&&rad<1e5f);
       cam.orthographicSize=rad*1.25f;cam.nearClipPlane=Mathf.Max(.001f,rad*.01f);cam.farClipPlane=rad*10+1;
       Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,1,1)};
       r.forward_path=true;
       for(int v=0;v<2;v++){
         cam.transform.position=bound.center+views[v].normalized*(rad*3+1);cam.transform.LookAt(bound.center,Vector3.up);
         // Disabled control only after original natural activation was proved.
         // Re-enable only this already-enabled renderer; never SetActive.
         Need(rend.enabled&&rend.gameObject.activeInHierarchy);
         rend.enabled=false;RSceneCapture(cam,rt,priv,r,v,"clear");rend.enabled=true;
         Need(RSceneLinks(rend,mf,mesh,mat,cfg,sh,native));RSceneCapture(cam,rt,priv,r,v,"source");
         r.links_unassigned&=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);RSceneCapture(cam,rt,priv,r,v,"repeat");
         r.links_unassigned&=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
         r.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
       }
     }finally{
       rend.enabled=true;
       if(cameraObject!=null)UnityEngine.Object.DestroyImmediate(cameraObject);
       if(lightObject!=null)UnityEngine.Object.DestroyImmediate(lightObject);
       if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
       RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;QualitySettings.pixelLightCount=oldLights;
       LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;
       for(int i=restore.Count-1;i>=0;i--)restore[i]();
       r.isolation_restored=checks.All(q=>q());
       r.component_restored=EditorJsonUtility.ToJson(rend)==oldR&&EditorJsonUtility.ToJson(mf)==oldF&&rend.transform.localToWorldMatrix.Equals(oldWorld)&&RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
       r.disk_scene_exact=RSceneBlob(sb,root)&&RSceneBlob(sp.mesh,root)&&RSceneBlob(cfg.shader,root);
     }
     Need(r.captures==6&&r.links_unassigned&&r.forward_path&&r.isolation_restored&&r.component_restored&&r.disk_scene_exact&&ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error")==0);
   }finally{
     // Never save the original scene. Close this private copy before any
     // texture asset replacement and observe a freshly opened scene next.
     Need(SceneManager.SetActiveScene(blank));Need(EditorSceneManager.CloseScene(scene,true));
   }
 }
 static void RSceneState(RankInput c,RankSceneInput sp,RankSceneResult r,Shader sh,string root,string priv,string label,bool native){
   foreach(var g in sp.graphs){var row=new RankSceneRow{graph_index=g.graph_index,state=label};r.rows.Add(row);RSceneOne(c,sp,g,row,sh,root,priv,native);}
 }
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new RankSceneResult{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
   try{
     RScenePhase(r,priv,run,"entry");RScenePhase(r,priv,run,"environment");
     Need(Application.isBatchMode&&r.backend=="Vulkan"&&r.unity_version=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     RScenePhase(r,priv,run,"guard");Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var c=JsonUtility.FromJson<RankInput>(File.ReadAllText(Path.Combine(priv,"binding.json")));
     var sp=JsonUtility.FromJson<RankSceneInput>(File.ReadAllText(Path.Combine(priv,"scene.json")));
     Need(c!=null&&sp!=null&&c.run_id==run&&sp.run_id==run&&c.items.Length==3&&c.slots.Length==4&&sp.graphs.Length==2&&sp.scenes.Length>=1&&sp.scenes.Length<=2&&sp.planned_captures==36);
     var blank=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(blank.IsValid()&&blank.isLoaded);
     string root=Directory.GetParent(Application.dataPath).FullName;
     RScenePhase(r,priv,run,"shader_import");StageBlob(c.shader,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(c.shader.asset_path);r.shader_identity=RankId(sh,c.shader);Need(r.shader_identity);
     r.shader_supported=sh.isSupported;r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(r.shader_supported&&sh.passCount==4&&sh.GetPropertyCount()==16&&r.shader_errors==0);
     RScenePhase(r,priv,run,"stage");foreach(var i in c.items)Stage(i,root,priv);StageBlob(c.material,root,priv);
     StageBlob(sp.mesh,root,priv);foreach(var sb in sp.scenes)StageBlob(sb,root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     RScenePhase(r,priv,run,"draw_A");r.a=RankObserve(c,root,false);Need(RankAccepted(r.a));RSceneState(c,sp,r,sh,root,priv,"A",false);
     var old=File.ReadAllBytes(Path.Combine(priv,c.material.blob));var fix=File.ReadAllBytes(Path.Combine(priv,"native-material.bytes"));
     Need(old.Length==fix.Length&&Sha(old)==c.material.sha256&&Sha(fix)==c.fixed_sha256);
     int changes=0;for(int j=0;j<old.Length;j++)if(old[j]!=fix[j]){Need(old[j]==(byte)'3'&&fix[j]==(byte)'2');changes++;}Need(changes==3);
     try{
       RScenePhase(r,priv,run,"native_B");foreach(var i in c.items){RankNative(i,priv,root);r.native_exact++;}
       File.WriteAllBytes(Path.Combine(root,c.material.asset_path),fix);
       RScenePhase(r,priv,run,"draw_B");r.b=RankObserve(c,root,true);Need(RankAccepted(r.b));RSceneState(c,sp,r,sh,root,priv,"B",true);
     }finally{
       string last=r.phase;RScenePhase(r,priv,run,"rollback_A");r.rollback_files_exact=RankRestore(c,priv,root);Need(r.rollback_files_exact);r.phase=last;
     }
     RScenePhase(r,priv,run,"draw_restored");r.restored=RankObserve(c,root,false);Need(RankAccepted(r.restored));RSceneState(c,sp,r,sh,root,priv,"restored",false);
     r.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");Need(r.shader_errors==0&&r.rows.Count==6);
     RScenePhase(r,priv,run,"complete");r.status="OBSERVED";code=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
