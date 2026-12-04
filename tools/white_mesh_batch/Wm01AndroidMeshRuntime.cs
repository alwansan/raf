// Optional extension for the source-free player. The native oracle remains
// mandatory; the mesh bundle is opened only after all five material rows close.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;

public sealed partial class Wm01AndroidNativeRuntime {
    [Serializable] sealed class MeshProbeReceipt {
        public string status="INCONCLUSIVE",phase="start",run_id,material_bundle_sha256,mesh_bundle_sha256,input_sha256,unity_version,backend,device_family,failure_category;
        public bool android_player,distinct_mesh_objects,distinct_material_objects,bundle_unloaded;
        public int guest_api;
        public List<Wm01AndroidMeshReadback.Row> rows=new List<Wm01AndroidMeshReadback.Row>();
    }
    [Serializable] sealed class GpuProbeReceipt {
        public string status="INCONCLUSIVE",phase="start",run_id,material_bundle_sha256,mesh_bundle_sha256,input_sha256,unity_version,backend,device_family,failure_category;
        public bool android_player,distinct_mesh_objects,distinct_material_objects,bundle_unloaded;
        public int guest_api;
        public List<Wm01AndroidMeshGpuReadback.Row> rows=new List<Wm01AndroidMeshGpuReadback.Row>();
    }
    partial void RunMeshProbe(string root,Input c,Receipt r,Material[] materials,Shader shader){
        if(c.mesh_gpu_probe){RunGpuMeshProbe(root,c,r,materials,shader);return;}
        var q=new MeshProbeReceipt{run_id=r.run_id,material_bundle_sha256=r.bundle_sha256,input_sha256=r.input_sha256,
            unity_version=r.unity_version,backend=r.backend,device_family=r.device_family,android_player=r.android_player};
        AssetBundle meshes=null;
        var seen=new HashSet<Mesh>();var used=new HashSet<Material>();
        var objects=new List<GameObject>();
        try{
            Need(c.mesh_probe&&materials.Length==5&&c.mesh_ordinals.Length==4&&c.mesh_ordinals.SequenceEqual(c.mesh_ordinals.Distinct().OrderBy(x=>x))&&c.mesh_ordinals.All(x=>x>=0&&x<5));
            using(var version=new AndroidJavaClass("android.os.Build$VERSION"))q.guest_api=version.GetStatic<int>("SDK_INT");
            Need(q.guest_api==30&&q.android_player&&q.backend=="Vulkan"&&q.device_family=="lavapipe");
            q.phase="bundle_load";var file=Path.Combine(root,"mesh-bundle");var fi=new FileInfo(file);
            Need(fi.Exists&&fi.Length>0&&fi.Length<=512L*1024*1024);
            q.mesh_bundle_sha256=HashFile(file);Need(q.mesh_bundle_sha256==c.mesh_bundle_sha256&&q.mesh_bundle_sha256!=r.bundle_sha256);
            meshes=AssetBundle.LoadFromFile(file);Need(meshes!=null);Mark("runtime_mesh_bundle_loaded");
            q.phase="readback";
            foreach(int i in c.mesh_ordinals){
                var mesh=meshes.LoadAsset<Mesh>("wm01_mesh"+i);var mat=materials[i];
                Need(mesh!=null&&mat!=null&&seen.Add(mesh)&&used.Add(mat));
                var go=new GameObject("WM01 inactive mesh probe");objects.Add(go);go.SetActive(false);
                var filter=go.AddComponent<MeshFilter>();var renderer=go.AddComponent<MeshRenderer>();
                filter.sharedMesh=mesh;renderer.sharedMaterials=new[]{mat};
                Need(!go.activeInHierarchy);
                q.rows.Add(Wm01AndroidMeshReadback.Observe(mesh,mat,filter,renderer,i));
                filter.sharedMesh=null;renderer.sharedMaterials=new Material[0];
            }
            q.distinct_mesh_objects=seen.Count==4;q.distinct_material_objects=used.Count==4;
            Need(q.rows.Count==4&&q.distinct_mesh_objects&&q.distinct_material_objects);
            q.phase="complete";q.status="OBSERVED_MESH_READBACK_ONLY";Mark("runtime_mesh_readback_complete");
        }catch(Exception e){q.failure_category=e.GetType().Name;}
        finally{
            foreach(var go in objects)if(go!=null)Destroy(go);
            if(meshes!=null)meshes.Unload(true);
            r.mesh_receipt_json=JsonUtility.ToJson(q);
        }
        Need(q.status=="OBSERVED_MESH_READBACK_ONLY");
    }

    void RunGpuMeshProbe(string root,Input c,Receipt r,Material[] materials,Shader shader){
        var q=new GpuProbeReceipt{run_id=r.run_id,material_bundle_sha256=r.bundle_sha256,input_sha256=r.input_sha256,
            unity_version=r.unity_version,backend=r.backend,device_family=r.device_family,android_player=r.android_player};
        AssetBundle meshes=null;var seen=new HashSet<Mesh>();var used=new HashSet<Material>();var objects=new List<GameObject>();var loadedMeshes=new List<Mesh>();var loadedMaterials=new List<Material>();
        try{
            Need(c.mesh_probe&&c.mesh_gpu_probe&&materials.Length==5&&c.mesh_ordinals.SequenceEqual(new[]{0,1,2,4}));
            using(var version=new AndroidJavaClass("android.os.Build$VERSION"))q.guest_api=version.GetStatic<int>("SDK_INT");
            Need(q.guest_api==30&&q.android_player&&q.backend=="Vulkan"&&q.device_family=="lavapipe");
            q.phase="bundle_load";var file=Path.Combine(root,"mesh-bundle");var fi=new FileInfo(file);
            Need(fi.Exists&&fi.Length>0&&fi.Length<=512L*1024*1024);
            q.mesh_bundle_sha256=HashFile(file);Need(q.mesh_bundle_sha256==c.mesh_bundle_sha256&&q.mesh_bundle_sha256!=r.bundle_sha256);
            meshes=AssetBundle.LoadFromFile(file);Need(meshes!=null);Mark("runtime_mesh_bundle_loaded");
            q.phase="readback";
            foreach(int i in c.mesh_ordinals){
                var m=meshes.LoadAsset<Mesh>("wm01_mesh"+i);var mat=materials[i];Need(m!=null&&mat!=null&&seen.Add(m)&&used.Add(mat));
                var go=new GameObject("WM01 inactive GPU mesh probe");objects.Add(go);go.SetActive(false);
                var filter=go.AddComponent<MeshFilter>();var renderer=go.AddComponent<MeshRenderer>();
                filter.sharedMesh=m;renderer.sharedMaterials=new[]{mat};
                q.rows.Add(Wm01AndroidMeshGpuReadback.Observe(m,mat,filter,renderer,i));
                loadedMeshes.Add(m);loadedMaterials.Add(mat);
                filter.sharedMesh=null;renderer.sharedMaterials=new Material[0];
            }
            q.distinct_mesh_objects=seen.Count==4;q.distinct_material_objects=used.Count==4;
            Need(q.rows.Count==4&&q.distinct_mesh_objects&&q.distinct_material_objects);
            // The host still independently verifies every hash before granting any
            // raster credit. A missing/failed optional draw must not erase GPU evidence.
            bool strictReady=q.rows.All(x=>x.phase=="complete"&&String.IsNullOrEmpty(x.failure_category));
            // Distinct opt-in measurement: metadata/binding and both handles must be
            // observed, with either exact read completion or explicit readback_status
            // failure. Never use this branch as strict GPU parity admission.
            bool measurementReady=q.rows.All(x=>x.geometry!=null&&!x.readable&&x.single_stream&&x.default_buffer_targets&&x.mesh_material_binding_exact&&x.vertex_released&&x.index_released&&
                (x.vertex_read&&x.vertex_read_stage=="complete"||!x.vertex_read&&x.vertex_read_stage=="readback_status"&&x.vertex_failure_category=="InvalidOperationException")&&
                (x.index_read&&x.index_read_stage=="complete"||!x.index_read&&x.index_read_stage=="readback_status"&&x.index_failure_category=="InvalidOperationException"));
            if((c.mesh_raster_probe&&strictReady)||(c.mesh_raster_measurement&&measurementReady)){
                try{RunOriginalRaster(root,r,q.mesh_bundle_sha256,loadedMeshes.ToArray(),loadedMaterials.ToArray(),shader);}catch(Exception){}
            }
            q.phase="unload";meshes.Unload(true);meshes=null;q.bundle_unloaded=true;
            q.phase="complete";q.status="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS";Mark("runtime_mesh_readback_complete");
        }catch(Exception e){q.failure_category=e.GetType().Name;}
        finally{
            foreach(var go in objects)if(go!=null)Destroy(go);
            if(meshes!=null)try{meshes.Unload(true);}catch(Exception){}
            r.mesh_receipt_json=JsonUtility.ToJson(q);
        }
        Need(q.status=="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS");
    }
}
