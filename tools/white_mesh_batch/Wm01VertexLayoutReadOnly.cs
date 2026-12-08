// Inert WM01 helper: no call sites or workflow activation.
// Reads an existing Mesh without changing readability, layout or data.
// Returned rows/hashes are private. Do not log or publish them.
// Unity 2021.3 MeshData API:
// https://docs.unity3d.com/2021.3/Documentation/ScriptReference/Mesh.MeshData.html
using System;
using System.Collections.Generic;
using System.Security.Cryptography;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Rendering;
#if UNITY_EDITOR
using UnityEditor;
#endif

public static class Wm01VertexLayoutReadOnly {
 const int MaxBytes=128*1024*1024, MaxVertices=4*1024*1024, MaxChannels=14, MaxStreams=4;
 [Serializable] public class ChannelRow {
   public int semantic,stream,offset,format,dimension;
 }
 [Serializable] public class StreamRow {
   public int stream,stride,length;
   public string sha256;
 }
 [Serializable] public class Observation {
   public string schema="wm01_vertex_layout_readonly_v1",unity_version,acquisition;
   public bool readable;
   public int vertex_count;
   public ChannelRow[] channels;
   public StreamRow[] streams;
 }
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 layout observation unproved");}
 static string Hash(NativeArray<byte> data){
   Need(data.IsCreated&&data.Length>0&&data.Length<=MaxBytes);
   byte[] chunk=new byte[Math.Min(65536,data.Length)];
   try{
     using(var h=SHA256.Create()){
       for(int start=0;start<data.Length;){
         int n=Math.Min(chunk.Length,data.Length-start);
         for(int i=0;i<n;i++)chunk[i]=data[start+i];
         h.TransformBlock(chunk,0,n,chunk,0);start+=n;
       }
       h.TransformFinalBlock(Array.Empty<byte>(),0,0);
       return BitConverter.ToString(h.Hash).Replace("-","").ToLowerInvariant();
     }
   }finally{Array.Clear(chunk,0,chunk.Length);}
 }
 // Caller must bind this exact mesh to the authenticated scene/filter/arm
 // and actual player or editor build. This function alone cannot do so.
 public static Observation Read(Mesh mesh){
   Need(mesh!=null&&Application.unityVersion=="2021.3.45f2");
   Need(mesh.vertexCount>0&&mesh.vertexCount<=MaxVertices);
   var r=new Observation{unity_version=Application.unityVersion,readable=mesh.isReadable,vertex_count=mesh.vertexCount};
#if UNITY_EDITOR
   r.acquisition="editor_mesh_utility";
   using(var snapshots=MeshUtility.AcquireReadOnlyMeshData(mesh)){
#else
   r.acquisition="player_read_only_mesh_data";
   // Never toggle readability or reconstruct a mesh to manufacture evidence.
   Need(mesh.isReadable);
   using(var snapshots=Mesh.AcquireReadOnlyMeshData(mesh)){
#endif
     Need(snapshots.Length==1);var data=snapshots[0];
     Need(data.vertexCount==r.vertex_count&&data.vertexBufferCount>=1&&data.vertexBufferCount<=MaxStreams);
     var rows=new List<ChannelRow>();var streams=new List<StreamRow>();
     for(int i=0;i<MaxChannels;i++){
       var a=(VertexAttribute)i;if(!data.HasVertexAttribute(a))continue;
       int stream=data.GetVertexAttributeStream(a),offset=data.GetVertexAttributeOffset(a);
       int format=(int)data.GetVertexAttributeFormat(a),dim=data.GetVertexAttributeDimension(a);
       Need(stream>=0&&stream<data.vertexBufferCount&&offset>=0&&offset<=255&&format>=0&&format<=11&&dim>=1&&dim<=4);
       rows.Add(new ChannelRow{semantic=i,stream=stream,offset=offset,format=format,dimension=dim});
     }
     Need(rows.Count>0&&rows[0].semantic==0&&rows[0].dimension==3&&(rows[0].format==0||rows[0].format==1));
     long total=0;
     for(int i=0;i<data.vertexBufferCount;i++){
       int stride=data.GetVertexBufferStride(i);
       long size=(long)stride*data.vertexCount;
       Need(stride>0&&stride<=255&&size>0&&size<=MaxBytes&&total+size<=MaxBytes);
       var bytes=data.GetVertexData<byte>(i);
       Need(bytes.IsCreated&&bytes.Length==size);
       streams.Add(new StreamRow{stream=i,stride=stride,length=bytes.Length,sha256=Hash(bytes)});
       total+=size;
     }
     r.channels=rows.ToArray();r.streams=streams.ToArray();
   }
   return r;
 }
}
