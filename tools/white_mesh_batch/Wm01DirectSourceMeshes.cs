using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT {
    // New private diagnostic meshes, not original game assets. No vertex
    // repacking or format conversion is permitted in the stage.
    internal static class DirectSourceMeshes {
        [Serializable] sealed class Attr {public int attribute,stream,offset,format,dimension;}
        [Serializable] sealed class Sub {
            public int index_start,index_count,topology,base_vertex,first_vertex,vertex_count;
            public int[] bounds;
        }
        [Serializable] sealed class Row {
            public int vertex_count,vertex_stride,vertex_bytes,index_bytes,index_format;
            public string vertex_file,index_file,vertex_sha256,index_sha256;
            public Attr[] attributes;public Sub[] submeshes;public int[] source_bounds;
        }
        [Serializable] sealed class Packet {public string run_id,candidate_sha256;public Row[] meshes;}
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01DirectMeshContract");}
        static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
        static float F(int v){return BitConverter.ToSingle(BitConverter.GetBytes(v),0);}
        static Bounds B(int[] v){
            Need(v!=null&&v.Length==6);
            var b=new Bounds();b.center=new Vector3(F(v[0]),F(v[1]),F(v[2]));b.extents=new Vector3(F(v[3]),F(v[4]),F(v[5]));return b;
        }
        static Mesh Make(Row x,byte[] vb,byte[] ib){
            var m=new Mesh();
            var flags=MeshUpdateFlags.DontRecalculateBounds|MeshUpdateFlags.DontValidateIndices;
            var data=Mesh.AllocateWritableMeshData(1);bool disposed=false;
            try {
                var d=data[0];
                var attrs=x.attributes.Select(a=>new VertexAttributeDescriptor((VertexAttribute)a.attribute,(VertexAttributeFormat)a.format,a.dimension,a.stream)).ToArray();
                d.SetVertexBufferParams(x.vertex_count,attrs);
                Need(d.GetVertexBufferStride(0)==x.vertex_stride);
                foreach(var a in x.attributes){
                    var attr=(VertexAttribute)a.attribute;
                    Need(d.GetVertexAttributeOffset(attr)==a.offset&&d.GetVertexAttributeFormat(attr)==(VertexAttributeFormat)a.format&&d.GetVertexAttributeDimension(attr)==a.dimension&&d.GetVertexAttributeStream(attr)==0);
                }
                var raw=d.GetVertexData<byte>(0);Need(raw.Length==vb.Length);raw.CopyFrom(vb);
                int width=x.index_format==0?2:4;
                Need(ib.Length%width==0);d.SetIndexBufferParams(ib.Length/width,(IndexFormat)x.index_format);
                if(width==2){
                    var ix=new ushort[ib.Length/2];Buffer.BlockCopy(ib,0,ix,0,ib.Length);d.GetIndexData<ushort>().CopyFrom(ix);
                }else{
                    var ix=new uint[ib.Length/4];Buffer.BlockCopy(ib,0,ix,0,ib.Length);d.GetIndexData<uint>().CopyFrom(ix);
                }
                d.subMeshCount=x.submeshes.Length;
                for(int i=0;i<x.submeshes.Length;i++){
                    var s=x.submeshes[i];Need(s.topology==0);
                    d.SetSubMesh(i,new SubMeshDescriptor(s.index_start,s.index_count,MeshTopology.Triangles){baseVertex=s.base_vertex,firstVertex=s.first_vertex,vertexCount=s.vertex_count,bounds=B(s.bounds)},flags);
                }
                Mesh.ApplyAndDisposeWritableMeshData(data,m,flags);disposed=true;
                m.bounds=B(x.source_bounds);
                MeshUtility.SetMeshCompression(m,ModelImporterMeshCompression.Off);
                Need(m.isReadable&&m.vertexCount==x.vertex_count&&m.GetVertexBufferStride(0)==x.vertex_stride&&m.subMeshCount==x.submeshes.Length);
                return m;
            }finally{if(!disposed)data.Dispose();}
        }
        public static string[] Stage(string root,string run,string candidate){
            Need(BitConverter.IsLittleEndian);
            string dir=Path.Combine(root,"direct-mesh");
            var p=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(dir,"input.json")));
            Need(p!=null&&p.run_id==run&&p.candidate_sha256==candidate&&p.meshes.Length==15&&p.meshes.Sum(x=>x.vertex_count)==40108&&p.meshes.Sum(x=>x.vertex_bytes)==1315344);
            const string folder="Assets/WM01DirectMeshes";Need(!AssetDatabase.IsValidFolder(folder));AssetDatabase.CreateFolder("Assets","WM01DirectMeshes");
            var paths=new string[15];
            for(int i=0;i<15;i++){
                var x=p.meshes[i];Need(x.vertex_file=="mesh"+i+".vertex"&&x.index_file=="mesh"+i+".index"&&x.index_format>=0&&x.index_format<=1);
                var vb=File.ReadAllBytes(Path.Combine(dir,x.vertex_file));var ib=File.ReadAllBytes(Path.Combine(dir,x.index_file));
                Need(vb.Length==x.vertex_bytes&&ib.Length==x.index_bytes&&Hash(vb)==x.vertex_sha256&&Hash(ib)==x.index_sha256);
                var m=Make(x,vb,ib);m.name="WM01Mesh"+i;paths[i]=folder+"/Mesh"+i+".asset";
                Need(!File.Exists(paths[i]));AssetDatabase.CreateAsset(m,paths[i]);
            }
            AssetDatabase.SaveAssets();return paths;
        }
    }
}
