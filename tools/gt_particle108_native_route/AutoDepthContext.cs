// Actual renderer, source saved camera projection and two isolated pragma paths.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static partial class NativeMipValidation {
 [Serializable] class SavedCamera {public string projection;public float saved_near,saved_far,saved_fov;public bool valid_saved_clip_planes,valid_saved_fov;public int eligible_emitters;}
 [Serializable] class CameraInput {public string status;public SavedCamera source_camera;}
 [Serializable] class AutoContextCase {public string tag;public bool quality_requested,depth_requested;public float expected_raw;public int global_soft_before_count,global_soft_after_count,depth_after_count;}
 [Serializable] class AutoRow {
   public int index,submissions;
   public bool complete,source_unchanged,particles_unchanged,streams_unchanged,camera_settings_match,blocks_unchanged,fixture_unchanged,original_renderer_instancing_off,auto_local_keywords_unchanged;
   public string phase="start",failure_category="";
   public AutoContextCase[] contexts;
 }
 [Serializable] class AutoResult {public string run_id;public int off,on;public AutoRow[] rows;public bool quality_restored,globals_restored;}
 static Material AutoDepthMat(string path,List<Material> owned){
   var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
   Need(shader!=null&&shader.isSupported&&shader.passCount>=1&&ShaderErrors(shader)==0);
   var m=new Material(shader){hideFlags=HideFlags.HideAndDontSave};owned.Add(m);return m;
 }
 static Material AutoMaterial(string path,Material source,Input input,List<Material> owned){
   AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
   Need(shader!=null&&shader.isSupported&&shader.passCount==1&&ShaderErrors(shader)==0);
   var m=new Material(shader){hideFlags=HideFlags.HideAndDontSave,renderQueue=source.renderQueue,enableInstancing=false};owned.Add(m);
   CopyTypedRouteValues(source,m,input);Need(SameRouteProperties(source,m,input));return m;
 }
 static AutoRow AutoObserve(Case item,Input input,Material source,SavedCamera saved,string root,string priv,int method,RouteVariant off,RouteVariant on){
   var row=new AutoRow{index=item.index};Camera cam=null;RenderTexture rt=null;GameObject plane=null;
   var owned=new List<Material>();bool srgb=GL.sRGBWrite;
   try{
     row.phase="fixture";var scene=EditorSceneManager.OpenScene(item.path,OpenSceneMode.Single);
     var go=scene.GetRootGameObjects().Single(x=>x.GetComponent<ParticleSystem>()!=null);
     var ps=go.GetComponent<ParticleSystem>();var ren=go.GetComponent<ParticleSystemRenderer>();
     var mats=ren.sharedMaterials;var words=source.shaderKeywords.OrderBy(x=>x).ToArray();
     Need(mats.Length==item.material_count&&mats.All(m=>m==source&&Id(m,input.material_guid,2100000)));
     row.original_renderer_instancing_off=!ren.enableGPUInstancing;
     Need(row.original_renderer_instancing_off&&ren.renderMode==ParticleSystemRenderMode.Billboard);
     var streams=new List<ParticleSystemVertexStream>();ren.GetActiveVertexStreams(streams);Need(streams.Count>0);
     var block=new BlockSnapshot(ren,mats.Length);
     Need(block.Matches(ren,input.selected_property));
     Need((block.global.GetTexture(input.selected_property)==null||block.global.GetTexture(input.selected_property)==source.GetTexture(input.selected_property))&&block.indexed.All(x=>x.GetTexture(input.selected_property)==null||x.GetTexture(input.selected_property)==source.GetTexture(input.selected_property)));
     ren.enabled=true;EmitOne(ps,method);ps.Pause(false);
     var particles=new ParticleSystem.Particle[ps.particleCount];Need(particles.Length==1&&ps.GetParticles(particles)==1);
     row.phase="camera";
     var bounds=LiveWorldBounds(ps,particles);
     cam=CameraFor(bounds.center);cam.orthographic=false;cam.nearClipPlane=saved.saved_near;cam.farClipPlane=saved.saved_far;cam.fieldOfView=saved.saved_fov;
     cam.allowHDR=true;cam.allowMSAA=false;
     row.camera_settings_match=!cam.orthographic&&Eq(cam.nearClipPlane,saved.saved_near)&&Eq(cam.farClipPlane,saved.saved_far)&&Eq(cam.fieldOfView,saved.saved_fov);
     Need(row.camera_settings_match);
     float halfAngle=cam.fieldOfView*Mathf.Deg2Rad*.5f;
     float extent=Mathf.Max(bounds.extents.x,bounds.extents.y);
     float distance=Mathf.Max(cam.nearClipPlane*2f,bounds.extents.z+extent*1.2f/Mathf.Tan(halfAngle));
     Need(Fin(distance)&&distance+2.1f<cam.farClipPlane);
     cam.transform.position=bounds.center-new Vector3(0,0,distance);
     int layer=go.layer==31?30:31;cam.cullingMask=(1<<go.layer)|(1<<layer);
     rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
     Need(rt.Create()&&!rt.sRGB&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);
     cam.targetTexture=rt;cam.backgroundColor=new Color(.125f,.25f,.5f,.25f);GL.sRGBWrite=false;
     plane=GameObject.CreatePrimitive(PrimitiveType.Quad);plane.layer=layer;
     float near=bounds.center.z+.005f,far=bounds.center.z+2f;
     plane.transform.position=new Vector3(bounds.center.x,bounds.center.y,near);
     float planeHalf=Mathf.Tan(halfAngle)*(far-cam.transform.position.z);
     plane.transform.localScale=new Vector3(planeHalf*4f,planeHalf*4f,1);
     var planeRenderer=plane.GetComponent<Renderer>();
     var occluder=AutoDepthMat("Assets/GTDepthOccluder.shader",owned);
     var witness=AutoDepthMat("Assets/GTDepthWitness.shader",owned);
     planeRenderer.sharedMaterial=occluder;planeRenderer.shadowCastingMode=ShadowCastingMode.On;
     row.phase="materials";
     var alternate=AutoMaterial("Assets/GTKeywordDiagnostic/auto-pragma.shader",source,input,owned);
     var nativeTag=AutoMaterial("Assets/GTKeywordDiagnostic/auto-tag-native.shader",source,input,owned);
     var alternateTag=AutoMaterial("Assets/GTKeywordDiagnostic/auto-tag-pragma.shader",source,input,owned);
     var refOff=AutoMaterial("Assets/GTKeywordDiagnostic/explicit-"+off.index+".shader",source,input,owned);
     var refOn=AutoMaterial("Assets/GTKeywordDiagnostic/explicit-"+on.index+".shader",source,input,owned);
     var cfg=input.route_candidate;
     var autoMats=new[]{source,alternate,nativeTag,alternateTag};
     var beforeWords=autoMats.Select(m=>m.shaderKeywords.OrderBy(k=>k).ToArray()).ToArray();
     Need(autoMats.All(m=>m.shader.keywordSpace.FindKeyword("SOFTPARTICLES_ON").isValid&&m.shader.keywordSpace.FindKeyword("INSTANCING_ON").isValid));
     Need(autoMats.All(m=>EnabledListMask(m,cfg)==0));
     string prefix=Path.Combine(priv,"auto-"+item.index+"-");
     void Draw(string tag,Material mat,bool depth,float z,AutoContextCase observation=null,bool readDepth=false){
       var pos=plane.transform.position;pos.z=z;plane.transform.position=pos;
       cam.depthTextureMode=depth?DepthTextureMode.Depth:DepthTextureMode.None;
       ren.enabled=mat!=null;
       if(mat!=null)ren.sharedMaterials=mats.Select(x=>mat).ToArray();
       var cmd=new CommandBuffer{name="GT isolated depth witness"};
       try{
         if(readDepth){cmd.DrawMesh(plane.GetComponent<MeshFilter>().sharedMesh,plane.transform.localToWorldMatrix,witness,0,0);cam.AddCommandBuffer(CameraEvent.BeforeForwardAlpha,cmd);}
         if(observation!=null&&Shader.IsKeywordEnabled("SOFTPARTICLES_ON"))observation.global_soft_before_count++;
         cam.Render();
         if(observation!=null){if(Shader.IsKeywordEnabled("SOFTPARTICLES_ON"))observation.global_soft_after_count++;if((cam.depthTextureMode&DepthTextureMode.Depth)!=0)observation.depth_after_count++;}
         WriteProbePixels(rt,prefix+tag+".f32");row.submissions++;
       }finally{if(readDepth)cam.RemoveCommandBuffer(CameraEvent.BeforeForwardAlpha,cmd);cmd.Release();ren.sharedMaterials=mats;ren.enabled=true;}
     }
     float Raw(float z){
       float eye=z-cam.transform.position.z,n=cam.nearClipPlane,f=cam.farClipPlane;
       float t=(f/(f-n))*(1f-n/eye);
       return SystemInfo.usesReversedZBuffer?1-t:t;
     }
     // Positive route markers use separate transient materials; auto cases
     // never set a global or local keyword or override the original material.
     row.phase="manual";QualitySettings.softParticles=false;
     Draw("manual-clear",null,true,near);
     foreach(var pair in new[]{new{key="native",mat=nativeTag},new{key="alternate",mat=alternateTag}}){
       var manual=new Material(pair.mat){hideFlags=HideFlags.HideAndDontSave};owned.Add(manual);
       var kw=manual.shader.keywordSpace.FindKeyword("SOFTPARTICLES_ON");Need(kw.isValid);
       manual.DisableKeyword(kw);Draw("manual-"+pair.key+"-off",manual,true,near);
       manual.EnableKeyword(kw);Need(manual.IsKeywordEnabled(kw));Draw("manual-"+pair.key+"-on",manual,true,near);
     }
     row.phase="contexts";var contexts=new List<AutoContextCase>();
     for(int q=0;q<2;q++)for(int d=0;d<2;d++){
       QualitySettings.softParticles=q==1;Need(QualitySettings.softParticles==(q==1));
       for(int k=0;k<2;k++){
         float z=k==0?near:far;string tag="q"+q+"d"+d+"-"+(k==0?"near":"far");
         // Use the same filename and order as the independent classifier.
         tag=tag.Replace("-","_");
         var state=new AutoContextCase{tag=tag,quality_requested=q==1,depth_requested=d==1,expected_raw=Raw(z)};
         contexts.Add(state);row.contexts=contexts.ToArray();
         Draw(tag+"-clear",null,d==1,z,state);
         Draw(tag+"-witness",null,d==1,z,state,true);
         Draw(tag+"-native",source,d==1,z,state);
         Draw(tag+"-alternate",alternate,d==1,z,state);
         Draw(tag+"-tag_native",nativeTag,d==1,z,state);
         Draw(tag+"-tag_alternate",alternateTag,d==1,z,state);
         Draw(tag+"-ref_off",refOff,d==1,z,state);
         Draw(tag+"-ref_on",refOn,d==1,z,state);
       }
     }
     row.phase="post";
     row.auto_local_keywords_unchanged=autoMats.Select((m,i)=>beforeWords[i].SequenceEqual(m.shaderKeywords.OrderBy(k=>k))).All(x=>x);
     row.source_unchanged=ren.sharedMaterials.SequenceEqual(mats)&&words.SequenceEqual(source.shaderKeywords.OrderBy(k=>k))&&autoMats.Skip(1).All(m=>SameRouteProperties(source,m,input));
     row.blocks_unchanged=block.Matches(ren,input.selected_property);
     var after=new List<ParticleSystemVertexStream>();ren.GetActiveVertexStreams(after);
     row.streams_unchanged=streams.SequenceEqual(after);row.particles_unchanged=ParticleStateEqual(ps,particles);
     row.fixture_unchanged=Sha(File.ReadAllBytes(Path.Combine(root,item.path)))==item.sha;
     Need(row.submissions==69&&row.source_unchanged&&row.auto_local_keywords_unchanged&&row.blocks_unchanged&&row.streams_unchanged&&row.particles_unchanged&&row.fixture_unchanged);
     row.complete=true;row.phase="complete";
   }catch(Exception e){row.failure_category=e.GetType().Name;}
   finally{
     GL.sRGBWrite=srgb;if(cam!=null){cam.targetTexture=null;UnityEngine.Object.DestroyImmediate(cam.gameObject);}
     if(plane!=null)UnityEngine.Object.DestroyImmediate(plane);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     foreach(var m in owned)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
   }
   return row;
 }
 static partial void AutoContext(Input input,Config cfg,Material source,string root,string priv,int method){
   var data=JsonUtility.FromJson<CameraInput>(File.ReadAllText(Path.Combine(root,"GTDepthCamera.json")));
   Need(data.status=="OBSERVED_SOURCE_PARTICLE108_CAMERA_PROJECTION"&&data.source_camera.projection=="perspective"&&data.source_camera.valid_saved_clip_planes&&data.source_camera.valid_saved_fov&&data.source_camera.eligible_emitters==12);
   var c=input.route_candidate;int si=Array.IndexOf(c.switches,"SOFTPARTICLES_ON");
   Need(si>=0&&si!=c.instancing_index);
   var off=c.rows.Single(x=>x.bits[si]==0&&x.bits[c.instancing_index]==0);var on=c.rows.Single(x=>x.bits[si]==1&&x.bits[c.instancing_index]==0);
   Need(c.selected==off.index);
   var result=new AutoResult{run_id=input.run_id,off=off.index,on=on.index};
   var global=GlobalBits(c);bool quality=QualitySettings.softParticles;
   try{
     var rows=new List<AutoRow>();
     foreach(var item in cfg.scenes.OrderBy(x=>x.index).Take(3)){rows.Add(AutoObserve(item,input,source,data.source_camera,root,priv,method,off,on));result.rows=rows.ToArray();}
   }finally{
     QualitySettings.softParticles=quality;
     // Only cleanup restores pre-existing global flags; no auto draw sets them.
     for(int i=0;i<global.Length;i++)if(Shader.IsKeywordEnabled(c.switches[i])!=global[i]){if(global[i])Shader.EnableKeyword(c.switches[i]);else Shader.DisableKeyword(c.switches[i]);}
     result.quality_restored=QualitySettings.softParticles==quality;result.globals_restored=global.SequenceEqual(GlobalBits(c));
     File.WriteAllText(Path.Combine(priv,"auto-depth-receipt.json"),JsonUtility.ToJson(result));
   }
   Need(result.rows!=null&&result.rows.Length==3&&result.rows.All(x=>x.complete)&&result.quality_restored&&result.globals_restored);
 }
}
#endif
