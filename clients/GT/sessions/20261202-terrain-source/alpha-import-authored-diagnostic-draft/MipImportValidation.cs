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

// Authored-only diagnostic. Not an acceptance gate or an original import.
public static class MipImportValidation {
    const string Root="Assets/GTAlphaAuthoredImportDiagnostic";
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    static readonly byte[] Pixels={17,31,47,255,61,79,97,223,113,127,149,191,167,181,199,159};
    [Serializable] public class Row {
        public bool force_binary,adapter_meta,copied_pair_exact,import_returned,asset_exact,meta_exact,public_identity,raw_payload,cleanup_exact;
        public string first_state="not_reached";
    }
    [Serializable] public class Receipt {
        public string run_id,status="INCONCLUSIVE",unity_version,backend;
        public bool private_guard,baseline_text,baseline_identity,cleanup_exact,original_inputs=false,production_integration=false;
        public Row[] rows;
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException();}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static byte[] Read(string path,int max=1048576){var f=new FileInfo(path);Need(f.Exists&&f.Length>0&&f.Length<=max&&(f.Attributes&FileAttributes.ReparsePoint)==0);return File.ReadAllBytes(path);}
    static bool EqualFile(string p,byte[] raw){try{return Read(p).SequenceEqual(raw);}catch{return false;}}
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(v=>v.ToString("x2")));}
    static void New(string p,byte[] b){using(var f=new FileStream(p,FileMode.CreateNew,FileAccess.Write))f.Write(b,0,b.Length);}
    static bool Identity(Texture2D t,string path,string guid,long id){
        return t!=null&&AssetDatabase.IsMainAsset(t)&&EditorUtility.IsPersistent(t)&&
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long n)&&g==guid&&n==id&&
            AssetDatabase.GUIDToAssetPath(g)==path&&t.width==2&&t.height==2&&t.format==TextureFormat.RGBA32&&t.mipmapCount==1&&t.isReadable;
    }
    static bool Raw(Texture2D t){return t!=null&&t.isReadable&&t.GetRawTextureData<byte>().ToArray().SequenceEqual(Pixels);}
    static byte[] AdapterMeta(string g,long fid){
        return Utf8.GetBytes("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: "+fid.ToString(System.Globalization.CultureInfo.InvariantCulture)+"\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n");
    }
    static byte[] UnityMeta(byte[] baseline,string oldGuid,string guid){
        string s=Utf8.GetString(baseline);
        string pattern=@"(?m)^guid: "+Regex.Escape(oldGuid)+@"(?=\r?$)";
        Need(Regex.Matches(s,pattern).Count==1);
        return Utf8.GetBytes(Regex.Replace(s,pattern,"guid: "+guid));
    }
    static void Remove(string path){
        if(File.Exists(path)||File.Exists(path+".meta")){
            if(!AssetDatabase.DeleteAsset(path)){
                if(File.Exists(path))File.Delete(path);
                if(File.Exists(path+".meta"))File.Delete(path+".meta");
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            }
        }
        Need(!File.Exists(path)&&!File.Exists(path+".meta"));
    }
    static Row Probe(int i,string run,byte[] asset,byte[] baselineMeta,string baselineGuid,long fid){
        var r=new Row{force_binary=(i&2)!=0,adapter_meta=(i&1)!=0};
        string path=Root+"/copy"+i+".asset";
        string guid=Sha(Utf8.GetBytes("GT_AUTHORED_IMPORT:"+run+":"+i)).Substring(0,32);
        try{
            EditorSettings.serializationMode=r.force_binary?SerializationMode.ForceBinary:SerializationMode.ForceText;
            r.first_state="guid_collision";Need(guid!=baselineGuid&&guid!=new string('0',32)&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid)));
            r.first_state="prepare_meta";byte[] meta=r.adapter_meta?AdapterMeta(guid,fid):UnityMeta(baselineMeta,baselineGuid,guid);
            r.first_state="write_asset";New(path,asset);
            r.first_state="write_meta";New(path+".meta",meta);
            r.first_state="preimport_pair";r.copied_pair_exact=EqualFile(path,asset)&&EqualFile(path+".meta",meta);Need(r.copied_pair_exact);
            r.first_state="import_call";AssetDatabase.ImportAsset(path,Sync);r.import_returned=true;
            // Both hash observations are independent. Never rewrite a mismatch.
            r.asset_exact=EqualFile(path,asset);r.meta_exact=EqualFile(path+".meta",meta);
            r.first_state=!r.asset_exact?"asset_hash":!r.meta_exact?"meta_hash":"public_identity";
            // Read-only observation, even if the exact-byte gate rejected the case.
            try{
                var t=AssetDatabase.LoadMainAssetAtPath(path) as Texture2D;
                r.public_identity=Identity(t,path,guid,fid);r.raw_payload=Raw(t);
                if(t!=null)Resources.UnloadAsset(t);
            }catch{}
            if(r.asset_exact&&r.meta_exact)
                r.first_state=!r.public_identity?"public_identity":!r.raw_payload?"raw_payload":"observed_exact";
        }catch{}
        finally{try{Remove(path);r.cleanup_exact=true;}catch{}}
        return r;
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
        try{
            Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            Need(Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            r.private_guard=true;Need(!Directory.Exists(Root)&&!File.Exists(Root+".meta"));
            var previous=EditorSettings.serializationMode;
            try{
                Directory.CreateDirectory(Root);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                EditorSettings.serializationMode=SerializationMode.ForceText;
                string path=Root+"/baseline.asset";
                var t=new Texture2D(2,2,TextureFormat.RGBA32,false,true);t.name="GTAuthoredAlpha";
                t.LoadRawTextureData(Pixels);t.Apply(false,false);
                AssetDatabase.CreateAsset(t,path);AssetDatabase.SaveAssets();
                AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
                AssetDatabase.ImportAsset(path,Sync);
                t=AssetDatabase.LoadMainAssetAtPath(path) as Texture2D;
                Need(t!=null);
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long fid)&&fid!=0);
                r.baseline_identity=Identity(t,path,g,fid)&&Raw(t);Need(r.baseline_identity);
                var a=Read(path);var m=Read(path+".meta");
                string yaml=Utf8.GetString(a);
                r.baseline_text=yaml.StartsWith("%YAML 1.1")&&Regex.Matches(yaml,@"(?m)^--- !u!").Count==1&&
                    Regex.IsMatch(yaml,@"(?m)^--- !u!28 &"+fid.ToString(System.Globalization.CultureInfo.InvariantCulture)+@"\r?$");
                Need(r.baseline_text);Resources.UnloadAsset(t);Remove(path);
                r.rows=new Row[4];for(int i=0;i<4;i++)r.rows[i]=Probe(i,run,a,m,g,fid);
                Need(r.rows.All(x=>x!=null&&x.cleanup_exact));
            }finally{
                EditorSettings.serializationMode=previous;
                if(AssetDatabase.IsValidFolder(Root))Need(AssetDatabase.DeleteAsset(Root));
                else if(Directory.Exists(Root))Directory.Delete(Root,true);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                r.cleanup_exact=!Directory.Exists(Root)&&!File.Exists(Root+".meta");Need(r.cleanup_exact);
            }
            r.status="OBSERVED_AUTHORED_IMPORT_DIAGNOSTIC";exit=0;
        }catch{}
        if(r.private_guard)try{New(Path.Combine(priv,"receipt.json"),Utf8.GetBytes(JsonUtility.ToJson(r,true)+"\n"));}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
