#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;

// Standalone diagnostic copies only; no original TerrainData, source GUID,
// setter, asset build, scene or player. Preserve the private wrapper entry.
public static class MipImportValidation {
    const string Root="Assets/GTAlphaStandalone";
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    [Serializable] public class Ints {
        public int m_Width,m_Height,m_TextureFormat,m_MipCount,m_CompleteImageSize,m_ImageCount;
    }
    [Serializable] public class Sampler {
        public int m_FilterMode,m_Aniso,m_MipBias,m_WrapU,m_WrapV,m_WrapW;
    }
    [Serializable] public class Extra {public int m_ColorSpace,m_TextureDimension,m_IsReadable;}
    [Serializable] public class Item {
        public int index,asset_bytes,raw_bytes;public long file_id;
        public string guid,asset_sha256,meta_sha256,raw_sha256;
        public Ints integers;public Sampler sampler;public Extra extra;
    }
    [Serializable] public class Input {public string run_id;public Item[] items;}
    [Serializable] public class Row {
        public int index,saved_bytes;public string state="import_rejected",saved_sha256;
        public bool public_exact;
        public string phase="not_reached";
    }
    [Serializable] public class Receipt {
        public string run_id,input_sha256,status="INCONCLUSIVE",unity_version,backend;
        public bool private_guard,cleanup_exact,production_integration=false,original_terrain_links_loaded=false;
        public Row[] items;
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(v=>v.ToString("x2")));}
    static byte[] Read(string p,int limit=128*1024*1024){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=limit&&(f.Attributes&FileAttributes.ReparsePoint)==0);return File.ReadAllBytes(p);}
    static void Match(string p,string hash){Need(Sha(Read(p))==hash);}
    static void WriteNew(string p,byte[] raw){using(var f=new FileStream(p,FileMode.CreateNew,FileAccess.Write))f.Write(raw,0,raw.Length);}
    static int Bits(float f)=>BitConverter.ToInt32(BitConverter.GetBytes(f),0);
    static void Validate(Input cfg,string run,string priv){
        Need(cfg!=null&&cfg.run_id==run&&cfg.items!=null&&cfg.items.Length==66&&!Directory.Exists(Root));
        Need(cfg.items.Select(x=>x.guid).Distinct().Count()==66);
        long total=0;
        for(int i=0;i<66;i++){
            var x=cfg.items[i];string l="a"+i.ToString("D2");
            Need(x!=null&&x.index==i&&x.file_id!=0&&Regex.IsMatch(x.guid,"^[0-9a-f]{32}$")&&x.integers!=null&&x.sampler!=null&&x.extra!=null);
            Need(x.raw_bytes>0&&x.raw_bytes<=64*1024*1024&&x.extra.m_TextureDimension==2&&(x.extra.m_IsReadable==0||x.extra.m_IsReadable==1));
            byte[] raw=Read(Path.Combine(priv,l+".asset.bytes"));total+=raw.Length;
            Need(raw.Length==x.asset_bytes&&Sha(raw)==x.asset_sha256);
            string yaml=Utf8.GetString(raw);
            Need(yaml.StartsWith("%YAML 1.1")&&Regex.Matches(yaml,@"(?m)^--- !u!").Count==1&&
                Regex.IsMatch(yaml,@"(?m)^--- !u!28 &"+x.file_id+@"\r?$"));
            Match(Path.Combine(priv,l+".meta.bytes"),x.meta_sha256);
        }
        Need(total<=512L*1024*1024);
    }
    static void Observe(string path,Item x){
        var t=AssetDatabase.LoadMainAssetAtPath(path) as Texture2D;
        Need(t!=null&&AssetDatabase.IsMainAsset(t)&&EditorUtility.IsPersistent(t)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&
            g==x.guid&&id==x.file_id&&AssetDatabase.GUIDToAssetPath(g)==path);
        try{
            var z=x.integers;var s=x.sampler;var e=x.extra;
            Need(t.width==z.m_Width&&t.height==z.m_Height&&(int)t.format==z.m_TextureFormat&&t.mipmapCount==z.m_MipCount&&
                (int)t.dimension==e.m_TextureDimension&&t.isReadable==(e.m_IsReadable==1)&&
                (int)t.filterMode==s.m_FilterMode&&t.anisoLevel==s.m_Aniso&&Bits(t.mipMapBias)==s.m_MipBias&&
                (int)t.wrapModeU==s.m_WrapU&&(int)t.wrapModeV==s.m_WrapV&&(int)t.wrapModeW==s.m_WrapW);
            if(t.isReadable){var raw=t.GetRawTextureData<byte>().ToArray();Need(raw.Length==x.raw_bytes&&Sha(raw)==x.raw_sha256);}
        }finally{Resources.UnloadAsset(t);}
    }
    static Row Exercise(Item x,string priv){
        var r=new Row{index=x.index};string label="a"+x.index.ToString("D2"),path=Root+"/"+label+".asset";
        try{
            r.phase="serialization_text";EditorSettings.serializationMode=SerializationMode.ForceText;
            Need(EditorSettings.serializationMode==SerializationMode.ForceText);
            r.phase="write_asset";File.WriteAllBytes(path,Read(Path.Combine(priv,label+".asset.bytes")));
            r.phase="write_meta";File.WriteAllBytes(path+".meta",Read(Path.Combine(priv,label+".meta.bytes"),256*1024));
            r.phase="import_call";AssetDatabase.ImportAsset(path,Sync);
            r.phase="asset_hash";Match(path,x.asset_sha256);
            r.phase="meta_hash";Match(path+".meta",x.meta_sha256);
            r.state="public_metadata_rejected";r.phase="public_observe";Observe(path,x);r.public_exact=true;
            r.state="save_rejected";r.phase="serialization_binary";EditorSettings.serializationMode=SerializationMode.ForceBinary;
            Need(EditorSettings.serializationMode==SerializationMode.ForceBinary);
            r.phase="force_save";AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
            r.phase="reload";AssetDatabase.ImportAsset(path,Sync);
            r.phase="saved_public_observe";Observe(path,x);
            r.phase="saved_meta_hash";Match(path+".meta",x.meta_sha256);
            r.phase="saved_read";var raw=Read(path);r.saved_bytes=raw.Length;r.saved_sha256=Sha(raw);
            r.phase="saved_write";WriteNew(Path.Combine(priv,label+".saved.bytes"),raw);r.state="saved";r.phase="complete";
        }catch(Exception){}
        finally{
            try{
                EditorSettings.serializationMode=SerializationMode.ForceText;
                Need(EditorSettings.serializationMode==SerializationMode.ForceText);
                if(File.Exists(path)||File.Exists(path+".meta")){
                    if(!AssetDatabase.DeleteAsset(path)){
                        if(File.Exists(path))File.Delete(path);if(File.Exists(path+".meta"))File.Delete(path+".meta");
                        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                    }
                }
                Need(!File.Exists(path)&&!File.Exists(path+".meta"));
            }catch{r.state="cleanup_rejected";r.phase="cleanup";}
        }
        return r;
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
        try{
            Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            Need(Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            r.private_guard=true;
            byte[] raw=Read(Path.Combine(priv,"input.json"),256*1024);r.input_sha256=Sha(raw);
            var cfg=JsonUtility.FromJson<Input>(Utf8.GetString(raw));Validate(cfg,run,priv);
            var previous=EditorSettings.serializationMode;
            Directory.CreateDirectory(Root);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            try{
                EditorSettings.serializationMode=SerializationMode.ForceText;r.items=new Row[66];
                for(int i=0;i<66;i++)r.items[i]=Exercise(cfg.items[i],priv);
            }finally{
                EditorSettings.serializationMode=previous;
                if(AssetDatabase.IsValidFolder(Root))Need(AssetDatabase.DeleteAsset(Root));
                else if(Directory.Exists(Root))Directory.Delete(Root,true);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                r.cleanup_exact=!Directory.Exists(Root)&&!File.Exists(Root+".meta");Need(r.cleanup_exact);
            }
            r.status="OBSERVED_STANDALONE_ALPHA";exit=0;
        }catch(Exception){}
        if(r.private_guard)try{WriteNew(Path.Combine(priv,"receipt.json"),Utf8.GetBytes(JsonUtility.ToJson(r,true)+"\n"));}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
