// Source-free MeshData calibration: never uses original geometry or draws.
using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class Wm01AndroidNativeRuntime {
 [Serializable] sealed class StreamRow {public int ordinal,stride,bytes;public string sha256;}
 [Serializable] sealed class MeshCase {
   public int vertex_count,index_bytes,index_format;
   public string index_sha256;
   public StreamRow[] streams;
   public Wm01AndroidMeshReadback.AttributeRow[] attributes;
   public Wm01AndroidMeshReadback.SubmeshRow[] submeshes;
 }
 [Serializable] sealed class MeshCalibration {
   public string status="INCONCLUSIVE",phase="start",failure_category;
   public List<MeshCase> rows=new List<MeshCase>();
 }
 static MeshCase ObserveAuthoredMesh(Mesh m){
   Need(m!=null&&m.isReadable&&m.vertexCount>0&&m.vertexBufferCount==2&&m.subMeshCount==1&&m.indexFormat==IndexFormat.UInt16);
   var a=m.GetVertexAttributes().Select(x=>new Wm01AndroidMeshReadback.AttributeRow{attribute=(int)x.attribute,stream=x.stream,offset=m.GetVertexAttributeOffset(x.attribute),format=(int)x.format,dimension=x.dimension}).OrderBy(x=>x.attribute).ToArray();
   var sub=m.GetSubMesh(0);
   using(var data=Mesh.AcquireReadOnlyMeshData(m)){
     Need(data.Length==1);var d=data[0];var rows=new List<StreamRow>();
     for(int s=0;s<m.vertexBufferCount;s++){
       var stride=m.GetVertexBufferStride(s);var b=d.GetVertexData<byte>(s);
       Need(stride>0&&b.Length==(long)m.vertexCount*stride&&b.Length<=1024);
       rows.Add(new StreamRow{ordinal=s,stride=stride,bytes=b.Length,sha256=Hash(b.ToArray())});
     }
     var indices=d.GetIndexData<ushort>().ToArray();Need(indices.Length>0&&indices.Length<=24);
     var raw=new byte[indices.Length*2];Buffer.BlockCopy(indices,0,raw,0,raw.Length);
     return new MeshCase{vertex_count=m.vertexCount,index_bytes=raw.Length,index_format=(int)m.indexFormat,index_sha256=Hash(raw),streams=rows.ToArray(),attributes=a,submeshes=new[]{new Wm01AndroidMeshReadback.SubmeshRow{index_start=sub.indexStart,index_count=sub.indexCount,topology=(int)sub.topology,base_vertex=sub.baseVertex,first_vertex=sub.firstVertex,vertex_count=sub.vertexCount}}};
   }
 }
 partial void RunAuthoredMeshCalibration(Receipt r){
   var q=new MeshCalibration();
   try{
     Need(r.android_player&&r.backend=="Vulkan"&&r.device_family=="lavapipe");
     q.phase="mesh_data";
     foreach(int n in new[]{3,4}){
       var m=new Mesh{name="WM01 authored stream calibration"};
       try{
         m.SetVertexBufferParams(n,new VertexAttributeDescriptor(VertexAttribute.Position,VertexAttributeFormat.Float32,3,0),new VertexAttributeDescriptor(VertexAttribute.TexCoord0,VertexAttributeFormat.Float32,2,1));
         var pos=new[]{new Vector3(-1,0,0),new Vector3(1,0,0),new Vector3(1,1,0),new Vector3(-1,1,0)};
         var uv=new[]{new Vector2(0,0),new Vector2(1,0),new Vector2(1,1),new Vector2(0,1)};
         m.SetVertexBufferData(pos,0,0,n,0,MeshUpdateFlags.DontRecalculateBounds);
         m.SetVertexBufferData(uv,0,0,n,1,MeshUpdateFlags.DontRecalculateBounds);
         ushort[] idx=n==3?new ushort[]{0,1,2}:new ushort[]{0,1,2,0,2,3};
         m.SetIndexBufferParams(idx.Length,IndexFormat.UInt16);m.SetIndexBufferData(idx,0,0,idx.Length,MeshUpdateFlags.DontRecalculateBounds);
         m.subMeshCount=1;m.SetSubMesh(0,new SubMeshDescriptor(0,idx.Length,MeshTopology.Triangles){firstVertex=0,vertexCount=n,baseVertex=0},MeshUpdateFlags.DontRecalculateBounds);
         q.rows.Add(ObserveAuthoredMesh(m));
       }finally{Destroy(m);}
     }
     Need(q.rows.Count==2);q.status="OBSERVED_AUTHORED_MESH_DATA";q.phase="complete";Mark("authored_mesh_calibration_complete");
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   r.authored_mesh_receipt_json=JsonUtility.ToJson(q);Need(q.status=="OBSERVED_AUTHORED_MESH_DATA");
 }
}
