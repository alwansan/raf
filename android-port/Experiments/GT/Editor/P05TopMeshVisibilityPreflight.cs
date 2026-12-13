#if UNITY_EDITOR
// Source-exact shader and state clone inspection, plus authored direct-draw control.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
 [Serializable] sealed class Request {public string nativePath,clonePath,markerPath;public int width,height;}
 [Serializable] sealed class ShaderInfo {
  public bool loaded,supported,hasError;
  public int passCount,materialPassCount,errors,forwardBaseCount,forwardBaseIndex=-1;
  public int exactCaseForwardBaseCount,activeIdMatches,activeCaseFoldMatches,activeNoneCount,subshaderCount,activeSubshaderIndex=-1,activeDataPassCount,subshaderIdOrCaseFoldMatches,editorIdOrCaseFoldMatches;
  public int subshaderForwardBaseIndex=-1,editorForwardBaseIndex=-1;
  public bool subshaderInspectionCompleted,editorInspectionCompleted;
 }
 [Serializable] sealed class Receipt {
  public string unityVersion,requestSha256,phase="admission",failureType;
  public bool softwareVulkan,linear,sourceInspected,markerInspected,complete;
  public ShaderInfo native=new ShaderInfo(),clone=new ShaderInfo(),marker=new ShaderInfo();
  public int draws;
 }
 static void Need(bool x){if(!x)throw new InvalidOperationException("GTPreflightGuard");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static ShaderInfo Inspect(Shader shader){
  var v=new ShaderInfo();v.loaded=shader!=null;if(!v.loaded)return v;
  v.supported=shader.isSupported;v.hasError=ShaderUtil.ShaderHasError(shader);
  v.errors=ShaderUtil.GetShaderMessages(shader).Count(x=>x.severity.ToString()=="Error");
  v.passCount=shader.passCount;Need(v.passCount>=0&&v.passCount<=64);
  var key=new ShaderTagId("LightMode");var forward=new ShaderTagId("ForwardBase");
  for(int i=0;i<v.passCount;i++){
   var tag=shader.FindPassTagValue(i,key);
   bool exact=String.Equals(tag.name,"ForwardBase",StringComparison.Ordinal);
   bool folded=String.Equals(tag.name,"ForwardBase",StringComparison.OrdinalIgnoreCase);
   bool sameId=tag==forward;
   if(exact)v.exactCaseForwardBaseCount++;
   if(sameId)v.activeIdMatches++;
   if(folded)v.activeCaseFoldMatches++;
   if(tag==ShaderTagId.none)v.activeNoneCount++;
   if(sameId||folded){if(v.forwardBaseIndex<0)v.forwardBaseIndex=i;v.forwardBaseCount++;}
  }
  v.subshaderCount=shader.subshaderCount;Need(v.subshaderCount>=0&&v.subshaderCount<=64);
  var data=ShaderUtil.GetShaderData(shader);v.activeSubshaderIndex=data.ActiveSubshaderIndex;
  if(v.activeSubshaderIndex>=0&&v.activeSubshaderIndex<v.subshaderCount){
   int n=shader.GetPassCountInSubshader(v.activeSubshaderIndex);Need(n>=0&&n<=64);
   for(int i=0;i<n;i++){
    var tag=shader.FindPassTagValue(v.activeSubshaderIndex,i,key);
    if(tag==forward||String.Equals(tag.name,"ForwardBase",StringComparison.OrdinalIgnoreCase)){if(v.subshaderForwardBaseIndex<0)v.subshaderForwardBaseIndex=i;v.subshaderIdOrCaseFoldMatches++;}
   }
   v.subshaderInspectionCompleted=true;
  }
  var active=data.ActiveSubshader;
  if(active!=null){
   v.activeDataPassCount=active.PassCount;Need(v.activeDataPassCount>=0&&v.activeDataPassCount<=64);
   for(int i=0;i<v.activeDataPassCount;i++){
    var pass=active.GetPass(i);Need(pass!=null);
    var tag=pass.FindTagValue(key);
    if(tag==forward||String.Equals(tag.name,"ForwardBase",StringComparison.OrdinalIgnoreCase)){if(v.editorForwardBaseIndex<0)v.editorForwardBaseIndex=i;v.editorIdOrCaseFoldMatches++;}
   }
   v.editorInspectionCompleted=true;
  }
  if(v.supported){var m=new Material(shader);try{v.materialPassCount=m.passCount;}finally{UnityEngine.Object.DestroyImmediate(m);}}
  return v;
 }
 static void Draw(Camera c,RenderTexture target,Texture2D read,string path,Receipt r){
  c.Render();var old=RenderTexture.active;
  try{
   RenderTexture.active=target;read.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);read.Apply(false,false);
   var bytes=read.GetRawTextureData<byte>().ToArray();Need(bytes.Length==target.width*target.height*4);
   using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))f.Write(bytes,0,bytes.Length);
   r.draws++;
  }finally{RenderTexture.active=old;}
 }
 static void Direct(Camera c,RenderTexture target,Texture2D read,string path,Receipt r,Mesh mesh,Matrix4x4 matrix,Material material,int pass){
  Need(pass>=0&&pass<material.passCount);
  var cmd=new CommandBuffer{name="GT isolated explicit pass"};
  cmd.DrawMesh(mesh,matrix,material,0,pass);
  c.AddCommandBuffer(CameraEvent.BeforeForwardOpaque,cmd);
  try{Draw(c,target,read,path,r);}finally{c.RemoveCommandBuffer(CameraEvent.BeforeForwardOpaque,cmd);cmd.Release();}
 }
 static void Execute(string root,string output,Receipt r){
  r.unityVersion=Application.unityVersion;
  byte[] raw=File.ReadAllBytes(Path.Combine(root,"GTVisibilityPreflightRequest.json"));Need(raw.Length>0&&raw.Length<1024*1024);r.requestSha256=Hash(raw);
  r.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&(SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
  PlayerSettings.colorSpace=ColorSpace.Linear;r.linear=QualitySettings.activeColorSpace==ColorSpace.Linear;
  Need(r.unityVersion=="2021.3.45f2"&&r.softwareVulkan&&r.linear&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64);
  var q=JsonUtility.FromJson<Request>(System.Text.Encoding.UTF8.GetString(raw));Need(q!=null&&q.width==192&&q.height==192);
  r.phase="native_inspection";r.native=Inspect(AssetDatabase.LoadAssetAtPath<Shader>(q.nativePath));
  r.phase="clone_inspection";r.clone=Inspect(AssetDatabase.LoadAssetAtPath<Shader>(q.clonePath));r.sourceInspected=true;
  r.phase="marker_inspection";var sh=AssetDatabase.LoadAssetAtPath<Shader>(q.markerPath);r.marker=Inspect(sh);r.markerInspected=true;
  Need(r.marker.loaded&&r.marker.supported&&!r.marker.hasError&&r.marker.errors==0&&r.marker.passCount==1&&r.marker.materialPassCount==1);
  r.phase="scene";EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
  var go=GameObject.CreatePrimitive(PrimitiveType.Cube);var mesh=go.GetComponent<MeshFilter>().sharedMesh;var renderer=go.GetComponent<MeshRenderer>();
  var mat=new Material(sh);renderer.sharedMaterial=mat;renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;
  var camObj=new GameObject("GT authored preflight camera");var c=camObj.AddComponent<Camera>();c.enabled=false;c.clearFlags=CameraClearFlags.SolidColor;c.backgroundColor=new Color(.013f,.037f,.081f,1);c.renderingPath=RenderingPath.Forward;c.allowHDR=false;c.allowMSAA=false;c.orthographic=true;c.orthographicSize=1.2f;c.nearClipPlane=.01f;c.farClipPlane=10;c.aspect=1;c.transform.position=new Vector3(2,1.4f,2);c.transform.LookAt(Vector3.zero);
  var target=new RenderTexture(q.width,q.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);target.useMipMap=false;target.autoGenerateMips=false;target.antiAliasing=1;Need(target.Create());
  var read=new Texture2D(q.width,q.height,TextureFormat.RGBA32,false,true);c.targetTexture=target;
  try{
   r.phase="draw";renderer.enabled=false;Draw(c,target,read,Path.Combine(output,"clear.rgba"),r);
   renderer.enabled=true;Draw(c,target,read,Path.Combine(output,"auto.rgba"),r);renderer.enabled=false;
   Direct(c,target,read,Path.Combine(output,"direct.rgba"),r,mesh,go.transform.localToWorldMatrix,mat,0);
   Direct(c,target,read,Path.Combine(output,"direct2.rgba"),r,mesh,go.transform.localToWorldMatrix,mat,0);
  }finally{c.targetTexture=null;target.Release();UnityEngine.Object.DestroyImmediate(target);UnityEngine.Object.DestroyImmediate(read);UnityEngine.Object.DestroyImmediate(mat);UnityEngine.Object.DestroyImmediate(go);UnityEngine.Object.DestroyImmediate(camObj);}
  Need(r.draws==4);r.phase="complete";r.complete=true;
 }
 public static void Run(){
  var r=new Receipt();string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);int rc=2;
  try{Execute(root,output,r);rc=0;}catch(Exception e){r.failureType=e.GetType().Name;}
  File.WriteAllText(Path.Combine(output,"preflight.json"),JsonUtility.ToJson(r,true));
  EditorApplication.Exit(rc);
 }
}
#endif
