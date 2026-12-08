// Source-free Unity PPtr calibration. No original asset, shader, or managed DLL.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
public static class GTGradientTextureNative {
    const string Png="Assets/Canary.png", Native="Assets/CanaryNative.asset", Temp="Assets/CanaryTemporary.asset", Script="Assets/GTTextureReferenceWitness.cs";
    [Serializable] sealed class Query {public string runId,pngSha,rawSha;}
    [Serializable] sealed class Target {
        public int arm,phase,canonicalType,referenceLines,canonicalTupleMatches,format,width,height,mips;
        public bool native,loaded,guidExact,localIdExact,mainAsset,rawReadable,rawExact,positiveCreated,positiveSerialized,positiveUnloaded,canonicalGuidExact,canonicalLocalIdExact,canonicalLineHasType;
    }
    [Serializable] sealed class Row {
        public int arm,kind,phase,serializedType;
        public bool loaded,referencePresent,guidExact,localIdExact,objectExact,rawReadable,rawExact,fileUnchanged,deleted;
    }
    [Serializable] sealed class Transition {
        public int arm,phase;
        public bool deleteReturned,assetAbsent,metaAbsent,defaultGuidPathEmpty,existingGuidEmpty,refreshComplete,
            defaultGuidPathEmptyAfterRefresh,existingGuidEmptyAfterRefresh,oldMainAssetAbsent;
    }
    [Serializable] sealed class Report {
        public string runId,unityVersion;
        public int phase,exceptionKind;
        public bool guard,sourceFree,inputPinsExact,nativeRawExact,originalPngRestored,completed;
        public List<Target> targets=new List<Target>();
        public List<Row> rows=new List<Row>();
        public List<Transition> transitions=new List<Transition>();
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("contract");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static string Hash(string p)=>Sha(File.ReadAllBytes(p));
    static void New(string p,byte[] b){using(var f=new FileStream(p,FileMode.CreateNew,FileAccess.Write))f.Write(b,0,b.Length);}
    static bool Raw(Texture2D t,Query q){
        try{return t!=null&&t.isReadable&&Sha(t.GetRawTextureData<byte>().ToArray())==q.rawSha;}catch(Exception){return false;}
    }
    static void Drop(string path){Need(AssetDatabase.DeleteAsset(path)&&!File.Exists(path)&&!File.Exists(path+".meta"));}
    static void TransitionDrop(Report r,int arm,string path,string guid,string dir){
        var t=new Transition{arm=arm,phase=1};r.transitions.Add(t);Save(dir,r);
        t.deleteReturned=AssetDatabase.DeleteAsset(path);
        t.assetAbsent=!File.Exists(path);t.metaAbsent=!File.Exists(path+".meta");t.phase=2;Save(dir,r);
        Need(t.deleteReturned&&t.assetAbsent&&t.metaAbsent);
        t.defaultGuidPathEmpty=string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid));
        t.existingGuidEmpty=string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets));
        t.phase=3;Save(dir,r);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);t.refreshComplete=true;
        t.defaultGuidPathEmptyAfterRefresh=string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid));
        t.existingGuidEmptyAfterRefresh=string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path,AssetPathToGUIDOptions.OnlyExistingAssets));
        t.oldMainAssetAbsent=AssetDatabase.LoadMainAssetAtPath(path)==null;
        t.phase=4;Save(dir,r);
        // Deleted GUIDs can remain in the session's lookup history. Require
        // actual absence, not that the historical reverse lookup is empty.
        Need(t.assetAbsent&&t.metaAbsent&&t.existingGuidEmptyAfterRefresh&&t.oldMainAssetAbsent);
        t.phase=0;Save(dir,r);
    }
    static Texture2D Import(string path){AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);return AssetDatabase.LoadAssetAtPath<Texture2D>(path);}
    static void Save(string d,Report r){File.WriteAllText(Path.Combine(d,"canary-result.json"),JsonUtility.ToJson(r));}
    static string YAML(string sg,string g,long id,int type){
        return "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"+
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"+
        "  m_Script: {fileID: 11500000, guid: "+sg+", type: 3}\n  m_Name: CanaryWitness\n  m_EditorClassIdentifier: \n"+
        "  textureReference: {fileID: "+id+", guid: "+g+", type: "+type+"}\n";
    }
    static void Observe(Report r,Row row,string path,byte[] bytes,Texture2D expected,string guid,long id,Query q,string dir) {
        row.phase=1;Save(dir,r);
        AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
        row.phase=2;Save(dir,r);
        var witness=AssetDatabase.LoadAssetAtPath<GTTextureReferenceWitness>(path);
        row.loaded=witness!=null;
        var t=witness==null?null:witness.textureReference;
        row.referencePresent=t!=null;
        if(t!=null){
            string g;long n;
            if(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out g,out n)){row.guidExact=g==guid;row.localIdExact=n==id;}
            row.objectExact=t==expected;row.rawReadable=t.isReadable;row.rawExact=Raw(t,q);
        }
        row.fileUnchanged=Hash(path)==Sha(bytes);
        row.phase=3;Save(dir,r);Drop(path);row.deleted=true;row.phase=0;Save(dir,r);
    }
    static void Arm(Report r,int arm,bool native,string path,string guid,long id,string sg,Query q,string dir) {
        var t=new Target{arm=arm,native=native,phase=1};r.targets.Add(t);Save(dir,r);
        var expected=Import(path);t.loaded=expected!=null;Need(t.loaded);
        string g;long n;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(expected,out g,out n));
        t.guidExact=g==guid&&AssetDatabase.GUIDToAssetPath(g)==path;t.localIdExact=n==id;
        t.mainAsset=AssetDatabase.LoadMainAssetAtPath(path)==expected;
        t.format=(int)expected.format;t.width=expected.width;t.height=expected.height;t.mips=expected.mipmapCount;
        t.rawReadable=expected.isReadable;t.rawExact=Raw(expected,q);t.phase=2;Save(dir,r);
        Need(t.guidExact&&t.localIdExact&&t.mainAsset);
        if(native)Need(t.rawExact);
        string w="Assets/CanaryWitness"+arm+"0.asset";
        var control=ScriptableObject.CreateInstance<GTTextureReferenceWitness>();control.textureReference=expected;
        AssetDatabase.CreateAsset(control,w);t.positiveCreated=true;Save(dir,r);
        AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{w},ForceReserializeAssetsOptions.ReserializeAssets);AssetDatabase.SaveAssets();
        byte[] bytes=File.ReadAllBytes(w);t.positiveSerialized=true;t.phase=3;
        // Record only syntax/identity predicates. A missing expected syntax is not a load failure.
        string text=System.Text.Encoding.UTF8.GetString(bytes);
        var lines=Regex.Matches(text,@"(?m)^\s*textureReference\s*:.*$");t.referenceLines=lines.Count;
        var rx=new Regex(@"(?m)^\s*textureReference\s*:\s*\{\s*fileID\s*:\s*(-?[0-9]+)\s*,\s*guid\s*:\s*([0-9a-f]{32})\s*,\s*type\s*:\s*([0-9]+)\s*\}\s*$");
        var matches=rx.Matches(text);t.canonicalTupleMatches=matches.Count;
        if(matches.Count==1){
            var x=matches[0];t.canonicalGuidExact=x.Groups[2].Value==guid;
            t.canonicalLocalIdExact=x.Groups[1].Value==id.ToString(System.Globalization.CultureInfo.InvariantCulture);
            t.canonicalLineHasType=int.TryParse(x.Groups[3].Value,out t.canonicalType);
        }
        Save(dir,r);
        // Distinguish a serializer row from a manually authored import. Unload only after saving.
        Resources.UnloadAsset(control);control=null;t.positiveUnloaded=true;t.phase=4;Save(dir,r);
        var p=new Row{arm=arm,kind=0,serializedType=t.canonicalType};r.rows.Add(p);
        Observe(r,p,w,bytes,expected,guid,id,q,dir);
        foreach(int type in new[]{3,2}){
            int kind=type==3?1:2;w="Assets/CanaryWitness"+arm+kind+".asset";
            bytes=System.Text.Encoding.UTF8.GetBytes(YAML(sg,guid,id,type));New(w,bytes);
            var row=new Row{arm=arm,kind=kind,serializedType=type};r.rows.Add(row);
            Observe(r,row,w,bytes,expected,guid,id,q,dir);
        }
        t.phase=0;Save(dir,r);
    }
    public static void Run(){
        var r=new Report{phase=1,unityVersion=Application.unityVersion};string dir=null;int exit=2;
        try{
            dir=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");
            var q=JsonUtility.FromJson<Query>(File.ReadAllText(Path.Combine(dir,"texture-query.json")));
            Need(q!=null&&q.runId==r.runId&&r.unityVersion=="2021.3.45f2");
            r.guard=File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.runId;
            r.sourceFree=Directory.GetFiles("Assets","*.cs",SearchOption.AllDirectories).Length==2&&Directory.GetFiles("Assets","*.dll",SearchOption.AllDirectories).Length==0&&Directory.GetFiles("Assets","*.asset",SearchOption.AllDirectories).Length==0;
            string pngPath=Path.Combine(dir,"fixture.png"),rawPath=Path.Combine(dir,"fixture.raw");
            byte[] png=File.ReadAllBytes(pngPath),raw=File.ReadAllBytes(rawPath);
            r.inputPinsExact=Sha(png)==q.pngSha&&Sha(raw)==q.rawSha&&raw.Length==8;
            Need(r.guard&&r.sourceFree&&r.inputPinsExact);
            EditorSettings.serializationMode=SerializationMode.ForceText;
            var script=AssetDatabase.LoadAssetAtPath<MonoScript>(Script);string sg;long sid;
            Need(script!=null&&script.GetClass()==typeof(GTTextureReferenceWitness));
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out sg,out sid)&&sid==11500000);
            r.phase=2;Save(dir,r);
            New(Png,png);var texture=Import(Png);Need(texture!=null);
            var ti=AssetImporter.GetAtPath(Png) as TextureImporter;Need(ti!=null);
            ti.isReadable=true;ti.mipmapEnabled=false;ti.sRGBTexture=true;ti.textureCompression=TextureImporterCompression.Uncompressed;ti.SaveAndReimport();
            texture=AssetDatabase.LoadAssetAtPath<Texture2D>(Png);
            string guid;long id;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(texture,out guid,out id)&&id==2800000);
            byte[] pngMeta=File.ReadAllBytes(Png+".meta");
            r.phase=3;Save(dir,r);Arm(r,0,false,Png,guid,id,sg,q,dir);
            TransitionDrop(r,0,Png,guid,dir);
            r.phase=4;Save(dir,r);
            var tex=new Texture2D(4,4,TextureFormat.DXT1,false,false);tex.name="CanaryNative";
            tex.LoadRawTextureData(raw);tex.Apply(false,false);r.nativeRawExact=Raw(tex,q);Need(r.nativeRawExact);
            AssetDatabase.CreateAsset(tex,Temp);AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{Temp},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
            string tg;long tid;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out tg,out tid)&&tid==id&&tg!=guid);
            byte[] native=File.ReadAllBytes(Temp);
            string meta=File.ReadAllText(Temp+".meta");
            var regex=new Regex("(?m)^guid: "+tg+"\\r?$");Need(regex.Matches(meta).Count==1);
            byte[] nm=System.Text.Encoding.UTF8.GetBytes(regex.Replace(meta,"guid: "+guid,1));
            Drop(Temp);New(Native,native);New(Native+".meta",nm);
            r.phase=5;Save(dir,r);Arm(r,1,true,Native,guid,id,sg,q,dir);
            TransitionDrop(r,1,Native,guid,dir);
            New(Png,png);New(Png+".meta",pngMeta);
            r.phase=6;Save(dir,r);Arm(r,2,false,Png,guid,id,sg,q,dir);
            r.originalPngRestored=Hash(Png)==Sha(png)&&Hash(Png+".meta")==Sha(pngMeta);
            r.inputPinsExact=Hash(pngPath)==q.pngSha&&Hash(rawPath)==q.rawSha;
            r.completed=r.originalPngRestored&&r.inputPinsExact&&r.targets.Count==3&&r.rows.Count==9&&r.transitions.Count==2&&r.transitions.All(x=>x.phase==0);
            Need(r.completed);r.phase=0;exit=0;
        }catch(Exception e){r.exceptionKind=e is InvalidOperationException?1:e is IOException?2:e is ArgumentException?3:e is NullReferenceException?4:5;}
        finally{if(dir!=null&&Directory.Exists(dir))Save(dir,r);EditorApplication.Exit(exit);}
    }
}
