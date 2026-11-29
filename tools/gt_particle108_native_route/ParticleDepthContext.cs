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
 [Serializable] class DepthCase {
   public int index,submissions,vertices,indices,particles;
   public bool exact_material,streams_preserved,fixture_unchanged,source_words_unchanged,source_properties_unchanged,complete,tap_properties_unchanged;
   public float near_raw,far_raw;
   public string phase="start",failure_category="";
 }
 [Serializable] class DepthResult {public string run_id;public DepthCase[] rows;public int nonsoft,soft;public bool quality_restored,globals_restored;}
 static Material DepthMat(Shader shader,List<Material> owned){
   Need(shader!=null&&shader.isSupported&&ShaderErrors(shader)==0&&shader.passCount>=1);
   var m=new Material(shader);m.hideFlags=HideFlags.HideAndDontSave;owned.Add(m);return m;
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
     cam.cullingMask=unchecked((int)(1u<<31));
     rt=new RenderTexture(64,64,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
     Need(rt.Create()&&!rt.sRGB&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);
     cam.targetTexture=rt;cam.backgroundColor=new Color(.125f,.25f,.5f,.25f);GL.sRGBWrite=false;
     plane=GameObject.CreatePrimitive(PrimitiveType.Quad);plane.layer=31;
     plane.transform.position=new Vector3(bounds.center.x,bounds.center.y,bounds.max.z);
     plane.transform.localScale=new Vector3(cam.orthographicSize*4f,cam.orthographicSize*4f,1);
     plane.GetComponent<Renderer>().sharedMaterial=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDepthOccluder.shader"),owned);
     plane.GetComponent<Renderer>().shadowCastingMode=ShadowCastingMode.On;
     float near=bounds.max.z+.125f,far=bounds.max.z+2f;
     float Raw(float z){float t=(z-cam.transform.position.z-cam.nearClipPlane)/(cam.farClipPlane-cam.nearClipPlane);return SystemInfo.usesReversedZBuffer?1-t:t;}
     row.near_raw=Raw(near);row.far_raw=Raw(far);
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
     bool tap=Arg("-gtParticleDepthTap")=="1";
     if(tap){
       row.phase="tap_materials";
       var tn=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTKeywordDiagnostic/depth-tap-native.shader"),owned);
       var tr=DepthMat(AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTKeywordDiagnostic/depth-tap-raw.shader"),owned);
       const string control="_GTParticleDepthTapMode";
       foreach(var m in new[]{tn,tr}){m.CopyPropertiesFromMaterial(source);if(!SameRouteProperties(source,m,input))CopyTypedRouteValues(source,m,input);Need(m.HasProperty(control));m.SetFloat(control,0);}
       void Tap(string name,Material m,float z,int mode){m.SetFloat(control,mode);Need(Eq(m.GetFloat(control),mode));Draw(name,m,z);}
       Tap("tap_normal_near",tn,near,0);Tap("tap_normal_far",tn,far,0);
       Tap("tap_sample_near",tr,near,1);Tap("tap_sample_far",tr,far,1);
       Tap("tap_inject_witness_low",tr,near,4);Tap("tap_inject_witness_high",tr,near,5);
       Tap("tap_natural_low",tn,near,2);Tap("tap_natural_high",tn,near,3);
       Tap("tap_raw_near",tr,near,0);Tap("tap_raw_far",tr,far,0);
       Tap("tap_raw_low",tr,near,2);Tap("tap_raw_high",tr,near,3);
       Tap("tap_restore",tn,near,0);Tap("tap_raw_restore",tr,near,0);
       row.tap_properties_unchanged=new[]{tn,tr}.All(m=>SameRouteProperties(source,m,input)&&Eq(m.GetFloat(control),0));Need(row.tap_properties_unchanged);
     }
     var after=new List<ParticleSystemVertexStream>();ren.GetActiveVertexStreams(after);
     row.streams_preserved=streams.SequenceEqual(after);
     row.fixture_unchanged=Sha(File.ReadAllBytes(Path.Combine(root,item.path)))==item.sha;
     row.source_words_unchanged=words.SequenceEqual(source.shaderKeywords.OrderBy(x=>x));
     row.source_properties_unchanged=new[]{routedOff,routedOn,explicitOff,explicitOn}.All(m=>SameRouteProperties(source,m,input));
     Need(row.streams_preserved&&row.fixture_unchanged&&row.source_words_unchanged&&row.source_properties_unchanged&&row.submissions==(tap?30:16));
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
     QualitySettings.softParticles=false;
     Need(!QualitySettings.softParticles);
     Need(GlobalBits(c).All(x=>!x));
     result.rows=cfg.scenes.OrderBy(x=>x.index).Take(3).Select(x=>DepthObserve(x,input,source,root,priv,method,off,on)).ToArray();
   }finally{
     QualitySettings.softParticles=quality;
     result.quality_restored=QualitySettings.softParticles==quality;result.globals_restored=globals.SequenceEqual(GlobalBits(c));
     File.WriteAllText(Path.Combine(priv,"depth-context-receipt.json"),JsonUtility.ToJson(result));
   }
   Need(result.rows!=null&&result.rows.Length==3&&result.rows.All(x=>x.complete)&&result.quality_restored&&result.globals_restored);
 }
}
#endif
