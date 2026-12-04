// Authored-only exercise of the exact original raster helper. No game inputs.
// Synthetic IDs are commitments to this fixture, not original bundle identities.
using System;
using System.Text;
using UnityEngine;

public sealed partial class Wm01AndroidNativeRuntime {
    partial void RunAuthoredOriginalHelper(Receipt r,string root){
        var meshes=new Mesh[4];var mats=new Material[4];
        try{
            var shader=Resources.Load<Shader>("Wm01AuthoredRasterSurrogate");
            Need(shader!=null&&shader.isSupported&&shader.passCount==4&&shader.GetPropertyCount()==16);
            var colors=new[]{new Vector4(1,0,0,1),new Vector4(0,1,0,1),new Vector4(0,0,1,1),new Vector4(1,1,1,1)};
            for(int i=0;i<4;i++){
                var m=new Mesh();meshes[i]=m;
                m.vertices=new[]{new Vector3(-1,-1,-1),new Vector3(1,-1,-1),new Vector3(1,1,-1),new Vector3(-1,1,-1),
                    new Vector3(-1,-1,1),new Vector3(1,-1,1),new Vector3(1,1,1),new Vector3(-1,1,1)};
                m.triangles=new[]{0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,2,3,7,2,7,6,0,4,7,0,7,3,1,2,6,1,6,5};
                m.RecalculateBounds();m.UploadMeshData(true);
                Need(!m.isReadable&&m.subMeshCount==1);
                mats[i]=new Material(shader);mats[i].SetVector("_DiagnosticColor",colors[i]);
            }
            // This is the exact helper used by the original isolated probe, not a copy.
            var q=Wm01OriginalAssetRaster.Observe(root,r.run_id,r.bundle_sha256,Hash(Encoding.UTF8.GetBytes("WM01 authored surrogate mesh v1")),
                r.input_sha256,r.device_family,meshes,mats,shader);
            r.authored_original_helper_json=JsonUtility.ToJson(q);
            Mark("authored_original_helper_receipt");
        }finally{
            foreach(var m in mats)if(m!=null)Destroy(m);
            foreach(var m in meshes)if(m!=null)Destroy(m);
        }
    }
}
