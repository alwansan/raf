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

public static class MipImportValidation
{
    const string Dir="Assets/GTLinkFixture";
    const string Png=Dir+"/selected.png", Other=Dir+"/retained.png",
        Native=Dir+"/selected.asset", Terrain=Dir+"/terrain.asset";
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);

    [Serializable] sealed class Receipt
    {
        public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category="";
        public bool private_guard,synthetic_only=true,original_source_read=false,unity=false;
        public bool public_and_serialized_prototype_agree,preload_field_observed,exact_two_tokens,
            exact_inverse,selected_native_storage_exact,rollback_attempted,rollback_bytes_exact,
            selected_native_guid_unique,unselected_png_bytes_exact,original_terrain_links_loaded=false,
            production_integration=false,device=false,XAPK=false;
        public int baseline_links,candidate_links,restored_links;
    }
    static string Arg(string name)
    {
        var a=Environment.GetCommandLineArgs();int i=System.Array.IndexOf(a,name);
        Need(i>=0&&i+1<a.Length);return a[i+1];
    }
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static void Refresh(){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
    static byte[] Bytes(string p){return File.ReadAllBytes(p);}
    static void Equal(string p,byte[] expected){Need(File.Exists(p)&&Bytes(p).SequenceEqual(expected));}
    static void Restore(string p,byte[] raw){File.WriteAllBytes(p,raw);}
    static void Remove(string p){if(File.Exists(p))File.Delete(p);}
    static Texture2D LoadTexture(string p)
    {
        var t=AssetDatabase.LoadAssetAtPath<Texture2D>(p);Need(t!=null);return t;
    }
    static Expected Identity(string p,bool native=false)
    {
        var t=LoadTexture(p);
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&
            Regex.IsMatch(g,"^[0-9a-f]{32}$")&&id==2800000);
        var x=new Expected{Guid=g,Path=p,LocalId=id,Native=native};
        Pointer(t,x);return x;
    }
    static void PngAsset(string p,Color32 c)
    {
        var t=new Texture2D(8,8,TextureFormat.RGBA32,false,false);
        t.SetPixels32(Enumerable.Repeat(c,64).ToArray());t.Apply();
        File.WriteAllBytes(p,t.EncodeToPNG());UnityEngine.Object.DestroyImmediate(t);
        Import(p);
        var imp=AssetImporter.GetAtPath(p) as TextureImporter;Need(imp!=null);
        imp.textureType=TextureImporterType.Default;imp.mipmapEnabled=true;
        imp.isReadable=true;imp.sRGBTexture=true;imp.textureCompression=TextureImporterCompression.Uncompressed;
        imp.SaveAndReimport();
    }
    static DetailPrototype Row(Texture2D t)
    {
        return new DetailPrototype{prototypeTexture=t,renderMode=DetailRenderMode.GrassBillboard,
            minWidth=0.5f,maxWidth=1f,minHeight=0.5f,maxHeight=1f,noiseSpread=0.1f};
    }
    static TerrainData LoadTerrain(string guid,long id)
    {
        Import(Terrain);var t=AssetDatabase.LoadAssetAtPath<TerrainData>(Terrain);
        Need(t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long f)
             &&g==guid&&f==id&&EditorUtility.IsPersistent(t));
        return t;
    }
    static byte[] NativeRaw()
    {
        // Four synthetic DXT5 mip levels 8x8,4x4,2x2,1x1: 7 blocks, 112 bytes.
        var b=new byte[112];
        for(int i=0;i<b.Length;i+=16){b[i]=255;b[i+1]=255;b[i+8]=0;b[i+9]=248;}
        return b;
    }
    static void Rebind(string meta,string oldGuid,string newGuid)
    {
        string s=Utf8.GetString(Bytes(meta));
        Need(oldGuid!=newGuid&&Regex.IsMatch(oldGuid,"^[0-9a-f]{32}$")&&
             Regex.Matches(s,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
             Regex.Matches(s,@"(?m)^NativeFormatImporter:\s*$").Count==1);
        string changed=s.Replace("guid: "+oldGuid,"guid: "+newGuid);
        Need(changed!=s&&changed.Length==s.Length);
        File.WriteAllBytes(meta,Utf8.GetBytes(changed));
    }
    static byte[] Plan(byte[] original,string guid)
    {
        // Only authored synthetic terrain: exactly two selected pointers.
        string s=Utf8.GetString(original);
        string a="{fileID: 2800000, guid: "+guid+", type: 3}";
        string b="{fileID: 2800000, guid: "+guid+", type: 2}";
        Need(Regex.Matches(s,Regex.Escape(a)).Count==2&&Regex.Matches(s,Regex.Escape(b)).Count==0);
        byte[] next=Utf8.GetBytes(s.Replace(a,b));
        Need(next.Length==original.Length&&next.Zip(original,(x,y)=>x!=y?1:0).Sum()==2);
        Need(Utf8.GetBytes(Utf8.GetString(next).Replace(b,a)).SequenceEqual(original));
        return next;
    }
    static void Exercise(Receipt r)
    {
        r.phase="author_pngs";Need(!Directory.Exists(Dir));Directory.CreateDirectory(Dir);
        EditorSettings.serializationMode=SerializationMode.ForceText;
        PngAsset(Png,new Color32(240,40,40,255));PngAsset(Other,new Color32(20,200,20,255));
        var a=Identity(Png);var u=Identity(Other);Need(a.Guid!=u.Guid);
        var t=new TerrainData();t.heightmapResolution=33;t.size=new Vector3(32,10,32);
        t.SetDetailResolution(16,8);
        t.detailPrototypes=new[]{Row(LoadTexture(Png)),Row(LoadTexture(Other))};
        AssetDatabase.CreateAsset(t,Terrain);AssetDatabase.SaveAssets();
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string tg,out long tid)&&tid!=0);
        r.phase="authored_preload_field";
        // Set the list only on the authored fixture, never on original data.
        var so=new SerializedObject(t);so.Update();
        var arr=TerrainLinkObserver.Array(so,PreloadPath);
        arr.arraySize=2;
        var p0=arr.GetArrayElementAtIndex(0);var p1=arr.GetArrayElementAtIndex(1);
        Need(p0.propertyType==SerializedPropertyType.ObjectReference&&p1.propertyType==SerializedPropertyType.ObjectReference);
        p0.objectReferenceValue=LoadTexture(Png);p1.objectReferenceValue=LoadTexture(Other);
        so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();
        Resources.UnloadAsset(t);
        r.phase="baseline_A";
        t=LoadTerrain(tg,tid);r.baseline_links=Observe(t,new[]{a,u},new[]{a,u});
        Need(r.baseline_links==4);r.preload_field_observed=true;r.public_and_serialized_prototype_agree=true;
        Resources.UnloadAsset(t);
        var tb=Bytes(Terrain);var tm=Bytes(Terrain+".meta");var pb=Bytes(Png);var pm=Bytes(Png+".meta");
        var ub=Bytes(Other);var um=Bytes(Other+".meta");
        r.phase="exact_type_plan";var patch=Plan(tb,a.Guid);r.exact_two_tokens=true;r.exact_inverse=true;
        var raw=NativeRaw();Texture2D created=null;
        try
        {
            r.phase="remove_selected_png";Need(AssetDatabase.DeleteAsset(Png));Refresh();
            Need(!File.Exists(Png)&&!File.Exists(Png+".meta")&&
                String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Png,AssetPathToGUIDOptions.OnlyExistingAssets))&&
                AssetDatabase.LoadAssetAtPath<Texture2D>(Png)==null);
            var lookup=AssetDatabase.GUIDToAssetPath(a.Guid);Need(String.IsNullOrEmpty(lookup)||lookup==Png);
            r.phase="create_native";created=new Texture2D(8,8,TextureFormat.DXT5,4,false);
            created.name="selected";created.LoadRawTextureData(raw);created.Apply(false,false);
            Need(created.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
            AssetDatabase.CreateAsset(created,Native);AssetDatabase.SaveAssets();
            string generated=AssetDatabase.AssetPathToGUID(Native);
            Resources.UnloadAsset(created);created=null;
            r.phase="rebind_native";Rebind(Native+".meta",generated,a.Guid);Refresh();Import(Native);
            var b=Identity(Native,true);Need(a.Guid==b.Guid&&a.LocalId==b.LocalId);
            var saved=LoadTexture(Native);
            Need(saved.width==8&&saved.height==8&&saved.mipmapCount==4&&saved.format==TextureFormat.DXT5&&
                saved.isReadable&&saved.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
            r.selected_native_storage_exact=true;
            r.selected_native_guid_unique=AssetDatabase.GUIDToAssetPath(a.Guid)==Native&&
                String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Png,AssetPathToGUIDOptions.OnlyExistingAssets));
            Need(r.selected_native_guid_unique);
            r.phase="candidate_B";Restore(Terrain,patch);Equal(Terrain+".meta",tm);Refresh();
            t=LoadTerrain(tg,tid);r.candidate_links=Observe(t,new[]{b,u},new[]{b,u});
            Need(r.candidate_links==4);Resources.UnloadAsset(t);Resources.UnloadAsset(saved);
            Equal(Terrain,patch);Equal(Other,ub);Equal(Other+".meta",um);
            r.unselected_png_bytes_exact=true;
        }
        finally
        {
            string phase=r.phase;r.rollback_attempted=true;r.phase="rollback_A_prime";
            if(created!=null)Resources.UnloadAsset(created);
            Remove(Native);Remove(Native+".meta");
            Restore(Png,pb);Restore(Png+".meta",pm);Restore(Terrain,tb);Restore(Terrain+".meta",tm);
            Refresh();Import(Png);
            var restored=Identity(Png);Need(restored.Guid==a.Guid&&restored.LocalId==a.LocalId);
            t=LoadTerrain(tg,tid);r.restored_links=Observe(t,new[]{a,u},new[]{a,u});
            Equal(Png,pb);Equal(Png+".meta",pm);Equal(Terrain,tb);Equal(Terrain+".meta",tm);
            Equal(Other,ub);Equal(Other+".meta",um);Need(!File.Exists(Native)&&!File.Exists(Native+".meta"));
            r.rollback_bytes_exact=true;r.phase=phase;
        }
        Need(r.baseline_links==4&&r.candidate_links==4&&r.restored_links==4&&r.rollback_bytes_exact);
        r.status="OBSERVED_SYNTHETIC_TERRAIN_LINK_ABA";r.phase="complete";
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
            r.private_guard=true;r.unity=true;Exercise(r);exit=0;
        }
        catch(Exception e){r.failure_category=e.GetType().Name;}
        try{File.WriteAllText(Path.Combine(priv,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");}catch{exit=2;}
        EditorApplication.Exit(exit);
    }
}
#endif
