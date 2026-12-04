// Actual source-free exercise of the exact original GPU diagnostic helper.
// No original assets, no vertex target changes, no CPU mesh copy.
using UnityEngine;

public sealed partial class Wm01AndroidNativeRuntime {
 partial void ObserveAuthoredStrictHelper(Mesh mesh,GpuMeshObservation observation){
   GameObject go=null;Material mat=null;MeshFilter filter=null;MeshRenderer renderer=null;
   try{
     var shader=Resources.Load<Shader>("Wm01AuthoredMeshDraw");
     Need(shader!=null&&shader.isSupported&&mesh!=null&&!mesh.isReadable);
     mat=new Material(shader);
     go=new GameObject("WM01 authored strict GPU helper");go.SetActive(false);
     filter=go.AddComponent<MeshFilter>();renderer=go.AddComponent<MeshRenderer>();
     filter.sharedMesh=mesh;renderer.sharedMaterials=new[]{mat};
     var row=Wm01AndroidMeshGpuReadback.Observe(mesh,mat,filter,renderer,1);
     observation.strict_helper_json=JsonUtility.ToJson(row);
   }finally{
     if(filter!=null)filter.sharedMesh=null;
     if(renderer!=null)renderer.sharedMaterials=new Material[0];
     if(go!=null)Destroy(go);if(mat!=null)Destroy(mat);
   }
 }
}
