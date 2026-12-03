#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Authored TerrainData only. No original assets and no setter after baseline creation.
public static class MipImportValidation {
    const string Root="Assets/GTAlphaLocalLinkFixture";
    const string Baseline=Root+"/terrain.asset",Copy=Root+"/copy.asset";
    const int Resolution=32,Layers=5;
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    [Serializable] public class Alpha {
        public long id;public int width,height,format,mips,raw_bytes;
        public bool readable;public string raw_sha256="";
    }
    [Serializable] public class Sample {
        public string guid;public long terrain_id;public Alpha[] alpha;
        public int weights_verified,layer_count;
    }
    [Serializable] public class Saved {
        public int bytes;public string sha256;public Sample sample;
    }
    [Serializable] public class Receipt {
        public string run_id,status="INCONCLUSIVE",phase="start",unity_version,backend,authored_representation;
        public bool private_guard,cleanup_exact,baseline_unchanged,copy_asset_exact,copy_meta_exact,original_inputs=false,production_integration=false;
        public bool setter_after_authoring=false;
        public int authored_bytes,copy_import_bytes;
        public string authored_sha256,copy_import_sha256;
        public Sample authored,copy_import;
        public Saved baseline_saved,copy_saved;
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException();}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(x=>x.ToString("x2")));}
    static byte[] Read(string p,int max=16*1024*1024){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=max&&(f.Attributes&FileAttributes.ReparsePoint)==0);return File.ReadAllBytes(p);}
    static void New(string p,byte[] b){using(var f=new FileStream(p,FileMode.CreateNew,FileAccess.Write))f.Write(b,0,b.Length);}
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static void Mode(SerializationMode m){EditorSettings.serializationMode=m;Need(EditorSettings.serializationMode==m);}
    static int WeightLayer(int x,int y)=>(x+3*y)%Layers;
    static TerrainLayer[] AuthorLayers(){
        var a=new TerrainLayer[Layers];
        for(int i=0;i<Layers;i++){
            var t=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
            t.SetPixels32(Enumerable.Repeat(new Color32((byte)(29+i*31),90,180,255),4).ToArray());t.Apply(false,false);
            AssetDatabase.CreateAsset(t,Root+"/diffuse"+i+".asset");
            var l=new TerrainLayer();l.diffuseTexture=t;l.tileSize=new Vector2(4,4);
            AssetDatabase.CreateAsset(l,Root+"/layer"+i+".terrainlayer");a[i]=l;
        }
        return a;
    }
    static void Author(){
        Mode(SerializationMode.ForceText);
        var t=new TerrainData();t.heightmapResolution=33;t.size=new Vector3(32,10,32);
        t.alphamapResolution=Resolution;t.terrainLayers=AuthorLayers();
        AssetDatabase.CreateAsset(t,Baseline);
        var w=new float[Resolution,Resolution,Layers];
        for(int y=0;y<Resolution;y++)for(int x=0;x<Resolution;x++)w[y,x,WeightLayer(x,y)]=1f;
        t.SetAlphamaps(0,0,w);EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();
        AssetDatabase.ForceReserializeAssets(new[]{Baseline},ForceReserializeAssetsOptions.ReserializeAssets);
        Import(Baseline);
    }
    static Sample Observe(string path,Receipt receipt,string prefix){
        receipt.phase=prefix+"_terrain_identity";
        var t=AssetDatabase.LoadMainAssetAtPath(path) as TerrainData;
        Need(t!=null&&AssetDatabase.IsMainAsset(t)&&EditorUtility.IsPersistent(t));
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string guid,out long tid)&&tid!=0&&Regex.IsMatch(guid,"^[0-9a-f]{32}$"));
        Need(AssetDatabase.GUIDToAssetPath(guid)==path&&t.alphamapResolution==Resolution&&t.alphamapLayers==Layers);
        try{
            receipt.phase=prefix+"_weights";var w=t.GetAlphamaps(0,0,Resolution,Resolution);
            Need(w.GetLength(0)==Resolution&&w.GetLength(1)==Resolution&&w.GetLength(2)==Layers);
            int count=0;
            for(int y=0;y<Resolution;y++)for(int x=0;x<Resolution;x++)for(int k=0;k<Layers;k++){
                Need(Math.Abs(w[y,x,k]-(k==WeightLayer(x,y)?1f:0f))<=1e-6f);count++;
            }
            receipt.phase=prefix+"_alpha_population";var tex=t.alphamapTextures;Need(tex!=null&&tex.Length==2);
            var rows=new Alpha[2];
            for(int i=0;i<2;i++){
                receipt.phase=prefix+"_alpha_identity";var a=tex[i];Need(a!=null&&EditorUtility.IsPersistent(a)&&!AssetDatabase.IsMainAsset(a));
                Need(AssetDatabase.GetAssetPath(a)==path);
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(a,out string g,out long id)&&g==guid&&id!=0&&id!=tid);
                Need(a.width==Resolution&&a.height==Resolution&&a.mipmapCount>=1);
                var r=new Alpha{id=id,width=a.width,height=a.height,format=(int)a.format,mips=a.mipmapCount,readable=a.isReadable};
                receipt.phase=prefix+"_alpha_payload";if(a.isReadable){var b=a.GetRawTextureData<byte>().ToArray();Need(b.Length>0);r.raw_bytes=b.Length;r.raw_sha256=Sha(b);}
                rows[i]=r;
            }
            Need(rows[0].id!=rows[1].id);
            return new Sample{guid=guid,terrain_id=tid,alpha=rows,weights_verified=count,layer_count=Layers};
        }finally{Resources.UnloadAsset(t);}
    }
    static void EqualSamples(Sample a,Sample b,bool sameGuid){
        Need(a.terrain_id==b.terrain_id&&(sameGuid?a.guid==b.guid:a.guid!=b.guid)&&a.weights_verified==b.weights_verified&&a.layer_count==b.layer_count);
        for(int i=0;i<2;i++){
            var x=a.alpha[i];var y=b.alpha[i];
            Need(x.id==y.id&&x.width==y.width&&x.height==y.height&&x.format==y.format&&x.mips==y.mips&&x.readable==y.readable&&x.raw_bytes==y.raw_bytes&&x.raw_sha256==y.raw_sha256);
        }
    }
    static Saved Persist(string path,string priv,string label,Sample before,Receipt receipt){
        receipt.phase=label+"_force_binary";
        Mode(SerializationMode.ForceBinary);
        AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
        Import(path);var sample=Observe(path,receipt,label+"_saved");receipt.phase=label+"_saved_equal";EqualSamples(before,sample,true);
        byte[] raw=Read(path);New(Path.Combine(priv,label+".saved.bytes"),raw);
        return new Saved{bytes=raw.Length,sha256=Sha(raw),sample=sample};
    }
    static byte[] CopyMeta(byte[] bytes,string oldGuid,string newGuid){
        string s=Utf8.GetString(bytes),pattern=@"(?m)^guid: "+Regex.Escape(oldGuid)+@"(?=\r?$)";
        Need(Regex.Matches(s,pattern).Count==1);return Utf8.GetBytes(Regex.Replace(s,pattern,"guid: "+newGuid));
    }
    static void Exercise(Receipt r,string priv){
        Need(!Directory.Exists(Root)&&!File.Exists(Root+".meta"));
        Directory.CreateDirectory(Root);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        r.phase="author";Author();r.authored=Observe(Baseline,r,"author");
        r.phase="author_capture";var authored=Read(Baseline);var meta=Read(Baseline+".meta",262144);
        r.authored_bytes=authored.Length;r.authored_sha256=Sha(authored);
        New(Path.Combine(priv,"authored.input.bytes"),authored);New(Path.Combine(priv,"authored.meta.bytes"),meta);
        r.authored_representation=authored.Take(9).SequenceEqual(Encoding.ASCII.GetBytes("%YAML 1.1"))?"yaml":"non_yaml";
        r.phase="baseline_persist";r.baseline_saved=Persist(Baseline,priv,"baseline",r.authored,r);
        Need(Read(Baseline+".meta",262144).SequenceEqual(meta));
        byte[] saved=Read(Baseline);
        r.phase="copy_import";Mode(SerializationMode.ForceText);
        string guid=Sha(Utf8.GetBytes("GT_ALPHA_LOCAL:"+r.run_id)).Substring(0,32);
        Need(guid!=r.authored.guid&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid)));
        var cm=CopyMeta(meta,r.authored.guid,guid);
        New(Copy,authored);New(Copy+".meta",cm);
        Need(Read(Copy).SequenceEqual(authored)&&Read(Copy+".meta",262144).SequenceEqual(cm));
        Import(Copy);
        r.phase="copy_capture";var imported=Read(Copy);var importedMeta=Read(Copy+".meta",262144);
        r.copy_import_bytes=imported.Length;r.copy_import_sha256=Sha(imported);
        New(Path.Combine(priv,"copy.import.bytes"),imported);New(Path.Combine(priv,"copy.meta.bytes"),importedMeta);
        r.copy_asset_exact=imported.SequenceEqual(authored);r.copy_meta_exact=importedMeta.SequenceEqual(cm);
        Need(r.copy_meta_exact);
        r.phase="copy_observe";r.copy_import=Observe(Copy,r,"copy");Need(r.copy_import.guid==guid);EqualSamples(r.authored,r.copy_import,false);
        r.phase="copy_persist";r.copy_saved=Persist(Copy,priv,"copy",r.copy_import,r);
        Need(Read(Copy+".meta",262144).SequenceEqual(cm));
        r.phase="baseline_rehash";r.baseline_unchanged=Read(Baseline).SequenceEqual(saved)&&Read(Baseline+".meta",262144).SequenceEqual(meta);
        Need(r.baseline_unchanged);
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
        try{
            Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            Need(Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            r.private_guard=true;var previous=EditorSettings.serializationMode;
            try{Exercise(r,priv);}
            finally{
                EditorSettings.serializationMode=previous;
                if(AssetDatabase.IsValidFolder(Root))Need(AssetDatabase.DeleteAsset(Root));else if(Directory.Exists(Root))Directory.Delete(Root,true);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                r.cleanup_exact=!Directory.Exists(Root)&&!File.Exists(Root+".meta");Need(r.cleanup_exact);
            }
            r.status="OBSERVED_AUTHORED_ALPHA_LOCAL_LINK";r.phase="complete";exit=0;
        }catch{}
        if(r.private_guard)try{New(Path.Combine(priv,"receipt.json"),Utf8.GetBytes(JsonUtility.ToJson(r,true)+"\n"));}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
