// Authored isolated Texture2D persistence/serialized pointer witness.
// Never import or execute the original Gradient script/asset.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class GTGradientTextureNative {
    const string Tmp="Assets/GTTemporaryTexture.asset", Native="Assets/GTReferencedTexture.asset",
        Witness="Assets/GTTextureReferenceWitness.asset", Script="Assets/GTTextureReferenceWitness.cs";
    [Serializable] sealed class Query {
        public string runId,name,guid,rawSha;
        public int width,height,mips,format,filter,aniso,wrapU,wrapV,wrapW,pointerType,rawBytes;
        public long localId;public float bias;public bool srgb;
    }
    [Serializable] sealed class Result {
        public string runId,unityVersion;
        public int phase,bytes,mips;
        public bool guardVerified,sourcePinsExact,projectIsolated,textureConstructed,rawBeforeSaveExact,descriptorBeforeSaveExact,samplerBeforeSaveExact,
            temporarySaved,temporaryGuidDistinct,nativeMetaRebound,nativeImported,nativeGuidExact,nativeLocalIdExact,nativeMainAsset,
            nativeRawExact,nativeDescriptorExact,nativeSamplerExact,nativeColorSpaceExact,nativeNameExact,unloadedAndReloaded,
            witnessScriptExact,witnessLoaded,witnessReferenceExact,witnessTupleUnchanged,sourcePinsAfterExact,completed;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT texture contract");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static string Hash(string p){return Sha(File.ReadAllBytes(p));}
    static bool Descriptor(Texture2D t,Query q)=>t!=null&&t.width==q.width&&t.height==q.height&&t.mipmapCount==q.mips&&t.format==TextureFormat.DXT1&&t.isReadable;
    static bool ColorExact(Texture2D t,Query q)=>t!=null&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==q.srgb;
    static bool Sample(Texture2D t,Query q)=>t!=null&&(int)t.filterMode==q.filter&&t.anisoLevel==q.aniso&&(int)t.wrapModeU==q.wrapU&&(int)t.wrapModeV==q.wrapV&&(int)t.wrapModeW==q.wrapW&&BitConverter.ToInt32(BitConverter.GetBytes(t.mipMapBias),0)==BitConverter.ToInt32(BitConverter.GetBytes(q.bias),0);
    static bool Raw(Texture2D t,Query q)=>t!=null&&t.GetRawTextureData<byte>().Length==q.rawBytes&&Sha(t.GetRawTextureData<byte>().ToArray())==q.rawSha;
    static void WriteNew(string path,byte[] b){using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write))f.Write(b,0,b.Length);}
    public static void Run(){
        var r=new Result{phase=1,unityVersion=Application.unityVersion};string dir=null;int exit=2;
        try{
            dir=Arg("-gtMipPrivate");r.runId=Arg("-gtMipRunId");
            string query=Path.Combine(dir,"texture-query.json"),rawPath=Path.Combine(dir,"texture.raw");
            string pin=Hash(query);
            var q=JsonUtility.FromJson<Query>(File.ReadAllText(query));
            Need(q!=null&&q.runId==r.runId&&r.unityVersion=="2021.3.45f2"&&q.width==4096&&q.height==2048&&q.mips==1&&q.format==10&&q.rawBytes==4194304&&q.localId==2800000&&q.pointerType==3&&Regex.IsMatch(q.guid,"^[0-9a-f]{32}$")&&Regex.IsMatch(q.rawSha,"^[0-9a-f]{64}$"));
            r.guardVerified=File.ReadAllText(Path.Combine(dir,"editor-output-private")).Trim()==r.runId;Need(r.guardVerified);
            byte[] raw=File.ReadAllBytes(rawPath);
            r.sourcePinsExact=raw.Length==q.rawBytes&&Sha(raw)==q.rawSha;Need(r.sourcePinsExact);
            r.projectIsolated=Directory.GetFiles("Assets","*.cs",SearchOption.AllDirectories).Length==2&&Directory.GetFiles("Assets","*.dll",SearchOption.AllDirectories).Length==0&&!File.Exists(Tmp)&&!File.Exists(Native)&&!File.Exists(Witness)&&AssetDatabase.GUIDToAssetPath(q.guid)=="";
            Need(r.projectIsolated);
            r.phase=2;EditorSettings.serializationMode=SerializationMode.ForceText;
            var texture=new Texture2D(q.width,q.height,TextureFormat.DXT1,false,!q.srgb);
            r.textureConstructed=texture!=null;Need(r.textureConstructed);
            texture.name=q.name;texture.filterMode=(FilterMode)q.filter;texture.anisoLevel=q.aniso;
            texture.wrapModeU=(TextureWrapMode)q.wrapU;texture.wrapModeV=(TextureWrapMode)q.wrapV;texture.wrapModeW=(TextureWrapMode)q.wrapW;texture.mipMapBias=q.bias;
            texture.LoadRawTextureData(raw);texture.Apply(false,false);
            r.rawBeforeSaveExact=Raw(texture,q);r.descriptorBeforeSaveExact=Descriptor(texture,q)&&ColorExact(texture,q);r.samplerBeforeSaveExact=Sample(texture,q);
            Need(r.rawBeforeSaveExact&&r.descriptorBeforeSaveExact&&r.samplerBeforeSaveExact);
            r.phase=3;AssetDatabase.CreateAsset(texture,Tmp);
            if(texture.name!=q.name){texture.name=q.name;EditorUtility.SetDirty(texture);}
            AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{Tmp},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
            string temporaryGuid;long temporaryId;
            r.temporarySaved=File.Exists(Tmp)&&File.Exists(Tmp+".meta")&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(texture,out temporaryGuid,out temporaryId);
            Need(r.temporarySaved);
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(texture,out temporaryGuid,out temporaryId));
            r.temporaryGuidDistinct=temporaryGuid!=q.guid&&temporaryId==q.localId;Need(r.temporaryGuidDistinct);
            string meta=File.ReadAllText(Tmp+".meta");var guidRx=new Regex("(?m)^guid: "+temporaryGuid+"\\r?$");
            Need(guidRx.Matches(meta).Count==1&&Regex.IsMatch(meta,@"(?m)^NativeFormatImporter:\s*$"));
            string rebound=guidRx.Replace(meta,"guid: "+q.guid,1);
            byte[] saved=File.ReadAllBytes(Tmp);
            Need(saved.Length>q.rawBytes&&saved.Length<=2*q.rawBytes+1048576);
            Resources.UnloadAsset(texture);texture=null;
            Need(AssetDatabase.DeleteAsset(Tmp)&&!File.Exists(Tmp)&&!File.Exists(Tmp+".meta")&&AssetDatabase.GUIDToAssetPath(q.guid)=="");
            // Do not reinterpret the original TextureImporter meta as native.
            // Only a fresh native importer meta gets the already-proven GUID.
            WriteNew(Native,saved);WriteNew(Native+".meta",System.Text.Encoding.UTF8.GetBytes(rebound));
            r.nativeMetaRebound=Hash(Native)==Sha(saved)&&Regex.Matches(File.ReadAllText(Native+".meta"),"(?m)^guid: "+q.guid+"\\r?$").Count==1;Need(r.nativeMetaRebound);
            r.phase=4;AssetDatabase.ImportAsset(Native,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var loaded=AssetDatabase.LoadAssetAtPath<Texture2D>(Native);r.nativeImported=loaded!=null;Need(r.nativeImported);
            string guid;long id;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(loaded,out guid,out id));
            r.nativeGuidExact=guid==q.guid&&AssetDatabase.AssetPathToGUID(Native)==guid&&AssetDatabase.GUIDToAssetPath(guid)==Native;
            r.nativeLocalIdExact=id==q.localId;r.nativeMainAsset=AssetDatabase.LoadMainAssetAtPath(Native)==loaded;
            r.nativeRawExact=Raw(loaded,q);r.nativeDescriptorExact=Descriptor(loaded,q);r.nativeSamplerExact=Sample(loaded,q);
            r.nativeColorSpaceExact=ColorExact(loaded,q);r.nativeNameExact=loaded.name==q.name;
            Need(r.nativeGuidExact&&r.nativeLocalIdExact&&r.nativeMainAsset&&r.nativeRawExact&&r.nativeDescriptorExact&&r.nativeSamplerExact&&r.nativeColorSpaceExact&&r.nativeNameExact);
            Resources.UnloadAsset(loaded);loaded=null;
            loaded=AssetDatabase.LoadAssetAtPath<Texture2D>(Native);
            r.unloadedAndReloaded=loaded!=null&&Raw(loaded,q)&&Descriptor(loaded,q)&&Sample(loaded,q)&&ColorExact(loaded,q)&&loaded.name==q.name&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(loaded,out guid,out id)&&guid==q.guid&&id==q.localId;
            Need(r.unloadedAndReloaded);
            r.phase=5;var script=AssetDatabase.LoadAssetAtPath<MonoScript>(Script);string sg;long sid;
            Need(script!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out sg,out sid));
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out sg,out sid));
            r.witnessScriptExact=script.GetClass()==typeof(GTTextureReferenceWitness)&&sid==11500000&&sg!=q.guid&&Regex.IsMatch(sg,"^[0-9a-f]{32}$");
            Need(r.witnessScriptExact);
            string yaml="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"+
                "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"+
                "  m_Script: {fileID: 11500000, guid: "+sg+", type: 3}\n  m_Name: GTTextureReferenceWitness\n  m_EditorClassIdentifier: \n"+
                "  textureReference: {fileID: 2800000, guid: "+q.guid+", type: 3}\n";
            byte[] witness=System.Text.Encoding.UTF8.GetBytes(yaml);WriteNew(Witness,witness);
            AssetDatabase.ImportAsset(Witness,ImportAssetOptions.ForceSynchronousImport);
            var probe=AssetDatabase.LoadAssetAtPath<GTTextureReferenceWitness>(Witness);r.witnessLoaded=probe!=null;
            r.witnessReferenceExact=probe!=null&&probe.textureReference!=null&&probe.textureReference==loaded&&Raw(probe.textureReference,q)&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(probe.textureReference,out guid,out id)&&guid==q.guid&&id==q.localId;
            r.witnessTupleUnchanged=Hash(Witness)==Sha(witness);
            Need(r.witnessLoaded&&r.witnessReferenceExact&&r.witnessTupleUnchanged);
            r.sourcePinsAfterExact=Hash(query)==pin&&Hash(rawPath)==q.rawSha;Need(r.sourcePinsAfterExact);
            r.bytes=q.rawBytes;r.mips=q.mips;r.completed=true;r.phase=0;exit=0;
        }catch(Exception){}
        finally{
            if(dir!=null&&Directory.Exists(dir))File.WriteAllText(Path.Combine(dir,"texture-result.json"),JsonUtility.ToJson(r));
            EditorApplication.Exit(exit);
        }
    }
}
