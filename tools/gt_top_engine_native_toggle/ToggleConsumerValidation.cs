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
   public int case_index,vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride,graph_count,original_case_index;
   public bool expected_added;public string[] source_saved_keywords;
   public string vertex_sha,index_sha,material_label;public Blob mesh;public bool source_geometry_exact,array_linked;
 }
 [Serializable] public class BatchInput {public string run_id;public Blob candidate;public BatchCase[] cases;public int planned_captures,texture_count;public ToggleAlternative[] alternatives;}
 [Serializable] public class ToggleAlternative {public string property,keyword,blob,sha256;public int offset;}
 [Serializable] public class ToggleArm {public string label,candidate_sha_before,candidate_sha_after,candidate_meta_before,candidate_meta_after;
   public bool shader_identity,shader_supported,selected_drawer_attribute_observed,selected_drawer_attribute_expected;
   public int shader_passes,shader_errors;public List<BatchCaseReceipt> cases=new List<BatchCaseReceipt>();
   public List<CohortMatReceipt> materials=new List<CohortMatReceipt>();public List<BatchKeywordSpace> private_keyword_space=new List<BatchKeywordSpace>();}
 [Serializable] public class ToggleReceipt {public string run_id,phase="start",failure_category,private_selected_keyword;
   public bool rollback_exact;public List<ToggleArm> arms=new List<ToggleArm>();}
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
   r.phase="render";try{BatchDraw(spec,r,mesh,mat,m,priv,root);r.phase="complete";r.checkpoint="complete";}
   finally{if(mat!=null)Resources.UnloadAsset(mat);}
 }
 static void ToggleImport(BatchInput spec,string root,string priv,ToggleAlternative alt){
   string path=Path.Combine(root,spec.candidate.asset_path);
   byte[] bytes=File.ReadAllBytes(Path.Combine(priv,alt==null?spec.candidate.blob:alt.blob));
   Need(Sha(bytes)==(alt==null?spec.candidate.sha256:alt.sha256));
   File.WriteAllBytes(path,bytes);
   AssetDatabase.ImportAsset(spec.candidate.asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
   Need(Sha(File.ReadAllBytes(path))==Sha(bytes)&&Sha(File.ReadAllBytes(path+".meta"))==spec.candidate.meta_sha256);
 }
 static Shader ToggleShader(BatchInput spec,ToggleArm arm,string root,string sha){
   string path=Path.Combine(root,spec.candidate.asset_path);
   arm.candidate_sha_before=Sha(File.ReadAllBytes(path));arm.candidate_meta_before=Sha(File.ReadAllBytes(path+".meta"));
   Need(arm.candidate_sha_before==sha&&arm.candidate_meta_before==spec.candidate.meta_sha256);
   var sh=AssetDatabase.LoadAssetAtPath<Shader>(spec.candidate.asset_path);arm.shader_identity=BatchId(sh,spec.candidate);Need(arm.shader_identity);
   arm.shader_supported=sh.isSupported;arm.shader_passes=sh.passCount;Need(sh.isSupported&&sh.passCount==4);
   return sh;
 }
 static bool ToggleAttribute(Shader shader,ToggleAlternative a,bool present){
   int i=shader.FindPropertyIndex(a.property);Need(i>=0);
   bool has=shader.GetPropertyAttributes(i).Contains("Toggle");
   return has==present;
 }
 static ToggleAlternative ToggleChoose(BatchInput spec,ToggleArm arm){
   Need(arm.cases.Count==4);
   var additions=new HashSet<string>(StringComparer.Ordinal);
   for(int i=0;i<4;i++){
     var steps=arm.cases[i].key_steps;Need(steps.Count==10);
     var first=steps[0].private_names;var last=steps.Last().private_names;
     Need(first.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(spec.cases[i].source_saved_keywords.OrderBy(x=>x,StringComparer.Ordinal)));
     var add=last.Except(first,StringComparer.Ordinal).ToArray();Need(!first.Except(last,StringComparer.Ordinal).Any());
     Need(add.Length==(spec.cases[i].expected_added?1:0));
     foreach(var k in add)additions.Add(k);
   }
   Need(additions.Count==1);return spec.alternatives.Single(x=>x.keyword==additions.Single());
 }
 static void ToggleDrawArm(BatchInput spec,CohortInput cfg,ToggleReceipt all,string label,string priv,string root,ToggleAlternative alt){
   var arm=new ToggleArm{label=label};all.arms.Add(arm);all.phase=label;
   string folder=Path.Combine(priv,label);Directory.CreateDirectory(folder);
   var sh=ToggleShader(spec,arm,root,label=="counterfactual"?alt.sha256:spec.candidate.sha256);
   // Each arm begins with the same material YAML/meta. Reload assets rather
   // than keeping a normalized runtime Material instance across import.
   var rr=new CohortReceipt();
   for(int i=0;i<cfg.materials.Length;i++)rr.materials.Add(new CohortMatReceipt{label=cfg.materials[i].label});
   arm.materials=rr.materials;
   for(int i=0;i<spec.cases.Length;i++){
     if(label!="source")AssetDatabase.ImportAsset(cfg.materials[i].asset_path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
     var cr=new BatchCaseReceipt{case_index=i};arm.cases.Add(cr);
     try{BatchOne(spec.cases[i],cfg.materials[i],rr,cr,sh,root,folder);}
     catch(Exception e){cr.failure_category=e.GetType().Name;}
   }
   if(label=="source"){alt=ToggleChoose(spec,arm);all.private_selected_keyword=alt.keyword;}
   arm.selected_drawer_attribute_observed=alt!=null;
   arm.selected_drawer_attribute_expected=alt!=null&&ToggleAttribute(sh,alt,label!="counterfactual");
   arm.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
   foreach(var k in sh.keywordSpace.keywords)arm.private_keyword_space.Add(new BatchKeywordSpace{name=k.name,overridable=k.isOverridable});
   string path=Path.Combine(root,spec.candidate.asset_path);
   arm.candidate_sha_after=Sha(File.ReadAllBytes(path));arm.candidate_meta_after=Sha(File.ReadAllBytes(path+".meta"));
   Need(arm.candidate_sha_before==arm.candidate_sha_after&&arm.candidate_meta_before==arm.candidate_meta_after&&arm.shader_errors==0);
 }
 public static void RunConsumer(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CohortReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   var tr=new ToggleReceipt{run_id=run};BatchInput spec=null;string root=null;bool staged=false;
   try{
     tr.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     tr.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var cfg=JsonUtility.FromJson<CohortInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     spec=JsonUtility.FromJson<BatchInput>(File.ReadAllText(Path.Combine(priv,"batch.json")));
     Need(cfg!=null&&spec!=null&&cfg.run_id==run&&spec.run_id==run&&cfg.items.Length==spec.texture_count&&cfg.array!=null
          &&cfg.materials.Length==spec.cases.Length&&spec.cases.Length==4&&spec.planned_captures==48&&spec.alternatives.Length>=1&&spec.alternatives.Length<=8);
     tr.phase="scene";var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(scene.IsValid()&&scene.isLoaded);
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");var ac=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipArrayRead.compute");
     Need(compute!=null&&ac!=null);root=Directory.GetParent(Application.dataPath).FullName;
     tr.phase="dependencies";
     foreach(var item in cfg.items){var row=new CohortTextureReceipt{label=item.label};r.textures.Add(row);InstallCohortTexture(item,priv,root,compute,row);}
     r.array=new ArrayReceipt{label="array"};InstallCohortArray(cfg.array,priv,root,ac,r.array);
     tr.phase="stage";StageBlob(spec.candidate,root,priv);staged=true;
     for(int i=0;i<spec.cases.Length;i++){Need(spec.cases[i].case_index==i);StageBlob(spec.cases[i].mesh,root,priv);StageBlob(cfg.materials[i],root,priv);}
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     ToggleDrawArm(spec,cfg,tr,"source",priv,root,null);
     var alt=spec.alternatives.Single(x=>x.keyword==tr.private_selected_keyword);
     tr.phase="counterfactual";ToggleImport(spec,root,priv,alt);
     ToggleDrawArm(spec,cfg,tr,"counterfactual",priv,root,alt);
     tr.phase="restored";ToggleImport(spec,root,priv,null);
     ToggleDrawArm(spec,cfg,tr,"restored",priv,root,alt);
     r.status="OBSERVED";r.phase="complete";tr.phase="complete";code=0;
   }catch(Exception e){tr.failure_category=e.GetType().Name;}
   finally{
     if(staged){
       try{
         string path=Path.Combine(root,spec.candidate.asset_path);
         if(Sha(File.ReadAllBytes(path))!=spec.candidate.sha256)ToggleImport(spec,root,priv,null);
         tr.rollback_exact=Sha(File.ReadAllBytes(path))==spec.candidate.sha256&&Sha(File.ReadAllBytes(path+".meta"))==spec.candidate.meta_sha256;
         if(!tr.rollback_exact)code=2;
       }catch{tr.rollback_exact=false;code=2;}
     }
   }
   try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");
       File.WriteAllText(Path.Combine(priv,"toggle-receipt.json"),JsonUtility.ToJson(tr,true)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
#endif
