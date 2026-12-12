#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;

namespace RaftAndroid.Editor
{
    // Opt-in successor to the old external-only V1 contract. Not yet wired
    // into the full player build. Strict source Linear, exact native identity,
    // sampler and readable compressed subresource hashes; no asset mutation.
    public static class OriginalTextureArrayImportGuardV2
    {
        [Serializable] private sealed class Sampler
        {
            public int m_FilterMode, m_Aniso, m_WrapU, m_WrapV, m_WrapW;
            public float m_MipBias;
        }
        [Serializable] private sealed class Subresource
        {
            public int layer,mip,bytes;
            public string sha256;
        }
        [Serializable] private sealed class Row
        {
            public string guid,source_storage;
            public long native_file_id,source_payload_bytes;
            public int width,height,depth,mipmap_count,graphics_format;
            public bool has_original_source_pixels;
            public Sampler source_sampler;
            public Subresource[] subresources;
        }
        [Serializable] private sealed class Contract
        {
            public string schema;
            public int source_color_space;
            public Row[] arrays;
        }
        [Serializable] private sealed class Safe
        {
            public string status="INCONCLUSIVE",unityVersion,failureType;
            public int playerColorSpace,activeColorSpace,arrays,layers,streamLayers,inlineLayers,subresources;
            public int samplerFieldsExact,guidFileIdsExact,readableArrays,unreadableArrays,readableSubresources,unreadableSubresources,exactReadableSubresources;
            public long sourceBytes,exactReadableBytes;
            public bool gamePlayerBuilt,deviceRenderVerified;
        }
        private static void Need(bool value,string code)
        {
            if(!value)throw new InvalidOperationException(code);
        }
        private static int Bits(float v)
        {
            return BitConverter.ToInt32(BitConverter.GetBytes(v),0);
        }
        private static string Digest(byte[] raw)
        {
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(raw)).Replace("-","").ToLowerInvariant();
        }
        private static Safe Check()
        {
            var q=new Safe { unityVersion=Application.unityVersion,playerColorSpace=(int)PlayerSettings.colorSpace,
                activeColorSpace=(int)QualitySettings.activeColorSpace };
            Need(q.unityVersion=="2021.3.45f2" && q.playerColorSpace==1 && q.activeColorSpace==1,"SourceLinear");
            string path=Path.Combine(Application.dataPath,"Editor/RaftAndroid/GTOriginalArrayImportContract.json");
            var data=JsonUtility.FromJson<Contract>(File.ReadAllText(path));
            Need(data!=null && data.schema=="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2" &&
                data.source_color_space==1 && data.arrays!=null && data.arrays.Length==9,"Contract");
            var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            long streamBytes=0,inlineBytes=0;
            int streamArrays=0,inlineArrays=0;
            foreach(Row row in data.arrays)
            {
                Need(row!=null && row.guid!=null && row.guid.Length==32 && seen.Add(row.guid) &&
                    row.native_file_id==18700000 && row.has_original_source_pixels && row.width==1024 && row.height==1024 &&
                    row.depth>0 && row.mipmap_count==11 && (row.graphics_format==100||row.graphics_format==101) &&
                    row.source_sampler!=null && row.subresources!=null &&
                    row.subresources.Length==row.depth*row.mipmap_count && row.source_payload_bytes>0,"ContractRow");
                string asset=AssetDatabase.GUIDToAssetPath(row.guid);
                Need(!String.IsNullOrEmpty(asset),"GuidPath");
                var t=AssetDatabase.LoadAssetAtPath<Texture2DArray>(asset);
                Need(t!=null && AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id) &&
                    String.Equals(g,row.guid,StringComparison.OrdinalIgnoreCase) && id==row.native_file_id,"Identity");
                q.guidFileIdsExact++;
                Need(t.width==row.width && t.height==row.height && t.depth==row.depth &&
                    t.mipmapCount==row.mipmap_count && (int)t.graphicsFormat==row.graphics_format,"ShapeFormat");
                Sampler s=row.source_sampler;
                Need((int)t.filterMode==s.m_FilterMode && t.anisoLevel==s.m_Aniso && Bits(t.mipMapBias)==Bits(s.m_MipBias) &&
                    (int)t.wrapModeU==s.m_WrapU && (int)t.wrapModeV==s.m_WrapV && (int)t.wrapModeW==s.m_WrapW,"Sampler");
                q.samplerFieldsExact+=6;
                if(t.isReadable)q.readableArrays++;else q.unreadableArrays++;
                long bytes=0;
                for(int i=0;i<row.subresources.Length;i++)
                {
                    Subresource sub=row.subresources[i];
                    Need(sub!=null && sub.layer==i/row.mipmap_count && sub.mip==i%row.mipmap_count &&
                        sub.sha256!=null && sub.sha256.Length==64,"SubresourceOrder");
                    int w=Math.Max(1,row.width>>sub.mip),h=Math.Max(1,row.height>>sub.mip);
                    Need(sub.bytes==((w+3)/4)*((h+3)/4)*16,"SubresourceSize");
                    bytes+=sub.bytes;
                    if(t.isReadable)
                    {
                        q.readableSubresources++;
                        var n=t.GetPixelData<byte>(sub.mip,sub.layer);
                        Need(n.Length==sub.bytes && Digest(n.ToArray())==sub.sha256,"ReadableBytes");
                        q.exactReadableSubresources++;
                        q.exactReadableBytes+=sub.bytes;
                    }
                    else q.unreadableSubresources++;
                }
                Need(bytes==row.source_payload_bytes,"PayloadSize");
                if(row.source_storage=="stream"){streamArrays++;q.streamLayers+=row.depth;streamBytes+=bytes;}
                else if(row.source_storage=="inline"){inlineArrays++;q.inlineLayers+=row.depth;inlineBytes+=bytes;}
                else throw new InvalidOperationException("StorageClass");
                q.arrays++;q.layers+=row.depth;q.subresources+=row.subresources.Length;q.sourceBytes+=bytes;
            }
            Need(q.arrays==9 && q.layers==52 && streamArrays==8 && inlineArrays==1 && q.streamLayers==50 &&
                q.inlineLayers==2 && streamBytes==69906400 && inlineBytes==2796256 && q.sourceBytes==72702656 &&
                q.subresources==572 && q.samplerFieldsExact==54 && q.guidFileIdsExact==9 &&
                q.readableSubresources==q.exactReadableSubresources && q.readableSubresources+q.unreadableSubresources==572,"Population");
            q.status="OBSERVED_P03_NATIVE_ARRAY_EDITOR_GUARD_V2";
            return q;
        }
        public static void Validate(){Check();}
        public static void ValidateDiagnostic()
        {
            Safe q;int code=1;
            try
            {
                Need(EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android,"WrongTarget");
                q=Check();code=0;
            }
            catch(Exception e){q=new Safe { unityVersion=Application.unityVersion,failureType=e.GetType().Name };}
            string root=Directory.GetParent(Application.dataPath).FullName;
            string evidence=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(evidence);
            string safe=JsonUtility.ToJson(q,true);
            File.WriteAllText(Path.Combine(evidence,"gt-p03-contract-v2-safe.json"),safe);
            Debug.Log("GT_P03_CONTRACT_V2_EDITOR "+JsonUtility.ToJson(q));
            EditorApplication.Exit(code);
        }
    }
}
#endif
