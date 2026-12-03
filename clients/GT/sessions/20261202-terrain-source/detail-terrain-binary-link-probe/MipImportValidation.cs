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
using UnityEngine.Experimental.Rendering;
using static TerrainLinkObserver;

public static class MipImportValidation
{
    const string Dir="Assets/GTBinaryLink";
    const string Png=Dir+"/selected.png", Other=Dir+"/retained.png",
        Native=Dir+"/selected.asset", Terrain=Dir+"/terrain.asset";
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    [Serializable] sealed class Snapshot
    {
        public string label,sha256,representation;
        public int public_links;
        public bool selected_dependency,retained_dependency,wrong_dependency_absent;
    }
    [Serializable] sealed class Receipt
    {
        public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category="",route="unobserved";
        public bool private_guard,synthetic_only=true,unity=false,original_source_read=false,
          original_terrain_links_loaded=false,production_integration=false,device=false,XAPK=false;
        public bool terrain_identity_exact,selected_native_storage_exact,selected_native_guid_unique,
          native_meta_main_id_exact,other_bytes_exact,rollback_attempted,rollback_bytes_exact,
          baseline_properties_absent,public_setter_used,terrain_bytes_unchanged_before_setter;
        public int direct_native_links=-1,baseline_links,candidate_links,restored_links;
        // Authored identities and hashes are private inputs to the independent reader.
        public string selected_guid,retained_guid,terrain_guid;
        public long terrain_id,texture_id;
        public Snapshot baseline,candidate,restored;
    }
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=System.Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static void Refresh(){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
    static byte[] Read(string p,int max=32*1024*1024){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=max);return File.ReadAllBytes(p);}
    static void Equal(string p,byte[] x){Need(Read(p).SequenceEqual(x));}
    static string Sha(byte[] x){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(x).Select(v=>v.ToString("x2")));}
    static void Remove(string p){if(File.Exists(p))File.Delete(p);}
    static Texture2D Tex(string p){var t=AssetDatabase.LoadAssetAtPath<Texture2D>(p);Need(t!=null);return t;}
    static Expected Identity(string p,bool native=false)
    {
        var t=Tex(p);Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)
            &&Regex.IsMatch(g,"^[0-9a-f]{32}$")&&id==2800000);
        var e=new Expected{Guid=g,Path=p,LocalId=id,Native=native};Pointer(t,e);return e;
    }
    static void MakePng(string p,Color32 c)
    {
        var t=new Texture2D(8,8,TextureFormat.RGBA32,false,false);
        t.SetPixels32(Enumerable.Repeat(c,64).ToArray());t.Apply();File.WriteAllBytes(p,t.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(t);Import(p);
        var imp=AssetImporter.GetAtPath(p) as TextureImporter;Need(imp!=null);
        imp.textureType=TextureImporterType.Default;imp.isReadable=true;imp.mipmapEnabled=true;
        imp.sRGBTexture=true;imp.textureCompression=TextureImporterCompression.Uncompressed;imp.SaveAndReimport();
    }
    static DetailPrototype Row(Texture2D t)=>new DetailPrototype{prototypeTexture=t,
        renderMode=DetailRenderMode.GrassBillboard,minWidth=0.5f,maxWidth=1f,
        minHeight=0.5f,maxHeight=1f,noiseSpread=0.1f};
    static TerrainData Load(Receipt r)
    {
        var t=AssetDatabase.LoadAssetAtPath<TerrainData>(Terrain);
        Need(t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)
             &&g==r.terrain_guid&&id==r.terrain_id&&EditorUtility.IsPersistent(t));
        return t;
    }
    static int Public(TerrainData t,Expected a,Expected b)
    {
        var rows=t.detailPrototypes;Need(rows.Length==2);
        int n=0;
        // Count matches independently; an unavailable native row is a diagnostic.
        try{Pointer(rows[0].prototypeTexture,a);n++;}catch(InvalidOperationException){}
        try{Pointer(rows[1].prototypeTexture,b);n++;}catch(InvalidOperationException){}
        return n;
    }
    static string Representation(byte[] raw)
    {
        try{return Utf8.GetString(raw).StartsWith("%YAML",StringComparison.Ordinal)?"yaml":"other_utf8";}
        catch(DecoderFallbackException){return "non_utf8";}
    }
    static Snapshot Capture(Receipt r,string label,string priv,Expected a,Expected b)
    {
        Need(label=="A"||label=="B"||label=="A_prime");
        var t=Load(r);int n=Public(t,a,b);Resources.UnloadAsset(t);
        var bytes=Read(Terrain);var deps=AssetDatabase.GetDependencies(Terrain,false);
        var snap=new Snapshot{label=label,sha256=Sha(bytes),representation=Representation(bytes),public_links=n,
            selected_dependency=deps.Contains(a.Path),retained_dependency=deps.Contains(b.Path),
            wrong_dependency_absent=!deps.Contains(a.Native?Png:Native)};
        File.WriteAllBytes(Path.Combine(priv,label+".terrain.bytes"),bytes);
        return snap;
    }
    static byte[] Raw()
    {
        var bytes=new byte[112];
        for(int i=0;i<bytes.Length;i+=16){bytes[i]=255;bytes[i+1]=255;bytes[i+8]=0;bytes[i+9]=248;}
        return bytes;
    }
    static void Rebind(string p,string oldGuid,string newGuid)
    {
        string s=Utf8.GetString(Read(p,256*1024));Need(oldGuid!=newGuid&&
            Regex.IsMatch(oldGuid,"^[0-9a-f]{32}$")&&Regex.Matches(s,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
            Regex.Matches(s,@"(?m)^NativeFormatImporter:\s*$").Count==1);
        string next=s.Replace("guid: "+oldGuid,"guid: "+newGuid);
        Need(next!=s&&next.Length==s.Length);File.WriteAllBytes(p,Utf8.GetBytes(next));
    }
    static void Exercise(Receipt r,string priv)
    {
        r.phase="author";Need(!Directory.Exists(Dir));Directory.CreateDirectory(Dir);
        EditorSettings.serializationMode=SerializationMode.ForceText;
        MakePng(Png,new Color32(240,40,40,255));MakePng(Other,new Color32(40,240,40,255));
        var a=Identity(Png);var u=Identity(Other);Need(a.Guid!=u.Guid);
        r.selected_guid=a.Guid;r.retained_guid=u.Guid;r.texture_id=a.LocalId;
        var t=new TerrainData();t.heightmapResolution=33;t.size=new Vector3(32,10,32);
        t.SetDetailResolution(16,8);t.detailPrototypes=new[]{Row(Tex(Png)),Row(Tex(Other))};
        AssetDatabase.CreateAsset(t,Terrain);AssetDatabase.SaveAssets();
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string tg,out long tid)&&tid!=0);
        r.terrain_guid=tg;r.terrain_id=tid;r.terrain_identity_exact=true;
        Resources.UnloadAsset(t);Import(Terrain);t=Load(r);
        var so=new SerializedObject(t);so.Update();
        r.baseline_properties_absent=so.FindProperty("m_DetailDatabase")==null&&
            so.FindProperty(PrototypePath)==null&&so.FindProperty(PreloadPath)==null;
        Resources.UnloadAsset(t);
        r.phase="baseline_A";r.baseline=Capture(r,"A",priv,a,u);r.baseline_links=r.baseline.public_links;
        Need(r.baseline_links==2&&r.baseline.selected_dependency&&r.baseline.retained_dependency&&r.baseline.wrong_dependency_absent);
        var tb=Read(Terrain);var tm=Read(Terrain+".meta");var pb=Read(Png);var pm=Read(Png+".meta");
        var ub=Read(Other);var um=Read(Other+".meta");
        Texture2D created=null;
        try
        {
            r.phase="remove_selected_png";Need(AssetDatabase.DeleteAsset(Png));Refresh();
            Need(!File.Exists(Png)&&!File.Exists(Png+".meta")&&
                String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Png,AssetPathToGUIDOptions.OnlyExistingAssets))&&
                AssetDatabase.LoadAssetAtPath<Texture2D>(Png)==null);
            string oldPath=AssetDatabase.GUIDToAssetPath(a.Guid);Need(String.IsNullOrEmpty(oldPath)||oldPath==Png);
            r.phase="create_native";var raw=Raw();
            created=new Texture2D(8,8,TextureFormat.DXT5,4,false);created.name="selected";
            created.LoadRawTextureData(raw);created.Apply(false,false);
            Need(created.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
            AssetDatabase.CreateAsset(created,Native);AssetDatabase.SaveAssets();
            string generated=AssetDatabase.AssetPathToGUID(Native);Resources.UnloadAsset(created);created=null;
            r.phase="rebind_native";Rebind(Native+".meta",generated,a.Guid);Refresh();Import(Native);
            var b=Identity(Native,true);Need(b.Guid==a.Guid&&b.LocalId==a.LocalId);
            var saved=Tex(Native);Need(saved.width==8&&saved.height==8&&saved.mipmapCount==4&&
                saved.format==TextureFormat.DXT5&&saved.isReadable&&GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)&&
                saved.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
            r.selected_native_storage_exact=true;
            r.selected_native_guid_unique=AssetDatabase.GUIDToAssetPath(a.Guid)==Native&&
                String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Png,AssetPathToGUIDOptions.OnlyExistingAssets));
            string meta=Utf8.GetString(Read(Native+".meta",256*1024));
            r.native_meta_main_id_exact=Regex.Matches(meta,@"(?m)^  mainObjectFileID: 2800000\r?$").Count==1;
            Need(r.selected_native_guid_unique&&r.native_meta_main_id_exact);
            r.phase="direct_reimport";r.terrain_bytes_unchanged_before_setter=Read(Terrain).SequenceEqual(tb);
            Need(r.terrain_bytes_unchanged_before_setter);Import(Terrain);t=Load(r);
            r.direct_native_links=Public(t,b,u);Resources.UnloadAsset(t);
            Equal(Terrain,tb);Equal(Terrain+".meta",tm);
            // B0 preserves original bytes if same-GUID import resolves. B1
            // authors a distinct synthetic-only public setter control otherwise.
            if(r.direct_native_links!=2)
            {
                r.phase="public_setter_control";t=Load(r);
                t.detailPrototypes=new[]{Row(Tex(Native)),Row(Tex(Other))};
                EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();r.public_setter_used=true;
                Resources.UnloadAsset(t);Import(Terrain);
            }
            r.phase="candidate_B";r.candidate=Capture(r,"B",priv,b,u);r.candidate_links=r.candidate.public_links;
            Need(r.candidate_links==2&&r.candidate.selected_dependency&&r.candidate.retained_dependency&&r.candidate.wrong_dependency_absent);
            if(!r.public_setter_used)Equal(Terrain,tb);
            Equal(Other,ub);Equal(Other+".meta",um);r.other_bytes_exact=true;
            r.route=r.public_setter_used?"synthetic_public_setter_required":"same_guid_direct_import";
            Resources.UnloadAsset(saved);
        }
        finally
        {
            string phase=r.phase;r.phase="restore";r.rollback_attempted=true;
            if(created!=null)Resources.UnloadAsset(created);
            Remove(Native);Remove(Native+".meta");
            File.WriteAllBytes(Png,pb);File.WriteAllBytes(Png+".meta",pm);
            File.WriteAllBytes(Terrain,tb);File.WriteAllBytes(Terrain+".meta",tm);
            Refresh();Import(Png);Import(Terrain);
            var restored=Identity(Png);Need(restored.Guid==a.Guid&&restored.LocalId==a.LocalId);
            r.restored=Capture(r,"A_prime",priv,a,u);r.restored_links=r.restored.public_links;
            Equal(Png,pb);Equal(Png+".meta",pm);Equal(Terrain,tb);Equal(Terrain+".meta",tm);
            Equal(Other,ub);Equal(Other+".meta",um);
            Need(!File.Exists(Native)&&!File.Exists(Native+".meta")&&r.restored_links==2&&
                r.restored.selected_dependency&&r.restored.retained_dependency&&r.restored.wrong_dependency_absent);
            r.rollback_bytes_exact=true;r.phase=phase;
        }
        Need(r.baseline_links==2&&r.candidate_links==2&&r.restored_links==2&&r.rollback_bytes_exact);
        r.status="OBSERVED_SYNTHETIC_BINARY_PUBLIC_LINK_ABA";r.phase="complete";
    }
    public static void Run()
    {
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
        try
        {
            r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&
                SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            r.phase="guard";Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
            r.private_guard=true;r.unity=true;Exercise(r,priv);exit=0;
        }
        catch(Exception e){r.failure_category=e.GetType().Name;}
        try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
