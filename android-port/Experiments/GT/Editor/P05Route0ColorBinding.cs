#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
using UnityEditor;
namespace RaftGT {
public static class P05Route0ColorBinding {
 [Serializable] public class Item {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW,floatBits;
  public string rawSha; public bool srgb,sourceReadable; public int[] uvBits,colorBits;
 }
 [Serializable] public class Input { public string runId,textureName,floatName,stName,colorName; public Item[] items; }
 [Serializable] public class Row {
  public int ordinal; public string textureGuid,materialGuid; public long textureLocal,materialLocal;
  public bool rawReloadExact,samplerExact,readabilityExact,materialApiExact,identityStable,assetsUnchanged;
  public bool nonColorApiExact;
  public int[] preApiBits,postApiBits,reloadApiBits,finalApiBits;
  public bool preNonColorExact,preColorStorageExact,preColorApiExact,serializedColorRepairAttempted,postColorStorageExact,postColorApiExact,reloadedColorStorageExact;
  public int preApiBitMatches=-1,preApiNumericMatches=-1,preStorageBitMatches=-1,preStorageNumericMatches=-1,postApiBitMatches=-1,postStorageBitMatches=-1;
 }
 [Serializable] public class Result {
  public string runId,unityVersion,shaderGuid,failureKind;public long shaderLocal;
  public bool complete,softwareVulkan,linear,privateGuard;public int phase,exactFloatTargets;public Row[] rows;
 }
 static void Need(bool b){if(!b)throw new InvalidOperationException("route0_binding_predicate");}
 static string Sha(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x)=>BitConverter.ToInt32(BitConverter.GetBytes(x),0);
 static float F(int b)=>BitConverter.ToSingle(BitConverter.GetBytes(b),0);
 static string P(string root,string rel)=>Path.Combine(root,rel);
 static string Hash(string p)=>Sha(File.ReadAllBytes(p));
 static bool Sampler(Texture2D t,Item q)=>t!=null&&t.width==q.width&&t.height==q.height&&t.mipmapCount==q.mips&&(int)t.format==q.format&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==q.srgb&&(int)t.filterMode==q.filterMode&&t.anisoLevel==q.aniso&&Bits(t.mipMapBias)==q.biasBits&&(int)t.wrapModeU==q.wrapU&&(int)t.wrapModeV==q.wrapV&&(int)t.wrapModeW==q.wrapW;
 static bool Identity(UnityEngine.Object o,string path,string guid,long id)=>o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out string g,out long l)&&g==guid&&l==id&&AssetDatabase.GUIDToAssetPath(guid)==path&&EditorUtility.IsPersistent(o)&&AssetDatabase.IsMainAsset(o)&&AssetDatabase.LoadMainAssetAtPath(path)==o;
 static int[] ColorBits(Color c)=>new[]{Bits(c.r),Bits(c.g),Bits(c.b),Bits(c.a)};
 static Color ExactColor(int[] b)=>new Color(F(b[0]),F(b[1]),F(b[2]),F(b[3]));
 static bool NonColorExact(Material m,Shader s,Texture2D t,Input a,Item q){
  if(m==null||m.shader!=s||m.GetTexture(a.textureName)!=t||Bits(m.GetFloat(a.floatName))!=q.floatBits)return false;
  var z=m.GetTextureScale(a.textureName);var o=m.GetTextureOffset(a.textureName);
  return new[]{Bits(z.x),Bits(z.y),Bits(o.x),Bits(o.y)}.SequenceEqual(q.uvBits);
 }
 static int Match(int[] a,int[] b,bool numeric){
  Need(a!=null&&b!=null&&a.Length==4&&b.Length==4);
  return Enumerable.Range(0,4).Count(i=>numeric?F(a[i])==F(b[i]):a[i]==b[i]);
 }
 static SerializedProperty ColorSlot(SerializedObject so,string name){
  var arr=so.FindProperty("m_SavedProperties.m_Colors");
  Need(arr!=null&&arr.isArray&&arr.arraySize==1);
  var pair=arr.GetArrayElementAtIndex(0);
  var key=pair.FindPropertyRelative("first")??pair.FindPropertyRelative("m_First");
  var value=pair.FindPropertyRelative("second")??pair.FindPropertyRelative("m_Second");
  Need(key!=null&&key.propertyType==SerializedPropertyType.String&&key.stringValue==name&&value!=null&&value.propertyType==SerializedPropertyType.Color);
  return value;
 }
 static int[] StoredColorBits(Material m,Input a){
  var so=new SerializedObject(m);so.Update();return ColorBits(ColorSlot(so,a.colorName).colorValue);
 }
 static void CheckColorAdmission(Material m,Shader s,Texture2D t,Input a,Item q,Row row){
  row.preNonColorExact=NonColorExact(m,s,t,a,q);
  var api=ColorBits(m.GetColor(a.colorName));row.preApiBits=api;
  row.preApiBitMatches=Match(api,q.colorBits,false);row.preApiNumericMatches=Match(api,q.colorBits,true);
  row.preColorApiExact=row.preApiBitMatches==4;
  var stored=StoredColorBits(m,a);
  row.preStorageBitMatches=Match(stored,q.colorBits,false);row.preStorageNumericMatches=Match(stored,q.colorBits,true);
  row.preColorStorageExact=row.preStorageBitMatches==4;
  Need(row.preNonColorExact);
  if(!row.preColorStorageExact){
   // SetColor did not retain exact source bits. Only the private disposable
   // Material can be repaired, using exact source bits, never a guessed color.
   row.serializedColorRepairAttempted=true;
   var so=new SerializedObject(m);so.Update();ColorSlot(so,a.colorName).colorValue=ExactColor(q.colorBits);
   so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(m);
  }
  row.postApiBits=ColorBits(m.GetColor(a.colorName));row.postApiBitMatches=Match(row.postApiBits,q.colorBits,false);
  row.postStorageBitMatches=Match(StoredColorBits(m,a),q.colorBits,false);
  row.postColorApiExact=row.postApiBitMatches==4;row.postColorStorageExact=row.postStorageBitMatches==4;
  // Preserve exact source storage. Observe API divergence without blocking the draw.
  Need(row.postColorStorageExact&&NonColorExact(m,s,t,a,q));
 }
 static bool MatStorageExact(Material m,Shader s,Texture2D t,Input a,Item q){
  return NonColorExact(m,s,t,a,q)&&StoredColorBits(m,a).SequenceEqual(q.colorBits);
 }
 static void Draw(Material m,int pass,int w,int h,string dst,Result r,int phase){
  r.phase=phase;
  var previous=RenderTexture.active;Texture2D read=null;CommandBuffer cmd=null;RenderTexture rt=null;
  try{
   // GetTemporary's creation/legacy format predicate failed in the previous
   // run. Use an owned, explicitly created linear float32 target; no fallback.
   var descriptor=new RenderTextureDescriptor(w,h,GraphicsFormat.R32G32B32A32_SFloat,0);
   descriptor.msaaSamples=1;descriptor.volumeDepth=1;descriptor.dimension=TextureDimension.Tex2D;
   descriptor.useMipMap=false;descriptor.autoGenerateMips=false;descriptor.enableRandomWrite=false;
   rt=new RenderTexture(descriptor);
   r.phase=phase+5;Need(rt!=null);
   r.phase=phase+6;Need(rt.Create());
   r.phase=phase+7;Need(rt.IsCreated());
   r.phase=phase+8;Need(rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);
   r.phase=phase+9;Need(rt.width==w&&rt.height==h&&rt.antiAliasing==1&&!rt.sRGB&&!rt.useMipMap&&rt.depth==0);
   r.exactFloatTargets++;
   r.phase=phase+1;cmd=new CommandBuffer();cmd.SetRenderTarget(rt);cmd.SetViewport(new Rect(0,0,w,h));cmd.ClearRenderTarget(false,true,new Color(-9,-9,-9,-9));
   cmd.DrawProcedural(Matrix4x4.identity,m,pass,MeshTopology.Triangles,3,1);
   Graphics.ExecuteCommandBuffer(cmd);
   r.phase=phase+2;RenderTexture.active=rt;read=new Texture2D(w,h,TextureFormat.RGBAFloat,false,true);Need(read!=null&&read.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&read.width==w&&read.height==h);
   r.phase=phase+3;read.ReadPixels(new Rect(0,0,w,h),0,0,false);read.Apply(false,false);
   r.phase=phase+4;var data=read.GetRawTextureData<byte>();Need(data.Length==w*h*16&&!File.Exists(dst));File.WriteAllBytes(dst,data.ToArray());
  }finally{RenderTexture.active=previous;if(cmd!=null)cmd.Release();if(read!=null)UnityEngine.Object.DestroyImmediate(read);if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}}
 }
 public static void Run(){
  string root=Path.GetFullPath(Path.Combine(Application.dataPath,"..")),priv=P(root,"GTPrivate");
  var r=new Result{phase=1,unityVersion=Application.unityVersion};int code=2;
  try{
   Need(Directory.Exists(priv)&&!File.Exists(P(priv,"result.json"))&&r.unityVersion=="2021.3.45f2");
   r.phase=101;var a=JsonUtility.FromJson<Input>(File.ReadAllText(P(priv,"input.json")));r.runId=a.runId;
   var args=Environment.GetCommandLineArgs();int pos=Array.IndexOf(args,"-gtMipRunId");
   Need(pos>=0&&pos+1<args.Length&&args[pos+1]==a.runId&&a.items.Length==3&&a.stName==a.textureName+"_ST");
   r.phase=102;string guard="/github/workspace/gt-mip-import-private";
   r.privateGuard=File.Exists(P(guard,"editor-output-private"))&&File.ReadAllText(P(guard,"editor-output-private")).Trim()==a.runId&&File.Exists(P(guard,"unity-driver.tsv"));
   r.phase=103;r.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&(SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
   r.linear=QualitySettings.activeColorSpace==ColorSpace.Linear;
   r.phase=104;Need(r.privateGuard&&r.softwareVulkan&&r.linear&&SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.DXT5));
   r.phase=105;EditorSettings.serializationMode=SerializationMode.ForceText;
   Need(!Directory.Exists(P(root,"Assets/GTNative")));Directory.CreateDirectory(P(root,"Assets/GTNative"));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   r.phase=106;const string sp="Assets/GTBinding.shader";var sh=AssetDatabase.LoadAssetAtPath<Shader>(sp);
   r.phase=107;Need(sh!=null);r.phase=108;Need(sh.isSupported&&!ShaderUtil.ShaderHasError(sh));r.phase=109;Need(sh.GetPropertyCount()==3&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sh,out r.shaderGuid,out r.shaderLocal));
   r.rows=new Row[3];
   for(int i=0;i<3;i++){
    int b=200+100*i;r.phase=b;var q=a.items[i];Need(q.ordinal==i&&q.width==256&&q.height==256&&q.format==12&&q.mips==1&&q.rawBytes==65536&&q.uvBits.Length==4&&q.colorBits.Length==4);
    var row=new Row{ordinal=i};r.rows[i]=row;
    string tp="Assets/GTNative/t"+i+".asset",mp="Assets/GTNative/m"+i+".mat";
    r.phase=b+1;var raw=File.ReadAllBytes(P(priv,"t"+i+".raw"));Need(raw.Length==q.rawBytes&&Sha(raw)==q.rawSha);
    r.phase=b+2;var t=new Texture2D(q.width,q.height,(TextureFormat)q.format,q.mips,!q.srgb);t.name="t"+i;t.LoadRawTextureData(raw);
    t.filterMode=(FilterMode)q.filterMode;t.anisoLevel=q.aniso;t.mipMapBias=F(q.biasBits);t.wrapModeU=(TextureWrapMode)q.wrapU;t.wrapModeV=(TextureWrapMode)q.wrapV;t.wrapModeW=(TextureWrapMode)q.wrapW;t.Apply(false,false);
    r.phase=b+3;Need(Sampler(t,q)&&Sha(t.GetRawTextureData<byte>().ToArray())==q.rawSha);
    r.phase=b+4;AssetDatabase.CreateAsset(t,tp);AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{tp},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
    r.phase=b+5;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out row.textureGuid,out row.textureLocal));string tm=Hash(P(root,tp+".meta"));
    r.phase=b+6;Resources.UnloadAsset(t);AssetDatabase.ImportAsset(tp,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);t=AssetDatabase.LoadAssetAtPath<Texture2D>(tp);
    r.phase=b+7;row.rawReloadExact=t!=null&&t.isReadable&&Sha(t.GetRawTextureData<byte>().ToArray())==q.rawSha;Need(row.rawReloadExact&&Identity(t,tp,row.textureGuid,row.textureLocal));
    r.phase=b+8;if(!q.sourceReadable){var so=new SerializedObject(t);var flag=so.FindProperty("m_IsReadable");Need(flag!=null&&flag.boolValue);flag.boolValue=false;Need(so.ApplyModifiedPropertiesWithoutUndo());EditorUtility.SetDirty(t);AssetDatabase.SaveAssets();}
    r.phase=b+9;Resources.UnloadAsset(t);AssetDatabase.ImportAsset(tp,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);t=AssetDatabase.LoadAssetAtPath<Texture2D>(tp);
    r.phase=b+10;row.samplerExact=Sampler(t,q);row.readabilityExact=t!=null&&t.isReadable==q.sourceReadable;Need(row.samplerExact&&row.readabilityExact&&Identity(t,tp,row.textureGuid,row.textureLocal)&&Hash(P(root,tp+".meta"))==tm);
    r.phase=b+11;
    var m=new Material(sh);m.name="m"+i;Need(m.HasProperty(a.textureName)&&m.HasProperty(a.floatName)&&m.HasProperty(a.colorName)&&m.passCount==5);
    r.phase=b+12;m.SetTexture(a.textureName,t);m.SetFloat(a.floatName,F(q.floatBits));m.SetColor(a.colorName,ExactColor(q.colorBits));
    m.SetTextureScale(a.textureName,new Vector2(F(q.uvBits[0]),F(q.uvBits[1])));m.SetTextureOffset(a.textureName,new Vector2(F(q.uvBits[2]),F(q.uvBits[3])));
    r.phase=b+13;CheckColorAdmission(m,sh,t,a,q,row);Need(MatStorageExact(m,sh,t,a,q));r.phase=b+14;AssetDatabase.CreateAsset(m,mp);AssetDatabase.SaveAssets();AssetDatabase.ForceReserializeAssets(new[]{mp},ForceReserializeAssetsOptions.ReserializeAssetsAndMetadata);AssetDatabase.SaveAssets();
    r.phase=b+15;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out row.materialGuid,out row.materialLocal));string mm=Hash(P(root,mp+".meta"));
    r.phase=b+16;Resources.UnloadAsset(m);AssetDatabase.ImportAsset(mp,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);m=AssetDatabase.LoadAssetAtPath<Material>(mp);
    r.phase=b+17;row.reloadedColorStorageExact=StoredColorBits(m,a).SequenceEqual(q.colorBits);row.nonColorApiExact=NonColorExact(m,sh,t,a,q);row.reloadApiBits=ColorBits(m.GetColor(a.colorName));row.materialApiExact=row.nonColorApiExact&&row.reloadApiBits.SequenceEqual(q.colorBits);row.identityStable=Identity(m,mp,row.materialGuid,row.materialLocal)&&Identity(t,tp,row.textureGuid,row.textureLocal)&&Hash(P(root,mp+".meta"))==mm;Need(row.nonColorApiExact&&row.reloadedColorStorageExact&&row.identityStable);
    r.phase=b+18;string[] paths={tp,tp+".meta",mp,mp+".meta"};var hashes=paths.Select(x=>Hash(P(root,x))).ToArray();
    Draw(m,0,1,1,P(priv,"st"+i+".bin"),r,b+20);Draw(m,1,1,1,P(priv,"float"+i+".bin"),r,b+30);Draw(m,2,256,256,P(priv,"alpha"+i+".bin"),r,b+40);
    Draw(m,3,1,1,P(priv,"color"+i+".bin"),r,b+50);Draw(m,4,256,256,P(priv,"rgb"+i+".bin"),r,b+80);
    r.phase=b+19;var control=new Material(m);
    try{
     control.SetTextureScale(a.textureName,new Vector2(.5f,2));control.SetTextureOffset(a.textureName,new Vector2(.25f,-.25f));control.SetFloat(a.floatName,-123.25f);control.SetColor(a.colorName,new Color(.25f,.5f,.75f,.625f));
     Draw(control,0,1,1,P(priv,"control-st"+i+".bin"),r,b+60);Draw(control,1,1,1,P(priv,"control-float"+i+".bin"),r,b+70);Draw(control,3,1,1,P(priv,"control-color"+i+".bin"),r,b+90);
    }finally{UnityEngine.Object.DestroyImmediate(control);}
    r.phase=b+99;row.finalApiBits=ColorBits(m.GetColor(a.colorName));row.assetsUnchanged=hashes.SequenceEqual(paths.Select(x=>Hash(P(root,x))))&&MatStorageExact(m,sh,t,a,q)&&row.finalApiBits.SequenceEqual(row.reloadApiBits);Need(row.assetsUnchanged&&!ShaderUtil.ShaderHasError(sh));
   }
   r.phase=500;Need(r.exactFloatTargets==24);r.phase=0;r.complete=true;code=0;
  }catch(Exception e){r.failureKind=e.GetType().Name;Debug.LogError("GT_P05_ROUTE0_COLOR_BINDING_EDITOR_BLOCKED phase="+r.phase+" type="+r.failureKind);}
  finally{try{File.WriteAllText(P(priv,"result.json"),JsonUtility.ToJson(r,true));}catch{code=2;}EditorApplication.Exit(code);}
 }
}
}
#endif
