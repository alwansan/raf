using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;

namespace RaftGT {
    // Only source-derived diagnostic texture assets. No original material
    // or shader asset is changed, and no texture decompression/recompression.
    internal static class DirectNativeTextures {
        [Serializable] sealed class Sampler {
            public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;
        }
        [Serializable] sealed class Item {
            public string raw_file,raw_sha256;
            public int raw_bytes,width,height,mips,format;
            public bool srgb;
            public Sampler source_sampler;
        }
        [Serializable] sealed class Packet {
            public string run_id,candidate_sha256;
            public Item[] items;
        }
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01DirectNativeTextureContract");}
        static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
        static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
        static void Check(Texture2D t,Item x){
            var s=x.source_sampler;
            Need(t!=null&&t.isReadable&&t.width==x.width&&t.height==x.height&&t.mipmapCount==x.mips&&(int)t.format==x.format
                &&(int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits
                &&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w
                &&Hash(t.GetRawTextureData())==x.raw_sha256);
        }
        public static string[] Stage(string privateRoot,string run,string candidate){
            string dir=Path.Combine(privateRoot,"direct-native");
            var p=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(dir,"input.json")));
            Need(p!=null&&p.run_id==run&&p.candidate_sha256==candidate&&p.items!=null&&p.items.Length==12
                &&p.items.Sum(x=>x.mips)==134&&p.items.Sum(x=>x.raw_bytes)==17476520);
            const string folder="Assets/WM01DirectNative";Need(!AssetDatabase.IsValidFolder(folder));AssetDatabase.CreateFolder("Assets","WM01DirectNative");
            var paths=new string[12];
            for(int i=0;i<12;i++){
                var x=p.items[i];var s=x.source_sampler;
                Need(x.raw_file=="native"+i+".raw"&&x.raw_bytes>0&&x.raw_bytes<=32*1024*1024&&x.width>0&&x.width<=4096&&x.height>0&&x.height<=4096&&x.mips>0&&x.mips<=13
                    &&(x.format==10||x.format==12)&&s!=null&&s.filter_mode>=0&&s.filter_mode<=2&&s.aniso>=0&&s.aniso<=16
                    &&s.wrap_u>=0&&s.wrap_u<=3&&s.wrap_v>=0&&s.wrap_v<=3&&s.wrap_w>=0&&s.wrap_w<=3);
                byte[] raw=File.ReadAllBytes(Path.Combine(dir,x.raw_file));Need(raw.Length==x.raw_bytes&&Hash(raw)==x.raw_sha256);
                var t=new Texture2D(x.width,x.height,(TextureFormat)x.format,x.mips,!x.srgb);
                t.name="WM01Native"+i;t.LoadRawTextureData(raw);
                float bias=BitConverter.ToSingle(BitConverter.GetBytes(s.mip_bias_bits),0);Need(!float.IsNaN(bias)&&!float.IsInfinity(bias));
                t.filterMode=(FilterMode)s.filter_mode;t.anisoLevel=s.aniso;t.mipMapBias=bias;
                t.wrapModeU=(TextureWrapMode)s.wrap_u;t.wrapModeV=(TextureWrapMode)s.wrap_v;t.wrapModeW=(TextureWrapMode)s.wrap_w;
                t.Apply(false,false);Check(t,x);
                paths[i]=folder+"/Native"+i+".asset";Need(!File.Exists(paths[i]));AssetDatabase.CreateAsset(t,paths[i]);
            }
            AssetDatabase.SaveAssets();
            for(int i=0;i<12;i++){
                AssetDatabase.ImportAsset(paths[i],ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                Check(AssetDatabase.LoadAssetAtPath<Texture2D>(paths[i]),p.items[i]);
            }
            return paths;
        }
    }
}
