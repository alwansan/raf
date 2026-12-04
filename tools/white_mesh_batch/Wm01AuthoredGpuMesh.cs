// Authored-only GPU buffer discriminator. No draw or original asset input.
using System;
using System.Linq;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class Wm01AndroidNativeRuntime {
 [StructLayout(LayoutKind.Sequential)] struct GpuVertex {
   public float x,y,z,u,v;
   public GpuVertex(float x,float y,float z,float u,float v){this.x=x;this.y=y;this.z=z;this.u=u;this.v=v;}
 }
 [Serializable] sealed class GpuMeshRow {
   public int ordinal,vertex_count,vertex_stride,vertex_bytes,index_bytes,index_format;
   public bool default_buffer_targets;
   public bool readable,async_supported,vertex_buffer_read,index_buffer_read,vertex_release_ok,index_release_ok,index_attempted;
   public string vertex_failure,index_failure,vertex_release_failure,index_release_failure;
   public string vertex_sha256,index_sha256,phase="entry",failure_category;
 }
 [Serializable] sealed class GpuMeshObservation {
   public string status="INCONCLUSIVE",phase="entry",failure_category,bundle_sha256;
   public bool loaded_from_bundle,distinct_meshes,bundle_unloaded;
   public string draw_receipt_json,strict_helper_json,stream_helper_json,stream_range_json,stream_warmup_json,stream_post_range_json;
   public List<GpuMeshRow> rows=new List<GpuMeshRow>();
 }
 static byte[] ReadGpuBytes(GraphicsBuffer buffer,int expectedBytes){
   Need(buffer!=null&&buffer.IsValid()&&expectedBytes>0&&expectedBytes<=1024);
   var req=AsyncGPUReadback.Request(buffer,expectedBytes,0);
   req.WaitForCompletion();
   Need(req.done&&!req.hasError);
   var b=req.GetData<byte>().ToArray();Need(b.Length==expectedBytes);return b;
 }
 static Mesh NewGpuQuad(){
   var m=new Mesh{name="WM01 Authored GPU quad"};
   try{
     // Set targets before allocating or discarding CPU copies.
     m.vertexBufferTarget|=GraphicsBuffer.Target.Raw;
     m.indexBufferTarget|=GraphicsBuffer.Target.Raw;
     m.SetVertexBufferParams(4,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2,0));
     var v=new[]{new GpuVertex(-1,0,0,0,0),new GpuVertex(1,0,0,1,0),new GpuVertex(1,1,0,1,1),new GpuVertex(-1,1,0,0,1)};
     m.SetVertexBufferData(v,0,0,4,0,MeshUpdateFlags.DontRecalculateBounds);
     m.SetIndexBufferParams(6,IndexFormat.UInt16);m.SetIndexBufferData(new ushort[]{0,1,2,0,2,3},0,0,6,MeshUpdateFlags.DontRecalculateBounds);
     m.subMeshCount=1;var bounds=new Bounds(new Vector3(0,.5f,0),new Vector3(2,1,0));m.bounds=bounds;
     m.SetSubMesh(0,new SubMeshDescriptor(0,6,MeshTopology.Triangles){firstVertex=0,vertexCount=4,baseVertex=0,bounds=bounds},MeshUpdateFlags.DontRecalculateBounds);
     return m;
   }catch{Destroy(m);throw;}
 }
 static GpuMeshRow ObserveGpuQuad(Mesh m,int ordinal){
   var q=new GpuMeshRow{ordinal=ordinal,readable=m.isReadable,async_supported=SystemInfo.supportsAsyncGPUReadback};
   try{
     q.phase="metadata";
     q.default_buffer_targets=m.vertexBufferTarget==GraphicsBuffer.Target.Vertex&&m.indexBufferTarget==GraphicsBuffer.Target.Index;
     q.vertex_count=m.vertexCount;q.vertex_stride=m.GetVertexBufferStride(0);q.index_format=(int)m.indexFormat;
     Need(q.async_supported&&q.readable==(ordinal==0)&&q.vertex_count==4&&q.vertex_stride==20&&q.index_format==0&&m.vertexBufferCount==1&&m.subMeshCount==1&&m.GetIndexCount(0)==6);

     // Attempt the two reads independently before releasing either handle.
     // A release exception must not erase a successful hash or skip the index read.
     GraphicsBuffer vertex=null,index=null;
     try{
       q.phase="vertex_gpu_read";
       try{
         vertex=m.GetVertexBuffer(0);
         var bytes=ReadGpuBytes(vertex,80);q.vertex_bytes=bytes.Length;q.vertex_sha256=Hash(bytes);q.vertex_buffer_read=true;
       }catch(Exception e){q.vertex_failure=e.GetType().Name;}
       q.phase="index_gpu_read";q.index_attempted=true;
       try{
         index=m.GetIndexBuffer();
         var bytes=ReadGpuBytes(index,12);q.index_bytes=bytes.Length;q.index_sha256=Hash(bytes);q.index_buffer_read=true;
       }catch(Exception e){q.index_failure=e.GetType().Name;}
     }finally{
       q.phase="release";
       if(index!=null)try{index.Release();q.index_release_ok=true;}catch(Exception e){q.index_release_failure=e.GetType().Name;}
       if(vertex!=null)try{vertex.Release();q.vertex_release_ok=true;}catch(Exception e){q.vertex_release_failure=e.GetType().Name;}
     }
     q.phase="complete";
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   return q;
 }
 partial void RunAuthoredGpuMesh(Receipt r){
   var q=new GpuMeshObservation();
   Mesh m=null;
   try{
     Need(r.android_player&&r.backend=="Vulkan"&&r.device_family=="lavapipe");
     q.phase="create";m=NewGpuQuad();
     q.phase="readable";m.UploadMeshData(false);q.rows.Add(ObserveGpuQuad(m,0));
     q.phase="unreadable";m.UploadMeshData(true);q.rows.Add(ObserveGpuQuad(m,1));
     // The host must compare independent byte oracles. Receipt completion
     // merely records both attempted states, not admission or draw parity.
     Need(q.rows.Count==2);q.status="OBSERVED_AUTHORED_GPU_MESH_ATTEMPTS";q.phase="complete";Mark("authored_gpu_mesh_complete");
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{if(m!=null)Destroy(m);}
   r.authored_gpu_mesh_json=JsonUtility.ToJson(q);
 }
 // Implemented only in the dedicated source-free strict-helper preflight.
 partial void ObserveAuthoredStrictHelper(Mesh mesh,GpuMeshObservation observation);
 partial void ObserveAuthoredStreamHelper(AssetBundle bundle,GpuMeshObservation observation,string privateRoot);
 partial void RunAuthoredLoadedMesh(Receipt r,string expectedSha,bool drawProbe,string privateRoot){
   var q=new GpuMeshObservation();AssetBundle pack=null;
   try{
     Need(r.android_player&&r.backend=="Vulkan"&&r.device_family=="lavapipe");
     q.phase="resource";var resource=Resources.Load<TextAsset>("Wm01AuthoredMeshBundle");
     Need(resource!=null&&resource.bytes.Length>0&&resource.bytes.Length<=1024*1024);
     q.bundle_sha256=Hash(resource.bytes);Need(q.bundle_sha256==expectedSha);
     q.phase="load";pack=AssetBundle.LoadFromMemory(resource.bytes);Need(pack!=null);q.loaded_from_bundle=true;
     var a=pack.LoadAsset<Mesh>("wm01_authored_readable");var b=pack.LoadAsset<Mesh>("wm01_authored_unreadable");
     Need(a!=null&&b!=null&&a!=b);q.distinct_meshes=true;
     // No buffer-target modification, UploadMeshData, CPU conversion or mesh cloning.
     q.phase="readback";q.rows.Add(ObserveGpuQuad(a,0));q.rows.Add(ObserveGpuQuad(b,1));
     if(drawProbe){ObserveAuthoredStrictHelper(b,q);ObserveAuthoredStreamHelper(pack,q,privateRoot);q.phase="draw";Mark("authored_loaded_mesh_draw");q.draw_receipt_json=JsonUtility.ToJson(DrawAuthoredLoadedMeshes(a,b,privateRoot));Mark("authored_loaded_mesh_draw_receipt");}
     q.phase="unload";pack.Unload(true);pack=null;q.bundle_unloaded=true;
     q.status="OBSERVED_AUTHORED_LOADED_GPU_MESH_ATTEMPTS";q.phase="complete";Mark("authored_loaded_mesh_complete");
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{if(pack!=null)try{pack.Unload(true);}catch(Exception){}}
   r.authored_loaded_mesh_json=JsonUtility.ToJson(q);
 }
}
