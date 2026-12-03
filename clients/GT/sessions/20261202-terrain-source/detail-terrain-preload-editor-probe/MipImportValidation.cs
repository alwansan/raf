#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static TerrainLinkObserver;

// Authored-only discrimination of editor property visibility, persisted YAML
// schema and preload-only dependency. Never load or patch game assets.
public static class MipImportValidation
{
    const string Dir="Assets/GTPreloadProbe";
    const string First=Dir+"/first.png", Second=Dir+"/second.png",
        Sentinel=Dir+"/preload_only.png", Terrain=Dir+"/terrain.asset";
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    static readonly Regex RootRx=new Regex(@"(?m)^TerrainData:[ \t]*\r?$");
    static readonly Regex DbRx=new Regex(@"(?m)^  m_DetailDatabase:[ \t]*\r?$");
    static readonly Regex FieldRx=new Regex(@"(?m)^    m_PreloadTextureAtlasData:(?<inline>[^\r\n]*)\r?$");
    static readonly Regex TopRx=new Regex(@"(?m)^  [A-Za-z_][A-Za-z0-9_]*:");
    static readonly Regex ChildRx=new Regex(@"(?m)^    [A-Za-z_][A-Za-z0-9_]*:");
    static readonly Regex AnyFieldRx=new Regex(@"(?m)^[ \t]*m_PreloadTextureAtlasData:");
    static readonly Regex PtrRx=new Regex(@"^ {4,6}- \{fileID: 2800000, guid: ([0-9a-f]{32}), type: 3\}$");

    [Serializable] sealed class Receipt
    {
        public string status="INCONCLUSIVE",phase="start",route="unobserved",run_id,backend,unity_version,failure_category="";
        public string database_property="unobserved",prototype_property="unobserved",preload_property="unobserved",
            preload_relative_property="unobserved",authored_yaml_field="unobserved",reserialized_yaml_field="unobserved",
            injected_property="unobserved";
        public int authored_preload_rows=-1,reserialized_preload_rows=-1,public_before=0,public_after=0,public_restored=0;
        public bool private_guard,synthetic_only=true,unity=false,original_source_read=false,
            original_terrain_links_loaded=false,production_integration=false,device=false,XAPK=false;
        public bool sentinel_absent_before,sentinel_present_after_import,sentinel_present_after_reserialize,
            sentinel_absent_restored,probe_inserted_field,probe_replaced_field,probe_exact_outside_bytes,
            direct_injected_order_equal,reserialized_order_equal,rollback_attempted,rollback_bytes_exact,
            all_three_texture_bytes_exact,terrain_identity_exact,texture_identities_exact;
    }
    sealed class Field
    {
        internal string State="database_unavailable";
        internal int Start,End;
        internal string[] Guids=System.Array.Empty<string>();
        internal bool Admitted=>State=="missing"||State=="empty"||State=="canonical";
    }
    static string Arg(string name)
    {
        var a=Environment.GetCommandLineArgs();int i=System.Array.IndexOf(a,name);
        Need(i>=0&&i+1<a.Length);return a[i+1];
    }
    static byte[] ReadBounded(string path,int limit=16*1024*1024)
    {
        var f=new FileInfo(path);Need(f.Exists&&f.Length>0&&f.Length<=limit);
        return File.ReadAllBytes(path);
    }
    static void Equal(string p,byte[] a){Need(ReadBounded(p).SequenceEqual(a));}
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static void Refresh(){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
    static Texture2D Texture(string p)
    {
        var t=AssetDatabase.LoadAssetAtPath<Texture2D>(p);Need(t!=null);return t;
    }
    static Expected Png(string p,Color32 color)
    {
        var t=new Texture2D(8,8,TextureFormat.RGBA32,false,false);
        t.SetPixels32(Enumerable.Repeat(color,64).ToArray());t.Apply();
        File.WriteAllBytes(p,t.EncodeToPNG());UnityEngine.Object.DestroyImmediate(t);
        Import(p);
        var imp=AssetImporter.GetAtPath(p) as TextureImporter;Need(imp!=null);
        imp.textureType=TextureImporterType.Default;imp.isReadable=true;
        imp.textureCompression=TextureImporterCompression.Uncompressed;imp.sRGBTexture=true;imp.SaveAndReimport();
        var x=Texture(p);
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(x,out string g,out long id)
             &&Regex.IsMatch(g,"^[0-9a-f]{32}$")&&id==2800000);
        var e=new Expected{Guid=g,Path=p,LocalId=id,Native=false};Pointer(x,e);return e;
    }
    static DetailPrototype Row(Texture2D t)
    {
        return new DetailPrototype{prototypeTexture=t,renderMode=DetailRenderMode.GrassBillboard,
            minWidth=0.5f,maxWidth=1f,minHeight=0.5f,maxHeight=1f,noiseSpread=0.1f};
    }
    static TerrainData LoadTerrain(string guid,long id)
    {
        var t=AssetDatabase.LoadAssetAtPath<TerrainData>(Terrain);
        Need(t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long f)
             &&g==guid&&f==id&&EditorUtility.IsPersistent(t));
        return t;
    }
    static int PublicRows(TerrainData t,Expected a,Expected b)
    {
        var rows=t.detailPrototypes;Need(rows.Length==2);
        Pointer(rows[0].prototypeTexture,a);Pointer(rows[1].prototypeTexture,b);
        return rows.Length;
    }
    static string PropertyKind(SerializedProperty p)
    {
        if(p==null)return "absent";
        if(!p.isArray)return "not_array";
        if(p.arraySize<0||p.arraySize>4096)return "array_size_unproven";
        if(p.arraySize==0)return p.editable?"empty_editable_array":"empty_readonly_array";
        if(p.GetArrayElementAtIndex(0).propertyType==SerializedPropertyType.ObjectReference)
            return p.editable?"object_reference_editable_array":"object_reference_readonly_array";
        return "other_element_array";
    }
    static bool DirectOrder(SerializedProperty p,Expected a,Expected c)
    {
        if(p==null||!p.isArray||p.arraySize!=2)return false;
        var x=p.GetArrayElementAtIndex(0);var y=p.GetArrayElementAtIndex(1);
        if(x.propertyType!=SerializedPropertyType.ObjectReference||y.propertyType!=SerializedPropertyType.ObjectReference)
            return false;
        try{Pointer(x.objectReferenceValue,a);Pointer(y.objectReferenceValue,c);return true;}
        catch(InvalidOperationException){return false;}
    }
    static Field Inspect(string text)
    {
        var r=new Field();
        if(!text.StartsWith("%YAML",StringComparison.Ordinal)||RootRx.Matches(text).Count!=1
           ||DbRx.Matches(text).Count!=1)return r;
        var db=DbRx.Match(text);
        var top=TopRx.Match(text,db.Index+db.Length);
        if(!top.Success)return r;
        int end=top.Index;
        var body=text.Substring(db.Index+db.Length,end-db.Index-db.Length);
        var fs=FieldRx.Matches(body);int anywhere=AnyFieldRx.Matches(text).Count;
        if(fs.Count==0&&anywhere==0)
        {
            // Insert only in a proven authored detail database, at the end
            // before its next same-level top field.
            r.State="missing";r.Start=r.End=end;return r;
        }
        r.State="shape_unproven";
        if(fs.Count!=1||anywhere!=1)return r;
        var f=fs[0];r.Start=db.Index+db.Length+f.Index;
        var next=ChildRx.Match(body,f.Index+f.Length);
        r.End=next.Success?db.Index+db.Length+next.Index:end;
        string tail=body.Substring(f.Index+f.Length,r.End-r.Start-f.Length);
        if(tail.StartsWith("\n",StringComparison.Ordinal))tail=tail.Substring(1);
        else return r;
        string inline=f.Groups["inline"].Value.Trim();
        if(inline=="[]"&&tail.Trim().Length==0){r.State="empty";return r;}
        if(inline.Length!=0||tail.Length>1024*1024)return r;
        var rows=tail.Replace("\r\n","\n").Split('\n').Where(s=>s.Length>0).ToArray();
        if(rows.Length<1||rows.Length>4096)return r;
        var ids=new string[rows.Length];
        for(int i=0;i<rows.Length;i++)
        {
            var m=PtrRx.Match(rows[i]);if(!m.Success)return r;ids[i]=m.Groups[1].Value;
        }
        r.Guids=ids;r.State="canonical";return r;
    }
    static bool ExactOrder(Field f,string a,string c)
    {
        return f.State=="canonical"&&f.Guids.SequenceEqual(new[]{a,c});
    }
    static byte[] Inject(byte[] raw,Field f,Expected a,Expected c)
    {
        Need(f.Admitted&&f.Start>=0&&f.End>=f.Start);
        string text=Utf8.GetString(raw);Need(Utf8.GetBytes(text).SequenceEqual(raw)&&f.End<=text.Length);
        string nl=text.Contains("\r\n")?"\r\n":"\n";
        string value="    m_PreloadTextureAtlasData:"+nl+
            "    - {fileID: 2800000, guid: "+a.Guid+", type: 3}"+nl+
            "    - {fileID: 2800000, guid: "+c.Guid+", type: 3}"+nl;
        string modified=text.Substring(0,f.Start)+value+text.Substring(f.End);
        var after=Inspect(modified);
        Need(ExactOrder(after,a.Guid,c.Guid)&&after.Start==f.Start);
        // Independently invert the known replacement, preserving every other byte.
        Need(Utf8.GetBytes(modified.Substring(0,after.Start)+text.Substring(f.Start,f.End-f.Start)
             +modified.Substring(after.End)).SequenceEqual(raw));
        return Utf8.GetBytes(modified);
    }
    static bool Dependency(string path)=>AssetDatabase.GetDependencies(Terrain,false).Contains(path);
    static void Probe(Receipt r)
    {
        r.phase="author";Need(!Directory.Exists(Dir));Directory.CreateDirectory(Dir);
        EditorSettings.serializationMode=SerializationMode.ForceText;
        var a=Png(First,new Color32(230,30,30,255));var b=Png(Second,new Color32(30,230,30,255));
        var c=Png(Sentinel,new Color32(30,30,230,255));
        Need(new[]{a.Guid,b.Guid,c.Guid}.Distinct().Count()==3);r.texture_identities_exact=true;
        var texturePaths=new[]{First,First+".meta",Second,Second+".meta",Sentinel,Sentinel+".meta"};
        var textureBytes=texturePaths.Select(p=>ReadBounded(p)).ToArray();
        var t=new TerrainData();t.heightmapResolution=33;t.size=new Vector3(32,10,32);
        t.SetDetailResolution(16,8);t.detailPrototypes=new[]{Row(Texture(First)),Row(Texture(Second))};
        AssetDatabase.CreateAsset(t,Terrain);AssetDatabase.SaveAssets();
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string tg,out long tid)&&tid!=0);
        Resources.UnloadAsset(t);Import(Terrain);t=LoadTerrain(tg,tid);r.terrain_identity_exact=true;
        r.phase="baseline_properties";
        r.public_before=PublicRows(t,a,b);
        var so=new SerializedObject(t);so.Update();
        var db=so.FindProperty("m_DetailDatabase");
        r.database_property=db==null?"absent":"present";
        r.prototype_property=PropertyKind(so.FindProperty(PrototypePath));
        r.preload_property=PropertyKind(so.FindProperty(PreloadPath));
        r.preload_relative_property=PropertyKind(db==null?null:db.FindPropertyRelative("m_PreloadTextureAtlasData"));
        r.phase="baseline_yaml";
        Resources.UnloadAsset(t);
        var tb=ReadBounded(Terrain);var tm=ReadBounded(Terrain+".meta");
        var field=Inspect(Utf8.GetString(tb));r.authored_yaml_field=field.State;
        r.authored_preload_rows=field.State=="canonical"?field.Guids.Length:field.State=="empty"?0:-1;
        r.sentinel_absent_before=!Dependency(Sentinel);
        Need(r.sentinel_absent_before);
        if(!field.Admitted)
        {
            r.route=field.State=="database_unavailable"?"baseline_database_unavailable":"baseline_preload_shape_unproven";
            r.public_restored=r.public_before;r.sentinel_absent_restored=r.sentinel_absent_before;
            for(int i=0;i<texturePaths.Length;i++)Equal(texturePaths[i],textureBytes[i]);
            Equal(Terrain,tb);Equal(Terrain+".meta",tm);r.all_three_texture_bytes_exact=true;r.rollback_bytes_exact=true;
            r.status="OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC";r.phase="complete";return;
        }
        r.phase="author_exact_preload_only_change";byte[] patch=Inject(tb,field,a,c);
        r.probe_inserted_field=field.State=="missing";r.probe_replaced_field=field.State!="missing";
        r.probe_exact_outside_bytes=true;
        try
        {
            File.WriteAllBytes(Terrain,patch);Refresh();Import(Terrain);
            r.phase="import_probe";t=LoadTerrain(tg,tid);r.public_after=PublicRows(t,a,b);
            var read=new SerializedObject(t);read.Update();var list=read.FindProperty(PreloadPath);
            r.injected_property=PropertyKind(list);r.direct_injected_order_equal=DirectOrder(list,a,c);
            r.sentinel_present_after_import=Dependency(Sentinel);
            Resources.UnloadAsset(t);
            r.phase="reserialize_probe";
            AssetDatabase.ForceReserializeAssets(new[]{Terrain},ForceReserializeAssetsOptions.ReserializeAssets);
            Import(Terrain);t=LoadTerrain(tg,tid);Need(PublicRows(t,a,b)==2);Resources.UnloadAsset(t);
            var f=Inspect(Utf8.GetString(ReadBounded(Terrain)));
            r.reserialized_yaml_field=f.State;r.reserialized_preload_rows=f.State=="canonical"?f.Guids.Length:f.State=="empty"?0:-1;
            r.reserialized_order_equal=ExactOrder(f,a.Guid,c.Guid);
            r.sentinel_present_after_reserialize=Dependency(Sentinel);
            Equal(Terrain+".meta",tm);
            r.route=!r.reserialized_order_equal?"preload_order_not_retained":
                !r.sentinel_present_after_import||!r.sentinel_present_after_reserialize?"preload_dependency_not_observed":
                "persisted_order_and_direct_dependency";
        }
        finally
        {
            string phase=r.phase;r.phase="restore";r.rollback_attempted=true;
            File.WriteAllBytes(Terrain,tb);File.WriteAllBytes(Terrain+".meta",tm);
            Refresh();Import(Terrain);t=LoadTerrain(tg,tid);r.public_restored=PublicRows(t,a,b);
            r.sentinel_absent_restored=!Dependency(Sentinel);Need(r.sentinel_absent_restored);
            Equal(Terrain,tb);Equal(Terrain+".meta",tm);
            for(int i=0;i<texturePaths.Length;i++)Equal(texturePaths[i],textureBytes[i]);
            r.all_three_texture_bytes_exact=true;r.rollback_bytes_exact=true;r.phase=phase;
        }
        Need(r.rollback_bytes_exact&&r.public_before==2&&r.public_after==2&&r.public_restored==2);
        r.status="OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC";r.phase="complete";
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
            r.private_guard=true;r.unity=true;Probe(r);exit=0;
        }
        catch(Exception e){r.failure_category=e.GetType().Name;}
        try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
