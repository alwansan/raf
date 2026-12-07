// Authored source-free Android player. Load three independently built traced
// scene bundles, never clone or reconstruct their original renderer/materials.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Runtime.CompilerServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
using UnityEngine.SceneManagement;

public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Slot {public string name;public int texture;public float[] scale,offset;}
 [Serializable] class Mat {public int ordinal;public string[] keywords;public Slot[] slots;}
 [Serializable] class Tex {public int width,height,mips,format;}
 [Serializable] class ArmInput {public string name,file,sha256;public string[] shaders;}
 [Serializable] class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] class Input {public bool normal_contrast;public string normal_slot,normal_packed_sha,normal_astc4_sha;public int normal_texture_index,normal_bytes,normal_astc4_bytes;public Sampler normal_sampler;public string run_id,scene;public int layer,case_index,depth,vertex_count,index_count;public double[] world;public ArmInput[] arms;public Mat[] materials;public Tex[] textures;}
 [Serializable] class Frame {public string label,sha256;public int bytes;}
 [Serializable] class View {public int view;public List<Frame> frames=new List<Frame>();}
 [Serializable] class Arm {
   public string name;public bool bundle_sha_exact,scene_path_exact,scene_loaded,geometry_counts_exact,active_layer_exact,world_matrix_within_tolerance,bounds_exact,material_partition_exact,shader_partition_exact,bindings_stable,scene_unloaded;
   public bool scene_valid_before,scene_loaded_before,scene_already_active,scene_activation_attempted,scene_activation_returned_true,scene_active_exact;
   public int hierarchy_depth,shader_names_exact,shader_supported_rows,keyword_rows_exact,exposed_slot_rows,uv_exact,nonnull_exact,null_exact,texture_partition,texture_shapes_exact;
   public List<View> views=new List<View>();
 }
 [Serializable] class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,input_sha256,unity_version,backend,device_family,failure_category;
   public bool astc4_texture_supported,astc4_sample_supported,normal_packed_exact,normal_astc4_exact,normal_rollback_exact,only_normal_binding_changed;
   public string failed_phase;
   public int failure_line,frames_written;
   public bool scene_load_observed,normal_slot_observed,normal_dimensions_exact,normal_unique_slot_exact,normal_source_sampler_exact;
   public bool sampler_filter_exact,sampler_aniso_exact,sampler_bias_exact,sampler_wrap_u_exact,sampler_wrap_v_exact,sampler_wrap_w_exact;
   public int case_index,guest_api,width=128,height=128;public bool android_player,linear,graphics_multi_threaded,all_bundles_unloaded;
   public List<Arm> arms=new List<Arm>();
 }
 const int Size=128;
 static readonly Vector3[] Directions={new Vector3(1,1,-2),new Vector3(-2,1,1)};
 float[] boundsReference;
 static int gateLine;
 static void Need(bool ok,[CallerLineNumber] int line=0){if(!ok){if(gateLine==0)gateLine=line;throw new InvalidOperationException("WM01 traced scene runtime gate");}}
 static void Fail(Receipt r,Exception e){if(r.failure_category==null){r.failure_category=e.GetType().Name;r.failed_phase=r.phase;r.failure_line=gateLine;}}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static string HashFile(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static void Atomic(string p,string text){Need(!File.Exists(p)&&!File.Exists(p+".tmp"));File.WriteAllText(p+".tmp",text);File.Move(p+".tmp",p);}
 static bool Same(float x,float y){return BitConverter.ToInt32(BitConverter.GetBytes(x),0)==BitConverter.ToInt32(BitConverter.GetBytes(y),0);}
 static bool Vec(Vector2 v,float[] a){return a!=null&&a.Length==2&&Same(v.x,a[0])&&Same(v.y,a[1]);}
 static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){
   var before=RenderTexture.active;
   try{
     cam.Render();RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);
     var c=cpu.GetPixels32();Need(c.Length==Size*Size);var raw=new byte[c.Length*4];
     for(int i=0;i<c.Length;i++){raw[i*4]=c[i].r;raw[i*4+1]=c[i].g;raw[i*4+2]=c[i].b;raw[i*4+3]=c[i].a;}
     file.Write(raw,0,raw.Length);return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw)};
   }finally{RenderTexture.active=before;}
 }
 static void MatObserve(Input q,ArmInput input,Arm arm,Material[] mats){
   arm.material_partition_exact=mats.Length==1&&mats.All(x=>x!=null)&&mats.Distinct().Count()==1;Need(arm.material_partition_exact);
   Need(mats.All(x=>x.shader!=null));arm.shader_partition_exact=mats[0].shader!=null;Need(arm.shader_partition_exact);
   var textures=new Dictionary<int,Texture2D>();var owners=new Dictionary<Texture2D,int>();
   for(int i=0;i<1;i++){
     var m=mats[i];var row=q.materials[i];Need(row.ordinal==i&&row.slots.Length==9);
     if(m.shader.name==input.shaders[i])arm.shader_names_exact++;
     if(m.shader.isSupported)arm.shader_supported_rows++;
     if(m.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal).SequenceEqual(row.keywords))arm.keyword_rows_exact++;
     foreach(var s in row.slots){
       Need(s.texture>=-1&&s.texture<q.textures.Length);
       if(!m.HasProperty(s.name))continue;
       arm.exposed_slot_rows++;
       if(Vec(m.GetTextureScale(s.name),s.scale)&&Vec(m.GetTextureOffset(s.name),s.offset))arm.uv_exact++;
       var t=m.GetTexture(s.name);
       if(s.texture<0){if(t==null)arm.null_exact++;continue;}
       var tex=t as Texture2D;if(tex==null)continue;
       Texture2D old;int oldOrdinal;
       if((textures.TryGetValue(s.texture,out old)&&old!=tex)||(owners.TryGetValue(tex,out oldOrdinal)&&oldOrdinal!=s.texture))continue;
       textures[s.texture]=tex;owners[tex]=s.texture;arm.nonnull_exact++;
     }
   }
   arm.texture_partition=textures.Count;
   foreach(var kv in textures){
     var x=q.textures[kv.Key];var t=kv.Value;
     if(t.width==x.width&&t.height==x.height&&t.mipmapCount==x.mips&&(int)t.format==x.format)arm.texture_shapes_exact++;
   }
   Need(arm.shader_names_exact==1);
 }
 void Observe(Scene scene,Input q,ArmInput input,Arm arm,Stream file){
   // The same loaded scene persists across all four arms. Setting an already
   // active scene is unnecessary; admit only its observed valid/loaded state
   // and exact active handle. Never waive an actual failed activation.
   arm.scene_valid_before=scene.IsValid();arm.scene_loaded_before=arm.scene_valid_before&&scene.isLoaded;
   Need(arm.scene_valid_before&&arm.scene_loaded_before);
   arm.scene_already_active=SceneManager.GetActiveScene().handle==scene.handle;
   if(!arm.scene_already_active){arm.scene_activation_attempted=true;arm.scene_activation_returned_true=SceneManager.SetActiveScene(scene);Need(arm.scene_activation_returned_true);}
   arm.scene_active_exact=SceneManager.GetActiveScene().handle==scene.handle&&scene.IsValid()&&scene.isLoaded;
   Need(arm.scene_active_exact);arm.scene_loaded=true;
   var rr=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
   Need(rr.Length==1&&scene.GetRootGameObjects().Length==1);
   var mr=rr[0];var mf=mr.GetComponent<MeshFilter>();Need(mf!=null&&mf.sharedMesh!=null);
   var mesh=mf.sharedMesh;var mats=mr.sharedMaterials;
   arm.geometry_counts_exact=mesh.vertexCount==q.vertex_count&&mesh.subMeshCount==1&&mesh.GetIndexCount(0)==q.index_count;
   arm.active_layer_exact=mr.enabled&&mr.gameObject.activeInHierarchy&&mr.gameObject.layer==q.layer;
   Transform t=mr.transform;while(t!=null){arm.hierarchy_depth++;Need(arm.hierarchy_depth<=q.depth);t=t.parent;}
   var matrix=mr.localToWorldMatrix;arm.world_matrix_within_tolerance=q.world.Length==16;
   for(int i=0;i<16&&arm.world_matrix_within_tolerance;i++){
     double x=matrix[i/4,i%4],y=q.world[i];arm.world_matrix_within_tolerance=!(Double.IsNaN(x)||Double.IsInfinity(x))&&Math.Abs(x-y)<=Math.Max(1e-5,1e-6*Math.Max(Math.Abs(x),Math.Abs(y)));
   }
   Need(arm.geometry_counts_exact&&arm.active_layer_exact&&arm.hierarchy_depth==q.depth&&arm.world_matrix_within_tolerance);
   MatObserve(q,input,arm,mats);
   var b=mr.bounds;var bounds=new[]{b.center.x,b.center.y,b.center.z,b.extents.x,b.extents.y,b.extents.z};
   Need(bounds.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)));
   if(boundsReference==null)boundsReference=bounds;
   arm.bounds_exact=bounds.Zip(boundsReference,(x,y)=>Same(x,y)).All(x=>x);Need(arm.bounds_exact);
   float rad=b.extents.magnitude;Need(rad>.001f&&rad<1e5f);
   // The retained original renderer/transform/mesh/materials are unchanged.
   // Only diagnostic context is authored: no original lights, fog or probes.
   GameObject camObj=null,sunObj=null;Camera cam=null;RenderTexture rt=null;Texture2D cpu=null;
   bool oldEnabled=mr.enabled;var oldCast=mr.shadowCastingMode;bool oldReceive=mr.receiveShadows;
   var oldProbe=mr.lightProbeUsage;var oldReflect=mr.reflectionProbeUsage;int oldLights=QualitySettings.pixelLightCount;
   try{
     Need(!scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Light>(true)).Any());
     QualitySettings.pixelLightCount=1;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
     sunObj=new GameObject("WM01 diagnostic sun");var sun=sunObj.AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;sun.color=Color.white;sun.renderMode=LightRenderMode.ForcePixel;sun.cullingMask=1<<q.layer;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     mr.shadowCastingMode=ShadowCastingMode.Off;mr.receiveShadows=false;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.Off;
     camObj=new GameObject("WM01 diagnostic camera");cam=camObj.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.aspect=1;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<q.layer;cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;cam.orthographicSize=rad*1.25f;cam.nearClipPlane=Mathf.Max(.001f,rad*.01f);cam.farClipPlane=rad*10+1;
     rt=new RenderTexture(Size,Size,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};Need(rt.Create()&&rt.IsCreated());cam.targetTexture=rt;cpu=new Texture2D(Size,Size,TextureFormat.RGBA32,false,true);
     for(int v=0;v<2;v++){
       var view=new View{view=v};arm.views.Add(view);cam.transform.position=b.center+Directions[v].normalized*(rad*3+1);cam.transform.LookAt(b.center,Vector3.up);
       // Only camera clear color changes. Preserve original shader, geometry,
       // camera pose, lighting, materials and all pass state across both clears.
       foreach(var bg in new[]{"black","white"}){
         cam.backgroundColor=bg=="black"?new Color(0,0,0,1):new Color(1,1,1,1);
         mr.enabled=false;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_empty0"));
         mr.enabled=true;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_draw"));view.frames.Add(Capture(cam,rt,cpu,file,bg+"_repeat"));
         Need(cam.actualRenderingPath==RenderingPath.Forward&&mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh);
         mr.enabled=false;view.frames.Add(Capture(cam,rt,cpu,file,bg+"_empty1"));
       }
     }
     arm.bindings_stable=mr.sharedMaterials.SequenceEqual(mats)&&mf.sharedMesh==mesh&&scene.IsValid()&&scene.isLoaded&&SceneManager.GetActiveScene().handle==scene.handle;
     Need(arm.bindings_stable);
   }finally{
     mr.enabled=oldEnabled;mr.shadowCastingMode=oldCast;mr.receiveShadows=oldReceive;mr.lightProbeUsage=oldProbe;mr.reflectionProbeUsage=oldReflect;
     QualitySettings.pixelLightCount=oldLights;RenderSettings.sun=null;
     if(cam!=null)cam.targetTexture=null;if(rt!=null){rt.Release();Destroy(rt);}if(cpu!=null)Destroy(cpu);
     if(camObj!=null)Destroy(camObj);if(sunObj!=null){sunObj.SetActive(false);Destroy(sunObj);}
   }
 }
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool Match(Texture2D t,Sampler s){return (int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w;}
 static Texture2D Native(string root,string file,string expected,Tex spec,Sampler s,int count,TextureFormat format){
   string path=Path.Combine(root,file);Need(new FileInfo(path).Length==count&&HashFile(path)==expected);
   var raw=File.ReadAllBytes(path);var t=new Texture2D(spec.width,spec.height,format,spec.mips,true);
   try{t.LoadRawTextureData(raw);t.filterMode=(FilterMode)s.filter_mode;t.anisoLevel=s.aniso;t.mipMapBias=BitConverter.ToSingle(BitConverter.GetBytes(s.mip_bias_bits),0);t.wrapModeU=(TextureWrapMode)s.wrap_u;t.wrapModeV=(TextureWrapMode)s.wrap_v;t.wrapModeW=(TextureWrapMode)s.wrap_w;t.Apply(false,false);
     Need(t.width==spec.width&&t.height==spec.height&&t.mipmapCount==spec.mips&&t.format==format&&(format!=TextureFormat.ASTC_4x4||t.graphicsFormat==GraphicsFormat.RGBA_ASTC4X4_UNorm)&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)&&Hash(t.GetRawTextureData<byte>().ToArray())==expected&&Match(t,s));return t;
   }catch{Destroy(t);throw;}
 }
 IEnumerator Start(){
   gateLine=0;Application.runInBackground=true;yield return null;
   string root=null;bool ready=false;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-private");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready"),"WM01_READY_V1");ready=true;Debug.Log("WM01_PHASE:ready_written");
   }catch(Exception){Debug.Log("WM01_PHASE:ready_write_failed");}
   if(!ready){Application.Quit(2);yield break;}
   float deadline=Time.realtimeSinceStartup+300;string inputPath=Path.Combine(root,"input.json");
   while(!File.Exists(inputPath)&&Time.realtimeSinceStartup<deadline)yield return null;
   if(!File.Exists(inputPath)){Application.Quit(2);yield break;}
   var r=new Receipt{unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
   Input q=null;Scene boot=SceneManager.GetActiveScene();FileStream stream=null;
   string tmp=Path.Combine(root,"traced-raster.rgba.tmp"),final=Path.Combine(root,"traced-raster.rgba");
   try{
     r.phase="environment";using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     string dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&!r.graphics_multi_threaded&&r.backend=="Vulkan"&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&r.guest_api==30);
     r.phase="input";Need(new FileInfo(inputPath).Length>0&&new FileInfo(inputPath).Length<=1024*1024);
     var data=File.ReadAllBytes(inputPath);r.input_sha256=Hash(data);q=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(data));
     Need(q!=null&&!String.IsNullOrEmpty(q.run_id)&&q.normal_contrast&&q.arms.Length==1&&q.case_index==2&&q.normal_slot=="_BumpMap"&&q.materials.Length==1&&q.textures.Length>=1&&q.textures.Length<=8&&q.layer>=0&&q.layer<=31&&q.case_index>=0&&q.case_index<4&&q.depth>=1&&q.depth<=256&&q.vertex_count>0&&q.index_count>0);
     r.run_id=q.run_id;r.case_index=q.case_index;
     foreach(var c in boot.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<Camera>(true)))c.enabled=false;
     Need(!File.Exists(tmp)&&!File.Exists(final));stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None);
   }catch(Exception e){Fail(r,e);}
   if(stream!=null){
     AssetBundle pack=null;AsyncOperation op=null;Scene scene=default(Scene);Texture2D packed=null,astc4=null;Material m=null;Texture old=null;bool ok=false;var input=q.arms[0];int originalFormat=0;
     try{
       r.phase="load";Need(input.name=="B"&&input.file=="bundle"&&input.shaders.Length==1&&input.shaders[0]=="Hidden/WM01/IntegratedOriginalRoutes");
       string path=Path.Combine(root,"bundle");Need(new FileInfo(path).Length>0&&new FileInfo(path).Length<=256L*1024*1024&&HashFile(path)==input.sha256);
       pack=AssetBundle.LoadFromFile(path);Need(pack!=null&&pack.isStreamedSceneAssetBundle);
       var scenes=pack.GetAllScenePaths();Need(scenes.Length==1&&String.Equals(scenes[0],q.scene,StringComparison.OrdinalIgnoreCase));op=SceneManager.LoadSceneAsync(scenes[0],LoadSceneMode.Additive);Need(op!=null);
     }catch(Exception e){Fail(r,e);}
     if(op!=null){deadline=Time.realtimeSinceStartup+90;while(!op.isDone&&Time.realtimeSinceStartup<deadline)yield return null;}
     if(op!=null&&r.failure_category==null){
       try{
         r.phase="scene_identity";Need(op.isDone&&SceneManager.sceneCount==2);scene=Enumerable.Range(0,SceneManager.sceneCount).Select(SceneManager.GetSceneAt).Single(s=>String.Equals(s.path,q.scene,StringComparison.OrdinalIgnoreCase));r.scene_load_observed=true;
         r.phase="normal_slot";var mr=scene.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).Single();m=mr.sharedMaterials.Single();Need(m!=null&&m.shader.name==input.shaders[0]&&m.HasProperty(q.normal_slot));old=m.GetTexture(q.normal_slot);
         var tex=old as Texture2D;Need(tex!=null&&q.normal_texture_index>=0&&q.normal_texture_index<q.textures.Length);r.normal_slot_observed=true;r.phase="normal_dimensions";
         var spec=q.textures[q.normal_texture_index];originalFormat=spec.format;Need(originalFormat==34&&spec.width==1024&&spec.height==1024&&spec.mips==11&&q.normal_bytes==5592404&&q.normal_astc4_bytes==1398128&&tex.width==spec.width&&tex.height==spec.height&&tex.mipmapCount==spec.mips&&(int)tex.format==originalFormat);
         r.normal_dimensions_exact=true;r.phase="normal_unique_slot";Need(q.materials[0].slots.Count(x=>x.texture==q.normal_texture_index)==1&&q.materials[0].slots.Single(x=>x.texture==q.normal_texture_index).name==q.normal_slot);r.normal_unique_slot_exact=true;
         r.phase="normal_source_sampler";var sampler=q.normal_sampler;Need(sampler!=null);
         r.sampler_filter_exact=(int)tex.filterMode==sampler.filter_mode;r.sampler_aniso_exact=tex.anisoLevel==sampler.aniso;r.sampler_bias_exact=Bits(tex.mipMapBias)==sampler.mip_bias_bits;r.sampler_wrap_u_exact=(int)tex.wrapModeU==sampler.wrap_u;r.sampler_wrap_v_exact=(int)tex.wrapModeV==sampler.wrap_v;r.sampler_wrap_w_exact=(int)tex.wrapModeW==sampler.wrap_w;
         r.normal_source_sampler_exact=Match(tex,sampler);Need(r.normal_source_sampler_exact);
         r.phase="native_packed";packed=Native(root,"integrated-bundle",q.normal_packed_sha,spec,sampler,q.normal_bytes,TextureFormat.RGBA32);r.normal_packed_exact=true;
         r.phase="native_astc4";r.astc4_texture_supported=SystemInfo.SupportsTextureFormat(TextureFormat.ASTC_4x4);r.astc4_sample_supported=SystemInfo.IsFormatSupported(GraphicsFormat.RGBA_ASTC4X4_UNorm,FormatUsage.Sample);Need(r.astc4_texture_supported&&r.astc4_sample_supported);astc4=Native(root,"mesh-bundle",q.normal_astc4_sha,spec,sampler,q.normal_astc4_bytes,TextureFormat.ASTC_4x4);r.normal_astc4_exact=true;
       }catch(Exception e){Fail(r,e);}
       if(r.failure_category==null){
         var spec=q.textures[q.normal_texture_index];var names=new[]{"ETC","PACKED","ASTC4","ETC_rollback"};var texs=new Texture[]{old,packed,astc4,old};
         var exposed=q.materials[0].slots.Where(s=>m.HasProperty(s.name)).ToArray();var before=exposed.ToDictionary(s=>s.name,s=>m.GetTexture(s.name));var shader=m.shader;var keys=m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
         r.phase="binding_population";try{Need(exposed.Length==9);r.only_normal_binding_changed=true;}catch(Exception e){Fail(r,e);}
         for(int i=0;i<4&&r.failure_category==null;i++){
           var arm=new Arm{name=names[i],bundle_sha_exact=true,scene_path_exact=true};r.arms.Add(arm);r.phase="draw_"+arm.name;
           try{
             m.SetTexture(q.normal_slot,texs[i]);spec.format=i==1?4:i==2?(int)TextureFormat.ASTC_4x4:originalFormat;
             Need(m.GetTexture(q.normal_slot)==texs[i]&&m.shader==shader&&keys.SequenceEqual(m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&exposed.All(s=>s.name==q.normal_slot||m.GetTexture(s.name)==before[s.name]));
             Observe(scene,q,input,arm,stream);
             Need(m.GetTexture(q.normal_slot)==texs[i]&&m.shader==shader&&keys.SequenceEqual(m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal))&&exposed.All(s=>s.name==q.normal_slot||m.GetTexture(s.name)==before[s.name]));
           }catch(Exception e){r.only_normal_binding_changed=false;Fail(r,e);}
           yield return null;
         }
         try{
           r.phase="rollback";m.SetTexture(q.normal_slot,old);spec.format=originalFormat;r.normal_rollback_exact=m.GetTexture(q.normal_slot)==old&&exposed.All(s=>m.GetTexture(s.name)==before[s.name])&&m.shader==shader;Need(r.normal_rollback_exact);ok=r.failure_category==null;
         }catch(Exception e){Fail(r,e);}
       }
     }
     if(m!=null&&old!=null)m.SetTexture(q.normal_slot,old);if(packed!=null)Destroy(packed);if(astc4!=null)Destroy(astc4);
     r.phase="unload";op=null;
     try{Need(SceneManager.SetActiveScene(boot));if(scene.IsValid()&&scene.isLoaded)op=SceneManager.UnloadSceneAsync(scene);}catch(Exception e){Fail(r,e);ok=false;}
     if(op!=null){deadline=Time.realtimeSinceStartup+60;while(!op.isDone&&Time.realtimeSinceStartup<deadline)yield return null;}
     try{
       Need(SceneManager.sceneCount==1&&(!scene.IsValid()||!scene.isLoaded));foreach(var arm in r.arms)arm.scene_unloaded=true;
       if(pack!=null)pack.Unload(true);pack=null;Need(ok&&r.failure_category==null&&r.arms.Count==4&&stream.Length==64L*Size*Size*4);
       stream.Flush();stream.Dispose();stream=null;File.Move(tmp,final);r.all_bundles_unloaded=true;r.status="OBSERVED";r.phase="complete";
     }catch(Exception e){if(r.failure_category==null)Fail(r,e);}
     finally{if(stream!=null){r.frames_written=(int)Math.Min(64L,stream.Length/(Size*Size*4L));stream.Dispose();}else if(File.Exists(final))r.frames_written=64;if(File.Exists(tmp))File.Delete(tmp);}
   }
   try{Atomic(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));Debug.Log("WM01_PHASE:runtime_direct_raster_receipt");}catch(Exception){}
   deadline=Time.realtimeSinceStartup+180;
   while(!File.Exists(Path.Combine(root,"authored-pull-ack"))&&Time.realtimeSinceStartup<deadline)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var p=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var a=p.GetStatic<AndroidJavaObject>("currentActivity"))a.Call("finish");
     }));
   }
 }
}
