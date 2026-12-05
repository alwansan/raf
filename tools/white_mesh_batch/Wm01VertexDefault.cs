// Authored-only Android Vulkan vertex fetch discriminator. No original asset inputs.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
public sealed partial class Wm01AndroidNativeRuntime {
 [StructLayout(LayoutKind.Sequential,Pack=1)] struct Vertex32 {
   public float x,y,z;
   public ushort nx,ny,nz,nw,tx,ty,tz,tw,u,v;
   public Vertex32(float x,float y){this.x=x;this.y=y;z=0;nx=ny=nw=tx=tz=0;nz=ty=0x3c00;tw=0xbc00;u=0x3400;v=0x3a00;}
 }
 [StructLayout(LayoutKind.Sequential,Pack=1)] struct Vertex36 {
   public Vertex32 baseVertex;
   public ushort u1,v1;
   public Vertex36(Vertex32 v){baseVertex=v;u1=0x3600;v1=0xb900;}
 }
 [Serializable] sealed class VertexDefaultFrame { public string label,bytes_base64,sha256; }
 [Serializable] sealed class VertexDefaultReceipt {
   public string status="INCONCLUSIVE",phase="setup",failure_category;
   public bool exact_layout,bindings_exact,restored,released,shader_supported;
   public int a_stride,b_stride;
   public List<VertexDefaultFrame> frames=new List<VertexDefaultFrame>();
 }
 static VertexAttributeDescriptor[] VertexDefaultDescriptors(bool hasUV1){
   var d=new List<VertexAttributeDescriptor>{
     new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3),
     new VertexAttributeDescriptor(VertexAttribute.Normal,VertexAttributeFormat.Float16,4),
     new VertexAttributeDescriptor(VertexAttribute.Tangent,VertexAttributeFormat.Float16,4),
     new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float16,2)};
   if(hasUV1)d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord1,VertexAttributeFormat.Float16,2));
   return d.ToArray();
 }
 static bool VertexDefaultLayout(Mesh m,bool uv1){
   var expected=VertexDefaultDescriptors(uv1);var actual=m.GetVertexAttributes();
   int[] offsets={0,12,20,28,32};
   if(m.vertexCount!=4||m.vertexBufferCount!=1||m.GetVertexBufferStride(0)!=(uv1?36:32)||actual.Length!=expected.Length)return false;
   for(int i=0;i<actual.Length;i++)if(actual[i].attribute!=expected[i].attribute||actual[i].format!=expected[i].format||actual[i].dimension!=expected[i].dimension||actual[i].stream!=0||m.GetVertexAttributeOffset(actual[i].attribute)!=offsets[i])return false;
   return true;
 }
 static void InitVertexDefaultMesh(Mesh m,bool uv1){
   Need(Marshal.SizeOf(typeof(Vertex32))==32&&Marshal.SizeOf(typeof(Vertex36))==36);
   var verts=new[]{new Vertex32(-1,0),new Vertex32(1,0),new Vertex32(1,1),new Vertex32(-1,1)};
   m.SetVertexBufferParams(4,VertexDefaultDescriptors(uv1));
   if(uv1)m.SetVertexBufferData(Array.ConvertAll(verts,v=>new Vertex36(v)),0,0,4,0,MeshUpdateFlags.DontRecalculateBounds);
   else m.SetVertexBufferData(verts,0,0,4,0,MeshUpdateFlags.DontRecalculateBounds);
   m.SetIndexBufferParams(6,IndexFormat.UInt16);
   m.SetIndexBufferData(new ushort[]{0,1,2,0,2,3},0,0,6,MeshUpdateFlags.DontRecalculateBounds);
   m.subMeshCount=1;
   var bounds=new Bounds(new Vector3(0,.5f,0),new Vector3(2,1,.01f));
   m.SetSubMesh(0,new SubMeshDescriptor(0,6,MeshTopology.Triangles){bounds=bounds,firstVertex=0,vertexCount=4},MeshUpdateFlags.DontRecalculateBounds);
   m.bounds=bounds;
   Need(VertexDefaultLayout(m,uv1)&&m.GetIndexCount(0)==6);
   m.UploadMeshData(true);Need(!m.isReadable&&VertexDefaultLayout(m,uv1));
 }
 static VertexDefaultFrame VertexDefaultCapture(Camera cam,RenderTexture target,Texture2D cpu,string label){
   cam.Render();var previous=RenderTexture.active;
   try {
     RenderTexture.active=target;cpu.ReadPixels(new Rect(0,0,16,16),0,0,false);cpu.Apply(false,false);
     var pixels=cpu.GetPixels();Need(pixels.Length==256);
     var raw=new byte[4096];
     for(int i=0;i<pixels.Length;i++){var p=pixels[i];var v=new[]{p.r,p.g,p.b,p.a};for(int j=0;j<4;j++)Buffer.BlockCopy(BitConverter.GetBytes(v[j]),0,raw,16*i+4*j,4);}
     return new VertexDefaultFrame{label=label,bytes_base64=Convert.ToBase64String(raw),sha256=Hash(raw)};
   }finally{RenderTexture.active=previous;}
 }
 static string RunVertexDefault(){
   var q=new VertexDefaultReceipt();Mesh a=null,b=null;Material mat=null;GameObject go=null,co=null;Camera cam=null;MeshRenderer mr=null;MeshFilter mf=null;RenderTexture rt=null;Texture2D cpu=null;
   try{
     Need(BitConverter.IsLittleEndian&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan);
     Need(SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat));
     var shader=Resources.Load<Shader>("Wm01VertexDefault");Need(shader!=null&&shader.isSupported);q.shader_supported=true;
     q.phase="layout";a=new Mesh();b=new Mesh();InitVertexDefaultMesh(a,false);InitVertexDefaultMesh(b,true);
     q.a_stride=a.GetVertexBufferStride(0);q.b_stride=b.GetVertexBufferStride(0);q.exact_layout=VertexDefaultLayout(a,false)&&VertexDefaultLayout(b,true);Need(q.exact_layout);
     q.phase="setup_draw";mat=new Material(shader);Need(mat.passCount==1);
     const int layer=30;foreach(var r in UnityEngine.Object.FindObjectsOfType<Renderer>())Need(r.gameObject.layer!=layer);
     go=new GameObject("WM01 authored vertex fetch");go.layer=layer;mf=go.AddComponent<MeshFilter>();mr=go.AddComponent<MeshRenderer>();mr.sharedMaterial=mat;
     mr.shadowCastingMode=ShadowCastingMode.Off;mr.receiveShadows=false;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.Off;
     co=new GameObject("WM01 vertex fetch camera");cam=co.AddComponent<Camera>();cam.enabled=false;cam.transform.position=new Vector3(0,.5f,-3);cam.transform.rotation=Quaternion.identity;
     cam.orthographic=true;cam.orthographicSize=1;cam.aspect=1;cam.nearClipPlane=.1f;cam.farClipPlane=10;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=Color.clear;cam.cullingMask=1<<layer;cam.allowHDR=true;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;
     rt=new RenderTexture(16,16,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};Need(rt.Create()&&rt.IsCreated());cam.targetTexture=rt;
     cpu=new Texture2D(16,16,TextureFormat.RGBAFloat,false,true);q.phase="draw";
     mf.sharedMesh=a;mr.enabled=false;q.frames.Add(VertexDefaultCapture(cam,rt,cpu,"empty0"));
     mr.enabled=true;Need(mf.sharedMesh==a&&mr.sharedMaterial==mat);q.frames.Add(VertexDefaultCapture(cam,rt,cpu,"A"));
     mf.sharedMesh=b;Need(mf.sharedMesh==b&&mr.sharedMaterial==mat);q.frames.Add(VertexDefaultCapture(cam,rt,cpu,"B"));
     mf.sharedMesh=a;Need(mf.sharedMesh==a&&mr.sharedMaterial==mat);q.frames.Add(VertexDefaultCapture(cam,rt,cpu,"A2"));
     mr.enabled=false;q.frames.Add(VertexDefaultCapture(cam,rt,cpu,"empty1"));
     q.bindings_exact=true;q.restored=mf.sharedMesh==a&&mr.sharedMaterial==mat&&!mr.enabled&&VertexDefaultLayout(a,false)&&VertexDefaultLayout(b,true);Need(q.restored);
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{
     try{if(mr!=null){mr.enabled=false;mr.sharedMaterial=null;}if(mf!=null)mf.sharedMesh=null;if(cam!=null)cam.targetTexture=null;if(rt!=null){rt.Release();Destroy(rt);}if(cpu!=null)Destroy(cpu);if(mat!=null)Destroy(mat);if(a!=null)Destroy(a);if(b!=null)Destroy(b);if(go!=null)Destroy(go);if(co!=null)Destroy(co);q.released=true;}
     catch(Exception e){if(String.IsNullOrEmpty(q.failure_category))q.failure_category=e.GetType().Name;}
   }
   if(q.frames.Count==5&&q.exact_layout&&q.bindings_exact&&q.restored&&q.released&&String.IsNullOrEmpty(q.failure_category)){q.phase="complete";q.status="OBSERVED_AUTHORED_VERTEX_DEFAULT";}
   return JsonUtility.ToJson(q);
 }
}
