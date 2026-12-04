// Future original GPU readback helper. Dormant until the loaded authored
// control is admitted. No mesh mutation, no drawing, no expected hashes.
using System;
using System.Linq;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

public static class Wm01AndroidMeshGpuReadback {
    const int Cap=64*1024*1024;
    [Serializable] public sealed class Row {
        public int material_ordinal;
        public bool readable,single_stream,mesh_material_binding_exact,default_buffer_targets,vertex_read,index_read,vertex_released,index_released;
        public string phase="entry",failure_category,vertex_read_stage,index_read_stage,vertex_failure_category,index_failure_category;
        public Wm01AndroidMeshReadback.Geometry geometry;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("WM01 GPU mesh gate");}
    static string Sha(byte[] bytes){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
    static byte[] Read(GraphicsBuffer b,int bytes,Action<string> stage){
        stage("handle_check");Need(b!=null&&b.IsValid());
        stage("extent_invalid");Need(bytes>0&&bytes<=Cap&&b.count>0&&b.stride>0);
        long actual=(long)b.count*b.stride;
        stage(actual<bytes?"extent_smaller":actual>bytes?"extent_larger":"extent_exact");
        Need(actual==bytes);
        stage("request");var q=AsyncGPUReadback.Request(b,bytes,0);
        stage("wait");q.WaitForCompletion();
        stage("readback_status");Need(q.done&&!q.hasError);
        stage("copy");var raw=q.GetData<byte>().ToArray();
        stage("length");Need(raw.Length==bytes);stage("complete");return raw;
    }
    public static Row Observe(Mesh mesh,Material mat,MeshFilter filter,MeshRenderer renderer,int ordinal){
        var r=new Row{material_ordinal=ordinal};
        GraphicsBuffer v=null,i=null;
        try{
            r.phase="metadata";
            Need(Application.platform==RuntimePlatform.Android&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.supportsAsyncGPUReadback&&mesh!=null&&mat!=null&&filter!=null&&renderer!=null&&ordinal>=0&&ordinal<5);
            r.readable=mesh.isReadable;r.single_stream=mesh.vertexBufferCount==1;
            r.default_buffer_targets=mesh.vertexBufferTarget==GraphicsBuffer.Target.Vertex&&mesh.indexBufferTarget==GraphicsBuffer.Target.Index;
            r.mesh_material_binding_exact=filter.gameObject==renderer.gameObject&&filter.sharedMesh==mesh&&renderer.sharedMaterials.Length==1&&renderer.sharedMaterial==mat&&!filter.gameObject.activeInHierarchy;
            Need(!r.readable&&r.single_stream&&r.default_buffer_targets&&r.mesh_material_binding_exact&&mesh.subMeshCount==1&&mesh.vertexCount>0);
            int stride=mesh.GetVertexBufferStride(0),width=mesh.indexFormat==IndexFormat.UInt16?2:mesh.indexFormat==IndexFormat.UInt32?4:0;
            Need(stride>0&&stride<=2048&&width>0&&(long)stride*mesh.vertexCount<=Cap);
            var attrs=mesh.GetVertexAttributes().Select(a=>new Wm01AndroidMeshReadback.AttributeRow{attribute=(int)a.attribute,stream=a.stream,offset=mesh.GetVertexAttributeOffset(a.attribute),format=(int)a.format,dimension=a.dimension}).OrderBy(a=>a.attribute).ToArray();
            Need(attrs.Length>0&&attrs.Length<=14&&attrs.All(a=>a.stream==0)&&attrs.Select(a=>a.attribute).Distinct().Count()==attrs.Length);
            var sub=mesh.GetSubMesh(0);Need(sub.topology==MeshTopology.Triangles&&sub.indexStart>=0&&sub.indexCount>0&&sub.indexCount%3==0);
            r.geometry=new Wm01AndroidMeshReadback.Geometry{vertex_count=mesh.vertexCount,vertex_stride=stride,index_format=(int)mesh.indexFormat,attributes=attrs,submeshes=new[]{new Wm01AndroidMeshReadback.SubmeshRow{index_start=sub.indexStart,index_count=sub.indexCount,topology=(int)sub.topology,base_vertex=sub.baseVertex,first_vertex=sub.firstVertex,vertex_count=sub.vertexCount}}};
            // Independent attempts: a vertex failure must not suppress the index observation.
            r.phase="vertex_read";
            try{
                r.vertex_read_stage="get_handle";v=mesh.GetVertexBuffer(0);
                var vertices=Read(v,checked(stride*mesh.vertexCount),s=>r.vertex_read_stage=s);
                r.vertex_read_stage="hash";r.geometry.vertex_bytes=vertices.Length;r.geometry.vertex_sha256=Sha(vertices);
                r.vertex_read=true;r.vertex_read_stage="complete";
            }catch(Exception e){r.vertex_failure_category=e.GetType().Name;r.failure_category=r.vertex_failure_category;}
            if(r.vertex_read)r.phase="index_read";
            try{
                r.index_read_stage="get_handle";i=mesh.GetIndexBuffer();
                r.index_read_stage="handle_check";Need(i!=null&&i.IsValid());
                r.index_read_stage="extent_invalid";Need((long)i.count*i.stride<=Cap&&i.count>0&&i.stride>0);
                int extent=checked(i.count*i.stride);
                r.index_read_stage="index_range";Need(extent%width==0&&((long)sub.indexStart+sub.indexCount)*width<=extent);
                var indices=Read(i,extent,s=>r.index_read_stage=s);
                r.index_read_stage="hash";r.geometry.index_bytes=indices.Length;r.geometry.index_sha256=Sha(indices);
                r.index_read=true;r.index_read_stage="complete";
            }catch(Exception e){r.index_failure_category=e.GetType().Name;if(String.IsNullOrEmpty(r.failure_category))r.failure_category=r.index_failure_category;}
            if(r.vertex_read&&r.index_read)r.phase="release";
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        finally{
            if(i!=null)try{i.Release();r.index_released=true;}catch(Exception e){if(String.IsNullOrEmpty(r.failure_category))r.failure_category=e.GetType().Name;}
            if(v!=null)try{v.Release();r.vertex_released=true;}catch(Exception e){if(String.IsNullOrEmpty(r.failure_category))r.failure_category=e.GetType().Name;}
        }
        if(r.vertex_read&&r.index_read&&r.vertex_released&&r.index_released&&String.IsNullOrEmpty(r.failure_category))r.phase="complete";
        return r;
    }
}
