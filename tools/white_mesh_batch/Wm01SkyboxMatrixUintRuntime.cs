// Private Android source-derived skybox diagnostic. No original game scene.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class BundleInput {public string run_id,bundle_sha256;public int bundle_bytes;}
 [Serializable] class UniformItem {public string property;public int dimension;}
 [Serializable] class UniformPacket {public string run_id;public UniformItem[] items;public int[] vertex,fragment;}
 [Serializable] class UniformRow {public string stage,label;public string[] samples;public bool api_readback_exact;}
 [Serializable] class Row {
   public string label;public int default_mode;public bool settings_exact,environment_update_requested,environment_update_exception;
   public string[] sky_base64,probe_base64;public bool sky_repeat_exact,probe_repeat_exact;
 }
 [Serializable] class MatrixInput {public string run_id;public string[] matrices,integers;}
 [Serializable] class MatrixRow {public string label,stage;public string[] samples;public bool api_readback_exact;}
 [Serializable] class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category,bundle_sha256;
   public int guest_api,source_property_count;public bool android_player,linear,graphics_multi_threaded,float_target,authored_control_exact,no_local_probes,source_bundle_exact,source_material_shader_exact;
   public List<MatrixRow> matrix_rows=new List<MatrixRow>();public string matrix_packet_sha256;public bool matrix_uint_restore_exact;
   public List<Row> rows=new List<Row>();public List<UniformRow> uniform_rows=new List<UniformRow>();public string uniform_packet_sha256;public int uniform_items;public bool uniform_restore_exact;
 }
 const int Width=18,Side=16;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 source skybox");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static Cubemap Cube(){
   var c=new Cubemap(4,TextureFormat.RGBAHalf,3);c.filterMode=FilterMode.Point;c.anisoLevel=0;c.mipMapBias=0;
   Need(c.graphicsFormat==GraphicsFormat.R16G16B16A16_SFloat&&c.mipmapCount==3);
   for(int f=0;f<6;f++)for(int m=0;m<3;m++){
     int w=Math.Max(1,4>>m),j=f*3+m;var data=new ushort[w*w*4];
     for(int k=0;k<w*w;k++){data[4*k]=(ushort)(0x3c00+16*j);data[4*k+1]=0x3800;data[4*k+2]=0x4000;data[4*k+3]=0x3c00;}
     c.SetPixelData(data,m,(CubemapFace)f,0);
   }
   c.Apply(false,false);return c;
 }
 static RenderTexture Target(int w,int h,int depth){
   var rt=new RenderTexture(w,h,depth,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
   rt.filterMode=FilterMode.Point;Need(rt.Create()&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);return rt;
 }
 static byte[] Read(Camera cam,RenderTexture rt,Texture2D cpu,int w,int h,bool preclear){
   var prev=RenderTexture.active;
   try{
     if(preclear){RenderTexture.active=rt;GL.Clear(true,true,cam.backgroundColor);}
     cam.Render();RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,w,h),0,0,false);cpu.Apply(false,false);
     var raw=cpu.GetRawTextureData<byte>().ToArray();Need(raw.Length==w*h*16);return raw;
   }finally{RenderTexture.active=prev;}
 }
 static byte[] Probe(Camera cam,RenderTexture rt,Texture2D cpu,Material m,int field){m.SetInt("_Field",field);Need(m.GetInt("_Field")==field);return Read(cam,rt,cpu,Width,1,false);}
 static bool Control(byte[] raw){
   for(int i=0;i<Width;i++)if(BitConverter.ToSingle(raw,i*16)!=1f+i/64f||BitConverter.ToSingle(raw,i*16+4)!=.5f||BitConverter.ToSingle(raw,i*16+8)!=2f||BitConverter.ToSingle(raw,i*16+12)!=1f)return false;
   return true;
 }
 static float Part(int ordinal,int component,int arm){return (ordinal*8+component+1)/256f+(arm==1?1f:0f);}
 static Vector4 TestValue(int ordinal,int arm){return new Vector4(Part(ordinal,0,arm),Part(ordinal,1,arm),Part(ordinal,2,arm),Part(ordinal,3,arm));}
 static bool Bits(float a,float b){return BitConverter.ToInt32(BitConverter.GetBytes(a),0)==BitConverter.ToInt32(BitConverter.GetBytes(b),0);}
 static bool SameValue(Vector4 a,Vector4 b,int dim){for(int j=0;j<dim;j++)if(!Bits(a[j],b[j]))return false;return true;}
 static Vector4 ReadUniform(int id,int dim){return dim==1?new Vector4(Shader.GetGlobalFloat(id),0,0,0):Shader.GetGlobalVector(id);}
 static void WriteUniform(int id,int dim,Vector4 v){if(dim==1)Shader.SetGlobalFloat(id,v.x);else Shader.SetGlobalVector(id,v);}
 static bool CheckUniforms(int[] ids,UniformItem[] items,Vector4[] values){
   return Enumerable.Range(0,ids.Length).All(i=>SameValue(ReadUniform(ids[i],items[i].dimension),values[i],items[i].dimension==1?1:4));
 }
 static void UniformProbe(Receipt r,Camera cam,RenderTexture rt,Texture2D cpu,MeshRenderer mr,Material restore){
   var input=Resources.Load<TextAsset>("Wm01SkyboxUniformInput");Need(input!=null);
   var p=JsonUtility.FromJson<UniformPacket>(input.text);Need(p!=null&&p.run_id==r.run_id&&p.items!=null&&p.items.Length>=2&&p.items.Length<=41);
   Need(p.items[0].property=="_Wm01GpuProbeControl"&&p.items[0].dimension==4&&p.items.All(x=>x.dimension>=1&&x.dimension<=4));
   Need(p.vertex!=null&&p.fragment!=null&&p.vertex.Length>1&&p.fragment.Length>1&&p.vertex[0]==0&&p.fragment[0]==0);
   Need(p.vertex.Distinct().Count()==p.vertex.Length&&p.fragment.Distinct().Count()==p.fragment.Length&&p.vertex.Concat(p.fragment).Distinct().OrderBy(i=>i).SequenceEqual(Enumerable.Range(0,p.items.Length)));
   var ids=p.items.Select(x=>Shader.PropertyToID(x.property)).ToArray();Need(ids.Distinct().Count()==ids.Length&&!ids.Contains(Shader.PropertyToID("_Wm01UniformLane")));
   var before=Enumerable.Range(0,ids.Length).Select(i=>ReadUniform(ids[i],p.items[i].dimension)).ToArray();
   r.uniform_packet_sha256=Hash(input.bytes);r.uniform_items=ids.Length;
   Material vm=null,fm=null;
   try{
     var vs=Resources.Load<Shader>("Wm01UniformVertex");var fs=Resources.Load<Shader>("Wm01UniformFragment");
     Need(vs!=null&&fs!=null&&vs.isSupported&&fs.isSupported&&vs.GetPropertyCount()==1&&fs.GetPropertyCount()==1);
     vm=new Material(vs);fm=new Material(fs);
     for(int arm=0;arm<3;arm++){
       var values=Enumerable.Range(0,ids.Length).Select(i=>TestValue(i,arm)).ToArray();
       for(int i=0;i<ids.Length;i++)WriteUniform(ids[i],p.items[i].dimension,values[i]);
       Need(CheckUniforms(ids,p.items,values));
       for(int stage=0;stage<2;stage++){
         var lanes=stage==0?p.vertex:p.fragment;var m=stage==0?vm:fm;mr.sharedMaterial=m;
         var row=new UniformRow{stage=stage==0?"vertex":"fragment",label=arm==0?"a":arm==1?"b":"a_rollback",samples=new string[lanes.Length*2]};
         for(int lane=0;lane<lanes.Length;lane++){
           m.SetInt("_Wm01UniformLane",lane);Need(m.GetInt("_Wm01UniformLane")==lane);
           for(int j=0;j<2;j++)row.samples[lane*2+j]=Convert.ToBase64String(Read(cam,rt,cpu,Width,1,true));
         }
         row.api_readback_exact=CheckUniforms(ids,p.items,values);Need(row.api_readback_exact);r.uniform_rows.Add(row);
       }
     }
   }finally{
     mr.sharedMaterial=restore;
     for(int i=0;i<ids.Length;i++)WriteUniform(ids[i],p.items[i].dimension,before[i]);
     r.uniform_restore_exact=CheckUniforms(ids,p.items,before);
     if(vm!=null)Destroy(vm);if(fm!=null)Destroy(fm);
   }
   Need(r.uniform_restore_exact&&r.uniform_rows.Count==6);
 }
 static Matrix4x4 MatrixValue(int ordinal,int arm){
   var m=new Matrix4x4();
   for(int i=0;i<4;i++)for(int j=0;j<4;j++)m[i,j]=(ordinal+1)*32+i*5+j+1+(arm==1?256:0);
   return m;
 }
 static int IntegerValue(int ordinal,int arm){
   return unchecked((int)((arm==1?0x81230000u:0x45670000u)+(uint)(ordinal*101+19)));
 }
 static bool SameMatrix(Matrix4x4 a,Matrix4x4 b){
   for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(!Bits(a[i,j],b[i,j]))return false;return true;
 }
 static bool MatrixCheck(int[] mi,int[] ui,Matrix4x4[] mv,int[] uv){
   return Enumerable.Range(0,mi.Length).All(i=>SameMatrix(Shader.GetGlobalMatrix(mi[i]),mv[i]))
       &&Enumerable.Range(0,ui.Length).All(i=>Shader.GetGlobalInteger(ui[i])==uv[i]);
 }
 static void MatrixUintProbe(Receipt r,Camera cam,RenderTexture rt,Texture2D cpu,MeshRenderer mr,Material restore){
   var input=Resources.Load<TextAsset>("Wm01MatrixUintInput");Need(input!=null);
   var p=JsonUtility.FromJson<MatrixInput>(input.text);Need(p!=null&&p.run_id==r.run_id
      &&p.matrices!=null&&p.matrices.Length==7&&p.integers!=null&&p.integers.Length==2
      &&p.matrices[0]=="_Wm01MatrixControl"&&p.integers[0]=="_Wm01UintControl");
   var mi=p.matrices.Select(x=>Shader.PropertyToID(x)).ToArray();var ui=p.integers.Select(x=>Shader.PropertyToID(x)).ToArray();
   Need(mi.Concat(ui).Distinct().Count()==mi.Length+ui.Length&&!mi.Concat(ui).Contains(Shader.PropertyToID("_Wm01MatrixLane")));
   var bm=mi.Select(x=>Shader.GetGlobalMatrix(x)).ToArray();var bu=ui.Select(x=>Shader.GetGlobalInteger(x)).ToArray();
   r.matrix_packet_sha256=Hash(input.bytes);Material vm=null,fm=null;
   try{
     var vs=Resources.Load<Shader>("Wm01MatrixVertex");var fs=Resources.Load<Shader>("Wm01UintFragment");
     Need(vs!=null&&fs!=null&&vs.isSupported&&fs.isSupported&&vs.GetPropertyCount()==1&&fs.GetPropertyCount()==1);
     vm=new Material(vs);fm=new Material(fs);
     for(int arm=0;arm<3;arm++){
       var mv=Enumerable.Range(0,mi.Length).Select(i=>MatrixValue(i,arm)).ToArray();
       var uv=Enumerable.Range(0,ui.Length).Select(i=>IntegerValue(i,arm)).ToArray();
       for(int i=0;i<mi.Length;i++)Shader.SetGlobalMatrix(mi[i],mv[i]);
       for(int i=0;i<ui.Length;i++)Shader.SetGlobalInteger(ui[i],uv[i]);
       Need(MatrixCheck(mi,ui,mv,uv));
       for(int stage=0;stage<2;stage++){
         var mat=stage==0?vm:fm;mr.sharedMaterial=mat;int n=stage==0?mi.Length*6:ui.Length;
         var row=new MatrixRow{label=arm==0?"a":arm==1?"b":"a_rollback",stage=stage==0?"vertex":"fragment",samples=new string[n*2]};
         for(int lane=0;lane<n;lane++){
           mat.SetInt("_Wm01MatrixLane",lane);Need(mat.GetInt("_Wm01MatrixLane")==lane);
           for(int repeat=0;repeat<2;repeat++)row.samples[lane*2+repeat]=Convert.ToBase64String(Read(cam,rt,cpu,Width,1,true));
         }
         row.api_readback_exact=MatrixCheck(mi,ui,mv,uv);Need(row.api_readback_exact);r.matrix_rows.Add(row);
       }
     }
   }finally{
     mr.sharedMaterial=restore;
     for(int i=0;i<mi.Length;i++)Shader.SetGlobalMatrix(mi[i],bm[i]);
     for(int i=0;i<ui.Length;i++)Shader.SetGlobalInteger(ui[i],bu[i]);
     r.matrix_uint_restore_exact=MatrixCheck(mi,ui,bm,bu);
     if(vm!=null)Destroy(vm);if(fm!=null)Destroy(fm);
   }
   Need(r.matrix_uint_restore_exact&&r.matrix_rows.Count==6);
 }
 static readonly Vector3[] Dirs={Vector3.right,Vector3.left,Vector3.up,Vector3.down,Vector3.forward,Vector3.back};
 static readonly Color[] Clears={new Color(1,0,1,1),new Color(0,1,0,1)};
 static readonly string[] Labels={"clear","custom","authored_a","authored_b","source","authored_a_rollback"};
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;AssetBundle bundle=null;Material source=null,authored=null,probe=null;Cubemap cube=null;Mesh mesh=null;
   GameObject obj=null,skyObj=null,probeObj=null;Camera sky=null,cam=null;RenderTexture skyRT=null,probeRT=null;Texture2D skyCpu=null,probeCpu=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
   bool setup=false;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var boot=Resources.Load<TextAsset>("Wm01BootInput");Need(boot!=null);var b=JsonUtility.FromJson<BootInput>(boot.text);
     Need(b!=null&&!String.IsNullOrEmpty(b.run_id)&&b.expected_backend=="Vulkan");r.run_id=b.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&!r.graphics_multi_threaded);
     r.phase="source_bundle";
     var packet=Resources.Load<TextAsset>("Wm01SkyboxInput");var bytes=Resources.Load<TextAsset>("Wm01SourceSkyboxBundle");Need(packet!=null&&bytes!=null);
     var q=JsonUtility.FromJson<BundleInput>(packet.text);var raw=bytes.bytes;
     Need(q!=null&&q.run_id==r.run_id&&raw.Length==q.bundle_bytes&&raw.Length>0&&raw.Length<=16*1024*1024&&Hash(raw)==q.bundle_sha256);
     r.bundle_sha256=q.bundle_sha256;r.source_bundle_exact=true;
     bundle=AssetBundle.LoadFromMemory(raw);Need(bundle!=null);
     var shader=bundle.LoadAsset<Shader>("wm01_skybox_shader");source=bundle.LoadAsset<Material>("wm01_skybox_material");
     Need(shader!=null&&source!=null&&source.shader==shader&&shader.isSupported&&shader.name=="Hidden/WM01/SourceSkyboxCandidate/raw_default");
     r.source_property_count=shader.GetPropertyCount();Need(r.source_property_count==0&&source.shaderKeywords.Length==0);r.source_material_shader_exact=true;
     r.phase="setup";Need(SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAHalf));
     foreach(var c in FindObjectsOfType<Camera>())c.enabled=false;
     r.no_local_probes=FindObjectsOfType<ReflectionProbe>().Length==0;Need(r.no_local_probes);
     var a=Resources.Load<Shader>("Wm01AuthoredSkybox");var ps=Resources.Load<Shader>("Wm01EngineReflectionProbe");Need(a!=null&&ps!=null&&a.isSupported&&ps.isSupported);
     authored=new Material(a);probe=new Material(ps);cube=Cube();
     skyObj=new GameObject("WM01 sky camera");sky=skyObj.AddComponent<Camera>();sky.enabled=false;sky.cullingMask=0;
     sky.fieldOfView=90;sky.aspect=1;sky.nearClipPlane=.1f;sky.farClipPlane=100;sky.renderingPath=RenderingPath.Forward;sky.allowHDR=true;sky.allowMSAA=false;
     skyRT=Target(Side,Side,24);sky.targetTexture=skyRT;skyCpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
     obj=new GameObject("WM01 reflection quad");obj.layer=30;var mr=obj.AddComponent<MeshRenderer>();var mf=obj.AddComponent<MeshFilter>();mesh=new Mesh();
     mesh.vertices=new[]{new Vector3(-9,-.5f,0),new Vector3(9,-.5f,0),new Vector3(9,.5f,0),new Vector3(-9,.5f,0)};
     mesh.uv=new[]{new Vector2(0,0),new Vector2(1,0),new Vector2(1,1),new Vector2(0,1)};mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
     mf.sharedMesh=mesh;mr.sharedMaterial=probe;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;mr.shadowCastingMode=ShadowCastingMode.Off;mr.receiveShadows=false;
     probeObj=new GameObject("WM01 reflection camera");cam=probeObj.AddComponent<Camera>();cam.enabled=false;cam.cullingMask=1<<30;cam.transform.position=new Vector3(0,0,-2);
     cam.orthographic=true;cam.orthographicSize=.5f;cam.aspect=18;cam.nearClipPlane=.1f;cam.farClipPlane=10;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(-1,-1,-1,1);cam.renderingPath=RenderingPath.Forward;cam.allowHDR=true;cam.allowMSAA=false;
     probeRT=Target(Width,1,0);cam.targetTexture=probeRT;probeCpu=new Texture2D(Width,1,TextureFormat.RGBAFloat,false,true);r.float_target=true;
     RenderSettings.sun=null;RenderSettings.fog=false;RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=Color.black;RenderSettings.reflectionIntensity=1;r.phase="uniform_probe";UniformProbe(r,cam,probeRT,probeCpu,mr,probe);MatrixUintProbe(r,cam,probeRT,probeCpu,mr,probe);setup=true;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   if(setup){
     for(int i=0;i<Labels.Length;i++){
       var row=new Row{label=Labels[i],sky_base64=new string[24],probe_base64=new string[14]};r.phase=row.label;bool configured=false;
       Material wanted=i<2?null:i==4?source:authored;var mode=i==1?DefaultReflectionMode.Custom:DefaultReflectionMode.Skybox;
       try{
         if(wanted==authored)authored.SetVector("_DiagnosticColor",i==3?new Vector4(.75f,.125f,.5f,1):new Vector4(.25f,.5f,.125f,1));
         RenderSettings.skybox=wanted;RenderSettings.defaultReflectionMode=mode;RenderSettings.customReflection=i==1?cube:null;
         sky.clearFlags=wanted==null?CameraClearFlags.SolidColor:CameraClearFlags.Skybox;row.default_mode=(int)mode;
         if(wanted!=null){row.environment_update_requested=true;try{DynamicGI.UpdateEnvironment();}catch(Exception){row.environment_update_exception=true;}}
         configured=true;
       }catch(Exception e){r.failure_category=e.GetType().Name;}
       if(!configured)break;
       for(int frame=0;frame<12;frame++)yield return null;
       try{
         row.sky_repeat_exact=true;row.probe_repeat_exact=true;
         for(int f=0;f<Dirs.Length;f++){
           sky.transform.rotation=Quaternion.LookRotation(Dirs[f],Math.Abs(Dirs[f].y)>.5f?Vector3.forward:Vector3.up);
           for(int j=0;j<2;j++){
             sky.backgroundColor=Clears[j];
             byte[] x=Read(sky,skyRT,skyCpu,Side,Side,true),y=Read(sky,skyRT,skyCpu,Side,Side,true);
             row.sky_base64[f*4+j*2]=Convert.ToBase64String(x);row.sky_base64[f*4+j*2+1]=Convert.ToBase64String(y);row.sky_repeat_exact&=x.SequenceEqual(y);
           }
         }
         int[] fields={0,1,2,3,4,5,12};
         for(int j=0;j<fields.Length;j++){
           var x=Probe(cam,probeRT,probeCpu,probe,fields[j]);var y=Probe(cam,probeRT,probeCpu,probe,fields[j]);
           row.probe_base64[j*2]=Convert.ToBase64String(x);row.probe_base64[j*2+1]=Convert.ToBase64String(y);row.probe_repeat_exact&=x.SequenceEqual(y);
           if(fields[j]==12)Need(Control(x)&&Control(y));
         }
         r.authored_control_exact=true;
         row.settings_exact=RenderSettings.skybox==wanted&&RenderSettings.defaultReflectionMode==mode&&RenderSettings.customReflection==(i==1?cube:null)&&RenderSettings.reflectionIntensity==1f&&sky.actualRenderingPath==RenderingPath.Forward&&cam.actualRenderingPath==RenderingPath.Forward&&FindObjectsOfType<ReflectionProbe>().Length==0;
         Need(row.settings_exact);r.rows.Add(row);
       }catch(Exception e){r.failure_category=e.GetType().Name;break;}
     }
     if(r.rows.Count==Labels.Length){r.status="OBSERVED";r.phase="complete";}
   }
   try{
     RenderSettings.skybox=null;RenderSettings.customReflection=null;RenderSettings.defaultReflectionMode=DefaultReflectionMode.Skybox;
     if(sky!=null)sky.targetTexture=null;if(cam!=null)cam.targetTexture=null;
     if(skyRT!=null){skyRT.Release();Destroy(skyRT);}if(probeRT!=null){probeRT.Release();Destroy(probeRT);}
     if(skyCpu!=null)Destroy(skyCpu);if(probeCpu!=null)Destroy(probeCpu);if(obj!=null)Destroy(obj);if(skyObj!=null)Destroy(skyObj);if(probeObj!=null)Destroy(probeObj);
     if(mesh!=null)Destroy(mesh);if(authored!=null)Destroy(authored);if(probe!=null)Destroy(probe);if(cube!=null)Destroy(cube);if(bundle!=null)bundle.Unload(true);
   }catch(Exception e){r.status="INCONCLUSIVE";r.phase="cleanup";r.failure_category=e.GetType().Name;}
   if(root!=null&&Directory.Exists(root)){try{File.WriteAllText(Path.Combine(root,"receipt.json.tmp"),JsonUtility.ToJson(r));File.Move(Path.Combine(root,"receipt.json.tmp"),Path.Combine(root,"receipt.json"));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;
   while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }
 }
}
