#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
namespace RaftGT {
public static class P05NativeMipPersistence {
 [Serializable] public class Item {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW;
  public string rawSha; public bool srgb;
 }
 [Serializable] public class Input { public string runId; public Item[] items; }
 [Serializable] public class Row {
  public int ordinal,bytes,mips; public long localId; public string guid;
  public bool beforeSave,afterImport,afterReload,stableGeneratedIdentity,nativeImporter,persistentMainAsset;
 }
 [Serializable] public class Result {
  public string runId,unityVersion; public int phase; public bool complete;
  public List<Row> rows=new List<Row>();
 }
 static void Need(bool b){if(!b)throw new InvalidOperationException("native_mip_predicate");}
 static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x)=>BitConverter.ToInt32(BitConverter.GetBytes(x),0);
 static void Sampler(Texture2D t,Item q){
  float bias=BitConverter.ToSingle(BitConverter.GetBytes(q.biasBits),0);
  Need(q.filterMode>=0&&q.filterMode<=2&&q.aniso>=0&&q.aniso<=16&&q.wrapU>=0&&q.wrapU<=3&&q.wrapV>=0&&q.wrapV<=3&&q.wrapW>=0&&q.wrapW<=3&&!float.IsNaN(bias)&&!float.IsInfinity(bias));
  t.filterMode=(FilterMode)q.filterMode;t.anisoLevel=q.aniso;t.mipMapBias=bias;
  t.wrapModeU=(TextureWrapMode)q.wrapU;t.wrapModeV=(TextureWrapMode)q.wrapV;t.wrapModeW=(TextureWrapMode)q.wrapW;
 }
 static bool Exact(Texture2D t,Item q){
  if(t==null||!t.isReadable||t.width!=q.width||t.height!=q.height||t.mipmapCount!=q.mips||(int)t.format!=q.format)return false;
  if(GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)!=q.srgb)return false;
  if((int)t.filterMode!=q.filterMode||t.anisoLevel!=q.aniso||Bits(t.mipMapBias)!=q.biasBits||(int)t.wrapModeU!=q.wrapU||(int)t.wrapModeV!=q.wrapV||(int)t.wrapModeW!=q.wrapW)return false;
  var b=t.GetRawTextureData<byte>();return b.Length==q.rawBytes&&Sha(b.ToArray())==q.rawSha;
 }
 static bool Identity(Texture2D t,string path,string guid,long local){
  return t!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string g,out long id)&&g==guid&&id==local&&AssetDatabase.GUIDToAssetPath(guid)==path;
 }
 public static void Run(){
  var root=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
  var priv=Path.Combine(root,"GTPrivate");var output=Path.Combine(priv,"result.json");
  var r=new Result{unityVersion=Application.unityVersion,phase=1};int code=2;
  try {
   Need(!File.Exists(output)&&Directory.Exists(priv)&&Application.unityVersion=="2021.3.45f2");
   var q=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(priv,"input.json")));
   var args=Environment.GetCommandLineArgs();int pos=Array.IndexOf(args,"-gtMipRunId");
   Need(pos>=0&&pos+1<args.Length&&q.runId==args[pos+1]&&q.items.Length==4);r.runId=q.runId;
   Need(!Directory.Exists(Path.Combine(Application.dataPath,"GTNative")));Directory.CreateDirectory(Path.Combine(Application.dataPath,"GTNative"));
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   EditorSettings.serializationMode=SerializationMode.ForceText;
   foreach(var t in q.items){
    r.phase=2;Need(t.ordinal==r.rows.Count&&(t.format==10||t.format==12)&&t.mips>0&&t.rawBytes>0);
    var row=new Row{ordinal=t.ordinal,bytes=t.rawBytes,mips=t.mips};r.rows.Add(row);
    var raw=File.ReadAllBytes(Path.Combine(priv,"t"+t.ordinal+".raw"));Need(raw.Length==t.rawBytes&&Sha(raw)==t.rawSha);
    var tex=new Texture2D(t.width,t.height,(TextureFormat)t.format,t.mips,!t.srgb);
    tex.name="t"+t.ordinal;tex.LoadRawTextureData(raw);Sampler(tex,t);tex.Apply(false,false);
    row.beforeSave=Exact(tex,t);Need(row.beforeSave);
    r.phase=3;string path="Assets/GTNative/t"+t.ordinal+".asset";
    Need(!File.Exists(path)&&!File.Exists(path+".meta"));
    AssetDatabase.CreateAsset(tex,path);AssetDatabase.SaveAssets();
    AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
    Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out string guid,out long local)&&!String.IsNullOrEmpty(guid)&&local>0);
    row.guid=guid;row.localId=local;
    Resources.UnloadAsset(tex);tex=null;
    r.phase=4;AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
    var saved=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    row.afterImport=Exact(saved,t);Need(row.afterImport&&Identity(saved,path,guid,local));
    var importer=AssetImporter.GetAtPath(path);row.nativeImporter=importer!=null&&importer.GetType().FullName=="UnityEditor.NativeFormatImporter";
    row.persistentMainAsset=EditorUtility.IsPersistent(saved)&&AssetDatabase.IsMainAsset(saved)&&AssetDatabase.LoadMainAssetAtPath(path)==saved;
    Need(row.nativeImporter&&row.persistentMainAsset);
    r.phase=5;Resources.UnloadAsset(saved);saved=null;
    saved=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    row.afterReload=Exact(saved,t);row.stableGeneratedIdentity=Identity(saved,path,guid,local);Need(row.afterReload&&row.stableGeneratedIdentity);
    Resources.UnloadAsset(saved);
   }
   r.phase=0;r.complete=true;code=0;
  } catch(Exception e){Debug.LogError("GT_P05_NATIVE_MIP_EDITOR_BLOCKED phase="+r.phase+" type="+e.GetType().Name);}
  finally {try{File.WriteAllText(output,JsonUtility.ToJson(r,true));}catch{code=2;}EditorApplication.Exit(code);}
 }
}
}
#endif
