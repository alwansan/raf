// Source-free diagnostic player. Private fixed-route bundle supplied only
// after build. Original mesh and material asset identities checked at load.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class Tex {public string raw_sha256;public int width,height,mips,format,raw_bytes;}
 [Serializable] class Slot {public string name;public int texture;public int[] uv_bits;}
 [Serializable] class Mat {public int ordinal;public string[] keywords;public Slot[] slots;}
 [Serializable] class Input {public string run_id,bundle_sha256,integrated_sha256,vertex_sha256,index_sha256;public bool direct_source_raster,transport_control,mesh_probe;public Tex[] items;public Mat[] materials;}
 [Serializable] class Frame {public string label,sha256;public int bytes;}
 [Serializable] class View {public int view;public List<Frame> frames=new List<Frame>();}
 [Serializable] class Row {public int ordinal;public bool exact_mesh_ranges,exact_materials,repeat_binding,integrated_binding,rollback_binding;public List<View> views=new List<View>();}
 [Serializable] class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,bundle_sha256,integrated_sha256,input_sha256,unity_version,backend,device_family,failure_category;
   public int integrated_pass_count,integrated_material_rows,guest_api,width=128,height=128,texture_rows_exact,material_rows_exact,uv_rows_exact;
   public bool android_player,linear,mesh_bytes_exact,ordered_prefab_exact,restored,targets_released;
   public List<Row> rows=new List<Row>();
 }
 const int Size=128,Layer=30;
 static readonly Vector3[] Directions={new Vector3(1,1,-2),new Vector3(-2,1,1)};
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 fixed forward runtime gate");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Bits(float f){return BitConverter.ToInt32(BitConverter.GetBytes(f),0);}
 static void Atomic(string p,string s){Need(!File.Exists(p)&&!File.Exists(p+".tmp"));File.WriteAllText(p+".tmp",s);File.Move(p+".tmp",p);}
 static void Mark(string x){Debug.Log("WM01_PHASE:"+x);}
 static bool MeshBytes(Mesh m,Input q){
   using(var data=Mesh.AcquireReadOnlyMeshData(m)){
     var d=data[0];var ix=d.GetIndexData<ushort>().ToArray();var raw=new byte[ix.Length*2];Buffer.BlockCopy(ix,0,raw,0,raw.Length);return BitConverter.IsLittleEndian&&Hash(d.GetVertexData<byte>(0).ToArray())==q.vertex_sha256&&Hash(raw)==q.index_sha256;
   }
 }
 static bool Binding(MeshFilter f,MeshRenderer r,Mesh m,Material[] mats){return f.sharedMesh==m&&r.sharedMaterials.SequenceEqual(mats)&&mats.All(x=>x!=null&&x.shader!=null&&x.shader.isSupported);}
 static bool V4(Vector4 a,Vector4 b){return Bits(a.x)==Bits(b.x)&&Bits(a.y)==Bits(b.y)&&Bits(a.z)==Bits(b.z)&&Bits(a.w)==Bits(b.w);}
 static bool V2(Vector2 a,Vector2 b){return Bits(a.x)==Bits(b.x)&&Bits(a.y)==Bits(b.y);}
 static bool Equivalent(Material a,Material b,Shader target){
   if(a==null||b==null||b.shader!=target||!target.isSupported||a.shader.GetPropertyCount()!=target.GetPropertyCount()||a.renderQueue!=b.renderQueue||a.enableInstancing!=b.enableInstancing||a.doubleSidedGI!=b.doubleSidedGI||a.globalIlluminationFlags!=b.globalIlluminationFlags||!a.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal).SequenceEqual(b.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal)))return false;
   for(int i=0;i<a.shader.GetPropertyCount();i++){
     string n=a.shader.GetPropertyName(i);int j=target.FindPropertyIndex(n);if(j<0||a.shader.GetPropertyType(i)!=target.GetPropertyType(j)||!a.HasProperty(n)||!b.HasProperty(n))return false;
     switch(a.shader.GetPropertyType(i)){
       case ShaderPropertyType.Color:if(!V4(a.GetColor(n),b.GetColor(n)))return false;break;
       case ShaderPropertyType.Vector:if(!V4(a.GetVector(n),b.GetVector(n)))return false;break;
       case ShaderPropertyType.Float:case ShaderPropertyType.Range:if(Bits(a.GetFloat(n))!=Bits(b.GetFloat(n)))return false;break;
       case ShaderPropertyType.Texture:if(a.GetTexture(n)!=b.GetTexture(n)||!V2(a.GetTextureScale(n),b.GetTextureScale(n))||!V2(a.GetTextureOffset(n),b.GetTextureOffset(n)))return false;break;
       default:return false;
     }
   }
   return true;
 }
 static bool AlternateBinding(MeshFilter f,MeshRenderer r,Mesh mesh,Material[] a,Material[] b,Shader integrated){
   return Binding(f,r,mesh,b)&&b[0]==a[0]&&b[1]!=a[1]&&b[2]!=a[2]&&Equivalent(a[1],b[1],integrated)&&Equivalent(a[2],b[2],integrated);
 }
 static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){
   cam.Render();var before=RenderTexture.active;
   try{
     RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,Size,Size),0,0,false);cpu.Apply(false,false);
     var c=cpu.GetPixels32();Need(c.Length==Size*Size);var raw=new byte[c.Length*4];
     for(int i=0;i<c.Length;i++){raw[i*4]=c[i].r;raw[i*4+1]=c[i].g;raw[i*4+2]=c[i].b;raw[i*4+3]=c[i].a;}
     file.Write(raw,0,raw.Length);return new Frame{label=label,bytes=raw.Length,sha256=Hash(raw)};
   }finally{RenderTexture.active=before;}
 }
 static void Observe(string root,Input q,Receipt r,AssetBundle pack,AssetBundle integratedPack){
   r.phase="native_texture";Need(q.items.Length==10&&q.materials.Length==3);
   var tex=new Texture2D[10];
   for(int i=0;i<10;i++){
     var t=pack.LoadAsset<Texture2D>("wm01_multi_native"+i);var x=q.items[i];
     Need(t!=null&&t.isReadable&&t.width==x.width&&t.height==x.height&&t.mipmapCount==x.mips&&(int)t.format==x.format);
     var raw=t.GetRawTextureData();Need(raw.Length==x.raw_bytes&&Hash(raw)==x.raw_sha256);tex[i]=t;r.texture_rows_exact++;
   }
   Need(tex.Distinct().Count()==10);
   r.phase="materials";var mats=new Material[3];var shaders=new Shader[3];
   for(int i=0;i<3;i++){
     var x=q.materials[i];var m=pack.LoadAsset<Material>("wm01_multi_material"+i);var sh=pack.LoadAsset<Shader>("wm01_layout"+i);
     Need(x.ordinal==i&&m!=null&&sh!=null&&m.shader==sh&&sh.isSupported&&sh.passCount==1&&sh.GetPropertyCount()==(i==0?16:27)&&m.shaderKeywords.OrderBy(k=>k,StringComparer.Ordinal).SequenceEqual(x.keywords)&&x.slots.Length==9);
     foreach(var s in x.slots){
       Need(m.HasProperty(s.name)&&s.texture>=-1&&s.texture<10&&s.uv_bits.Length==4);
       var t=m.GetTexture(s.name);Need(t==(s.texture<0?null:tex[s.texture]));
       var a=m.GetTextureScale(s.name);var b=m.GetTextureOffset(s.name);
       Need(new[]{Bits(a.x),Bits(a.y),Bits(b.x),Bits(b.y)}.SequenceEqual(s.uv_bits));r.uv_rows_exact++;
     }
     mats[i]=m;shaders[i]=sh;r.material_rows_exact++;
   }
   Need(mats.Distinct().Count()==3&&shaders.Distinct().Count()==3);
   var integrated=integratedPack.LoadAsset<Shader>("wm01_integrated_shader");Need(integrated!=null&&integrated.isSupported&&integrated.GetPropertyCount()==27&&(integrated.passCount==4||integrated.passCount==3));r.integrated_pass_count=integrated.passCount;
   var alt=new Material[]{mats[0],null,null};
   r.phase="mesh_readback";var mesh=pack.LoadAsset<Mesh>("wm01_multi_geometry");var prefab=pack.LoadAsset<GameObject>("wm01_multi_prefab");
   Need(mesh!=null&&mesh.isReadable&&mesh.vertexCount==26310&&mesh.vertexBufferCount==1&&mesh.GetVertexBufferStride(0)==32&&mesh.indexFormat==IndexFormat.UInt16&&mesh.subMeshCount==3&&prefab!=null&&!prefab.activeSelf);
   Need(mesh.GetIndexCount(0)==6234&&mesh.GetIndexCount(1)==96480&&mesh.GetIndexCount(2)==4032);
   r.mesh_bytes_exact=MeshBytes(mesh,q);Need(r.mesh_bytes_exact);
   var pf=prefab.GetComponent<MeshFilter>();var pr=prefab.GetComponent<MeshRenderer>();r.ordered_prefab_exact=pf!=null&&pr!=null&&Binding(pf,pr,mesh,mats);Need(r.ordered_prefab_exact);
   Need(!FindObjectsOfType<Renderer>().Any(x=>x.gameObject.layer==Layer)&&!FindObjectsOfType<Light>().Any(x=>x.enabled&&(x.cullingMask&(1<<Layer))!=0));
   var oldSun=RenderSettings.sun;var oldFog=RenderSettings.fog;var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;var oldReflection=RenderSettings.reflectionIntensity;var oldLights=QualitySettings.pixelLightCount;
   var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;
   GameObject go=null,camObj=null,sunObj=null;RenderTexture target=null;Texture2D cpu=null;Camera cam=null;MeshRenderer rr=null;MeshFilter ff=null;var clones=new List<Mesh>();
   string path=Path.Combine(root,"direct-raster-captures.rgba"),tmp=path+".tmp";
   try{
     r.phase="capture_setup";
     for(int i=1;i<3;i++){
       var src=mats[i];var alternate=new Material(src);alt[i]=alternate;alternate.shader=integrated;
       alternate.shaderKeywords=src.shaderKeywords;alternate.renderQueue=src.renderQueue;alternate.enableInstancing=src.enableInstancing;alternate.doubleSidedGI=src.doubleSidedGI;alternate.globalIlluminationFlags=src.globalIlluminationFlags;
       Need(Equivalent(src,alternate,integrated));r.integrated_material_rows++;
     }
     QualitySettings.pixelLightCount=1;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
     sunObj=new GameObject("WM01 diagnostic sun");var sun=sunObj.AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=2;sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=1<<Layer;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
     go=Instantiate(prefab);go.layer=Layer;ff=go.GetComponent<MeshFilter>();rr=go.GetComponent<MeshRenderer>();rr.enabled=false;rr.shadowCastingMode=ShadowCastingMode.Off;rr.receiveShadows=false;rr.lightProbeUsage=LightProbeUsage.Off;rr.reflectionProbeUsage=ReflectionProbeUsage.Off;go.SetActive(true);
     Need(Binding(ff,rr,mesh,mats));var b=rr.bounds;float rad=b.extents.magnitude;Need(!Single.IsNaN(rad)&&!Single.IsInfinity(rad)&&rad>.001f&&rad<1e5f);
     camObj=new GameObject("WM01 diagnostic camera");cam=camObj.AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.aspect=1;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<Layer;cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;cam.orthographicSize=rad*1.25f;cam.nearClipPlane=Mathf.Max(.001f,rad*.01f);cam.farClipPlane=rad*10+1;
     target=new RenderTexture(Size,Size,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};Need(target.Create()&&target.IsCreated());cam.targetTexture=target;cpu=new Texture2D(Size,Size,TextureFormat.RGBA32,false,true);
     r.phase="capture";Need(!File.Exists(path)&&!File.Exists(tmp));
     using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
       for(int i=0;i<4;i++){
         Mesh m=mesh;Material[] ms=mats;var row=new Row{ordinal=i};r.rows.Add(row);
         if(i<3){
           // Copy the complete vertex/index buffer. Keep the chosen original
           // index range in slot zero; do not reindex or repack.
           m=Instantiate(mesh);clones.Add(m);var sub=mesh.GetSubMesh(i);
           // SetSubMesh first, then change count. Unity may truncate the index
           // buffer when reducing subMeshCount; avoid reduction entirely.
           for(int j=0;j<3;j++)m.SetSubMesh(j,j==i?sub:new SubMeshDescriptor(0,0,MeshTopology.Triangles){bounds=sub.bounds},MeshUpdateFlags.DontRecalculateBounds|MeshUpdateFlags.DontValidateIndices);
           ms=mats;
           row.exact_mesh_ranges=MeshBytes(m,q)&&m.GetSubMesh(i).indexStart==sub.indexStart&&m.GetSubMesh(i).indexCount==sub.indexCount&&m.GetSubMesh(i).baseVertex==sub.baseVertex&&Enumerable.Range(0,3).Where(j=>j!=i).All(j=>m.GetIndexCount(j)==0);
         }else row.exact_mesh_ranges=MeshBytes(m,q)&&Enumerable.Range(0,3).All(j=>m.GetSubMesh(j).indexCount==mesh.GetSubMesh(j).indexCount);
         ff.sharedMesh=m;rr.sharedMaterials=ms;row.exact_materials=Binding(ff,rr,m,ms);Need(row.exact_mesh_ranges&&row.exact_materials&&!rr.enabled);row.repeat_binding=true;
         for(int v=0;v<2;v++){
           var view=new View{view=v};row.views.Add(view);cam.transform.position=b.center+Directions[v].normalized*(rad*3+1);cam.transform.LookAt(b.center,Vector3.up);
           view.frames.Add(Capture(cam,target,cpu,stream,"empty0"));rr.enabled=true;
           view.frames.Add(Capture(cam,target,cpu,stream,"A"));view.frames.Add(Capture(cam,target,cpu,stream,"A_repeat"));
           row.repeat_binding&=Binding(ff,rr,m,ms)&&cam.actualRenderingPath==RenderingPath.Forward;
           rr.sharedMaterials=alt;Need(AlternateBinding(ff,rr,m,mats,alt,integrated));
           view.frames.Add(Capture(cam,target,cpu,stream,"B"));view.frames.Add(Capture(cam,target,cpu,stream,"B_repeat"));
           row.integrated_binding=AlternateBinding(ff,rr,m,mats,alt,integrated)&&cam.actualRenderingPath==RenderingPath.Forward&&(v==0||row.integrated_binding);
           rr.sharedMaterials=ms;Need(Binding(ff,rr,m,ms));view.frames.Add(Capture(cam,target,cpu,stream,"A_rollback"));
           row.rollback_binding=Binding(ff,rr,m,ms)&&(v==0||row.rollback_binding);
           rr.enabled=false;view.frames.Add(Capture(cam,target,cpu,stream,"empty1"));row.repeat_binding&=Binding(ff,rr,m,ms);
         }
         Need(row.repeat_binding&&row.integrated_binding&&row.rollback_binding);
       }
       Need(stream.Length==56L*Size*Size*4);stream.Flush();
     }
     File.Move(tmp,path);
     ff.sharedMesh=mesh;rr.sharedMaterials=mats;Need(!rr.enabled&&Binding(ff,rr,mesh,mats)&&MeshBytes(mesh,q));
   }finally{
     if(rr!=null){rr.enabled=false;rr.sharedMaterials=new Material[0];}
     if(ff!=null)ff.sharedMesh=null;if(cam!=null)cam.targetTexture=null;
     if(target!=null){target.Release();Destroy(target);}if(cpu!=null)Destroy(cpu);
     if(go!=null){go.SetActive(false);Destroy(go);}if(camObj!=null)Destroy(camObj);if(sunObj!=null){sunObj.SetActive(false);Destroy(sunObj);}
     foreach(var m in clones)Destroy(m);for(int i=1;i<3;i++)if(alt[i]!=null)Destroy(alt[i]);r.targets_released=true;
     RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;QualitySettings.pixelLightCount=oldLights;LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
     r.restored=RenderSettings.sun==oldSun&&RenderSettings.fog==oldFog&&RenderSettings.ambientMode==oldAmbient&&RenderSettings.ambientLight==oldColor&&RenderSettings.reflectionIntensity==oldReflection&&QualitySettings.pixelLightCount==oldLights&&LightmapSettings.lightmapsMode==oldMode&&LightmapSettings.lightmaps.SequenceEqual(oldMaps);
     if(File.Exists(tmp))File.Delete(tmp);
   }
   Need(r.restored&&r.targets_released&&r.rows.Count==4&&File.Exists(path));
 }
 IEnumerator Start(){
   Mark("start_enter");Application.runInBackground=true;yield return null;Mark("first_frame");
   string root=null;bool ready=false;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-private");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);Atomic(Path.Combine(root,"ready"),"WM01_READY_V1");ready=true;Mark("ready_written");
   }catch(Exception){Mark("ready_write_failed");}
   if(!ready){Application.Quit(2);yield break;}
   float deadline=Time.realtimeSinceStartup+300;string input=Path.Combine(root,"input.json");
   while(!File.Exists(input)&&Time.realtimeSinceStartup<deadline)yield return null;
   if(!File.Exists(input)){Application.Quit(2);yield break;}Mark("input_seen");
   var r=new Receipt{unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString(),android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear};
   AssetBundle pack=null,integratedPack=null;
   try{
     r.phase="environment";using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     string name=SystemInfo.graphicsDeviceName??"";r.device_family=name.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||name.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&r.guest_api==30);
     r.phase="input";Need(new FileInfo(input).Length>0&&new FileInfo(input).Length<=1024*1024);var raw=File.ReadAllBytes(input);r.input_sha256=Hash(raw);var q=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(raw));Need(q!=null&&q.direct_source_raster&&!q.transport_control&&!q.mesh_probe&&!String.IsNullOrEmpty(q.run_id));r.run_id=q.run_id;
     var p=Path.Combine(root,"bundle");Need(new FileInfo(p).Length>0&&new FileInfo(p).Length<=128*1024*1024);r.bundle_sha256=Hash(File.ReadAllBytes(p));Need(r.bundle_sha256==q.bundle_sha256);
     var ip=Path.Combine(root,"integrated-bundle");Need(new FileInfo(ip).Length>0&&new FileInfo(ip).Length<=128*1024*1024);r.integrated_sha256=Hash(File.ReadAllBytes(ip));Need(r.integrated_sha256==q.integrated_sha256);
     r.phase="bundle_load";pack=AssetBundle.LoadFromFile(p);integratedPack=AssetBundle.LoadFromFile(ip);Need(pack!=null&&integratedPack!=null);Observe(root,q,r,pack,integratedPack);r.status="OBSERVED";r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   try{Atomic(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));Mark("runtime_direct_raster_receipt");}catch(Exception){Mark("receipt_write_failed");}
   deadline=Time.realtimeSinceStartup+60;
   while(!File.Exists(Path.Combine(root,"authored-pull-ack"))&&Time.realtimeSinceStartup<deadline)yield return null;
   if(pack!=null)pack.Unload(true);if(integratedPack!=null)integratedPack.Unload(true);Application.Quit(r.status=="OBSERVED"?0:2);
 }
}
