// Independent isolated actual emitter mesh + engine camera depth context.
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
 [Serializable] class TapShaderObservation {
   public bool loaded,supported,control_declared,typed_properties_match,mode0_readback;
   public int passes=-1,errors=-1,syntax_errors,undeclared_errors,conversion_errors,unsupported_errors,other_errors;
 }
 [Serializable] class DepthCase {
   public int index,submissions,vertices,indices,particles;
   public bool exact_material,streams_preserved,fixture_unchanged,source_words_unchanged,source_properties_unchanged,complete,tap_properties_unchanged;
   public float near_raw,far_raw,mid_raw,clip_near,clip_far;
   public bool perspective,reversed_z,projection_completed;
   public TapShaderObservation tap_native,tap_raw;
   public string tap_native_phase="not_attempted",tap_raw_phase="not_attempted";
   public bool baseline_completed;
   public string phase="start",failure_category="";
 }
 [Serializable] class ProjectionMeta {public bool source_zparams_float4_join;}
 [Serializable] class DepthResult {public string run_id;public DepthCase[] rows;public int nonsoft,soft;public bool quality_restored,globals_restored;public string phase="start";}
 static Material DepthMat(Shader shader,List<Material> owned){
   Need(shader!=null&&shader.isSupported&&ShaderErrors(shader)==0&&shader.passCount>=1);
   var m=new Material(shader);m.hideFlags=HideFlags.HideAndDontSave;owned.Add(m);return m;
 }
 static Material LoadTapMaterial(string path,Material source,Input input,TapShaderObservation obs,List<Material> owned){
   const string control="_GTParticleDepthTapMode";
   AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
   obs.loaded=shader!=null;if(shader==null)return null;
   obs.supported=shader.isSupported;obs.passes=shader.passCount;
   var messages=ShaderUtil.GetShaderMessages(shader).Where(x=>x.severity.ToString()=="Error").ToArray();
   obs.errors=messages.Length;
   foreach(var msg in messages){
     string word=(msg.message??"").ToLowerInvariant();
     if(word.Contains("syntax")||word.Contains("unexpected token")||word.Contains("parse error"))obs.syntax_errors++;
     else if(word.Contains("undeclared")||word.Contains("unrecognized identifier")||word.Contains("redefinition"))obs.undeclared_errors++;
     else if(word.Contains("convert")||word.Contains("type mismatch")||word.Contains("invalid subscript"))obs.conversion_errors++;
     else if(word.Contains("not supported")||word.Contains("unsupported"))obs.unsupported_errors++;
     else obs.other_errors++;
   }
   if(!obs.supported||obs.passes!=1||obs.errors!=0)return null;
   var m=new Material(shader){hideFlags=HideFlags.HideAndDontSave,enableInstancing=false,renderQueue=source.renderQueue};owned.Add(m);
   obs.control_declared=m.HasProperty(control);
   CopyTypedRouteValues(source,m,input);
   obs.typed_properties_match=SameRouteProperties(source,m,input);
   if(!obs.control_declared||!obs.typed_properties_match)return null;
   m.SetFloat(control,0);obs.mode0_readback=Eq(m.GetFloat(control),0);
   return obs.mode0_readback?m:null;
 }
 static void DepthDraw(Camera cam,Mesh mesh,Material m,RenderTexture rt,GameObject plane,float z,DepthTextureMode mode,string path){
   var p=plane.transform.position;p.z=z;plane.transform.position=p;
   cam.depthTextureMode=mode;Need(cam.depthTextureMode==mode);
   var cb=new CommandBuffer{name="GT depth context draw"};
   try{
     if(m!=null)cb.DrawMesh(mesh,Matrix4x4.identity,m,0,0);
     cam.AddCommandBuffer(CameraEvent.BeforeForwardAlpha,cb);cam.Render();WriteProbePixels(rt,path);
   }finally{cam.RemoveCommandBuffer(CameraEvent.BeforeForwardAlpha,cb);cb.Release();}
 }
 static DepthCase DepthObserve(Case item,Input input,Material source,string root,string priv,int method,RouteVariant nonsoft,RouteVariant soft){
   var row=new DepthCase{index=item.index};Camera cam=null,bakeCam=null;RenderTexture rt=null;GameObject plane=null;
   Mesh mesh=null;var owned=new List<Material>();bool srgb=GL.sRGBWrite;
   try{
     row.phase="fixture";
     var scene=EditorSceneManager.OpenScene(item.path,OpenSceneMode.Single);
     var go=scene.GetRootGameObjects().Single(x=>x.GetComponent<ParticleSystem>()!=null);
     var ps=go.GetComponent<ParticleSystem>();var ren=go.GetComponent<ParticleSystemRenderer>();
     var words=source.shaderKeywords.OrderBy(x=>x).ToArray();
     row.exact_material=ren.sharedMaterials.Length==item.material_count&&ren.sharedMaterials.All(m=>m==source&&Id(m,input.material_guid,2100000));
     var streams=new List<ParticleSystemVertexStream>();ren.GetActiveVertexStreams(streams);Need(row.exact_material&&streams.Count>0&&ren.renderMode==ParticleSystemRenderMode.Billboard);
     row.phase="bake";ren.enabled=true;EmitOne(ps,method);bakeCam=CameraFor(go.transform.position);
     mesh=new Mesh();ren.BakeMesh(mesh,bakeCam,false);
     row.vertices=mesh.vertexCount;row.indices=mesh.subMeshCount>0?mesh.GetIndices(0).Length:0;row.particles=ps.particleCount;
     Need(row.vertices==4&&row.indices==6&&row.particles==1&&mesh.vertices.All(x=>Fin(x)));
     ren.enabled=false;
     row.phase="camera";cam=CameraFor(Vector3.zero);var bounds=MeshBounds(mesh);Frame(cam,bounds);
     row.perspective=Arg("-gtParticleDepthProjection")=="1";
     if(row.perspective){
       float extent=Mathf.Max(bounds.extents.x,bounds.extents.y);
       float d=bounds.extents.z+Mathf.Max(2f*extent,.05f);
       cam.transform.position=bounds.center-new Vector3(0,0,d);
       cam.orthographic=false;
       cam.nearClipPlane=Mathf.Max(.0001f,(d-bounds.extents.z)*.25f);
       cam.farClipPlane=d+bounds.extents.z+4f;
       cam.fieldOfView=2f*Mathf.Atan(1.4f*extent/(d-bounds.extents.z))*Mathf.Rad2Deg;
       Need(Fin(cam.fieldOfView)&&cam.fieldOfView>=1&&cam.fieldOfView<175&&cam.nearClipPlane>0);
     }
     row.clip_near=cam.nearClipPlane;row.clip_far=cam.farClipPlane;row.reversed_z=SystemInfo.usesReversedZBuffer;
     cam.cullingMask=unchecked((int)(1u<<31));
     rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
     Need(rt.Create()&&!rt.sRGB&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);
     cam.targetTexture=rt;cam.backgroundColor=new Color(.125f,.25f,.5f,.25f);GL.sRGBWrite=false;
     plane=GameObject.CreatePrimitive(PrimitiveType.Quad);plane.layer=31;
     plane.transform.position=new Vector3(bounds.center.x,bounds.center.y,bounds.max.z);
     plane.transform.localScale=new Vector3(cam.orthographicSize*4f,cam.orthographicSize*4f,1);
     plane.GetComponent<Renderer>().sharedMaterial=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDepthOccluder.shader"),owned);
     plane.GetComponent<Renderer>().shadowCastingMode=ShadowCastingMode.On;
     float near=bounds.max.z+(row.perspective?.005f:.125f),far=bounds.max.z+2f,mid=(near+far)*.5f;
     if(row.perspective){
       float half=Mathf.Tan(cam.fieldOfView*Mathf.Deg2Rad*.5f)*(far-cam.transform.position.z);
       plane.transform.localScale=new Vector3(half*4f,half*4f,1);
     }
     float Raw(float z){
       float eye=z-cam.transform.position.z,n=cam.nearClipPlane,f=cam.farClipPlane;
       float t=row.perspective?(f/(f-n))*(1f-n/eye):(eye-n)/(f-n);
       return row.reversed_z?1-t:t;
     }
     row.near_raw=Raw(near);row.far_raw=Raw(far);row.mid_raw=Raw(mid);
     Need(Fin(row.near_raw)&&Fin(row.far_raw)&&row.near_raw>0&&row.near_raw<1&&row.far_raw>0&&row.far_raw<1&&Mathf.Abs(row.near_raw-row.far_raw)>.01f);
     row.phase="materials";
     var witness=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDepthWitness.shader"),owned);
     var markerShader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTKeywordDiagnostic/marker.shader");
     var marker=DepthMat(markerShader,owned);
     var routedOff=new Material(source){hideFlags=HideFlags.HideAndDontSave};owned.Add(routedOff);
     var routedOn=new Material(source){hideFlags=HideFlags.HideAndDontSave};owned.Add(routedOn);
     routedOff.enableInstancing=false;routedOn.enableInstancing=false;
     Need(SetLocalBits(routedOff,input.route_candidate,nonsoft).matched&&SetLocalBits(routedOn,input.route_candidate,soft).matched);
     Need(SetLocalBits(marker,input.route_candidate,soft).matched);
     var explicitOff=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTKeywordDiagnostic/explicit-"+nonsoft.index+".shader"),owned);
     var explicitOn=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTKeywordDiagnostic/explicit-"+soft.index+".shader"),owned);
     foreach(var m in new[]{explicitOff,explicitOn}){m.CopyPropertiesFromMaterial(source);if(!SameRouteProperties(source,m,input))CopyTypedRouteValues(source,m,input);}
     Need(new[]{routedOff,routedOn,explicitOff,explicitOn}.All(m=>SameRouteProperties(source,m,input)));
     string prefix=Path.Combine(priv,"depth-"+item.index+"-");
     void Draw(string tag,Material m,float z,DepthTextureMode mode=DepthTextureMode.Depth){
       row.phase="draw_"+tag;DepthDraw(cam,mesh,m,rt,plane,z,mode,prefix+tag+".f32");row.submissions++;
     }
     // Neither depth texture nor camera uniforms are explicitly supplied.
     // Equal-color opaque plane stays behind the mesh at both distances.
     Draw("clear_near",null,near);Draw("clear_far",null,far);
     Draw("marker",marker,near);
     Draw("witness_near",witness,near);Draw("witness_far",witness,far);
     Draw("witness_none",witness,near,DepthTextureMode.None);
     Draw("off_near",routedOff,near);Draw("off_far",routedOff,far);
     Draw("on_near",routedOn,near);Draw("on_far",routedOn,far);
     Draw("ref_off_near",explicitOff,near);Draw("ref_off_far",explicitOff,far);
     Draw("ref_on_near",explicitOn,near);Draw("ref_on_far",explicitOn,far);
     Draw("on_repeat",routedOn,near);Draw("witness_repeat",witness,near);
     row.baseline_completed=row.submissions==16;
     bool tap=Arg("-gtParticleDepthTap")=="1";
     if(tap){
       row.phase="tap_materials";
       const string control="_GTParticleDepthTapMode";
       row.tap_native=new TapShaderObservation();row.tap_raw=new TapShaderObservation();
       Material tn=null,tr=null;
       row.tap_native_phase="load";
       try{tn=LoadTapMaterial("Assets/GTKeywordDiagnostic/depth-tap-native.shader",source,input,row.tap_native,owned);row.tap_native_phase=tn!=null?"ready":"rejected";}
       catch(Exception){row.tap_native_phase="load_exception";}
       row.tap_raw_phase="load";
       try{tr=LoadTapMaterial("Assets/GTKeywordDiagnostic/depth-tap-raw.shader",source,input,row.tap_raw,owned);row.tap_raw_phase=tr!=null?"ready":"rejected";}
       catch(Exception){row.tap_raw_phase="load_exception";}
       void Tap(string name,Material m,float z,int mode){row.phase="set_"+name;m.SetFloat(control,mode);Need(Eq(m.GetFloat(control),mode));Draw(name,m,z);}
       if(tn!=null)try{
         Tap("tap_normal_near",tn,near,0);Tap("tap_normal_far",tn,far,0);
         Tap("tap_natural_low",tn,near,2);Tap("tap_natural_high",tn,near,3);
         Tap("tap_restore",tn,near,0);row.tap_native_phase="complete";
       }catch(Exception){row.tap_native_phase=row.phase;}
       if(tr!=null)try{
         Tap("tap_sample_near",tr,near,1);Tap("tap_sample_far",tr,far,1);
         Tap("tap_inject_witness_low",tr,near,4);Tap("tap_inject_witness_high",tr,near,5);
         Tap("tap_raw_near",tr,near,0);Tap("tap_raw_far",tr,far,0);
         Tap("tap_raw_low",tr,near,2);Tap("tap_raw_high",tr,near,3);
         Tap("tap_raw_restore",tr,near,0);row.tap_raw_phase="complete";
       }catch(Exception){row.tap_raw_phase=row.phase;}
       if(row.perspective && tr!=null && row.tap_raw_phase=="complete"){
         row.phase="projection";
         const string value="_GTParticleDepthTapValue";
         Need(tr.HasProperty(value));
         string[] tags={"near","mid","far"};float[] zs={near,mid,far},vs={row.near_raw,row.mid_raw,row.far_raw};
         for(int i=0;i<3;i++){
           Draw("projection_witness_"+tags[i],witness,zs[i]);
           Tap("projection_raw_"+tags[i],tr,zs[i],0);
           tr.SetFloat(value,vs[i]);Need(Eq(tr.GetFloat(value),vs[i]));
           Tap("projection_force_"+tags[i],tr,near,6);
           Tap("projection_value_"+tags[i],tr,near,7);
         }
         var metadata=JsonUtility.FromJson<ProjectionMeta>(File.ReadAllText(Path.Combine(root,"GTDepthTapSource.json")));
         if(metadata.source_zparams_float4_join)Tap("projection_zparams",tr,near,8);
         tr.SetFloat(control,0);tr.SetFloat(value,0);
         Need(Eq(tr.GetFloat(control),0)&&Eq(tr.GetFloat(value),0));row.projection_completed=true;
       }
       row.phase="tap_postconditions";
       row.tap_properties_unchanged=tn!=null&&tr!=null&&new[]{tn,tr}.All(m=>SameRouteProperties(source,m,input)&&Eq(m.GetFloat(control),0));
     }
     var after=new List<ParticleSystemVertexStream>();ren.GetActiveVertexStreams(after);
     row.streams_preserved=streams.SequenceEqual(after);
     row.fixture_unchanged=Sha(File.ReadAllBytes(Path.Combine(root,item.path)))==item.sha;
     row.source_words_unchanged=words.SequenceEqual(source.shaderKeywords.OrderBy(x=>x));
     row.source_properties_unchanged=new[]{routedOff,routedOn,explicitOff,explicitOn}.All(m=>SameRouteProperties(source,m,input));
     row.phase="postconditions";
     Need(row.streams_preserved&&row.fixture_unchanged&&row.source_words_unchanged&&row.source_properties_unchanged&&row.submissions==(row.perspective?42+(JsonUtility.FromJson<ProjectionMeta>(File.ReadAllText(Path.Combine(root,"GTDepthTapSource.json"))).source_zparams_float4_join?1:0):tap?30:16)&&(!row.perspective||row.projection_completed)&&(!tap||(row.tap_properties_unchanged&&row.tap_native_phase=="complete"&&row.tap_raw_phase=="complete")));
     row.complete=true;row.phase="complete";
   }catch(Exception e){row.failure_category=e.GetType().Name;}
   finally{
     GL.sRGBWrite=srgb;if(cam!=null){cam.targetTexture=null;UnityEngine.Object.DestroyImmediate(cam.gameObject);}
     if(bakeCam!=null)UnityEngine.Object.DestroyImmediate(bakeCam.gameObject);
     if(plane!=null)UnityEngine.Object.DestroyImmediate(plane);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
     if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);
     foreach(var m in owned)if(m!=null)UnityEngine.Object.DestroyImmediate(m);
   }
   return row;
 }
 static partial void DepthContext(Input input,Config cfg,Material source,string root,string priv,int method){
   var c=input.route_candidate;Need(c!=null&&c.switches.Length==2&&c.rows.Length==4);
   int si=Array.IndexOf(c.switches,"SOFTPARTICLES_ON");Need(si>=0&&si!=c.instancing_index);
   var off=c.rows.Single(x=>x.bits[c.instancing_index]==0&&x.bits[si]==0);
   var on=c.rows.Single(x=>x.bits[c.instancing_index]==0&&x.bits[si]==1);
   var result=new DepthResult{run_id=input.run_id,nonsoft=off.index,soft=on.index};
   bool quality=QualitySettings.softParticles;
   var globals=GlobalBits(c);
   try{
     result.phase="quality";QualitySettings.softParticles=false;
     Need(!QualitySettings.softParticles);
     Need(GlobalBits(c).All(x=>!x));
     result.phase="fixtures";var rows=new List<DepthCase>();
     foreach(var x in cfg.scenes.OrderBy(x=>x.index).Take(3)){rows.Add(DepthObserve(x,input,source,root,priv,method,off,on));result.rows=rows.ToArray();}
     result.phase="final_contract";
   }finally{
     QualitySettings.softParticles=quality;
     result.quality_restored=QualitySettings.softParticles==quality;result.globals_restored=globals.SequenceEqual(GlobalBits(c));
     File.WriteAllText(Path.Combine(priv,"depth-context-receipt.json"),JsonUtility.ToJson(result));
   }
   Need(result.rows!=null&&result.rows.Length==3&&result.rows.All(x=>x.complete)&&result.quality_restored&&result.globals_restored);
 }
}
#endif
