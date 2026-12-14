#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.Rendering;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
namespace RaftGT {
public static class P05Rank17TextureStackPersistence {
 [Serializable] public class Item {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW;
  public string rawSha; public bool srgb,sourceReadable;
 }
 [Serializable] public class Input { public string runId; public Item[] items; }
 [Serializable] public class Slot {public string name,resolution;public int target;public int[] bits;}
 [Serializable] public class MaterialItem {public int ordinal;public Slot[] slots;}
 [Serializable] public class TexEnvInput {public string runId;public MaterialItem[] materials;}
 [Serializable] public class NumericSlot {public string name;public int[] bits;}
 [Serializable] public class NumericMaterial {public int ordinal;public NumericSlot[] colors,floats;}
 [Serializable] public class NumericInput {public string runId;public NumericMaterial[] materials;}
 [Serializable] public class MetadataItem {public int ordinal,rawQueue,lightmapFlags,overrideTagCount;public bool instancing,doubleSidedGI;}
 [Serializable] public class MetadataInput {public string runId;public MetadataItem[] materials;}
 [Serializable] public class KeywordItem {public int ordinal;public string[] invalid;}
 [Serializable] public class KeywordInput {public string runId;public KeywordItem[] materials;}
 [Serializable] public class MaterialRow {
  public int stackBefore=-3,stackAfter=-3;
  public bool keywordBeforeSave,keywordAfterReload;public int invalidKeywordCount,activeKeywordsBefore,activeKeywordsAfter;
  public bool numericBeforeSave,numericAfterReload;
  public int numericFloatCount,allSavedFloatCount,allSavedColorCount;
  public bool allSavedBefore,allSavedAfter,metadataBeforeSave,metadataAfterReload;
  public int ordinal,slots,bound,nulls,uvComponents;public string guid;public long localId;
  public bool beforeSave,afterReload,shaderExact,identityStable,metaUnchanged;
 }
 [Serializable] public class Row {
  public int ordinal,bytes,mips; public long localId; public string guid;
  public bool beforeSave,afterImport,afterReload,stableGeneratedIdentity,nativeImporter,persistentMainAsset;
  public string importerKind="unobserved";
  public bool savedPersistent,savedMainAsset,savedMainTypeTexture2D,savedMainObjectExact,savedPathExact;
  public bool importedDescriptor,importedColor,importedSampler,importedRaw,importedIdentity;
  public bool policyChanged,finalReadable,finalPolicyExact,finalIdentity,finalDescriptor,finalSampler,finalName,metaUnchanged,assetMutationExact;
 }
 [Serializable] public class Result {
  public string runId,unityVersion; public int phase; public bool complete;
  public List<Row> rows=new List<Row>();
  public List<MaterialRow> materials=new List<MaterialRow>();
  public string materialShaderGuid;public long materialShaderLocalId;
  public bool privateGuard,materialShaderNamesExact,materialShaderIdentity,texturesUnchangedDuringBinding,materialsComplete;
  public bool numericComplete,allSavedComplete,metadataComplete,keywordComplete,candidateSupported;public int candidatePropertyCount,candidateTextureCount,candidateFloatRangeCount,candidatePassCount;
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
 static float Float(int b)=>BitConverter.ToSingle(BitConverter.GetBytes(b),0);
 static string TexturePath(int i)=>"Assets/GTNative/t"+i+".asset";
 static bool MatIdentity(Material m,string p,string g,long id){
  return m!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string x,out long y)&&x==g&&y==id&&AssetDatabase.GUIDToAssetPath(g)==p&&EditorUtility.IsPersistent(m)&&AssetDatabase.IsMainAsset(m)&&AssetDatabase.LoadMainAssetAtPath(p)==m;
 }
 static Texture2D Target(Slot s,Result r){
  if(s.target==-1){Need(s.resolution=="null");return null;}
  Need(s.target>=0&&s.target<r.rows.Count&&(s.resolution=="local"||s.resolution=="external_owner"));
  var row=r.rows[s.target];var path=TexturePath(s.target);var t=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
  Need(Identity(t,path,row.guid,row.localId)&&!t.isReadable);return t;
 }
 static bool CheckMaterial(Material m,Shader sh,MaterialItem q,Result r){
  if(m==null||m.shader!=sh)return false;
  if(!new HashSet<string>(m.GetTexturePropertyNames(),StringComparer.Ordinal).SetEquals(q.slots.Select(s=>s.name)))return false;
  foreach(var s in q.slots){
   if(!m.HasProperty(s.name)||s.bits.Length!=4)return false;
   var t=Target(s,r);if(m.GetTexture(s.name)!=t)return false;
   var scale=m.GetTextureScale(s.name);var offset=m.GetTextureOffset(s.name);
   if(Bits(scale.x)!=s.bits[0]||Bits(scale.y)!=s.bits[1]||Bits(offset.x)!=s.bits[2]||Bits(offset.y)!=s.bits[3])return false;
  }
  return true;
 }
 static bool NumericCheck(Material m,NumericMaterial n){
  return m!=null&&n.floats.Length==5&&n.floats.All(s=>m.HasProperty(s.name)&&s.bits.Length==1&&Bits(m.GetFloat(s.name))==s.bits[0]);
 }
 static void ApplyNumeric(Material m,Shader sh,NumericMaterial n){
  var names=new HashSet<string>(StringComparer.Ordinal);
  for(int i=0;i<sh.GetPropertyCount();i++){
   var ty=sh.GetPropertyType(i);
   if(ty==ShaderPropertyType.Float||ty==ShaderPropertyType.Range)Need(names.Add(sh.GetPropertyName(i)));
  }
  Need(names.Count==5&&n.floats.Length==5&&names.SetEquals(n.floats.Select(s=>s.name))&&n.floats.Select(s=>s.name).Distinct().Count()==5);
  foreach(var s in n.floats){Need(s.bits.Length==1&&m.HasProperty(s.name));m.SetFloat(s.name,Float(s.bits[0]));}
 }
 static SerializedProperty PairPart(SerializedProperty pair,string name){
  var p=pair.FindPropertyRelative(name);
  if(p==null)p=pair.FindPropertyRelative(name=="first"?"m_First":"m_Second");
  Need(p!=null);return p;
 }
 static SerializedProperty SavedArray(SerializedObject so,string field){
  var p=so.FindProperty("m_SavedProperties."+field);Need(p!=null&&p.isArray);return p;
 }
 static void WriteSaved(SerializedProperty a,NumericSlot[] slots,bool color){
  a.arraySize=slots.Length;
  for(int i=0;i<slots.Length;i++){
   var x=slots[i];var pair=a.GetArrayElementAtIndex(i);var k=PairPart(pair,"first");var v=PairPart(pair,"second");
   Need(k.propertyType==SerializedPropertyType.String&&x.bits.Length==(color?4:1));
   k.stringValue=x.name;
   if(color){
    Need(v.propertyType==SerializedPropertyType.Color);
    v.colorValue=new Color(Float(x.bits[0]),Float(x.bits[1]),Float(x.bits[2]),Float(x.bits[3]));
   }else{Need(v.propertyType==SerializedPropertyType.Float);v.floatValue=Float(x.bits[0]);}
  }
 }
 static bool CheckSaved(SerializedProperty a,NumericSlot[] slots,bool color){
  if(a.arraySize!=slots.Length)return false;
  var expected=slots.ToDictionary(x=>x.name,StringComparer.Ordinal);var seen=new HashSet<string>(StringComparer.Ordinal);
  for(int i=0;i<a.arraySize;i++){
   var p=a.GetArrayElementAtIndex(i);var k=PairPart(p,"first");var v=PairPart(p,"second");
   if(k.propertyType!=SerializedPropertyType.String||!seen.Add(k.stringValue)||!expected.TryGetValue(k.stringValue,out var x))return false;
   if(color){
    if(v.propertyType!=SerializedPropertyType.Color||x.bits.Length!=4)return false;
    var c=v.colorValue;if(Bits(c.r)!=x.bits[0]||Bits(c.g)!=x.bits[1]||Bits(c.b)!=x.bits[2]||Bits(c.a)!=x.bits[3])return false;
   }else if(v.propertyType!=SerializedPropertyType.Float||x.bits.Length!=1||Bits(v.floatValue)!=x.bits[0])return false;
  }
  return seen.Count==expected.Count;
 }
 static bool AllSavedCheck(Material m,NumericMaterial n){
  var so=new SerializedObject(m);so.Update();
  return SavedArray(so,"m_Ints").arraySize==0&&CheckSaved(SavedArray(so,"m_Floats"),n.floats,false)&&CheckSaved(SavedArray(so,"m_Colors"),n.colors,true);
 }
 static void ApplyAllSaved(Material m,NumericMaterial n){
  Need(n.ordinal>=0&&n.ordinal<2&&n.floats.Length==(n.ordinal==0?34:21)&&n.colors.Length==2);
  var so=new SerializedObject(m);so.Update();
  Need(SavedArray(so,"m_Ints").arraySize==0);
  WriteSaved(SavedArray(so,"m_Floats"),n.floats,false);WriteSaved(SavedArray(so,"m_Colors"),n.colors,true);
  Need(so.ApplyModifiedPropertiesWithoutUndo());
  EditorUtility.SetDirty(m);
 }
 static bool MetadataCheck(Material m,Shader sh,MetadataItem x){
  if(m==null||m.shader!=sh||x.rawQueue!=-1||x.overrideTagCount!=0)return false;
  var so=new SerializedObject(m);so.Update();
  var queue=so.FindProperty("m_CustomRenderQueue");var flags=so.FindProperty("m_LightmapFlags");
  var inst=so.FindProperty("m_EnableInstancingVariants");var gi=so.FindProperty("m_DoubleSidedGI");
  return queue!=null&&queue.intValue==x.rawQueue&&m.renderQueue==sh.renderQueue
    &&flags!=null&&flags.intValue==x.lightmapFlags&&unchecked((int)m.globalIlluminationFlags)==x.lightmapFlags
    &&inst!=null&&inst.boolValue==x.instancing&&m.enableInstancing==x.instancing
    &&gi!=null&&gi.boolValue==x.doubleSidedGI&&m.doubleSidedGI==x.doubleSidedGI;
 }
 static void ApplyMetadata(Material m,MetadataItem x){
  Need(x.rawQueue==-1&&x.overrideTagCount==0);
  m.renderQueue=x.rawQueue;
  m.globalIlluminationFlags=unchecked((MaterialGlobalIlluminationFlags)x.lightmapFlags);
  m.enableInstancing=x.instancing;m.doubleSidedGI=x.doubleSidedGI;
  // Independent YAML must confirm the empty override map, not inferred tags.
  EditorUtility.SetDirty(m);
 }
 static bool KeywordCheck(Material m,KeywordItem x){
  if(m==null||x.invalid==null||x.invalid.Length!=2||x.invalid.Distinct(StringComparer.Ordinal).Count()!=2)return false;
  var so=new SerializedObject(m);so.Update();
  var v=so.FindProperty("m_ValidKeywords");var i=so.FindProperty("m_InvalidKeywords");var d=so.FindProperty("disabledShaderPasses");
  if(v==null||i==null||d==null||!v.isArray||!i.isArray||!d.isArray||v.arraySize!=0||i.arraySize!=2||d.arraySize!=0||m.enabledKeywords.Length!=0)return false;
  var got=new HashSet<string>(StringComparer.Ordinal);
  for(int k=0;k<i.arraySize;k++){var p=i.GetArrayElementAtIndex(k);if(p.propertyType!=SerializedPropertyType.String||!got.Add(p.stringValue))return false;}
  return got.SetEquals(x.invalid);
 }
 static void ApplyInvalidKeywords(Material m,KeywordItem x){
  Need(x.invalid!=null&&x.invalid.Length==2&&x.invalid.Distinct(StringComparer.Ordinal).Count()==2&&m.enabledKeywords.Length==0);
  var so=new SerializedObject(m);so.Update();
  var v=so.FindProperty("m_ValidKeywords");var i=so.FindProperty("m_InvalidKeywords");var d=so.FindProperty("disabledShaderPasses");
  Need(v!=null&&i!=null&&d!=null&&v.isArray&&i.isArray&&d.isArray&&v.arraySize==0&&i.arraySize==0&&d.arraySize==0);
  i.arraySize=x.invalid.Length;
  for(int k=0;k<x.invalid.Length;k++){var p=i.GetArrayElementAtIndex(k);Need(p.propertyType==SerializedPropertyType.String&&!String.IsNullOrEmpty(x.invalid[k]));p.stringValue=x.invalid[k];}
  Need(so.ApplyModifiedPropertiesWithoutUndo());EditorUtility.SetDirty(m);
 }
 static int TextureStackCount(Material m){
  var so=new SerializedObject(m);so.Update();
  var stack=so.FindProperty("m_BuildTextureStacks");
  if(stack==null)return -1;
  if(!stack.isArray||stack.propertyType==SerializedPropertyType.String||stack.arraySize<0||stack.arraySize>4096)return -2;
  return stack.arraySize;
 }
 static void BindMaterials(string root,string priv,Result r){
  r.phase=61;
  var q=JsonUtility.FromJson<TexEnvInput>(File.ReadAllText(Path.Combine(priv,"texenv-input.json")));
  Need(q.runId==r.runId&&q.materials.Length==2&&r.rows.Count==5);
  var nq=JsonUtility.FromJson<NumericInput>(File.ReadAllText(Path.Combine(priv,"numeric-input.json")));
  Need(nq.runId==r.runId&&nq.materials.Length==2);
  var aq=JsonUtility.FromJson<NumericInput>(File.ReadAllText(Path.Combine(priv,"all-numeric-input.json")));
  Need(aq.runId==r.runId&&aq.materials.Length==2);
  var mq=JsonUtility.FromJson<MetadataInput>(File.ReadAllText(Path.Combine(priv,"material-metadata-input.json")));
  Need(mq.runId==r.runId&&mq.materials.Length==2);
  var kq=JsonUtility.FromJson<KeywordInput>(File.ReadAllText(Path.Combine(priv,"keyword-input.json")));
  Need(kq.runId==r.runId&&kq.materials.Length==2);
  var snapshot=new string[10];
  for(int i=0;i<5;i++){var p=Path.Combine(root,TexturePath(i));snapshot[i*2]=Sha(File.ReadAllBytes(p));snapshot[i*2+1]=Sha(File.ReadAllBytes(p+".meta"));}
  const string sp="Assets/GTSourceTexEnv.shader";
  var sh=AssetDatabase.LoadAssetAtPath<Shader>(sp);Need(sh!=null&&!ShaderUtil.ShaderHasError(sh));
  Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sh,out string sg,out long sid)&&!String.IsNullOrEmpty(sg)&&sid>0&&AssetDatabase.GUIDToAssetPath(sg)==sp);
  r.materialShaderGuid=sg;r.materialShaderLocalId=sid;r.materialShaderIdentity=true;
  var names=new HashSet<string>(StringComparer.Ordinal);
  r.candidatePropertyCount=sh.GetPropertyCount();r.candidateSupported=sh.isSupported;r.candidatePassCount=sh.passCount;
  r.phase=611;
  for(int i=0;i<sh.GetPropertyCount();i++){
   var ty=sh.GetPropertyType(i);
   if(ty==ShaderPropertyType.Texture){Need(names.Add(sh.GetPropertyName(i))&&sh.GetPropertyTextureDimension(i)==TextureDimension.Tex2D);r.candidateTextureCount++;}
   else if(ty==ShaderPropertyType.Float||ty==ShaderPropertyType.Range)r.candidateFloatRangeCount++;
   else Need(false);
  }
  Need(r.candidateSupported&&r.candidatePassCount==4&&r.candidatePropertyCount==11&&r.candidateTextureCount==6&&r.candidateFloatRangeCount==5);
  r.phase=612;
  r.materialShaderNamesExact=names.Count==6&&q.materials.All(m=>m.slots.Length==6&&names.SetEquals(m.slots.Select(x=>x.name)));
  Need(r.materialShaderNamesExact);
  foreach(var m in q.materials){
   r.phase=62;Need(m.ordinal==r.materials.Count&&m.slots.Count(s=>s.target==-1)==(m.ordinal==0?1:4));
   var row=new MaterialRow{ordinal=m.ordinal,slots=6,bound=(m.ordinal==0?5:2),nulls=(m.ordinal==0?1:4),uvComponents=24};r.materials.Add(row);
   var mat=new Material(sh);mat.name="m"+m.ordinal;
   foreach(var s in m.slots){
    Need(s.bits.Length==4&&mat.HasProperty(s.name));mat.SetTexture(s.name,Target(s,r));
    mat.SetTextureScale(s.name,new Vector2(Float(s.bits[0]),Float(s.bits[1])));
    mat.SetTextureOffset(s.name,new Vector2(Float(s.bits[2]),Float(s.bits[3])));
   }
   r.phase=621;var n=nq.materials[m.ordinal];Need(n.ordinal==m.ordinal);
   ApplyNumeric(mat,sh,n);
   r.phase=622;var all=aq.materials[m.ordinal];Need(all.ordinal==m.ordinal);
   ApplyAllSaved(mat,all);
   r.phase=623;var mdq=mq.materials[m.ordinal];Need(mdq.ordinal==m.ordinal);
   ApplyMetadata(mat,mdq);row.metadataBeforeSave=MetadataCheck(mat,sh,mdq);Need(row.metadataBeforeSave);
   r.phase=624;var kwq=kq.materials[m.ordinal];Need(kwq.ordinal==m.ordinal);ApplyInvalidKeywords(mat,kwq);row.keywordBeforeSave=KeywordCheck(mat,kwq);row.invalidKeywordCount=kwq.invalid.Length;row.activeKeywordsBefore=mat.enabledKeywords.Length;Need(row.keywordBeforeSave);
   row.allSavedFloatCount=all.floats.Length;row.allSavedColorCount=all.colors.Length;
   row.allSavedBefore=AllSavedCheck(mat,all);Need(row.allSavedBefore);
   row.numericFloatCount=n.floats.Length;row.numericBeforeSave=NumericCheck(mat,n);Need(row.numericBeforeSave);
   row.beforeSave=CheckMaterial(mat,sh,m,r);Need(row.beforeSave);
   r.phase=645;row.stackBefore=TextureStackCount(mat);
   r.phase=63;string path="Assets/GTNative/m"+m.ordinal+".mat";Need(!File.Exists(path)&&!File.Exists(path+".meta"));
   AssetDatabase.CreateAsset(mat,path);AssetDatabase.SaveAssets();
   AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
   Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mat,out string g,out long id)&&!String.IsNullOrEmpty(g)&&id>0);
   row.guid=g;row.localId=id;string meta=Path.Combine(root,path+".meta");string md=Sha(File.ReadAllBytes(meta));
   Resources.UnloadAsset(mat);mat=null;
   r.phase=64;AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   mat=AssetDatabase.LoadAssetAtPath<Material>(path);row.afterReload=CheckMaterial(mat,sh,m,r);
   row.shaderExact=mat!=null&&mat.shader==sh;row.identityStable=MatIdentity(mat,path,g,id);row.metaUnchanged=Sha(File.ReadAllBytes(meta))==md;
   Need(row.afterReload&&row.shaderExact&&row.identityStable&&row.metaUnchanged);
   r.phase=641;row.numericAfterReload=NumericCheck(mat,n);Need(row.numericAfterReload);
   r.phase=642;row.allSavedAfter=AllSavedCheck(mat,all);Need(row.allSavedAfter);
   r.phase=643;row.metadataAfterReload=MetadataCheck(mat,sh,mdq);Need(row.metadataAfterReload);
   r.phase=644;row.keywordAfterReload=KeywordCheck(mat,kwq);row.activeKeywordsAfter=mat.enabledKeywords.Length;Need(row.keywordAfterReload);
   r.phase=646;row.stackAfter=TextureStackCount(mat);
   Resources.UnloadAsset(mat);
  }
  r.phase=65;
  r.texturesUnchangedDuringBinding=true;
  for(int i=0;i<5;i++){var p=Path.Combine(root,TexturePath(i));r.texturesUnchangedDuringBinding&=snapshot[i*2]==Sha(File.ReadAllBytes(p))&&snapshot[i*2+1]==Sha(File.ReadAllBytes(p+".meta"));}
  Need(r.texturesUnchangedDuringBinding&&r.materials.Count==2&&!ShaderUtil.ShaderHasError(sh));r.materialsComplete=true;r.numericComplete=r.materials.All(m=>m.numericBeforeSave&&m.numericAfterReload&&m.numericFloatCount==5);Need(r.numericComplete);r.allSavedComplete=r.materials.All(m=>m.allSavedBefore&&m.allSavedAfter);Need(r.allSavedComplete);r.metadataComplete=r.materials.All(m=>m.metadataBeforeSave&&m.metadataAfterReload);Need(r.metadataComplete);r.keywordComplete=r.materials.All(m=>m.keywordBeforeSave&&m.keywordAfterReload&&m.invalidKeywordCount==2&&m.activeKeywordsBefore==0&&m.activeKeywordsAfter==0);Need(r.keywordComplete);
 }
 public static void Run(){
  var root=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
  var priv=Path.Combine(root,"GTPrivate");var output=Path.Combine(priv,"result.json");
  var r=new Result{unityVersion=Application.unityVersion,phase=1};int code=2;
  try {
   Need(!File.Exists(output)&&Directory.Exists(priv)&&Application.unityVersion=="2021.3.45f2");
   var q=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(priv,"input.json")));
   var args=Environment.GetCommandLineArgs();int pos=Array.IndexOf(args,"-gtMipRunId");
   Need(pos>=0&&pos+1<args.Length&&q.runId==args[pos+1]&&q.items.Length==5);r.runId=q.runId;
   r.phase=11;string guard="/github/workspace/gt-mip-import-private";
   r.privateGuard=File.Exists(Path.Combine(guard,"editor-output-private"))&&File.ReadAllText(Path.Combine(guard,"editor-output-private")).Trim()==r.runId&&File.Exists(Path.Combine(guard,"unity-driver.tsv"));Need(r.privateGuard);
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
    Resources.UnloadAsset(saved);
   }
   BindMaterials(root,priv,r);
   r.phase=0;r.complete=true;code=0;
  } catch(Exception e){Debug.LogError("GT_P05_NATIVE_MIP_EDITOR_BLOCKED phase="+r.phase+" type="+e.GetType().Name);}
  finally {try{File.WriteAllText(output,JsonUtility.ToJson(r,true));}catch{code=2;}EditorApplication.Exit(code);}
 }
}
}
#endif
