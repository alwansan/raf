// Private isolated consumer gate; no original assets included.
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
 [Serializable] public class ConsumerInput {
   public string run_id,vertex_sha,index_sha;public Blob candidate,mesh;
   public int vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride,texture2d_count,array_count,capture_count,factor_slot,factor_format;
   public bool distinct_source_geometry_exact;
 }
 [Serializable] public class FactorSamples {public int cell;public List<Samples> levels=new List<Samples>();}
 [Serializable] public class ConsumerReceipt {
   public string run_id,phase="start",checkpoint="none",failure_category;
   public bool shader_identity,shader_supported,mesh_identity,mesh_bytes_exact,material_identity,
      material_unchanged,keywords_unchanged,exact_clone_slots;
   public int shader_passes,shader_errors,mutations,captures,forward_views;
   public int old_order_alive=-1,new_order_alive=-1;
   public bool scene_before_source_load;
   public int factor_format;
   public List<FactorSamples> factor_samples=new List<FactorSamples>();
 }
 static bool ConsumerId(UnityEngine.Object o,Blob b) {
   return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out string g,out long id)
     &&g==b.guid&&id==b.file_id&&AssetDatabase.GetAssetPath(o)==b.asset_path;
 }
 static string ConsumerKeys(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static bool ConsumerUV(Material a,Material b,string key){
   var x=a.GetTextureScale(key);var y=b.GetTextureScale(key);var u=a.GetTextureOffset(key);var v=b.GetTextureOffset(key);
   return Bits(x.x)==Bits(y.x)&&Bits(x.y)==Bits(y.y)&&Bits(u.x)==Bits(v.x)&&Bits(u.y)==Bits(v.y);
 }
 static byte[] FactorBlocks(int length,int format,int cell){
   int block=format==10?8:16;Need((format==10||format==12)&&length>0&&length%block==0&&cell>=0&&cell<4);
   byte[] result=new byte[length];
   ushort color=format==12?(cell<2?(ushort)0xf800:(ushort)0x07e0):
     (cell==0?(ushort)0xf800:cell==1?(ushort)0x07e0:(ushort)0);
   for(int p=0;p<length;p+=block){
     int c=p;if(format==12){result[p]=result[p+1]=(cell%2==1?(byte)224:(byte)32);c+=8;}
     result[c]=result[c+2]=(byte)(color&255);result[c+1]=result[c+3]=(byte)(color>>8);
     // BC1 alpha-only black pair: selector 3 in three-color mode versus
     // selector 0. GPU calibration determines whether this format exposes alpha.
     if(format==10&&cell==3)for(int j=4;j<8;j++)result[c+j]=255;
   }return result;
 }
 static Texture2D FactorAlternative(CohortInput cfg,CohortSlot slot,Texture original,string priv,int cell,int fmt){
   Need(slot.cls==28);
   var i=cfg.items.Single(x=>x.guid==slot.guid&&x.file_id==slot.file_id);Need(i.format==fmt);
   var t=new Texture2D(i.width,i.height,(TextureFormat)i.format,i.mips,!i.srgb);
   try{
     int length=File.ReadAllBytes(Path.Combine(priv,i.raw_file)).Length;
     t.LoadRawTextureData(FactorBlocks(length,i.format,cell));ApplySampler(t,i.source_sampler);t.Apply(false,true);
     var orig=(Texture2D)original;
     Need(!t.isReadable&&t.width==orig.width&&t.height==orig.height&&t.mipmapCount==orig.mipmapCount
          &&t.graphicsFormat==orig.graphicsFormat&&SamplerEqual(t,i.source_sampler));return t;
   }catch{UnityEngine.Object.DestroyImmediate(t);throw;}
 }
 // One authored lifecycle discriminator before any original assets enter Assets.
 // Old-order liveness is observational only: it is not assumed to fail.
 static int ConsumerAlive(params UnityEngine.Object[] objects){
   return objects.Count(x=>x!=null);
 }
 static void ConsumerDispose(params UnityEngine.Object[] objects){
   foreach(var o in objects)if(o!=null)UnityEngine.Object.DestroyImmediate(o);
 }
 static void ConsumerLifecycle(ConsumerReceipt r){
   r.checkpoint="lifecycle_old_create";
   var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");
   Need(sh!=null&&sh.isSupported);
   var m=new Material(sh);var clone=new Material(m);var tex=new Texture2D(4,4,TextureFormat.RGBA32,false,true);var mesh=new Mesh();
   try{
     Need(ConsumerAlive(m,clone,tex,mesh)==4);
     r.checkpoint="lifecycle_scene_switch";
     var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     Need(scene.IsValid()&&scene.isLoaded&&SceneManager.GetActiveScene().handle==scene.handle);
     r.old_order_alive=ConsumerAlive(m,clone,tex,mesh);
   }finally{ConsumerDispose(clone,m,tex,mesh);}
   r.checkpoint="lifecycle_new_create";
   sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");Need(sh!=null&&sh.isSupported);
   m=new Material(sh);clone=new Material(m);tex=new Texture2D(4,4,TextureFormat.RGBA32,false,true);mesh=new Mesh();
   try{
     r.new_order_alive=ConsumerAlive(m,clone,tex,mesh);
     Need(r.new_order_alive==4&&clone.shader==sh&&tex.width==4&&mesh.vertexCount==0);
     r.scene_before_source_load=true;
   }finally{ConsumerDispose(clone,m,tex,mesh);}
 }
 static void ConsumerCapture(Camera cam,MeshRenderer rend,Material mat,RenderTexture rt,string file,bool draw){
   // A destroyed draw material must never silently turn into a clear frame.
   Need(cam!=null&&rend!=null&&rt!=null&&rt.IsCreated()&&(!draw?ReferenceEquals(mat,null):mat!=null&&mat.shader!=null));
   rend.enabled=draw;if(draw)rend.sharedMaterial=mat;
   cam.Render();var old=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
   try{
     read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
     using(var writer=new BinaryWriter(new FileStream(file,FileMode.CreateNew,FileAccess.Write)))
       foreach(var c in read.GetPixels()){writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
   }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}
 }
 static void ConsumerRecordCapture(ConsumerReceipt r,Camera cam,MeshRenderer rend,Material mat,RenderTexture rt,string file,bool draw,string kind){
   r.checkpoint=kind;
   ConsumerCapture(cam,rend,mat,rt,file,draw);
   r.captures++;
 }
 static void ConsumerDraw(CohortInput cfg,ConsumerInput spec,ConsumerReceipt r,Mesh mesh,Material mat,string priv,string root){
   r.checkpoint="render_entry";Need(r.scene_before_source_load&&mesh!=null&&mat!=null&&mat.shader!=null);
   var slots=cfg.materials[0].slots.Where(s=>s.cls==28).ToArray();Need(slots.Length==spec.texture2d_count&&spec.array_count==0&&spec.factor_slot==0);
   var target=slots[spec.factor_slot];var item=cfg.items.Single(x=>x.guid==target.guid&&x.file_id==target.file_id);
   Need(item.format==spec.factor_format&&(item.format==10||item.format==12));r.factor_format=item.format;
   var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
   var clones=new List<Material>();var textures=new List<Texture>();Material control=null;RenderTexture rt=null;
   string keys=ConsumerKeys(mat),mp=Path.Combine(root,cfg.materials[0].asset_path);
   string mh=Sha(File.ReadAllBytes(mp)),meta=Sha(File.ReadAllBytes(mp+".meta"));
   Need(mh==cfg.materials[0].sha256&&meta==cfg.materials[0].meta_sha256);
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   bool oldFog=RenderSettings.fog;int oldLights=QualitySettings.pixelLightCount;
   try{
     foreach(var s in new[]{target}){
       r.checkpoint="clone_source_reference";
       Need(mat!=null&&mat.shader!=null&&mesh!=null&&mat.HasProperty(s.name));int n=mat.shader.FindPropertyIndex(s.name);
       Need(n>=0&&mat.shader.GetPropertyType(n)==ShaderPropertyType.Texture);
       Texture original=mat.GetTexture(s.name);Need(CohortPointer(original,s)=="expected");
       var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
       Need(Bits(scale.x)==s.uv_bits[0]&&Bits(scale.y)==s.uv_bits[1]&&Bits(offset.x)==s.uv_bits[2]&&Bits(offset.y)==s.uv_bits[3]);
       for(int i=0;i<4;i++){
         r.checkpoint="clone_alternative";
         Need(original!=null&&mat!=null&&mat.shader!=null);
         var alt=FactorAlternative(cfg,s,original,priv,i,spec.factor_format);textures.Add(alt);
         r.checkpoint="factor_calibration";var row=new FactorSamples{cell=i};
         foreach(var l in item.levels)row.levels.Add(new Samples{level=l.level,width=l.width,height=l.height,native=Read(compute,alt,l)});
         r.factor_samples.Add(row);
         r.checkpoint="clone_material";
         Need(alt!=null&&mat!=null&&mat.shader!=null);
         var clone=new Material(mat);clones.Add(clone);clone.SetTexture(s.name,alt);
         r.checkpoint="clone_verify";
         Need(clone.shader==mat.shader&&clone.renderQueue==mat.renderQueue&&clone.enableInstancing==mat.enableInstancing
              &&ConsumerKeys(clone)==keys&&clone.GetTexture(s.name)==alt);
         foreach(var k in cfg.materials[0].slots){
           Need(mat.HasProperty(k.name)&&ConsumerUV(mat,clone,k.name));
           if(k.name!=s.name)Need(clone.GetTexture(k.name)==mat.GetTexture(k.name));
         }r.mutations++;
       }
     }r.exact_clone_slots=true;
     r.checkpoint="render_control";
     var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");Need(sh!=null&&sh.isSupported);
     control=new Material(sh);
     // Scene creation occurred BEFORE loading any original or transient draw asset.
     r.checkpoint="render_scene_setup";
     Need(mesh!=null&&mat!=null&&mat.shader!=null&&control!=null&&clones.Count==4&&textures.Count==4&&r.factor_samples.Count==4
          &&clones.All(x=>x!=null&&x.shader==mat.shader)&&textures.All(x=>x!=null));
     QualitySettings.pixelLightCount=1;RenderSettings.fog=false;
     LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     r.checkpoint="render_mesh_camera";
     var go=new GameObject("GT native consumer mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;var rend=go.AddComponent<MeshRenderer>();
     rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;rend.lightmapIndex=-1;
     var cam=new GameObject("GT native consumer camera").AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     float radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsInfinity(radius)&&!float.IsNaN(radius));
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     r.checkpoint="render_light";
     var sun=new GameObject("GT native consumer light").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;
     sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=1<<30;sun.shadows=LightShadows.None;
     sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
     for(int v=0;v<views.Length;v++){
       r.checkpoint="render_view_setup";
       cam.transform.position=views[v].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
       Color[] backgrounds={new Color(.173f,.217f,.389f,.67f),new Color(.761f,.109f,.293f,.29f)};
       for(int b=0;b<backgrounds.Length;b++){
         cam.backgroundColor=backgrounds[b];
         string p=Path.Combine(priv,"view-"+v+"-bg-"+b+"-");
         ConsumerRecordCapture(r,cam,rend,null,rt,p+"clear.f32",false,"capture_clear");
         ConsumerRecordCapture(r,cam,rend,control,rt,p+"control.f32",true,"capture_control");
         ConsumerRecordCapture(r,cam,rend,mat,rt,p+"source.f32",true,"capture_source");
         for(int j=0;j<4;j++)ConsumerRecordCapture(r,cam,rend,clones[j],rt,p+"factor-"+j+".f32",true,"capture_factor");
         ConsumerRecordCapture(r,cam,rend,mat,rt,p+"repeat.f32",true,"capture_repeat");
       }
       r.checkpoint="render_forward_path";Need(cam.actualRenderingPath==RenderingPath.Forward);r.forward_views++;
     }
     r.checkpoint="render_final_identity";
     Need(mat!=null&&mat.shader!=null&&clones.All(x=>x!=null));
     r.keywords_unchanged=ConsumerKeys(mat)==keys&&clones.All(x=>ConsumerKeys(x)==keys);
     r.material_unchanged=Sha(File.ReadAllBytes(mp))==mh&&Sha(File.ReadAllBytes(mp+".meta"))==meta;
     r.shader_errors=ShaderUtil.GetShaderMessages(mat.shader).Count(x=>x.severity.ToString()=="Error");
     Need(r.keywords_unchanged&&r.material_unchanged&&r.shader_errors==0&&r.captures==spec.capture_count);
   }finally{
     LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;RenderSettings.fog=oldFog;
     QualitySettings.pixelLightCount=oldLights;
     foreach(var x in clones)if(x!=null)UnityEngine.Object.DestroyImmediate(x);
     foreach(var x in textures)if(x!=null)UnityEngine.Object.DestroyImmediate(x);
     if(control!=null)UnityEngine.Object.DestroyImmediate(control);
     if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
   }
 }
 public static void RunConsumer(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   var r=new CohortReceipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,color_space=QualitySettings.activeColorSpace.ToString()};
   var c=new ConsumerReceipt{run_id=run};
   try{
     c.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.supportsComputeShaders);
     c.phase="guard";Need(!String.IsNullOrEmpty(priv)&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);r.private_guard=true;
     var cfg=JsonUtility.FromJson<CohortInput>(File.ReadAllText(Path.Combine(priv,"input.json")));
     var spec=JsonUtility.FromJson<ConsumerInput>(File.ReadAllText(Path.Combine(priv,"consumer.json")));
     Need(cfg!=null&&spec!=null&&cfg.run_id==run&&spec.run_id==run&&spec.distinct_source_geometry_exact
          &&spec.texture2d_count>=2&&spec.texture2d_count<=6&&cfg.items.Length==spec.texture2d_count&&cfg.materials.Length==1
          &&spec.array_count==0&&spec.factor_slot==0&&(spec.factor_format==10||spec.factor_format==12)&&spec.capture_count==48);
     c.phase="scene_lifecycle";ConsumerLifecycle(c);Need(c.scene_before_source_load);
     c.checkpoint="none";
     var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");var ac=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipArrayRead.compute");
     Need(compute!=null&&ac!=null);string root=Directory.GetParent(Application.dataPath).FullName;
     c.phase="selected_dependencies";
     foreach(var item in cfg.items){var t=new CohortTextureReceipt{label=item.label};r.textures.Add(t);InstallCohortTexture(item,priv,root,compute,t);}
     // Distinct non-array cohort: do not install/replay the prior shared array.
     c.phase="stage_original_consumer";StageBlob(spec.candidate,root,priv);StageBlob(spec.mesh,root,priv);
     StageBlob(cfg.materials[0],root,priv);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(spec.candidate.asset_path);
     c.shader_identity=ConsumerId(sh,spec.candidate);Need(c.shader_identity);c.shader_supported=sh.isSupported;
     c.shader_passes=sh.passCount;c.shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
     Need(c.shader_supported&&c.shader_passes==4&&c.shader_errors==0);
     c.phase="mesh_identity";var mesh=AssetDatabase.LoadAllAssetsAtPath(spec.mesh.asset_path).OfType<Mesh>().Single(x=>ConsumerId(x,spec.mesh));
     c.mesh_identity=ConsumerId(mesh,spec.mesh);
     Need(c.mesh_identity&&mesh.vertexCount==spec.vertex_count&&mesh.subMeshCount==1&&mesh.vertexBufferCount==1
          &&mesh.GetVertexBufferStride(0)==spec.mesh_stride&&(int)mesh.indexFormat==spec.index_format);
     using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
       var d=data[0];byte[] v=d.GetVertexData<byte>(0).ToArray();byte[] idx;
       if(mesh.indexFormat==IndexFormat.UInt16){var a=d.GetIndexData<ushort>().ToArray();idx=new byte[a.Length*2];Buffer.BlockCopy(a,0,idx,0,idx.Length);}
       else{var a=d.GetIndexData<uint>().ToArray();idx=new byte[a.Length*4];Buffer.BlockCopy(a,0,idx,0,idx.Length);}
       c.mesh_bytes_exact=v.Length==spec.vertex_bytes&&Sha(v)==spec.vertex_sha&&idx.Length==spec.index_bytes&&Sha(idx)==spec.index_sha;
     }Need(c.mesh_bytes_exact);
     c.phase="material_identity";var m=cfg.materials[0];var receipt=new CohortMatReceipt{label=m.label};r.materials.Add(receipt);
     ObserveCohortMaterial(m,root,receipt);var mat=AssetDatabase.LoadAssetAtPath<Material>(m.asset_path);
     c.material_identity=ConsumerId(mat,m)&&mat.shader==sh;Need(c.material_identity);
     c.phase="render";ConsumerDraw(cfg,spec,c,mesh,mat,priv,root);
     r.status="OBSERVED";r.phase="complete";c.phase="complete";c.checkpoint="complete";code=0;
   }catch(Exception e){c.failure_category=e.GetType().Name;}
   try{
     File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");
     File.WriteAllText(Path.Combine(priv,"consumer-receipt.json"),JsonUtility.ToJson(c,true)+"\n");
   }catch{code=2;}EditorApplication.Exit(code);
 }
}
#endif
