// Source-free native Texture2D external PPtr A/B and direct-assignment persistence.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private";
    const string Root="Assets/GTPPtrProbe";
    const int N=2;
    [Serializable] sealed class Receipt {
        public string runId,unityVersion,phase="guard";
        public bool guardVerified,vulkan,sourceFree=true;
        public int pngIdentity,nativeIdentity,nativeRawExact,pngPointerKind2,pngPointerKind3,nativePointerKind2,nativePointerKind3,pngPointerKindOther,nativePointerKindOther;
        public int type2Loaded,type3Loaded,type2Exact,type3Exact,type2Null,type3Null,type2Wrong,type3Wrong,type2UvExact,type3UvExact,type2MissingId,type3MissingId;
        public int directAttempted,directImmediateExact,directPersistedExact,directPersistedUvExact,directPersistedOtherValuesExact,directPersistedPointerKind2,directPersistedPointerKind3,directPersistedPointerKindOther,negativeGuidNull,failedItems;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_native_pptr_probe");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Full(string p){Need(p.StartsWith("Assets/"));return Path.Combine(Application.dataPath,p.Substring(7));}
    static void Save(Receipt r){File.WriteAllText(Path.Combine(Priv,"pptr-result.json"),JsonUtility.ToJson(r,true));}
    static bool Identity(UnityEngine.Object o,string guid,long id){string g;long f;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out f)&&g==guid&&f==id;}
    static void Import(string p){AssetDatabase.ImportAsset(p,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);}
    static byte[] Pixels(int i){return Enumerable.Range(0,64).Select(x=>(byte)((x%4==3)?255:(x+i*37)%256)).ToArray();}
    static Texture2D NewTex(int i){var t=new Texture2D(4,4,TextureFormat.RGBA32,false,true);t.LoadRawTextureData(Pixels(i));t.Apply(false,false);return t;}
    static void SetMaterial(Material mat,Texture tex){mat.SetTexture("_MainTex",tex);mat.SetTextureScale("_MainTex",new Vector2(.5f,.75f));mat.SetTextureOffset("_MainTex",new Vector2(.125f,.25f));mat.SetFloat("_ProbeLod",1.25f);mat.renderQueue=2442;}
    static SerializedProperty Slot(SerializedObject so){
        var list=so.FindProperty("m_SavedProperties.m_TexEnvs");Need(list!=null&&list.isArray);
        SerializedProperty found=null;
        for(int i=0;i<list.arraySize;i++){
            var e=list.GetArrayElementAtIndex(i);var k=e.FindPropertyRelative("first");Need(k!=null);
            if(k.stringValue=="_MainTex"){Need(found==null);found=e.FindPropertyRelative("second").Copy();}
        }
        Need(found!=null);return found;
    }
    static bool Uv(SerializedProperty p){var s=p.FindPropertyRelative("m_Scale");var o=p.FindPropertyRelative("m_Offset");return s!=null&&o!=null&&s.vector2Value==new Vector2(.5f,.75f)&&o.vector2Value==new Vector2(.125f,.25f);}
    static bool Other(Material m,Shader shader){return m!=null&&m.shader==shader&&m.GetFloat("_ProbeLod")==1.25f&&m.renderQueue==2442;}
    static Regex Pointer(string g){Need(Regex.IsMatch(g,@"^[0-9a-f]{32}$"));return new Regex(@"(?m)^(\s*m_Texture:\s*\{fileID:\s*2800000,\s*guid:\s*"+g+@",\s*type:\s*)([0-9]+)(\}\r?)$");}
    static int Kind(string text,string g){var m=Pointer(g).Matches(text);return m.Count==1?int.Parse(m[0].Groups[2].Value):-1;}
    static string WithKind(string text,string g,int kind){var rx=Pointer(g);Need(rx.Matches(text).Count==1);return rx.Replace(text,m=>m.Groups[1].Value+kind+m.Groups[3].Value,1);}
    static int RefState(Material m,string guid,out bool uv,out bool missing){
        var so=new SerializedObject(m);var p=Slot(so);var tp=p.FindPropertyRelative("m_Texture");Need(tp!=null&&tp.propertyType==SerializedPropertyType.ObjectReference);
        uv=Uv(p);missing=tp.objectReferenceValue==null&&tp.objectReferenceInstanceIDValue!=0;
        return Identity(tp.objectReferenceValue,guid,2800000)&&tp.objectReferenceValue is Texture2D?1:tp.objectReferenceValue==null?0:-1;
    }
    static Material ReadCase(string path,string text){Need(!File.Exists(Full(path)));File.WriteAllText(Full(path),text);Import(path);var m=AssetDatabase.LoadAssetAtPath<Material>(path);Need(m!=null);return m;}
    static void Item(int i,Shader shader,Receipt r){
        string png=Root+"/old-"+i+".png",native=Root+"/native-"+i+".asset",temp=Root+"/temp-"+i+".asset",mPath=Root+"/source-"+i+".mat";
        var authored=NewTex(i);File.WriteAllBytes(Full(png),authored.EncodeToPNG());UnityEngine.Object.DestroyImmediate(authored);Import(png);
        var imported=AssetDatabase.LoadAssetAtPath<Texture2D>(png);string guid="";long fid=0;
        Need(imported!=null);
        Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(imported,out guid,out fid)&&fid==2800000);r.pngIdentity++;
        var m=new Material(shader);SetMaterial(m,imported);EditorSettings.serializationMode=SerializationMode.ForceText;AssetDatabase.CreateAsset(m,mPath);AssetDatabase.SaveAssets();
        string original=File.ReadAllText(Full(mPath));int pk=Kind(original,guid);
        if(pk==2)r.pngPointerKind2++;else if(pk==3)r.pngPointerKind3++;else r.pngPointerKindOther++;
        Need(pk==2||pk==3);
        Need(AssetDatabase.DeleteAsset(mPath));Need(AssetDatabase.DeleteAsset(png));Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(guid)));
        // Exactly the production diagnostic's native CreateAsset, copied meta
        // rejoin, source GUID preserved and explicit synchronous import.
        EditorSettings.serializationMode=SerializationMode.ForceBinary;var t=NewTex(i);AssetDatabase.CreateAsset(t,temp);AssetDatabase.SaveAssets();
        string fresh;long tid;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out fresh,out tid)&&tid==2800000&&fresh!=guid);
        var meta=File.ReadAllText(Full(temp)+".meta");var rx=new Regex(@"(?m)^guid: "+fresh+@"\r?$");Need(rx.Matches(meta).Count==1&&meta.Contains("NativeFormatImporter:"));
        string f=Path.Combine(Priv,"native-"+i+".asset");File.Copy(Full(temp),f,false);string newMeta=rx.Replace(meta,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
        Need(AssetDatabase.DeleteAsset(temp));File.Copy(f,Full(native),false);File.WriteAllText(Full(native)+".meta",newMeta);Import(native);
        t=AssetDatabase.LoadAssetAtPath<Texture2D>(native);Need(Identity(t,guid,2800000)&&AssetDatabase.GUIDToAssetPath(guid)==native);r.nativeIdentity++;
        if(t.GetRawTextureData<byte>().ToArray().SequenceEqual(Pixels(i)))r.nativeRawExact++;
        Resources.UnloadAsset(t);
        // Native canonical pointer kind independently generated by Unity.
        EditorSettings.serializationMode=SerializationMode.ForceText;string canonical=Root+"/canonical-"+i+".mat";
        t=AssetDatabase.LoadAssetAtPath<Texture2D>(native);Need(Identity(t,guid,2800000));
        m=new Material(shader);SetMaterial(m,t);AssetDatabase.CreateAsset(m,canonical);AssetDatabase.SaveAssets();
        int nk=Kind(File.ReadAllText(Full(canonical)),guid);if(nk==2)r.nativePointerKind2++;else if(nk==3)r.nativePointerKind3++;else r.nativePointerKindOther++;
        Need(AssetDatabase.DeleteAsset(canonical));Resources.UnloadAsset(t);
        // Independently import the same authored material bytes with the two
        // candidate type tags. No changes to GUID, local ID, UV or other values.
        for(int kind=2;kind<=3;kind++){
            string path=Root+"/case-"+i+"-"+kind+".mat";
            var q=ReadCase(path,WithKind(original,guid,kind));if(kind==2)r.type2Loaded++;else r.type3Loaded++;
            bool uv,missing;int state=RefState(q,guid,out uv,out missing);
            if(kind==2){if(state==1)r.type2Exact++;else if(state==0)r.type2Null++;else r.type2Wrong++;if(uv)r.type2UvExact++;if(missing)r.type2MissingId++;}
            else{if(state==1)r.type3Exact++;else if(state==0)r.type3Null++;else r.type3Wrong++;if(uv)r.type3UvExact++;if(missing)r.type3MissingId++;}
            if(kind==pk){
                // Targeted assignment against exact authenticated asset identity;
                // do not infer which kind works in advance.
                r.directAttempted++;var target=AssetDatabase.LoadAssetAtPath<Texture2D>(native);Need(Identity(target,guid,2800000));
                var so=new SerializedObject(q);var p=Slot(so);Need(Uv(p));
                p.FindPropertyRelative("m_Texture").objectReferenceValue=target;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(q);AssetDatabase.SaveAssets();
                if(RefState(q,guid,out uv,out missing)==1)r.directImmediateExact++;
                AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssets);
                Resources.UnloadAsset(q);Import(path);q=AssetDatabase.LoadAssetAtPath<Material>(path);Need(q!=null);
                if(RefState(q,guid,out uv,out missing)==1)r.directPersistedExact++;
                if(uv)r.directPersistedUvExact++;if(Other(q,shader))r.directPersistedOtherValuesExact++;
                int k=Kind(File.ReadAllText(Full(path)),guid);if(k==2)r.directPersistedPointerKind2++;else if(k==3)r.directPersistedPointerKind3++;else r.directPersistedPointerKindOther++;
            }
            Resources.UnloadAsset(q);
        }
        string badGuid=Guid.NewGuid().ToString("N");Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(badGuid)));
        var negative=ReadCase(Root+"/negative-"+i+".mat",WithKind(original,guid,2).Replace(guid,badGuid));bool u,miss;
        if(RefState(negative,guid,out u,out miss)==0&&u)r.negativeGuidNull++;
        Resources.UnloadAsset(negative);
    }
    public static void Run(){
        var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")==Priv&&r.unityVersion=="2021.3.45f2"&&Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)QualitySettings.activeColorSpace==1);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/NativeBC7Format25Probe.shader");Need(shader!=null&&!ShaderUtil.ShaderHasError(shader));
            Need(!AssetDatabase.IsValidFolder(Root)&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTPPtrProbe")));
            r.phase="cases";Save(r);
            for(int i=0;i<N;i++){try{Item(i,shader,r);}catch(Exception){r.failedItems++;}finally{Save(r);}}
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
