// Actual source-free exercise of the exact original GPU diagnostic helper.
// No original assets, no vertex target changes, no CPU mesh copy.
using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class Wm01AndroidNativeRuntime {
 partial void ObserveAuthoredStrictHelper(Mesh mesh,GpuMeshObservation observation){
   observation.strict_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,1));
 }
 partial void ObserveAuthoredStreamHelper(AssetBundle bundle,GpuMeshObservation observation,string privateRoot){
   var mesh=bundle.LoadAsset<Mesh>("wm01_authored_large");
   if(mesh==null)return; // optional source-free fixture, verified by the host
   observation.stream_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,2));
   observation.stream_range_json=JsonUtility.ToJson(ObserveAuthoredRanges(mesh));
   observation.stream_warmup_json=JsonUtility.ToJson(ObserveStreamWarmup(mesh,privateRoot));
   observation.stream_post_range_json=JsonUtility.ToJson(ObserveAuthoredRanges(mesh));
 }
 Wm01AndroidMeshGpuReadback.Row ObserveAuthoredBinding(Mesh mesh,int ordinal){
   GameObject go=null;Material mat=null;MeshFilter filter=null;MeshRenderer renderer=null;
   try{
     var shader=Resources.Load<Shader>("Wm01AuthoredMeshDraw");
     Need(shader!=null&&shader.isSupported&&mesh!=null&&!mesh.isReadable);
     mat=new Material(shader);
     go=new GameObject("WM01 authored strict GPU helper");go.SetActive(false);
     filter=go.AddComponent<MeshFilter>();renderer=go.AddComponent<MeshRenderer>();
     filter.sharedMesh=mesh;renderer.sharedMaterials=new[]{mat};
     return Wm01AndroidMeshGpuReadback.Observe(mesh,mat,filter,renderer,ordinal);
   }finally{
     if(filter!=null)filter.sharedMesh=null;
     if(renderer!=null)renderer.sharedMaterials=new Material[0];
     if(go!=null)Destroy(go);if(mat!=null)Destroy(mat);
   }
 }

 [Serializable] sealed class RangeTrial {
   public string label,phase="entry",sha256,failure_category;
   public int offset,bytes,read_bytes;
   public bool status_observed,done,has_error;
 }
 [Serializable] sealed class RangeBuffer {
   public string label,failure_category;
   public int extent;
   public bool released;
   public List<RangeTrial> trials=new List<RangeTrial>();
 }
 [Serializable] sealed class RangeReceipt {
   public List<RangeBuffer> buffers=new List<RangeBuffer>();
 }
 static void ProbeRange(GraphicsBuffer b,RangeBuffer row,string label,int offset,int bytes){
   var t=new RangeTrial{label=label,offset=offset,bytes=bytes};row.trials.Add(t);
   try{
     t.phase="request";var req=AsyncGPUReadback.Request(b,bytes,offset);
     t.phase="wait";req.WaitForCompletion();
     t.phase="status";t.done=req.done;t.has_error=req.hasError;t.status_observed=true;
     if(!t.done||t.has_error)return;
     t.phase="copy";var raw=req.GetData<byte>().ToArray();t.read_bytes=raw.Length;t.sha256=Hash(raw);
     t.phase="complete";
   }catch(Exception e){t.failure_category=e.GetType().Name;}
 }
 static void ProbeBuffer(RangeBuffer row,Func<GraphicsBuffer> create){
   GraphicsBuffer b=null;
   try{
     b=create();Need(b!=null&&b.IsValid()&&b.count>0&&b.stride>0);
     long extent=(long)b.count*b.stride;Need(extent>=4096&&extent<=1024*1024&&extent%4==0);
     row.extent=(int)extent;
     ProbeRange(b,row,"head4",0,4);ProbeRange(b,row,"head4096",0,4096);
     ProbeRange(b,row,"tail4",row.extent-4,4);ProbeRange(b,row,"full",0,row.extent);
   }catch(Exception e){row.failure_category=e.GetType().Name;}
   finally{if(b!=null)try{b.Release();row.released=true;}catch(Exception e){row.failure_category=e.GetType().Name;}}
 }
 static RangeReceipt ObserveAuthoredRanges(Mesh mesh){
   var q=new RangeReceipt();
   var v=new RangeBuffer{label="vertex"};q.buffers.Add(v);ProbeBuffer(v,()=>mesh.GetVertexBuffer(0));
   var i=new RangeBuffer{label="index"};q.buffers.Add(i);ProbeBuffer(i,()=>mesh.GetIndexBuffer());
   // Independent authored Raw buffer, same extent as the loaded vertex buffer.
   // Never change original/default mesh targets or repair mesh payloads.
   var c=new RangeBuffer{label="raw_control"};q.buffers.Add(c);
   ProbeBuffer(c,()=>{
     Need(v.extent>=4096&&v.extent<=1024*1024&&v.extent%4==0);
     var b=new GraphicsBuffer(GraphicsBuffer.Target.Raw,v.extent/4,4);
     try{var data=new int[v.extent/4];for(int n=0;n<data.Length;n++)data[n]=0x12345678^n;b.SetData(data);return b;}
     catch{b.Release();throw;}
   });
   return q;
 }

 [Serializable] sealed class WarmFrame {public string label,sha256;public int bytes,nonblack;}
 [Serializable] sealed class WarmReceipt {
   public string phase="entry",failure_category;
   public bool bindings_exact,restored,targets_released;
   public List<WarmFrame> frames=new List<WarmFrame>();
 }
 static WarmFrame CaptureWarm(Camera cam,RenderTexture target,Texture2D cpu,Stream output,string label){
   cam.Render();var previous=RenderTexture.active;
   try{
     RenderTexture.active=target;cpu.ReadPixels(new Rect(0,0,256,64),0,0,false);cpu.Apply(false,false);
     var pixels=cpu.GetPixels32();Need(pixels.Length==256*64);
     var raw=new byte[pixels.Length*4];int nonblack=0;
     for(int j=0;j<pixels.Length;j++){var p=pixels[j];int k=j*4;raw[k]=p.r;raw[k+1]=p.g;raw[k+2]=p.b;raw[k+3]=p.a;if(p.r!=0||p.g!=0||p.b!=0)nonblack++;}
     output.Write(raw,0,raw.Length);return new WarmFrame{label=label,bytes=raw.Length,sha256=Hash(raw),nonblack=nonblack};
   }finally{RenderTexture.active=previous;}
 }
 static bool WarmBinding(MeshFilter filter,MeshRenderer renderer,Mesh mesh,Material mat){
   return filter.sharedMesh==mesh&&renderer.sharedMaterial==mat&&renderer.sharedMaterials.Length==1&&!mesh.isReadable&&mesh.vertexBufferTarget==GraphicsBuffer.Target.Vertex&&mesh.indexBufferTarget==GraphicsBuffer.Target.Index;
 }
 static WarmReceipt ObserveStreamWarmup(Mesh mesh,string privateRoot){
   var q=new WarmReceipt();GameObject root=null,cameraObject=null;MeshFilter filter=null;MeshRenderer renderer=null;Material mat=null;Camera cam=null;RenderTexture target=null;Texture2D cpu=null;
   string file=Path.Combine(privateRoot,"authored-stream-raster.rgba"),tmp=file+".tmp";
   try{
     q.phase="setup";const int layer=29; // Separate from the existing authored quad layer (30).
     Need(mesh!=null&&mesh.vertexCount==32766&&!mesh.isReadable&&!File.Exists(file)&&!File.Exists(tmp));
     Need(!UnityEngine.Object.FindObjectsOfType<Renderer>().Any(x=>x.gameObject.layer==layer));
     var shader=Resources.Load<Shader>("Wm01AuthoredMeshDraw");Need(shader!=null&&shader.isSupported);
     mat=new Material(shader);root=new GameObject("WM01 authored streamed draw");root.layer=layer;
     filter=root.AddComponent<MeshFilter>();renderer=root.AddComponent<MeshRenderer>();filter.sharedMesh=mesh;renderer.sharedMaterial=mat;renderer.enabled=false;
     renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;renderer.lightProbeUsage=LightProbeUsage.Off;renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
     cameraObject=new GameObject("WM01 authored streamed camera");cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
     cam.transform.position=new Vector3(63.5f,200,3);cam.transform.rotation=Quaternion.LookRotation(Vector3.down,Vector3.forward);
     cam.orthographic=true;cam.orthographicSize=17;cam.aspect=4;cam.nearClipPlane=.1f;cam.farClipPlane=300;
     cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<layer;cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;
     target=new RenderTexture(256,64,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};
     Need(target.Create()&&target.IsCreated());cam.targetTexture=target;cpu=new Texture2D(256,64,TextureFormat.RGBA32,false,true);
     q.phase="capture";q.bindings_exact=WarmBinding(filter,renderer,mesh,mat);
     using(var output=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
       q.frames.Add(CaptureWarm(cam,target,cpu,output,"empty0"));renderer.enabled=true;
       q.frames.Add(CaptureWarm(cam,target,cpu,output,"draw"));q.bindings_exact&=WarmBinding(filter,renderer,mesh,mat);
       q.frames.Add(CaptureWarm(cam,target,cpu,output,"repeat"));q.bindings_exact&=WarmBinding(filter,renderer,mesh,mat);
       renderer.enabled=false;q.frames.Add(CaptureWarm(cam,target,cpu,output,"empty1"));
       q.restored=!renderer.enabled&&WarmBinding(filter,renderer,mesh,mat);
       Need(output.Length==4*256*64*4);output.Flush();
     }
     File.Move(tmp,file);q.phase="release";
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{
     try{
       if(renderer!=null){renderer.enabled=false;renderer.sharedMaterials=new Material[0];}
       if(filter!=null)filter.sharedMesh=null;if(cam!=null)cam.targetTexture=null;
       if(target!=null){target.Release();Destroy(target);}if(cpu!=null)Destroy(cpu);
       if(root!=null){root.SetActive(false);Destroy(root);}if(cameraObject!=null){cameraObject.SetActive(false);Destroy(cameraObject);}if(mat!=null)Destroy(mat);
       q.targets_released=true;if(File.Exists(tmp))File.Delete(tmp);
     }catch(Exception e){if(String.IsNullOrEmpty(q.failure_category))q.failure_category=e.GetType().Name;}
   }
   if(q.phase=="release"&&q.targets_released&&String.IsNullOrEmpty(q.failure_category))q.phase="complete";
   return q;
 }
}
