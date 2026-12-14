#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
namespace RaftGT {
public static class P05Rank18Rank20NativeGpu {
 [Serializable] public class Item {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW;
  public string rawSha; public bool srgb,sourceReadable;
 }
 [Serializable] public class Input { public string runId; public Item[] items; }
 [Serializable] public class Point {public int x,y;}
 [Serializable] public class Level {public int level,width,height;public Point[] points;}
 [Serializable] public class GpuItem {public int ordinal;public Level[] levels;}
 [Serializable] public class Cal {public int ordinal,width,height,format,mips;public bool srgb;public string rawSha;public Level[] levels;}
 [Serializable] public class GpuInput {public string runId;public GpuItem[] items;public Cal[] calibration;}
 [Serializable] public class Sample {public int level,width,height;public float[] values;}
 [Serializable] public class CalRow {public int ordinal;public List<Sample> levels;}
 [Serializable] public class Row {
  public int ordinal,bytes,mips; public long localId; public string guid;
  public bool beforeSave,afterImport,afterReload,stableGeneratedIdentity,nativeImporter,persistentMainAsset;
  public string importerKind="unobserved";
  public bool savedPersistent,savedMainAsset,savedMainTypeTexture2D,savedMainObjectExact,savedPathExact;
  public bool importedDescriptor,importedColor,importedSampler,importedRaw,importedIdentity;
  public bool policyChanged,finalReadable,finalPolicyExact,finalIdentity,finalDescriptor,finalSampler,finalName,metaUnchanged,assetMutationExact;
  public List<Sample> gpuBefore,gpuAfter;
  public bool gpuBeforeDiskUnchanged,gpuAfterDiskUnchanged;
 }
 [Serializable] public class Result {
  public string runId,unityVersion; public int phase; public bool complete;
  public List<Row> rows=new List<Row>();
  public List<CalRow> calibration=new List<CalRow>();
  public bool privateGuard,softwareVulkan,linear,computeSupported;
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
 static float[] Read(ComputeShader s,Texture2D t,Level l){
  Need(l.points!=null&&l.points.Length>0&&l.points.Length<=64&&l.level>=0&&l.level<t.mipmapCount&&l.width==Math.Max(1,t.width>>l.level)&&l.height==Math.Max(1,t.height>>l.level));
  foreach(var p in l.points)Need(p.x>=0&&p.x<l.width&&p.y>=0&&p.y<l.height);
  var points=new ComputeBuffer(l.points.Length,8);var output=new ComputeBuffer(l.points.Length,16);
  try{
   var gpuPoints=new Vector2Int[l.points.Length];for(int i=0;i<gpuPoints.Length;i++)gpuPoints[i]=new Vector2Int(l.points[i].x,l.points[i].y);
   points.SetData(gpuPoints);var sentinel=new Vector4[l.points.Length];for(int i=0;i<sentinel.Length;i++)sentinel[i]=new Vector4(-10,-10,-10,-10);output.SetData(sentinel);
   int k=s.FindKernel("ReadMip");s.SetTexture(k,"_Input",t);s.SetBuffer(k,"_Points",points);s.SetBuffer(k,"_Output",output);s.SetInt("_Level",l.level);s.SetInt("_Count",l.points.Length);s.Dispatch(k,(l.points.Length+63)/64,1,1);
   var data=new Vector4[l.points.Length];output.GetData(data);var result=new float[data.Length*4];
   for(int i=0;i<data.Length;i++){result[4*i]=data[i].x;result[4*i+1]=data[i].y;result[4*i+2]=data[i].z;result[4*i+3]=data[i].w;}
   return result;
  }finally{points.Release();output.Release();}
 }
 static List<Sample> Observe(ComputeShader s,Texture2D t,Level[] levels){
  Need(levels!=null&&levels.Length==t.mipmapCount);var rows=new List<Sample>();
  for(int i=0;i<levels.Length;i++){var l=levels[i];Need(l.level==i);rows.Add(new Sample{level=l.level,width=l.width,height=l.height,values=Read(s,t,l)});}return rows;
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
   r.phase=11;
   string guard="/github/workspace/gt-mip-import-private";
   r.privateGuard=File.Exists(Path.Combine(guard,"editor-output-private"))&&File.ReadAllText(Path.Combine(guard,"editor-output-private")).Trim()==r.runId&&File.Exists(Path.Combine(guard,"unity-driver.tsv"));
   r.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&(SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
   r.linear=QualitySettings.activeColorSpace==ColorSpace.Linear;r.computeSupported=SystemInfo.supportsComputeShaders;
   Need(Application.isBatchMode&&r.privateGuard&&r.softwareVulkan&&r.linear&&r.computeSupported);
   var gpu=JsonUtility.FromJson<GpuInput>(File.ReadAllText(Path.Combine(priv,"gpu-input.json")));
   Need(gpu.runId==r.runId&&gpu.items.Length==4&&gpu.calibration.Length==4);
   var compute=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/MipRead.compute");Need(compute!=null);
   r.phase=12;
   foreach(var cal in gpu.calibration){
    Need(cal.ordinal==r.calibration.Count&&cal.width==8&&cal.height==8&&cal.mips==4&&cal.format==(cal.ordinal<2?10:12)&&cal.srgb==(cal.ordinal%2==1)&&SystemInfo.SupportsTextureFormat((TextureFormat)cal.format));
    var bytes=File.ReadAllBytes(Path.Combine(priv,"cal"+cal.ordinal+".raw"));Need(Sha(bytes)==cal.rawSha);
    var tcal=new Texture2D(cal.width,cal.height,(TextureFormat)cal.format,cal.mips,!cal.srgb);
    try{tcal.LoadRawTextureData(bytes);tcal.Apply(false,false);Need(tcal.mipmapCount==cal.mips&&GraphicsFormatUtility.IsSRGBFormat(tcal.graphicsFormat)==cal.srgb);r.calibration.Add(new CalRow{ordinal=cal.ordinal,levels=Observe(compute,tcal,cal.levels)});}
    finally{UnityEngine.Object.DestroyImmediate(tcal);}
   }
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
    r.phase=41;Need(saved!=null);
    row.importedDescriptor=saved.isReadable&&saved.width==t.width&&saved.height==t.height&&saved.mipmapCount==t.mips&&(int)saved.format==t.format;
    row.importedColor=GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)==t.srgb;
    row.importedSampler=(int)saved.filterMode==t.filterMode&&saved.anisoLevel==t.aniso&&Bits(saved.mipMapBias)==t.biasBits&&(int)saved.wrapModeU==t.wrapU&&(int)saved.wrapModeV==t.wrapV&&(int)saved.wrapModeW==t.wrapW;
    if(saved.isReadable){var b=saved.GetRawTextureData<byte>();row.importedRaw=b.Length==t.rawBytes&&Sha(b.ToArray())==t.rawSha;}
    row.importedIdentity=Identity(saved,path,guid,local);
    var importer=AssetImporter.GetAtPath(path);
    row.nativeImporter=importer!=null&&importer.GetType().FullName=="UnityEditor.NativeFormatImporter";
    row.importerKind=row.nativeImporter?"native_format":importer==null?"missing":importer.GetType().FullName=="UnityEditor.AssetImporter"?"generic_asset":"other";
    row.savedPersistent=EditorUtility.IsPersistent(saved);row.savedMainAsset=AssetDatabase.IsMainAsset(saved);
    row.savedMainTypeTexture2D=AssetDatabase.GetMainAssetTypeAtPath(path)==typeof(Texture2D);
    row.savedMainObjectExact=AssetDatabase.LoadMainAssetAtPath(path)==saved;
    row.savedPathExact=AssetDatabase.GetAssetPath(saved)==path;
    row.persistentMainAsset=row.savedPersistent&&row.savedMainAsset&&row.savedMainTypeTexture2D&&row.savedMainObjectExact&&row.savedPathExact;
    Debug.Log("GT_P05_NATIVE_MIP_IMPORT_GATES ordinal="+t.ordinal+" descriptor="+row.importedDescriptor+" color="+row.importedColor+" sampler="+row.importedSampler+" raw="+row.importedRaw+" identity="+row.importedIdentity+" importer="+row.importerKind+" persistentMain="+row.persistentMainAsset);
    r.phase=42;Need(row.importedDescriptor);
    r.phase=43;Need(row.importedColor);
    r.phase=44;Need(row.importedSampler);
    r.phase=45;Need(row.importedRaw);
    r.phase=46;Need(row.importedIdentity);
    row.afterImport=Exact(saved,t);Need(row.afterImport);
    // Generic AssetImporter is only a candidate here. The host independently
    // requires exact NativeFormatImporter YAML, local ID, raw and sampler proof.
    r.phase=47;Need(row.importerKind=="native_format"||row.importerKind=="generic_asset");
    r.phase=48;Need(row.persistentMainAsset);
    r.phase=5;Resources.UnloadAsset(saved);saved=null;
    saved=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    row.afterReload=Exact(saved,t);row.stableGeneratedIdentity=Identity(saved,path,guid,local);Need(row.afterReload&&row.stableGeneratedIdentity);
    r.phase=51;
    string full=Path.Combine(root,path);
    string assetBefore=Sha(File.ReadAllBytes(full)),metaBefore=Sha(File.ReadAllBytes(full+".meta"));
    var spec=gpu.items[t.ordinal];Need(spec.ordinal==t.ordinal&&!t.sourceReadable);
    r.phase=56;row.gpuBefore=Observe(compute,saved,spec.levels);
    row.gpuBeforeDiskUnchanged=Sha(File.ReadAllBytes(full))==assetBefore&&Sha(File.ReadAllBytes(full+".meta"))==metaBefore;Need(row.gpuBeforeDiskUnchanged);
    r.phase=51;
    var so=new SerializedObject(saved);var flag=so.FindProperty("m_IsReadable");
    Need(flag!=null&&flag.propertyType==SerializedPropertyType.Boolean&&flag.boolValue&&saved.isReadable);
    if(!t.sourceReadable){
     flag.boolValue=false;
     row.policyChanged=so.ApplyModifiedPropertiesWithoutUndo();Need(row.policyChanged);
     EditorUtility.SetDirty(saved);AssetDatabase.SaveAssets();
    }
    Resources.UnloadAsset(saved);saved=null;
    r.phase=52;AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
    saved=AssetDatabase.LoadAssetAtPath<Texture2D>(path);Need(saved!=null);
    var finalSO=new SerializedObject(saved);var finalFlag=finalSO.FindProperty("m_IsReadable");
    row.finalReadable=saved.isReadable;
    row.finalPolicyExact=finalFlag!=null&&finalFlag.propertyType==SerializedPropertyType.Boolean&&finalFlag.boolValue==t.sourceReadable&&row.finalReadable==t.sourceReadable;
    row.finalIdentity=Identity(saved,path,guid,local)&&EditorUtility.IsPersistent(saved)&&AssetDatabase.IsMainAsset(saved)&&AssetDatabase.GetMainAssetTypeAtPath(path)==typeof(Texture2D)&&AssetDatabase.LoadMainAssetAtPath(path)==saved&&AssetDatabase.GetAssetPath(saved)==path;
    row.finalDescriptor=saved.width==t.width&&saved.height==t.height&&saved.mipmapCount==t.mips&&(int)saved.format==t.format&&GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)==t.srgb;
    row.finalSampler=(int)saved.filterMode==t.filterMode&&saved.anisoLevel==t.aniso&&Bits(saved.mipMapBias)==t.biasBits&&(int)saved.wrapModeU==t.wrapU&&(int)saved.wrapModeV==t.wrapV&&(int)saved.wrapModeW==t.wrapW;
    row.finalName=saved.name=="t"+t.ordinal;
    row.metaUnchanged=Sha(File.ReadAllBytes(full+".meta"))==metaBefore;
    row.assetMutationExact=(Sha(File.ReadAllBytes(full))!=assetBefore)==!t.sourceReadable;
    r.phase=53;Need(row.finalPolicyExact&&row.policyChanged==!t.sourceReadable);
    r.phase=54;Need(row.finalIdentity&&row.finalDescriptor&&row.finalSampler&&row.finalName);
    r.phase=55;Need(row.metaUnchanged&&row.assetMutationExact);
    if(t.sourceReadable)Need(Exact(saved,t));
    r.phase=57;string assetAfter=Sha(File.ReadAllBytes(full));
    row.gpuAfter=Observe(compute,saved,spec.levels);
    row.gpuAfterDiskUnchanged=Sha(File.ReadAllBytes(full))==assetAfter&&Sha(File.ReadAllBytes(full+".meta"))==metaBefore;
    Need(row.gpuAfterDiskUnchanged&&!saved.isReadable&&Identity(saved,path,guid,local));
    Resources.UnloadAsset(saved);
   }
   r.phase=0;r.complete=true;code=0;
  } catch(Exception e){Debug.LogError("GT_P05_NATIVE_MIP_EDITOR_BLOCKED phase="+r.phase+" type="+e.GetType().Name);}
  finally {try{File.WriteAllText(output,JsonUtility.ToJson(r,true));}catch{code=2;}EditorApplication.Exit(code);}
 }
}
}
#endif
