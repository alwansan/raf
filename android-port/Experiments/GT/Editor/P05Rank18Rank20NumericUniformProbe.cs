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
public static class P05Rank18Rank20NumericUniformProbe {
 [Serializable] public class Item {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW;
  public string rawSha; public bool srgb,sourceReadable;
 }
 [Serializable] public class Input { public string runId; public Item[] items; }
 [Serializable] public class Slot {public string name,resolution;public int target;public int[] bits;}
 [Serializable] public class MaterialItem {public int ordinal,rank;public Slot[] slots;}
 [Serializable] public class TexEnvInput {public string runId;public MaterialItem[] materials;}
 [Serializable] public class NumericSlot {public string name;public int[] bits;}
 [Serializable] public class NumericMaterial {public int ordinal,rank;public NumericSlot[] colors,floats;public string[] validKeywords,invalidKeywords,disabledPasses;}
 [Serializable] public class NumericInput {public string runId;public NumericMaterial[] materials;}
 [Serializable] public class ColorStats {
  public int properties,otherFlags,storedMissing;
  public int[] flags=new int[4],getColor=new int[2],getVector=new int[2],serialized=new int[2],colorVector=new int[2];
  public int[] colorTransforms=new int[4],vectorTransforms=new int[4],colorUlp=new int[5],vectorUlp=new int[5];
 }
 [Serializable] public class ColorWitness {
  public int flag;
  public int[] candidateColor,candidateVector,candidateStored,referenceColor,referenceVector,referenceStored;
 }
 [Serializable] public class NumericWitness {
  public int[] floatBits;public List<ColorWitness> colors=new List<ColorWitness>();
 }
 [Serializable] public class MetadataItem {public int ordinal,rank,rawQueue,lightmapFlags,overrideTagCount;public bool instancing,doubleSidedGI;}
 [Serializable] public class MetadataInput {public string runId;public MetadataItem[] materials;}
 [Serializable] public class UniformRow {
  public int ordinal,rank,passCount,candidatePassCount=-1,referencePassCount=-1,currentProperty=-1,sourceColorFlagged,sourceFloatFlagged,sourceFloatFlagsOr;
  public bool deviceAdmitted,formatAdmitted,shadersAdmitted,passPopulationExact,declarationExact,cloneSavedExact,cloneWitnessExact,cloneStoredExact,referenceInputsExact,targetExact,originalUnchanged,controlExact;
  public List<UniformRead> reads=new List<UniformRead>();
 }
 [Serializable] public class UniformRead {public int ordinal;public int[] candidate,repeatCandidate,reference,repeatReference;}
 [Serializable] public class MaterialRow {
  public int ordinal,rank,slots,bound,nulls,uvComponents;public string guid,shaderGuid;public long localId,shaderLocalId;
  public bool candidateSupported,materialShaderNamesExact;public int candidatePropertyCount,candidateTextureCount,candidatePassCount;
  public bool beforeSave,afterReload,shaderExact,identityStable,metaUnchanged;
  public bool numericBeforeSave,numericAfterReload,emptyKeywordApiBefore,emptyKeywordApiAfter,allSavedBefore,allSavedAfter;
  public int numericFloatCount,numericColorCount,allSavedFloatCount,allSavedColorCount;
  public int numericMismatchBefore=-1,numericMismatchAfter=-1;
  public int[] setterMismatch=new int[0],rewriteMismatch=new int[0],reapplyMismatch=new int[0];
  public bool allSavedAfterRewrite,reapplyAttempted;
  public ColorStats setterColor,rewriteColor,reapplyColor;
  public NumericWitness rawBefore,rawAfter;public bool referenceBefore,referenceAfter,metadataBeforeSave,metadataAfterReload;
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
  public string runId,unityVersion,failureType,activeColorSpace,projectColorSpace; public int phase; public bool complete;
  public List<ColorStats> calibration=new List<ColorStats>();public bool colorControls,rawPersistenceComplete,metadataComplete,uniformProbeComplete,softwareVulkanFloatTarget;
  public List<UniformRow> uniformRows=new List<UniformRow>();
  public List<Row> rows=new List<Row>();
  public List<MaterialRow> materials=new List<MaterialRow>();
  public string materialShaderGuid;public long materialShaderLocalId;
  public bool privateGuard,materialShaderNamesExact,materialShaderIdentity,texturesUnchangedDuringBinding,materialsComplete,numericComplete,allSavedComplete;
  public bool candidateSupported;public int candidatePropertyCount,candidateTextureCount,candidateColorCount,candidateFloatRangeCount,candidatePassCount;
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
  if(m==null)return false;
  foreach(var s in n.floats){if(!m.HasProperty(s.name)||s.bits.Length!=1||Bits(m.GetFloat(s.name))!=s.bits[0])return false;}
  foreach(var s in n.colors){
   if(!m.HasProperty(s.name)||s.bits.Length!=4)return false;
   var c=m.GetColor(s.name);
   if(Bits(c.r)!=s.bits[0]||Bits(c.g)!=s.bits[1]||Bits(c.b)!=s.bits[2]||Bits(c.a)!=s.bits[3])return false;
  }
  return true;
 }
 static int NumericMismatchLanes(Material m,NumericMaterial n){
  try{
   if(m==null)return -1;
   int count=0;
   foreach(var s in n.floats){
    if(s.bits.Length!=1)return -1;
    if(!m.HasProperty(s.name)||Bits(m.GetFloat(s.name))!=s.bits[0])count++;
   }
   foreach(var s in n.colors){
    if(s.bits.Length!=4)return -1;
    if(!m.HasProperty(s.name)){count+=4;continue;}
    var c=m.GetColor(s.name);
    if(Bits(c.r)!=s.bits[0])count++;if(Bits(c.g)!=s.bits[1])count++;
    if(Bits(c.b)!=s.bits[2])count++;if(Bits(c.a)!=s.bits[3])count++;
   }
   return count;
  }catch{return -1;}
 }
 // Anonymous counts: float, RGB, alpha; no original names or values published.
 static int[] MismatchPartition(Material m,NumericMaterial n){
  var count=new int[3];
  foreach(var s in n.floats){
   Need(s.bits.Length==1);
   if(!m.HasProperty(s.name)||Bits(m.GetFloat(s.name))!=s.bits[0])count[0]++;
  }
  foreach(var s in n.colors){
   Need(s.bits.Length==4);
   if(!m.HasProperty(s.name)){count[1]+=3;count[2]++;continue;}
   var v=m.GetColor(s.name);
   if(Bits(v.r)!=s.bits[0])count[1]++;
   if(Bits(v.g)!=s.bits[1])count[1]++;
   if(Bits(v.b)!=s.bits[2])count[1]++;
   if(Bits(v.a)!=s.bits[3])count[2]++;
  }
  Need(count.Sum()==NumericMismatchLanes(m,n));
  return count;
 }
 static bool Finite(float x)=>!float.IsNaN(x)&&!float.IsInfinity(x);
 static int UlpBucket(float expected,float actual){
  int e=Bits(expected),v=Bits(actual);
  Need(e!=v);
  if(!Finite(expected)||!Finite(actual)||(e<0)!=(v<0))return 4;
  long distance=Math.Abs((long)e-(long)v);
  return distance==1?0:distance<=4?1:distance<=16?2:3;
 }
 static void ClassifyMismatch(float e,float v,float linear,float gamma,int[] transform,int[] ulp){
  Need(Bits(e)!=Bits(v));
  int i=(Bits(v)==Bits(linear)?1:0)+(Bits(v)==Bits(gamma)?2:0);
  transform[i]++;ulp[UlpBucket(e,v)]++;
 }
 static ColorStats ObserveColors(Material mat,Shader sh,NumericSlot[] slots){
  var result=new ColorStats{properties=slots.Length};
  var so=new SerializedObject(mat);so.Update();
  var saved=SavedArray(so,"m_Colors");
  foreach(var s in slots){
   Need(s.bits.Length==4&&mat.HasProperty(s.name));
   int idx=sh.FindPropertyIndex(s.name);Need(idx>=0&&sh.GetPropertyType(idx)==ShaderPropertyType.Color);
   var flags=sh.GetPropertyFlags(idx);
   var relevant=ShaderPropertyFlags.HDR|ShaderPropertyFlags.Gamma;
   result.flags[((flags&ShaderPropertyFlags.HDR)!=0?1:0)+((flags&ShaderPropertyFlags.Gamma)!=0?2:0)]++;
   if((flags&~relevant)!=0)result.otherFlags++;
   Color src=new Color(Float(s.bits[0]),Float(s.bits[1]),Float(s.bits[2]),Float(s.bits[3]));
   Color linear=src.linear,gamma=src.gamma,read=mat.GetColor(s.name);
   Vector4 vec=mat.GetVector(s.name);
   bool found=false;Color stored=new Color();
   for(int j=0;j<saved.arraySize;j++){
    var pair=saved.GetArrayElementAtIndex(j);var key=PairPart(pair,"first");var val=PairPart(pair,"second");
    Need(key.propertyType==SerializedPropertyType.String&&val.propertyType==SerializedPropertyType.Color);
    if(key.stringValue==s.name){Need(!found);stored=val.colorValue;found=true;}
   }
   if(!found)result.storedMissing++;
   for(int lane=0;lane<4;lane++){
    int family=lane==3?1:0;float e=src[lane],x=read[lane],y=vec[lane];
    Need(Finite(e));
    if(Bits(x)==s.bits[lane])result.getColor[family]++;
    else if(lane<3)ClassifyMismatch(e,x,linear[lane],gamma[lane],result.colorTransforms,result.colorUlp);
    if(Bits(y)==s.bits[lane])result.getVector[family]++;
    else if(lane<3)ClassifyMismatch(e,y,linear[lane],gamma[lane],result.vectorTransforms,result.vectorUlp);
    if(Bits(x)==Bits(y))result.colorVector[family]++;
    if(found&&Bits(stored[lane])==s.bits[lane])result.serialized[family]++;
   }
  }
  Need(result.flags.Sum()==slots.Length&&result.getColor[0]+result.colorTransforms.Sum()==3*slots.Length&&result.getVector[0]+result.vectorTransforms.Sum()==3*slots.Length);
  Need(result.colorTransforms.Sum()==result.colorUlp.Sum()&&result.vectorTransforms.Sum()==result.vectorUlp.Sum());
  return result;
 }
 static void CalibrateColors(Result r){
  r.phase=12;
  r.activeColorSpace=QualitySettings.activeColorSpace.ToString();
  r.projectColorSpace=PlayerSettings.colorSpace.ToString();
  Need((r.activeColorSpace=="Linear"||r.activeColorSpace=="Gamma")&&(r.projectColorSpace=="Linear"||r.projectColorSpace=="Gamma"));
  int one=Bits(1f);Need(UlpBucket(1f,Float(one+1))==0&&UlpBucket(1f,Float(one+4))==1&&UlpBucket(1f,Float(one+16))==2&&UlpBucket(1f,Float(one+17))==3&&UlpBucket(1f,-1f)==4);
  var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTColorRepresentationFixture.shader");
  Need(sh!=null&&!ShaderUtil.ShaderHasError(sh)&&sh.GetPropertyCount()==3);
  var mat=new Material(sh);
  try{
   string[] names={"_Plain","_Hdr","_Gamma"};
   var sample=new Color(.25f,.5f,1.25f,.75f);
   for(int i=0;i<names.Length;i++){
    mat.SetColor(names[i],sample);
    var slot=new NumericSlot{name=names[i],bits=new[]{Bits(sample.r),Bits(sample.g),Bits(sample.b),Bits(sample.a)}};
    var stat=ObserveColors(mat,sh,new[]{slot});
    Need(stat.flags[i]==1&&stat.flags.Sum()==1);
    r.calibration.Add(stat);
   }
  }finally{UnityEngine.Object.DestroyImmediate(mat);}
  r.colorControls=true;
 }
 static int[] ColorBits(Color c)=>new[]{Bits(c.r),Bits(c.g),Bits(c.b),Bits(c.a)};
 static int[] VectorBits(Vector4 c)=>new[]{Bits(c.x),Bits(c.y),Bits(c.z),Bits(c.w)};
 static int[] StoredColor(Material m,string name){
  var so=new SerializedObject(m);so.Update();var a=SavedArray(so,"m_Colors");int[] result=null;
  for(int i=0;i<a.arraySize;i++){
   var p=a.GetArrayElementAtIndex(i);var k=PairPart(p,"first");var v=PairPart(p,"second");
   Need(k.propertyType==SerializedPropertyType.String&&v.propertyType==SerializedPropertyType.Color);
   if(k.stringValue==name){Need(result==null);result=ColorBits(v.colorValue);}
  }
  Need(result!=null);return result;
 }
 static NumericWitness CaptureWitness(Material m,Shader sh,NumericMaterial n){
  var fixture=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTColorRepresentationFixture.shader");
  Need(fixture!=null&&!ShaderUtil.ShaderHasError(fixture)&&fixture.GetPropertyCount()==3);
  var result=new NumericWitness{floatBits=n.floats.Select(s=>Bits(m.GetFloat(s.name))).ToArray()};
  string[] names={"_Plain","_Hdr","_Gamma"};
  foreach(var s in n.colors){
   int idx=sh.FindPropertyIndex(s.name);Need(idx>=0&&sh.GetPropertyType(idx)==ShaderPropertyType.Color);
   var flags=sh.GetPropertyFlags(idx);var relevant=ShaderPropertyFlags.HDR|ShaderPropertyFlags.Gamma;
   Need((flags&~relevant)==0);
   int flag=((flags&ShaderPropertyFlags.HDR)!=0?1:0)+((flags&ShaderPropertyFlags.Gamma)!=0?2:0);
   Need(flag>=0&&flag<names.Length);string name=names[flag];int j=fixture.FindPropertyIndex(name);
   Need(j>=0&&fixture.GetPropertyType(j)==ShaderPropertyType.Color&&fixture.GetPropertyFlags(j)==flags);
   var control=new Material(fixture);
   try{
    control.SetColor(name,new Color(Float(s.bits[0]),Float(s.bits[1]),Float(s.bits[2]),Float(s.bits[3])));
    result.colors.Add(new ColorWitness{flag=flag,candidateColor=ColorBits(m.GetColor(s.name)),candidateVector=VectorBits(m.GetVector(s.name)),candidateStored=StoredColor(m,s.name),
     referenceColor=ColorBits(control.GetColor(name)),referenceVector=VectorBits(control.GetVector(name)),referenceStored=StoredColor(control,name)});
   }finally{UnityEngine.Object.DestroyImmediate(control);}
  }
  return result;
 }
 static bool WitnessExact(NumericWitness w,NumericMaterial n){
  if(w==null||w.colors.Count!=n.colors.Length||!w.floatBits.SequenceEqual(n.floats.Select(s=>s.bits[0])))return false;
  for(int i=0;i<n.colors.Length;i++){
   var x=w.colors[i];var b=n.colors[i].bits;
   if(!x.candidateStored.SequenceEqual(b)||!x.referenceStored.SequenceEqual(b)||!x.candidateColor.SequenceEqual(x.referenceColor)||!x.candidateVector.SequenceEqual(x.referenceVector)||!x.candidateColor.SequenceEqual(x.candidateVector)||x.candidateColor[3]!=b[3])return false;
  }
  return true;
 }
 static void ApplyNumeric(Material m,Shader sh,NumericMaterial n,Result r){
  r.phase=6211;
  Need((n.rank==18||n.rank==20)&&n.colors.Length==(n.rank==18?2:1)&&n.floats.Length==(n.rank==18?2:7)&&n.validKeywords.Length==0&&n.invalidKeywords.Length==0&&n.disabledPasses.Length==0);
  var cn=new HashSet<string>(StringComparer.Ordinal);var fn=new HashSet<string>(StringComparer.Ordinal);
  for(int i=0;i<sh.GetPropertyCount();i++){
   var ty=sh.GetPropertyType(i);
   if(ty==ShaderPropertyType.Color)Need(cn.Add(sh.GetPropertyName(i)));
   if(ty==ShaderPropertyType.Float||ty==ShaderPropertyType.Range)Need(fn.Add(sh.GetPropertyName(i)));
  }
  r.phase=6212;Need(cn.SetEquals(n.colors.Select(x=>x.name))&&fn.SetEquals(n.floats.Select(x=>x.name)));
  r.phase=6213;
  foreach(var s in n.floats){Need(s.bits.Length==1&&m.HasProperty(s.name));m.SetFloat(s.name,Float(s.bits[0]));}
  r.phase=6214;foreach(var s in n.colors){Need(s.bits.Length==4&&m.HasProperty(s.name));m.SetColor(s.name,new Color(Float(s.bits[0]),Float(s.bits[1]),Float(s.bits[2]),Float(s.bits[3])));}
  r.phase=6215;m.shaderKeywords=new string[0];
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
 static void ApplyAllSaved(Material m,NumericMaterial n,Result r){
  r.phase=6221;
  Need((n.rank==18||n.rank==20)&&n.floats.Length==(n.rank==18?18:23)&&n.colors.Length==3&&n.validKeywords.Length==0&&n.invalidKeywords.Length==0&&n.disabledPasses.Length==0);
  var so=new SerializedObject(m);so.Update();
  Need(SavedArray(so,"m_Ints").arraySize==0);
  r.phase=6222;WriteSaved(SavedArray(so,"m_Floats"),n.floats,false);
  r.phase=6223;WriteSaved(SavedArray(so,"m_Colors"),n.colors,true);
  r.phase=6224;Need(so.ApplyModifiedPropertiesWithoutUndo());
  r.phase=6225;EditorUtility.SetDirty(m);
 }
 static bool MetadataCheck(Material m,Shader sh,MetadataItem x){
  if(m==null||m.shader!=sh||x.overrideTagCount!=0||!(x.rank==18?x.rawQueue>=0&&x.rawQueue<=5000:x.rank==20&&x.rawQueue==-1))return false;
  var so=new SerializedObject(m);so.Update();
  var queue=so.FindProperty("m_CustomRenderQueue");var flags=so.FindProperty("m_LightmapFlags");
  var inst=so.FindProperty("m_EnableInstancingVariants");var gi=so.FindProperty("m_DoubleSidedGI");
  return queue!=null&&queue.intValue==x.rawQueue&&m.renderQueue==(x.rawQueue==-1?sh.renderQueue:x.rawQueue)
    &&flags!=null&&flags.intValue==x.lightmapFlags&&unchecked((int)m.globalIlluminationFlags)==x.lightmapFlags
    &&inst!=null&&inst.boolValue==x.instancing&&m.enableInstancing==x.instancing
    &&gi!=null&&gi.boolValue==x.doubleSidedGI&&m.doubleSidedGI==x.doubleSidedGI;
 }
 static void ApplyMetadata(Material m,MetadataItem x){
  Need(x.overrideTagCount==0&&(x.rank==18?x.rawQueue>=0&&x.rawQueue<=5000:x.rank==20&&x.rawQueue==-1));
  m.renderQueue=x.rawQueue;m.globalIlluminationFlags=unchecked((MaterialGlobalIlluminationFlags)x.lightmapFlags);
  m.enableInstancing=x.instancing;m.doubleSidedGI=x.doubleSidedGI;EditorUtility.SetDirty(m);
  // No invented tags or queue values: independent YAML checks the empty map.
 }
 static int[] UniformReadback(Material m,int pass,RenderTexture rt,Texture2D read){
  var active=RenderTexture.active;bool srgb=GL.sRGBWrite;
  try{
   GL.sRGBWrite=false;RenderTexture.active=rt;GL.Clear(false,true,new Color(-9f,-7f,-5f,-3f));
   Graphics.Blit(null,rt,m,pass);
   RenderTexture.active=rt;read.ReadPixels(new Rect(0,0,1,1),0,0,false);read.Apply(false,false);
   var words=read.GetRawTextureData<int>().ToArray();Need(words.Length==4);return words;
  }finally{GL.sRGBWrite=srgb;RenderTexture.active=active;}
 }
 static bool SameDeclaration(Shader a,Shader b){
  if(a.GetPropertyCount()!=b.GetPropertyCount())return false;
  for(int i=0;i<a.GetPropertyCount();i++){
   if(a.GetPropertyName(i)!=b.GetPropertyName(i)||a.GetPropertyType(i)!=b.GetPropertyType(i)||a.GetPropertyFlags(i)!=b.GetPropertyFlags(i))return false;
   if(a.GetPropertyType(i)==ShaderPropertyType.Texture&&a.GetPropertyTextureDimension(i)!=b.GetPropertyTextureDimension(i))return false;
  }
  return true;
 }
 static void ProbeUniforms(Material original,Shader sourceShader,NumericMaterial n,NumericMaterial all,MetadataItem metadata,Result r){
  r.phase=6511;
  int count=n.colors.Length+n.floats.Length;
  var row=new UniformRow{ordinal=n.ordinal,rank=n.rank,passCount=count+1};r.uniformRows.Add(row);
  Need(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.graphicsDeviceName.ToLowerInvariant().Contains("llvmpipe")||
       SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&SystemInfo.graphicsDeviceName.ToLowerInvariant().Contains("lavapipe"));
  row.deviceAdmitted=true;r.phase=6512;
  Need(QualitySettings.activeColorSpace==ColorSpace.Linear&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat));
  row.formatAdmitted=true;r.phase=6513;
  foreach(var slot in n.colors){int i=sourceShader.FindPropertyIndex(slot.name);if(i>=0&&sourceShader.GetPropertyFlags(i)!=0)row.sourceColorFlagged++;}
  foreach(var slot in n.floats){int i=sourceShader.FindPropertyIndex(slot.name);if(i>=0){int flags=(int)sourceShader.GetPropertyFlags(i);if(flags!=0)row.sourceFloatFlagged++;row.sourceFloatFlagsOr|=flags;}}
  var sh=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTUniformCandidate"+n.rank+".shader");
  var referenceShader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTUniformReference"+n.rank+".shader");
  Need(sh!=null&&referenceShader!=null&&sh.isSupported&&referenceShader.isSupported&&!ShaderUtil.ShaderHasError(sh)&&!ShaderUtil.ShaderHasError(referenceShader));
  row.shadersAdmitted=true;r.phase=6514;row.candidatePassCount=sh.passCount;row.referencePassCount=referenceShader.passCount;
  row.passPopulationExact=sh.passCount==count+1&&referenceShader.passCount==count+1;Need(row.passPopulationExact);
  r.phase=6515;row.declarationExact=SameDeclaration(sourceShader,sh);Need(row.declarationExact);
  var clone=new Material(original);var reference=new Material(referenceShader);
  var rt=new RenderTexture(1,1,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
  var read=new Texture2D(1,1,TextureFormat.RGBAFloat,false,true);
  try{
   r.phase=6516;clone.shader=sh;
   row.cloneSavedExact=AllSavedCheck(clone,all);Need(row.cloneSavedExact);
   r.phase=6517;row.cloneWitnessExact=WitnessExact(CaptureWitness(clone,sh,n),n);
   row.cloneStoredExact=row.cloneSavedExact&&row.cloneWitnessExact;Need(row.cloneStoredExact);
   int i=0;
   foreach(var slot in n.colors){
    r.phase=6518;row.currentProperty=i;int idx=sourceShader.FindPropertyIndex(slot.name);
    Need(idx>=0&&sourceShader.GetPropertyType(idx)==ShaderPropertyType.Color&&sourceShader.GetPropertyFlags(idx)==0);
    string k="_GTRef"+i;int ri=referenceShader.FindPropertyIndex(k);
    Need(ri>=0&&referenceShader.GetPropertyType(ri)==ShaderPropertyType.Color&&referenceShader.GetPropertyFlags(ri)==0);
    reference.SetColor(k,new Color(Float(slot.bits[0]),Float(slot.bits[1]),Float(slot.bits[2]),Float(slot.bits[3])));
    Need(StoredColor(reference,k).SequenceEqual(slot.bits));i++;
   }
   foreach(var slot in n.floats){
    r.phase=6519;row.currentProperty=i;int idx=sourceShader.FindPropertyIndex(slot.name);
    Need(idx>=0&&(sourceShader.GetPropertyType(idx)==ShaderPropertyType.Float||sourceShader.GetPropertyType(idx)==ShaderPropertyType.Range));
    var flags=sourceShader.GetPropertyFlags(idx);
    // Only the observed, source-authenticated editor visibility flag is admitted.
    // Reference declaration must independently retain the same exact flag.
    Need(flags==0||flags==ShaderPropertyFlags.HideInInspector);
    string k="_GTRef"+i;int ri=referenceShader.FindPropertyIndex(k);
    Need(ri>=0&&referenceShader.GetPropertyType(ri)==ShaderPropertyType.Float&&referenceShader.GetPropertyFlags(ri)==flags);
    reference.SetFloat(k,Float(slot.bits[0]));Need(Bits(reference.GetFloat(k))==slot.bits[0]);i++;
   }
   row.referenceInputsExact=i==count;Need(row.referenceInputsExact);r.phase=6520;
   row.targetExact=rt.Create()&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&read.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat;Need(row.targetExact);
   r.softwareVulkanFloatTarget=true;r.phase=652;
   var expected=new[]{Bits(.25f),Bits(-.5f),Bits(1.25f),Bits(1f)};
   row.controlExact=UniformReadback(clone,0,rt,read).SequenceEqual(expected)&&UniformReadback(reference,0,rt,read).SequenceEqual(expected);Need(row.controlExact);
   for(int j=0;j<count;j++){
    r.phase=653;row.currentProperty=j;var a=UniformReadback(clone,j+1,rt,read);var a2=UniformReadback(clone,j+1,rt,read);
    var b=UniformReadback(reference,j+1,rt,read);var b2=UniformReadback(reference,j+1,rt,read);
    row.reads.Add(new UniformRead{ordinal=j,candidate=a,repeatCandidate=a2,reference=b,repeatReference=b2});
   }
   r.phase=654;row.originalUnchanged=original.shader==sourceShader&&MetadataCheck(original,sourceShader,metadata)&&AllSavedCheck(original,all)&&WitnessExact(CaptureWitness(original,sourceShader,n),n);
   Need(row.originalUnchanged);
  }finally{rt.Release();UnityEngine.Object.DestroyImmediate(rt);UnityEngine.Object.DestroyImmediate(read);UnityEngine.Object.DestroyImmediate(clone);UnityEngine.Object.DestroyImmediate(reference);}
 }
 static void BindMaterials(string root,string priv,Result r){
  r.phase=61;
  var q=JsonUtility.FromJson<TexEnvInput>(File.ReadAllText(Path.Combine(priv,"texenv-input.json")));
  Need(q.runId==r.runId&&q.materials.Length==2&&r.rows.Count==4);
  var mq=JsonUtility.FromJson<MetadataInput>(File.ReadAllText(Path.Combine(priv,"material-metadata-input.json")));
  Need(mq.runId==r.runId&&mq.materials.Length==2);
  var nq=JsonUtility.FromJson<NumericInput>(File.ReadAllText(Path.Combine(priv,"numeric-input.json")));
  var aq=JsonUtility.FromJson<NumericInput>(File.ReadAllText(Path.Combine(priv,"all-numeric-input.json")));
  Need(nq.runId==r.runId&&aq.runId==r.runId&&nq.materials.Length==2&&aq.materials.Length==2);
  var snapshot=new string[8];var shaderGuids=new HashSet<string>(StringComparer.Ordinal);
  var shaderNames=new HashSet<string>(StringComparer.Ordinal);
  for(int j=0;j<4;j++){var p=Path.Combine(root,TexturePath(j));snapshot[j*2]=Sha(File.ReadAllBytes(p));snapshot[j*2+1]=Sha(File.ReadAllBytes(p+".meta"));}
  foreach(var m in q.materials){
   r.phase=62;Need(m.ordinal==r.materials.Count&&m.rank==(m.ordinal==0?18:20));
   int slots=m.rank==18?4:1,bound=m.rank==18?3:1,nulls=m.rank==18?1:0;
   Need(m.slots.Length==slots&&m.slots.Count(s=>s.target==-1)==nulls);
   string sp="Assets/GTSourceRank"+m.rank+".shader";
   var sh=AssetDatabase.LoadAssetAtPath<Shader>(sp);Need(sh!=null&&!ShaderUtil.ShaderHasError(sh)&&sh.isSupported);
   Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sh,out string sg,out long sid)&&!String.IsNullOrEmpty(sg)&&sid>0&&AssetDatabase.GUIDToAssetPath(sg)==sp&&shaderGuids.Add(sg)&&shaderNames.Add(sh.name));
   var row=new MaterialRow{ordinal=m.ordinal,rank=m.rank,slots=slots,bound=bound,nulls=nulls,uvComponents=slots*4,shaderGuid=sg,shaderLocalId=sid,
    candidatePropertyCount=sh.GetPropertyCount(),candidatePassCount=sh.passCount,candidateSupported=sh.isSupported};
   r.materials.Add(row);
   var names=new HashSet<string>(StringComparer.Ordinal);int colors=0,floats=0;
   for(int j=0;j<sh.GetPropertyCount();j++){
    var ty=sh.GetPropertyType(j);var name=sh.GetPropertyName(j);
    if(ty==ShaderPropertyType.Texture){
     Need(names.Add(name));
     var slot=m.slots.SingleOrDefault(s=>s.name==name);
     Need(slot!=null&&(slot.target==-1||sh.GetPropertyTextureDimension(j)==TextureDimension.Tex2D));
    }else if(ty==ShaderPropertyType.Color)colors++;
    else if(ty==ShaderPropertyType.Float||ty==ShaderPropertyType.Range)floats++;
    else Need(false);
   }
   row.candidateTextureCount=names.Count;
   row.materialShaderNamesExact=names.Count==slots&&names.SetEquals(m.slots.Select(s=>s.name));
   Need(row.materialShaderNamesExact&&row.candidatePassCount==2&&row.candidatePropertyCount==(m.rank==18?8:9)&&colors==(m.rank==18?2:1)&&floats==(m.rank==18?2:7));
   var mat=new Material(sh);mat.name="m"+m.ordinal;
   foreach(var s in m.slots){
    Need(s.bits.Length==4&&mat.HasProperty(s.name));mat.SetTexture(s.name,Target(s,r));
    mat.SetTextureScale(s.name,new Vector2(Float(s.bits[0]),Float(s.bits[1])));
    mat.SetTextureOffset(s.name,new Vector2(Float(s.bits[2]),Float(s.bits[3])));
   }
   r.phase=621;var n=nq.materials[m.ordinal];var all=aq.materials[m.ordinal];
   Need(n.ordinal==m.ordinal&&all.ordinal==m.ordinal&&n.rank==m.rank&&all.rank==m.rank);
   ApplyNumeric(mat,sh,n,r);
    row.setterMismatch=MismatchPartition(mat,n);
    row.setterColor=ObserveColors(mat,sh,n.colors);
    r.phase=622;ApplyAllSaved(mat,all,r);
   row.allSavedFloatCount=all.floats.Length;row.allSavedColorCount=all.colors.Length;
   row.numericFloatCount=n.floats.Length;row.numericColorCount=n.colors.Length;
   r.phase=6226;row.allSavedAfterRewrite=AllSavedCheck(mat,all);
    r.phase=6227;row.rewriteMismatch=MismatchPartition(mat,n);
    row.rewriteColor=ObserveColors(mat,sh,n.colors);
    if(row.allSavedAfterRewrite&&row.rewriteMismatch.Sum()>0){
     row.reapplyAttempted=true;
     ApplyNumeric(mat,sh,n,r);EditorUtility.SetDirty(mat);
     r.phase=6227;row.reapplyMismatch=MismatchPartition(mat,n);
     row.reapplyColor=ObserveColors(mat,sh,n.colors);
    }
    r.phase=643;var metadataItem=mq.materials[m.ordinal];Need(metadataItem.ordinal==m.ordinal&&metadataItem.rank==m.rank);
    ApplyMetadata(mat,metadataItem);row.metadataBeforeSave=MetadataCheck(mat,sh,metadataItem);Need(row.metadataBeforeSave);
    row.allSavedBefore=AllSavedCheck(mat,all);
    r.phase=6227;row.numericBeforeSave=NumericCheck(mat,n);row.numericMismatchBefore=row.numericBeforeSave?0:NumericMismatchLanes(mat,n);
   r.phase=6228;row.emptyKeywordApiBefore=mat.shaderKeywords.Length==0;
   row.rawBefore=CaptureWitness(mat,sh,n);row.referenceBefore=WitnessExact(row.rawBefore,n);
   // Raw persistence is a distinct diagnostic gate, never an API source-bit pass.
   Need(row.allSavedBefore&&row.referenceBefore&&row.emptyKeywordApiBefore);
   r.phase=6229;row.beforeSave=CheckMaterial(mat,sh,m,r);Need(row.beforeSave);
   r.phase=63;string path="Assets/GTNative/m"+m.ordinal+".mat";Need(!File.Exists(path)&&!File.Exists(path+".meta"));
   AssetDatabase.CreateAsset(mat,path);AssetDatabase.SaveAssets();
   AssetDatabase.ForceReserializeAssets(new[]{path},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
   Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mat,out string g,out long id)&&!String.IsNullOrEmpty(g)&&id>0);
   row.guid=g;row.localId=id;string meta=Path.Combine(root,path+".meta");string md=Sha(File.ReadAllBytes(meta));
   Resources.UnloadAsset(mat);mat=null;
   r.phase=64;AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   mat=AssetDatabase.LoadAssetAtPath<Material>(path);row.afterReload=CheckMaterial(mat,sh,m,r);
   row.shaderExact=mat!=null&&mat.shader==sh;row.identityStable=MatIdentity(mat,path,g,id);row.metaUnchanged=Sha(File.ReadAllBytes(meta))==md;
   Need(row.afterReload&&row.shaderExact&&row.identityStable&&row.metaUnchanged&&!ShaderUtil.ShaderHasError(sh));
   r.phase=641;row.numericAfterReload=NumericCheck(mat,n);row.numericMismatchAfter=row.numericAfterReload?0:NumericMismatchLanes(mat,n);r.phase=6411;row.emptyKeywordApiAfter=mat.shaderKeywords.Length==0;
   row.rawAfter=CaptureWitness(mat,sh,n);row.referenceAfter=WitnessExact(row.rawAfter,n);
   Need(row.referenceAfter&&row.emptyKeywordApiAfter);
   r.phase=642;row.allSavedAfter=AllSavedCheck(mat,all);Need(row.allSavedAfter);
   r.phase=644;row.metadataAfterReload=MetadataCheck(mat,sh,metadataItem);Need(row.metadataAfterReload);
   ProbeUniforms(mat,sh,n,all,metadataItem,r);
   Resources.UnloadAsset(mat);
  }
  r.phase=65;r.texturesUnchangedDuringBinding=true;
  for(int j=0;j<4;j++){var p=Path.Combine(root,TexturePath(j));r.texturesUnchangedDuringBinding&=snapshot[j*2]==Sha(File.ReadAllBytes(p))&&snapshot[j*2+1]==Sha(File.ReadAllBytes(p+".meta"));}
  Need(r.texturesUnchangedDuringBinding&&r.materials.Count==2&&shaderGuids.Count==2);r.materialsComplete=true;r.numericComplete=r.materials.All(m=>m.numericBeforeSave&&m.numericAfterReload&&m.emptyKeywordApiBefore&&m.emptyKeywordApiAfter);r.allSavedComplete=r.materials.All(m=>m.allSavedBefore&&m.allSavedAfter);r.rawPersistenceComplete=r.allSavedComplete&&r.materials.All(m=>m.referenceBefore&&m.referenceAfter&&m.emptyKeywordApiBefore&&m.emptyKeywordApiAfter);Need(r.rawPersistenceComplete);r.metadataComplete=r.materials.All(m=>m.metadataBeforeSave&&m.metadataAfterReload);Need(r.metadataComplete);r.uniformProbeComplete=r.softwareVulkanFloatTarget&&r.uniformRows.Count==2&&r.uniformRows.All(x=>x.declarationExact&&x.cloneStoredExact&&x.originalUnchanged&&x.controlExact&&x.reads.Count==x.passCount-1);Need(r.uniformProbeComplete);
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
   r.phase=11;string guard="/github/workspace/gt-mip-import-private";
   r.privateGuard=File.Exists(Path.Combine(guard,"editor-output-private"))&&File.ReadAllText(Path.Combine(guard,"editor-output-private")).Trim()==r.runId&&File.Exists(Path.Combine(guard,"unity-driver.tsv"));Need(r.privateGuard);
   Need(!Directory.Exists(Path.Combine(Application.dataPath,"GTNative")));Directory.CreateDirectory(Path.Combine(Application.dataPath,"GTNative"));
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   EditorSettings.serializationMode=SerializationMode.ForceText;
   CalibrateColors(r);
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
  } catch(Exception e){r.failureType=e.GetType().Name;Debug.LogError("GT_P05_NATIVE_MIP_EDITOR_BLOCKED phase="+r.phase+" type="+e.GetType().Name);}
  finally {try{File.WriteAllText(output,JsonUtility.ToJson(r,true));}catch{code=2;}EditorApplication.Exit(code);}
 }
}
}
#endif
