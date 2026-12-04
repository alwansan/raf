// Actual source-free exercise of the exact original GPU diagnostic helper.
// No original assets, no vertex target changes, no CPU mesh copy.
using UnityEngine;

public sealed partial class Wm01AndroidNativeRuntime {
 partial void ObserveAuthoredStrictHelper(Mesh mesh,GpuMeshObservation observation){
   observation.strict_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,1));
 }
 partial void ObserveAuthoredStreamHelper(AssetBundle bundle,GpuMeshObservation observation){
   var mesh=bundle.LoadAsset<Mesh>("wm01_authored_large");
   if(mesh==null)return; // optional source-free fixture, verified by the host
   observation.stream_helper_json=JsonUtility.ToJson(ObserveAuthoredBinding(mesh,2));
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
}
