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

// Authored-only direct YAML import differential. No game source, no public
// setter on any imported terrain, no conversion or player build.
public static class MipImportValidation
{
    const string Root="Assets/GTPreloadSentinel";
    const string Terrain=Root+"/terrain.asset";
    static readonly string[] Paths={Root+"/first.png",Root+"/second.png",Root+"/sentinel.png"};
    static readonly string[] Labels={"empty","matched","sentinel_first","sentinel_last","empty_restored"};
    static readonly int[][] Orders={new int[0],new[]{0,1},new[]{2,0},new[]{0,2},new int[0]};
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    [Serializable] public class Phase {
        public string label,sha256,blob,source_sha256;
        public int bytes,public_before,public_after,public_reloaded;
        public bool source_yaml_unchanged,meta_exact,sentinel_dependency_import,sentinel_dependency_saved,sentinel_dependency_reload;
        public bool prototypes_dependency_import,prototypes_dependency_saved,prototypes_dependency_reload;
    }
    [Serializable] public class Receipt {
        public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category="",terrain_guid;
        public string[] texture_guids;
        public long terrain_id;
        public bool private_guard,synthetic_only=true,original_source_read=false,production_integration=false,device=false,XAPK=false;
        public bool rollback_attempted,rollback_bytes_exact,public_setter_used=false;
        public Phase[] phases;
    }
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(x=>x.ToString("x2")));}
    static byte[] Read(string p,int max=32*1024*1024){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=max&&(f.Attributes&FileAttributes.ReparsePoint)==0);return File.ReadAllBytes(p);}
    static void Equal(string p,byte[] b){Need(Read(p).SequenceEqual(b));}
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static void Refresh(){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
    static string TextureIdentity(int i){
        var t=AssetDatabase.LoadMainAssetAtPath(Paths[i]) as Texture2D;
        Need(t!=null&&AssetDatabase.IsMainAsset(t)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&id==2800000&&Regex.IsMatch(g,"^[0-9a-f]{32}$"));
        return AssetDatabase.AssetPathToGUID(Paths[i]);
    }
    static string MakeTexture(int i){
        var t=new Texture2D(8,8,TextureFormat.RGBA32,false,false);
        t.SetPixels32(Enumerable.Repeat(new Color32((byte)(40+i*60),(byte)(190-i*50),120,255),64).ToArray());
        t.Apply();File.WriteAllBytes(Paths[i],t.EncodeToPNG());UnityEngine.Object.DestroyImmediate(t);Import(Paths[i]);
        var imp=AssetImporter.GetAtPath(Paths[i]) as TextureImporter;Need(imp!=null);
        imp.textureType=TextureImporterType.Default;imp.isReadable=true;imp.sRGBTexture=true;imp.mipmapEnabled=true;
        imp.textureCompression=TextureImporterCompression.Uncompressed;imp.SaveAndReimport();
        return TextureIdentity(i);
    }
    static string Ptr(string g)=>"{fileID: 2800000, guid: "+g+", type: 3}";
    static byte[] Yaml(Receipt r,int[] preload){
        // The same narrow YAML shape whose public direct-import route passed
        // 47013685687. Only this list changes between phases.
        var s=new StringBuilder("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!156 &"+r.terrain_id+"\nTerrainData:\n");
        s.Append("  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_Name: GTAuthored\n  serializedVersion: 5\n  m_DetailDatabase:\n    m_DetailPrototypes:\n");
        foreach(int i in new[]{0,1}){
            s.Append("    - serializedVersion: 2\n      prototype: {fileID: 0}\n      prototypeTexture: ").Append(Ptr(r.texture_guids[i])).Append("\n");
            foreach(string k in new[]{"dryColor","healthyColor"})s.Append("      ").Append(k).Append(": {r: 1, g: 1, b: 1, a: 1}\n");
            foreach(string k in new[]{"holeTestRadius","noiseSpread","minHeight","minWidth"})s.Append("      ").Append(k).Append(": 0.5\n");
            foreach(string k in new[]{"maxHeight","maxWidth"})s.Append("      ").Append(k).Append(": 1\n");
            s.Append("      noiseSeed: 0\n      renderMode: 2\n      useInstancing: 0\n      usePrototypeMesh: 0\n");
        }
        s.Append("    m_PreloadTextureAtlasData:").Append(preload.Length==0?" []\n":"\n");
        foreach(int i in preload)s.Append("    - ").Append(Ptr(r.texture_guids[i])).Append("\n");
        return Utf8.GetBytes(s.ToString());
    }
    static int Observe(Receipt r,out bool sentinel,out bool prototypes){
        var t=AssetDatabase.LoadMainAssetAtPath(Terrain) as TerrainData;
        Need(t!=null&&EditorUtility.IsPersistent(t)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&g==r.terrain_guid&&id==r.terrain_id);
        try{
            var rows=t.detailPrototypes;Need(rows.Length==2);
            for(int i=0;i<2;i++){
                var tex=rows[i].prototypeTexture;
                Need(rows[i].prototype==null&&tex!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out string tg,out long tid)&&
                    tg==r.texture_guids[i]&&tid==2800000&&AssetDatabase.GetAssetPath(tex)==Paths[i]);
            }
            var deps=AssetDatabase.GetDependencies(Terrain,false);
            sentinel=deps.Contains(Paths[2]);prototypes=deps.Contains(Paths[0])&&deps.Contains(Paths[1]);Need(prototypes);
            return rows.Length;
        }finally{Resources.UnloadAsset(t);}
    }
    static Phase Sample(Receipt r,int i,byte[] meta,string priv){
        var p=new Phase{label=Labels[i],blob=Labels[i]+".terrain.bytes"};
        byte[] raw=Yaml(r,Orders[i]);p.source_sha256=Sha(raw);
        File.WriteAllBytes(Terrain,raw);Refresh();Import(Terrain);
        p.public_before=Observe(r,out p.sentinel_dependency_import,out p.prototypes_dependency_import);
        p.source_yaml_unchanged=Read(Terrain).SequenceEqual(raw);
        Need(p.source_yaml_unchanged);Equal(Terrain+".meta",meta);
        // Compare dependency census on the imported YAML, after forced binary
        // persistence, and after explicit reload of the persisted asset.
        AssetDatabase.ForceReserializeAssets(new[]{Terrain},ForceReserializeAssetsOptions.ReserializeAssets);
        p.public_after=Observe(r,out p.sentinel_dependency_saved,out p.prototypes_dependency_saved);
        var saved=Read(Terrain);p.bytes=saved.Length;p.sha256=Sha(saved);
        using(var f=new FileStream(Path.Combine(priv,p.blob),FileMode.CreateNew,FileAccess.Write))f.Write(saved,0,saved.Length);
        Import(Terrain);p.public_reloaded=Observe(r,out p.sentinel_dependency_reload,out p.prototypes_dependency_reload);
        Equal(Terrain,saved);Equal(Terrain+".meta",meta);p.meta_exact=true;
        return p;
    }
    static void Exercise(Receipt r,string priv){
        Need(!Directory.Exists(Root));Directory.CreateDirectory(Root);
        r.phase="author_textures";r.texture_guids=Enumerable.Range(0,3).Select(MakeTexture).ToArray();Need(r.texture_guids.Distinct().Count()==3);
        var paths=Paths.SelectMany(p=>new[]{p,p+".meta"}).ToArray();var before=paths.Select(p=>Read(p)).ToArray();
        r.phase="author_meta";
        var obj=new TerrainData();obj.heightmapResolution=33;obj.size=new Vector3(32,10,32);obj.SetDetailResolution(16,8);
        AssetDatabase.CreateAsset(obj,Terrain);AssetDatabase.SaveAssets();
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)&&id==15600000);
        r.terrain_guid=g;r.terrain_id=id;Resources.UnloadAsset(obj);
        var meta=Read(Terrain+".meta",256*1024);
        Need(Regex.Matches(Utf8.GetString(meta),@"(?m)^guid: "+g+@"\r?$").Count==1&&!r.texture_guids.Contains(g));
        var previous=EditorSettings.serializationMode;
        r.phases=new Phase[5];byte[] baseline=Yaml(r,Orders[0]);
        try{
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            for(int i=0;i<5;i++){r.phase=Labels[i];r.phases[i]=Sample(r,i,meta,priv);}
        }finally{
            string phase=r.phase;r.phase="rollback";r.rollback_attempted=true;
            try{
                File.WriteAllBytes(Terrain,baseline);File.WriteAllBytes(Terrain+".meta",meta);Refresh();Import(Terrain);
                Need(Observe(r,out bool sentinel,out bool prototypes)==2&&!sentinel&&prototypes);
                Equal(Terrain,baseline);Equal(Terrain+".meta",meta);
                for(int i=0;i<paths.Length;i++)Equal(paths[i],before[i]);
                r.rollback_bytes_exact=true;r.phase=phase;
            }finally{EditorSettings.serializationMode=previous;}
        }
        Need(r.phases.All(p=>p!=null)&&r.rollback_bytes_exact);
        r.status="OBSERVED_AUTHORED_PRELOAD_SENTINEL_DIFFERENTIAL";r.phase="complete";
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
        try{
            r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            r.phase="guard";Need(Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            r.private_guard=true;Exercise(r,priv);exit=0;
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        if(r.private_guard){try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n",Utf8);}catch{exit=2;}}
        EditorApplication.Exit(exit);
    }
}
#endif
