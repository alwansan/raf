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
public static partial class MipImportValidation {
 [Serializable] public class BatchCase {
   public int case_index,vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride,graph_count;
   public string vertex_sha,index_sha,material_label;public Blob mesh;public bool source_geometry_exact,array_linked;
 }
 [Serializable] public class BatchInput {public string run_id;public Blob candidate;public BatchCase[] cases;public int planned_captures,texture_count;}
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
 static void BatchDraw(BatchCase spec,BatchCaseReceipt r,Mesh mesh,Material mat,CohortMaterial m,string priv,string root){
   var controlShader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");Need(controlShader!=null&&controlShader.isSupported);
   Material control=null;RenderTexture rt=null;GameObject go=null,co=null,lo=null;
   var oldSun=RenderSettings.sun;bool oldFog=RenderSettings.fog;int oldLights=QualitySettings.pixelLightCount;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   string path=Path.Combine(root,m.asset_path);var shader=mat.shader;
   string[] prior=null;BatchObserveKeys(r,mat,m,shader,path,"initial",-1,null,ref prior);var keys=prior;
   Need(r.key_steps.Last().disk_exact&&r.key_steps.Last().material_identity&&r.key_steps.Last().shader_identity);
   try{
     r.checkpoint="setup";control=new Material(controlShader);
     QualitySettings.pixelLightCount=1;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     go=new GameObject("GT batch mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;rend.lightmapIndex=-1;
     co=new GameObject("GT batch camera");var cam=co.AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     lo=new GameObject("GT batch light");var sun=lo.AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;
     sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=1<<30;sun.shadows=LightShadows.None;
     sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     BatchObserveKeys(r,mat,m,shader,path,"after_setup",-1,keys,ref prior);
     Vector3[] views={new Vector3(1,1,-2)};
     for(int v=0;v<views.Length;v++){
       cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
       string p=Path.Combine(priv,"case-"+spec.case_index.ToString("D2")+"-view-"+v+"-");
       r.checkpoint="capture_clear";BatchCapture(cam,rend,null,rt,p+"clear.f32",false,r);
       BatchObserveKeys(r,mat,m,shader,path,"after_clear",v,keys,ref prior);
       r.checkpoint="capture_control";BatchCapture(cam,rend,control,rt,p+"control.f32",true,r);
       BatchObserveKeys(r,mat,m,shader,path,"after_control",v,keys,ref prior);
       r.checkpoint="capture_source";Need(mat!=null&&mat.shader!=null&&rt.IsCreated());
       rend.enabled=true;BatchObserveKeys(r,mat,m,shader,path,"after_enable",v,keys,ref prior);
       rend.sharedMaterial=mat;BatchObserveKeys(r,mat,m,shader,path,"after_assignment",v,keys,ref prior);
       cam.Render();BatchObserveKeys(r,mat,m,shader,path,"after_render",v,keys,ref prior);
       BatchRead(rt,p+"source.f32",r);BatchObserveKeys(r,mat,m,shader,path,"after_readback",v,keys,ref prior);
       r.checkpoint="capture_repeat";BatchCapture(cam,rend,mat,rt,p+"repeat.f32",true,r);
       BatchObserveKeys(r,mat,m,shader,path,"after_repeat",v,keys,ref prior);
       r.checkpoint="forward_path";Need(cam.actualRenderingPath==RenderingPath.Forward);r.forward_views++;
     }
     BatchObserveKeys(r,mat,m,shader,path,"final",-1,keys,ref prior);
     r.keywords_unchanged=keys.SequenceEqual(prior);r.keyword_final_observed=true;
     r.material_unchanged=r.key_steps.Last().disk_exact;r.disk_final_observed=true;
     r.checkpoint="keyword_final";Need(r.keywords_unchanged);
     r.checkpoint="material_disk_final";Need(r.material_unchanged);
     r.checkpoint="capture_population";Need(r.captures==4&&r.forward_views==1);
     r.checkpoint="all_checkpoint_identity";Need(r.key_steps.All(x=>x.disk_exact&&x.material_identity&&x.shader_identity));
     r.checkpoint="cleanup";
   }finally{
     RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;QualitySettings.pixelLightCount=oldLights;LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
     if(go!=null)UnityEngine.Object.DestroyImmediate(go);
     if(co!=null)UnityEngine.Object.DestroyImmediate(co);
     if(lo!=null)UnityEngine.Object.DestroyImmediate(lo);
     if(control!=null)UnityEngine.Object.DestroyImmediate(control);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
 static void BatchOne(BatchCase spec,CohortMaterial m,CohortReceipt all,BatchCaseReceipt r,Shader sh,string root,string priv){
   r.phase="mesh";r.checkpoint="mesh_identity";Need(spec.source_geometry_exact&&spec.material_label==m.label);
   var mesh=AssetDatabase.LoadAllAssetsAtPath(spec.mesh.asset_path).OfType<Mesh>().Single(x=>BatchId(x,spec.mesh));
   r.mesh_identity=BatchId(mesh,spec.mesh);
   Need(r.mesh_identity&&mesh.vertexCount==spec.vertex_count&&mesh.subMeshCount==1&&mesh.vertexBufferCount==1
        &&mesh.GetVertexBufferStride(0)==spec.mesh_stride&&(int)mesh.indexFormat==spec.index_format);
   using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
     var d=data[0];byte[] v=d.GetVertexData<byte>(0).ToArray();byte[] idx;
     if(mesh.indexFormat==IndexFormat.UInt16){var a=d.GetIndexData<ushort>().ToArray();idx=new byte[a.Length*2];Buffer.BlockCopy(a,0,idx,0,idx.Length);}
     else{var a=d.GetIndexData<uint>().ToArray();idx=new byte[a.Length*4];Buffer.BlockCopy(a,0,idx,0,idx.Length);}
     r.mesh_bytes_exact=v.Length==spec.vertex_bytes&&Sha(v)==spec.vertex_sha&&idx.Length==spec.index_bytes&&Sha(idx)==spec.index_sha;
   }Need(r.mesh_bytes_exact);
   r.phase="material";r.checkpoint="material_identity";
   var receipt=all.materials[spec.case_index];
   ObserveCohortMaterial(m,root,receipt);
   var mat=AssetDatabase.LoadAssetAtPath<Material>(m.asset_path);
   r.material_identity=BatchId(mat,m)&&mat.shader==sh;Need(r.material_identity);
   r.phase="render";BatchDraw(spec,r,mesh,mat,m,priv,root);r.phase="complete";r.checkpoint="complete";
 }
 public static void RunConsumer(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CohortReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   var b=new BatchReceipt{run_id=run};
   try{
     b.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     b.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var cfg=JsonUtility.FromJson<CohortInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     var spec=JsonUtility.FromJson<BatchInput>(File.ReadAllText(Path.Combine(priv,"batch.json")));
     Need(cfg!=null&&spec!=null&&cfg.run_id==run&&spec.run_id==run&&cfg.items.Length==spec.texture_count&&cfg.array!=null
          &&cfg.materials.Length==spec.cases.Length&&spec.cases.Length>=8&&spec.cases.Length<=12&&spec.planned_captures==4*spec.cases.Length);
     b.phase="scene";var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     Need(scene.IsValid()&&scene.isLoaded);b.scene_before_source_load=true;
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");var ac=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipArrayRead.compute");
     Need(compute!=null&&ac!=null);string root=Directory.GetParent(Application.dataPath).FullName;
     b.phase="native_dependencies";
     foreach(var item in cfg.items){var tr=new CohortTextureReceipt{label=item.label};r.textures.Add(tr);InstallCohortTexture(item,priv,root,compute,tr);}
     r.array=new ArrayReceipt{label="array"};InstallCohortArray(cfg.array,priv,root,ac,r.array);
     b.phase="stage";StageBlob(spec.candidate,root,priv);
     for(int i=0;i<spec.cases.Length;i++){Need(spec.cases[i].case_index==i);StageBlob(spec.cases[i].mesh,root,priv);StageBlob(cfg.materials[i],root,priv);}
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     b.phase="shader";var sh=AssetDatabase.LoadAssetAtPath<Shader>(spec.candidate.asset_path);
     b.shader_identity=BatchId(sh,spec.candidate);Need(b.shader_identity);b.shader_supported=sh.isSupported;
     b.shader_passes=sh.passCount;b.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(b.shader_supported&&b.shader_passes==4&&b.shader_errors==0);
     b.phase="cases";
     for(int i=0;i<spec.cases.Length;i++)r.materials.Add(new CohortMatReceipt{label=cfg.materials[i].label});
     for(int i=0;i<spec.cases.Length;i++){
       var cr=new BatchCaseReceipt{case_index=i};b.cases.Add(cr);
       try{BatchOne(spec.cases[i],cfg.materials[i],r,cr,sh,root,priv);}
       catch(Exception e){cr.failure_category=e.GetType().Name;}
     }
     b.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     foreach(var k in sh.keywordSpace.keywords)b.private_keyword_space.Add(new BatchKeywordSpace{name=k.name,overridable=k.isOverridable});
     Need(b.shader_errors==0&&b.cases.All(x=>x.phase=="complete"));
     r.status="OBSERVED";r.phase="complete";b.phase="complete";code=0;
   }catch(Exception e){b.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");
       File.WriteAllText(Path.Combine(priv,"batch-receipt.json"),JsonUtility.ToJson(b,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
