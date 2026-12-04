// Authored-only exercise of the exact original raster helper with two native
// compressed textures and four UV routes. No game assets or original IDs.
using System;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public sealed partial class Wm01AndroidNativeRuntime {
    [Serializable] sealed class AuthoredTextureRouteRow {
        public int ordinal,format,width,height,mips;
        public string raw_sha256;
        public int[] scale_bits,offset_bits;
        public bool binding_exact,sampler_exact,linear,raw_exact,post_exact;
    }
    [Serializable] sealed class AuthoredTextureRouteReceipt {
        public string version="BC1_BC3_UV_V2";
        public bool two_distinct_textures;
        public List<AuthoredTextureRouteRow> rows=new List<AuthoredTextureRouteRow>();
    }
    static byte[] AuthoredBlock(ushort color,bool alpha){
        var b=new byte[alpha?16:8];int offset=alpha?8:0;
        if(alpha){b[0]=255;b[1]=0;} // alpha index zero selects opaque endpoint
        b[offset]=(byte)(color&255);b[offset+1]=(byte)(color>>8);
        // Other endpoint and all selectors are zero: exact RGB565 endpoint zero.
        return b;
    }
    static byte[] AuthoredBlocks(int slot){
        return slot==0?AuthoredBlock(0xf800,false).Concat(AuthoredBlock(0x07e0,false)).ToArray():
                       AuthoredBlock(0x001f,true).Concat(AuthoredBlock(0xffff,true)).ToArray();
    }
    static bool RouteSampler(Texture2D t){
        return t.filterMode==FilterMode.Point&&t.wrapModeU==TextureWrapMode.Clamp&&t.wrapModeV==TextureWrapMode.Clamp&&t.anisoLevel==1;
    }
    static bool RouteBinding(Material m,Texture2D t,int i){
        return m.GetTexture("_MainTex")==t&&m.GetTextureScale("_MainTex")==new Vector2(.5f,1)&&m.GetTextureOffset("_MainTex")==new Vector2((i%2)*.5f,0);
    }
    partial void RunAuthoredOriginalHelper(Receipt r,string root){
        var meshes=new Mesh[4];var mats=new Material[4];var textures=new Texture2D[2];var route=new AuthoredTextureRouteReceipt();
        try{
            var shader=Resources.Load<Shader>("Wm01AuthoredRasterSurrogate");
            Need(shader!=null&&shader.isSupported&&shader.passCount==4&&shader.GetPropertyCount()==16&&r.bc1_supported&&r.bc3_supported);
            for(int k=0;k<2;k++){
                var format=k==0?TextureFormat.DXT1:TextureFormat.DXT5;var t=new Texture2D(8,4,format,false,true);textures[k]=t;
                t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;t.anisoLevel=1;
                var raw=AuthoredBlocks(k);t.LoadRawTextureData(raw);t.Apply(false,false);
                Need(t.format==format&&t.width==8&&t.height==4&&t.mipmapCount==1&&t.isReadable&&Hash(t.GetRawTextureData<byte>().ToArray())==Hash(raw));
            }
            route.two_distinct_textures=textures[0]!=textures[1];Need(route.two_distinct_textures);
            for(int i=0;i<4;i++){
                var m=new Mesh();meshes[i]=m;
                m.vertices=new[]{new Vector3(-1,-1,-1),new Vector3(1,-1,-1),new Vector3(1,1,-1),new Vector3(-1,1,-1),
                    new Vector3(-1,-1,1),new Vector3(1,-1,1),new Vector3(1,1,1),new Vector3(-1,1,1)};
                m.triangles=new[]{0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,2,3,7,2,7,6,0,4,7,0,7,3,1,2,6,1,6,5};
                m.uv=Enumerable.Repeat(new Vector2(.5f,.5f),8).ToArray();
                m.RecalculateBounds();m.UploadMeshData(true);Need(!m.isReadable&&m.subMeshCount==1);
                var mat=new Material(shader);mats[i]=mat;var t=textures[i/2];
                mat.SetTexture("_MainTex",t);mat.SetTextureScale("_MainTex",new Vector2(.5f,1));mat.SetTextureOffset("_MainTex",new Vector2((i%2)*.5f,0));
                var scale=mat.GetTextureScale("_MainTex");var offset=mat.GetTextureOffset("_MainTex");
                var row=new AuthoredTextureRouteRow{ordinal=new[]{0,1,2,4}[i],format=(int)t.format,width=t.width,height=t.height,mips=t.mipmapCount,
                    raw_sha256=Hash(t.GetRawTextureData<byte>().ToArray()),scale_bits=new[]{Bits(scale.x),Bits(scale.y)},offset_bits=new[]{Bits(offset.x),Bits(offset.y)},
                    binding_exact=RouteBinding(mat,t,i),sampler_exact=RouteSampler(t),linear=!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)};
                row.raw_exact=row.raw_sha256==Hash(AuthoredBlocks(i/2));route.rows.Add(row);
                Need(row.binding_exact&&row.sampler_exact&&row.linear&&row.raw_exact);
            }
            var q=Wm01OriginalAssetRaster.Observe(root,r.run_id,r.bundle_sha256,Hash(Encoding.UTF8.GetBytes("WM01 authored surrogate mesh texture v2")),
                r.input_sha256,r.device_family,meshes,mats,shader);
            for(int i=0;i<4;i++){
                var t=textures[i/2];route.rows[i].post_exact=RouteBinding(mats[i],t,i)&&RouteSampler(t)&&Hash(t.GetRawTextureData<byte>().ToArray())==route.rows[i].raw_sha256;
            }
            r.authored_original_helper_json=JsonUtility.ToJson(q);r.authored_original_texture_route_json=JsonUtility.ToJson(route);
            Mark("authored_original_helper_receipt");
        }finally{
            foreach(var m in mats)if(m!=null)Destroy(m);
            foreach(var m in meshes)if(m!=null)Destroy(m);
            foreach(var t in textures)if(t!=null)Destroy(t);
        }
    }
}
