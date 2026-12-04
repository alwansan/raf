// Future private Android mesh diagnostic. No game scene or draw claim.
// Keep actual runtime observations independent of the expected source hashes.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

public static class Wm01AndroidMeshReadback {
    [Serializable] public sealed class AttributeRow {
        public int attribute,stream,offset,format,dimension;
    }
    [Serializable] public sealed class SubmeshRow {
        public int index_start,index_count,topology,base_vertex,first_vertex,vertex_count;
    }
    [Serializable] public sealed class Geometry {
        public int vertex_count,vertex_bytes,vertex_stride,index_bytes,index_format;
        public string vertex_sha256,index_sha256;
        public AttributeRow[] attributes;
        public SubmeshRow[] submeshes;
    }
    [Serializable] public sealed class Row {
        public int material_ordinal;
        public bool readable,single_stream,mesh_material_binding_exact;
        public Geometry geometry;
    }
    static void Need(bool value) {
        if(!value)throw new InvalidOperationException("WM01 mesh readback gate");
    }
    static string Sha(byte[] data) {
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();
    }
    // This caller supplies the exact canonical AssetBundle objects, never
    // objects selected by original names or reconstructed/repacked meshes.
    public static Row Observe(Mesh mesh,Material material,MeshFilter filter,MeshRenderer renderer,int ordinal) {
        Need(Application.platform==RuntimePlatform.Android &&
            SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan &&
            ordinal>=0&&ordinal<5&&mesh!=null&&material!=null&&filter!=null&&renderer!=null);
        Need(filter.gameObject==renderer.gameObject&&filter.sharedMesh==mesh&&
            renderer.sharedMaterials.Length==1&&renderer.sharedMaterial==material);
        Need(mesh.isReadable&&mesh.vertexBufferCount==1&&mesh.subMeshCount==1&&
            mesh.vertexCount>0&&mesh.GetVertexBufferStride(0)>0&&
            (mesh.indexFormat==IndexFormat.UInt16||mesh.indexFormat==IndexFormat.UInt32));
        int stride=mesh.GetVertexBufferStride(0);
        Need((long)stride*mesh.vertexCount<=64L*1024*1024);
        var attrs=mesh.GetVertexAttributes().Select(a=>new AttributeRow{
            attribute=(int)a.attribute,stream=a.stream,offset=mesh.GetVertexAttributeOffset(a.attribute),
            format=(int)a.format,dimension=a.dimension
        }).OrderBy(a=>a.attribute).ToArray();
        Need(attrs.Length>0&&attrs.Length<=14&&attrs.All(a=>a.stream==0)&&
            attrs.Select(a=>a.attribute).Distinct().Count()==attrs.Length);
        var sub=mesh.GetSubMesh(0);
        Need(sub.topology==MeshTopology.Triangles&&sub.indexCount>0&&sub.indexCount%3==0);
        using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
            Need(data.Length==1);
            var d=data[0];var vdata=d.GetVertexData<byte>(0);
            Need(vdata.Length==(long)mesh.vertexCount*stride);
            int width=mesh.indexFormat==IndexFormat.UInt16?2:4;
            byte[] indices;
            if(width==2){
                var q=d.GetIndexData<ushort>();Need((long)q.Length*width<=64L*1024*1024);
                var words=q.ToArray();indices=new byte[words.Length*width];
                Buffer.BlockCopy(words,0,indices,0,indices.Length);
            }else{
                var q=d.GetIndexData<uint>();Need((long)q.Length*width<=64L*1024*1024);
                var words=q.ToArray();indices=new byte[words.Length*width];
                Buffer.BlockCopy(words,0,indices,0,indices.Length);
            }
            Need(sub.indexStart>=0&&((long)sub.indexStart+sub.indexCount)*width<=indices.Length);
            var vertices=vdata.ToArray();
            return new Row{material_ordinal=ordinal,readable=true,single_stream=true,
                mesh_material_binding_exact=true,geometry=new Geometry{
                vertex_count=mesh.vertexCount,vertex_bytes=vertices.Length,vertex_stride=stride,
                vertex_sha256=Sha(vertices),index_bytes=indices.Length,index_sha256=Sha(indices),
                index_format=(int)mesh.indexFormat,attributes=attrs,submeshes=new[]{
                    new SubmeshRow{index_start=sub.indexStart,index_count=sub.indexCount,
                        topology=(int)sub.topology,base_vertex=sub.baseVertex,
                        first_vertex=sub.firstVertex,vertex_count=sub.vertexCount}
                }}};
        }
    }
}
