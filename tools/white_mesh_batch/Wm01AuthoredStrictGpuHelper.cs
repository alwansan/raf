// Actual source-free exercise of the exact original GPU diagnostic helper.
// No original assets, no vertex target changes, no CPU mesh copy.
using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

public sealed partial class Wm01AndroidNativeRuntime {
 partial void ObserveAuthoredStrictHelper(Mesh mesh,GpuMeshObservation observation){
   observation.strict_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,1));
 }
 partial void ObserveAuthoredStreamHelper(AssetBundle bundle,GpuMeshObservation observation){
   var mesh=bundle.LoadAsset<Mesh>("wm01_authored_large");
   if(mesh==null)return; // optional source-free fixture, verified by the host
   observation.stream_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,2));
   observation.stream_range_json=JsonUtility.ToJson(ObserveAuthoredRanges(mesh));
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
}
