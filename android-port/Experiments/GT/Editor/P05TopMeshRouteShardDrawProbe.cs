#if UNITY_EDITOR
// First bounded shard: source fixed routes 0/1/3/4, original fragments and constant markers.
// The camera/light are authored controls, not an original game scene.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static class MipImportValidation {
 [Serializable] sealed class FileSpec {public string path,sha256;}
 [Serializable] sealed class Request {
  public string meshPath,meshGuid,materialPath,materialGuid,shaderPath,shaderGuid,dummyPath,statePath,vertexMarkerPath,referenceMarkerPath,discardBypassPath,pinnedStatePath;
  public string[] forcedPaths,valuePaths;
  public long meshFileId,materialFileId,shaderFileId;
  public int vertexCount,indexCount,width,height;
  public FileSpec[] files;
 }
 [Serializable] sealed class Receipt {
  public string unityVersion,requestSha256,phase="admission",failureType;
  public bool softwareVulkan,linear,identityMatches,meshShapeMatches,complete,nativeForwardBaseVerified,stateForwardBaseVerified,vertexMarkerForwardBaseVerified,referenceMarkerVerified,discardBypassForwardBaseVerified,pinnedStateForwardBaseVerified,forcedRoutesForwardBaseVerified,valueRoutesForwardBaseVerified;
  public int views,draws,checkpoint,currentDraw;
 }
 static string receiptPath;
 static void Save(Receipt r){string tmp=receiptPath+".tmp";File.WriteAllText(tmp,JsonUtility.ToJson(r,true));if(File.Exists(receiptPath))File.Replace(tmp,receiptPath,null);else File.Move(tmp,receiptPath);}
 static void Mark(Receipt r,int n){r.checkpoint=n;Save(r);
 }
 static void Need(bool x){if(!x)throw new InvalidOperationException("P05MeshDrawGuard");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static bool Identity(UnityEngine.Object o,string guid,long fid){
  string g;long id;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out id)&&String.Equals(g,guid,StringComparison.OrdinalIgnoreCase)&&id==fid;
 }
 static bool ForwardBaseZero(Shader shader,Material material){
  if(shader==null||material==null||material.shader!=shader||shader.passCount!=3||material.passCount!=3)return false;
  var data=ShaderUtil.GetShaderData(shader);var active=data.ActiveSubshader;
  if(data.ActiveSubshaderIndex!=0||shader.subshaderCount<1||active==null||active.PassCount!=3||shader.GetPassCountInSubshader(0)!=3)return false;
  var key=new ShaderTagId("LightMode");var expected=new ShaderTagId("ForwardBase");
  int a=0,b=0,c=0;bool zero=false;
  for(int i=0;i<3;i++){
   var t=shader.FindPassTagValue(i,key);var u=shader.FindPassTagValue(0,i,key);var v=active.GetPass(i).FindTagValue(key);
   bool x=t==expected||String.Equals(t.name,"ForwardBase",StringComparison.OrdinalIgnoreCase);
   bool y=u==expected||String.Equals(u.name,"ForwardBase",StringComparison.OrdinalIgnoreCase);
   bool z=v==expected||String.Equals(v.name,"ForwardBase",StringComparison.OrdinalIgnoreCase);
   if(x)a++;if(y)b++;if(z)c++;if(i==0)zero=x&&y&&z;
  }
  return zero&&a==1&&b==1&&c==1;
 }
 static void Draw(Camera c,RenderTexture target,Texture2D read,string path,Receipt r){
  r.currentDraw=r.draws+1;Mark(r,90);c.Render();Mark(r,91);var old=RenderTexture.active;
  try{
   RenderTexture.active=target;read.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);read.Apply(false,false);
   var bytes=read.GetRawTextureData<byte>().ToArray();Need(bytes.Length==target.width*target.height*4);
   using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))f.Write(bytes,0,bytes.Length);
   r.draws++;Mark(r,92);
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
  r.softwareVulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&(SystemInfo.graphicsDeviceName.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0||SystemInfo.graphicsDeviceName.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0);
  PlayerSettings.colorSpace=ColorSpace.Linear;
  r.linear=QualitySettings.activeColorSpace==ColorSpace.Linear;
  Need(r.unityVersion=="2021.3.45f2"&&r.softwareVulkan&&r.linear&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.StandaloneLinux64);
  byte[] raw=File.ReadAllBytes(Path.Combine(root,"GTMeshDrawRequest.json"));Need(raw.Length>0&&raw.Length<1024*1024);r.requestSha256=Hash(raw);
  var q=JsonUtility.FromJson<Request>(System.Text.Encoding.UTF8.GetString(raw));Need(q!=null&&q.width==192&&q.height==192&&q.files.Length==32&&q.forcedPaths!=null&&q.forcedPaths.Length==4&&q.valuePaths!=null&&q.valuePaths.Length==4);
  r.phase="identity";Mark(r,10);
  var mesh=AssetDatabase.LoadAllAssetsAtPath(q.meshPath).OfType<Mesh>().SingleOrDefault(x=>Identity(x,q.meshGuid,q.meshFileId));
  var mat=AssetDatabase.LoadAllAssetsAtPath(q.materialPath).OfType<Material>().SingleOrDefault(x=>Identity(x,q.materialGuid,q.materialFileId));
  var shader=AssetDatabase.LoadAssetAtPath<Shader>(q.shaderPath);var dummy=AssetDatabase.LoadAssetAtPath<Shader>(q.dummyPath);
  r.identityMatches=mesh!=null&&mat!=null&&Identity(shader,q.shaderGuid,q.shaderFileId)&&mat.shader==shader;
  Need(r.identityMatches&&dummy!=null&&shader.isSupported&&dummy.isSupported&&!ShaderUtil.ShaderHasError(shader)&&!ShaderUtil.ShaderHasError(dummy));
  r.meshShapeMatches=mesh.vertexCount==q.vertexCount&&mesh.subMeshCount==1&&mesh.GetTopology(0)==MeshTopology.Triangles&&mesh.GetIndexCount(0)==q.indexCount;
  Need(r.meshShapeMatches);
  r.phase="scene";Mark(r,20);
  EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
  var go=new GameObject("GT source mesh");var filter=go.AddComponent<MeshFilter>();filter.sharedMesh=mesh;var renderer=go.AddComponent<MeshRenderer>();
  renderer.sharedMaterial=mat;renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;renderer.lightProbeUsage=LightProbeUsage.Off;renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
  var a=new Material(mat);a.shader=dummy;
  var stateShader=AssetDatabase.LoadAssetAtPath<Shader>(q.statePath);Need(stateShader!=null&&stateShader.isSupported&&!ShaderUtil.ShaderHasError(stateShader)&&stateShader.passCount==shader.passCount&&shader.passCount==3);
  r.phase="forwardbase";Mark(r,30);
  var state=new Material(mat);state.shader=stateShader;
  r.nativeForwardBaseVerified=ForwardBaseZero(shader,mat);
  r.stateForwardBaseVerified=ForwardBaseZero(stateShader,state);
  var vertexShader=AssetDatabase.LoadAssetAtPath<Shader>(q.vertexMarkerPath);var referenceShader=AssetDatabase.LoadAssetAtPath<Shader>(q.referenceMarkerPath);
  Need(vertexShader!=null&&referenceShader!=null&&vertexShader.isSupported&&referenceShader.isSupported&&!ShaderUtil.ShaderHasError(vertexShader)&&!ShaderUtil.ShaderHasError(referenceShader));
  var vertexMarker=new Material(mat);vertexMarker.shader=vertexShader;
  var referenceMarker=new Material(referenceShader);
  r.vertexMarkerForwardBaseVerified=ForwardBaseZero(vertexShader,vertexMarker);
  r.referenceMarkerVerified=referenceShader.passCount==1&&referenceMarker.passCount==1;
  var discardShader=AssetDatabase.LoadAssetAtPath<Shader>(q.discardBypassPath);
  Need(discardShader!=null&&discardShader.isSupported&&!ShaderUtil.ShaderHasError(discardShader)&&discardShader.passCount==3);
  var discardBypass=new Material(mat);discardBypass.shader=discardShader;
  r.discardBypassForwardBaseVerified=ForwardBaseZero(discardShader,discardBypass);
  Need(r.nativeForwardBaseVerified&&r.stateForwardBaseVerified&&r.vertexMarkerForwardBaseVerified&&r.referenceMarkerVerified&&r.discardBypassForwardBaseVerified&&a.passCount>=1);
  var pinnedShader=AssetDatabase.LoadAssetAtPath<Shader>(q.pinnedStatePath);
  Need(pinnedShader!=null&&pinnedShader.isSupported&&!ShaderUtil.ShaderHasError(pinnedShader));
  var pinned=new Material(mat);pinned.shader=pinnedShader;
  r.pinnedStateForwardBaseVerified=ForwardBaseZero(pinnedShader,pinned);
  Mark(r,40);var forcedShaders=q.forcedPaths.Select(p=>AssetDatabase.LoadAssetAtPath<Shader>(p)).ToArray();
  Need(forcedShaders.All(sh=>sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh)));
  var forced=forcedShaders.Select(sh=>{var m=new Material(mat);m.shader=sh;return m;}).ToArray();
  r.forcedRoutesForwardBaseVerified=forced.Select((m,i)=>ForwardBaseZero(forcedShaders[i],m)).All(x=>x);
  Mark(r,50);var valueShaders=q.valuePaths.Select(p=>AssetDatabase.LoadAssetAtPath<Shader>(p)).ToArray();
  Need(valueShaders.All(sh=>sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh)));
  var valueMaterials=valueShaders.Select(sh=>{var m=new Material(mat);m.shader=sh;return m;}).ToArray();
  r.valueRoutesForwardBaseVerified=valueMaterials.Select((m,i)=>ForwardBaseZero(valueShaders[i],m)).All(x=>x);
  Need(r.pinnedStateForwardBaseVerified&&r.forcedRoutesForwardBaseVerified&&r.valueRoutesForwardBaseVerified);
  r.phase="scene";Mark(r,20);
  RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.45f,.45f,.45f);RenderSettings.fog=false;RenderSettings.skybox=null;
  var lightObj=new GameObject("GT authored directional");var light=lightObj.AddComponent<Light>();light.type=LightType.Directional;light.intensity=1;light.color=Color.white;light.shadows=LightShadows.None;
  lightObj.transform.rotation=Quaternion.Euler(42,-31,0);
  var camObj=new GameObject("GT authored camera");var c=camObj.AddComponent<Camera>();c.enabled=false;c.clearFlags=CameraClearFlags.SolidColor;c.backgroundColor=new Color(.013f,.037f,.081f,1);c.renderingPath=RenderingPath.Forward;c.allowHDR=false;c.allowMSAA=false;c.orthographic=true;
  var bounds=mesh.bounds;float radius=bounds.extents.magnitude;Need(!Single.IsNaN(radius)&&!Single.IsInfinity(radius)&&radius>0&&radius<1e5f);
  c.orthographicSize=radius*1.12f;c.nearClipPlane=Mathf.Max(.00001f,radius*.01f);c.farClipPlane=radius*10;c.aspect=1;
  var target=new RenderTexture(q.width,q.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);target.useMipMap=false;target.autoGenerateMips=false;target.antiAliasing=1;Need(target.Create());
  var read=new Texture2D(q.width,q.height,TextureFormat.RGBA32,false,true);c.targetTexture=target;
  var dirs=new[]{new Vector3(1,.7f,1),new Vector3(-1,.5f,-1),new Vector3(.2f,1,-.4f)};
  try{
   r.phase="draw";Mark(r,80);
   for(int i=0;i<dirs.Length;i++){
    c.transform.position=bounds.center+dirs[i].normalized*radius*3;c.transform.LookAt(bounds.center);
    var backgrounds=new[]{new Color(.013f,.037f,.081f,1),new Color(.91f,.73f,.47f,0)};
    for(int b=0;b<backgrounds.Length;b++){
     c.backgroundColor=backgrounds[b];
     string p=Path.Combine(output,"view-"+i+"-bg"+b+"-");
     renderer.enabled=false;Draw(c,target,read,p+"clear.rgba",r);
     renderer.enabled=true;renderer.sharedMaterial=a;Draw(c,target,read,p+"a.rgba",r);
     renderer.sharedMaterial=a;Draw(c,target,read,p+"a2.rgba",r);
     renderer.enabled=false;
     var matrix=go.transform.localToWorldMatrix;
     var labels=new[]{"r00a","r01a","r03a","r04a"};
     var names=new[]{"vertex-marker","reference-marker"}.Concat(labels.Select(x=>"fixed-"+x)).Concat(labels.Select(x=>"marker-"+x)).ToArray();
     var materials=new[]{vertexMarker,referenceMarker}.Concat(forced).Concat(valueMaterials).ToArray();Need(names.Length==materials.Length&&names.Length==10);
     for(int j=0;j<names.Length;j++){
      Direct(c,target,read,p+names[j]+".rgba",r,mesh,matrix,materials[j],0);
      Direct(c,target,read,p+names[j]+"2.rgba",r,mesh,matrix,materials[j],0);
     }
    }
    r.views++;Mark(r,93);
   }
  }finally{
   c.targetTexture=null;target.Release();UnityEngine.Object.DestroyImmediate(target);UnityEngine.Object.DestroyImmediate(read);UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(state);UnityEngine.Object.DestroyImmediate(vertexMarker);UnityEngine.Object.DestroyImmediate(referenceMarker);UnityEngine.Object.DestroyImmediate(discardBypass);UnityEngine.Object.DestroyImmediate(pinned);foreach(var m in forced)UnityEngine.Object.DestroyImmediate(m);foreach(var m in valueMaterials)UnityEngine.Object.DestroyImmediate(m);
   UnityEngine.Object.DestroyImmediate(go);UnityEngine.Object.DestroyImmediate(camObj);UnityEngine.Object.DestroyImmediate(lightObj);
  }
  Need(r.views==3&&r.draws==138&&!ShaderUtil.ShaderHasError(shader)&&!ShaderUtil.ShaderHasError(stateShader)&&!ShaderUtil.ShaderHasError(vertexShader)&&!ShaderUtil.ShaderHasError(referenceShader)&&!ShaderUtil.ShaderHasError(discardShader)&&!ShaderUtil.ShaderHasError(pinnedShader)&&forcedShaders.All(sh=>!ShaderUtil.ShaderHasError(sh))&&valueShaders.All(sh=>!ShaderUtil.ShaderHasError(sh)));
  r.phase="complete";r.complete=true;Mark(r,100);
 }
 public static void Run(){
  var r=new Receipt();string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);receiptPath=Path.Combine(output,"gt-mesh-draw.json");int rc=2;Mark(r,1);
  try{Execute(root,output,r);rc=0;}catch(Exception e){r.failureType=e.GetType().Name;}
  Save(r);
  Debug.Log("GT_P05_TOP_MESH_ROUTE_SHARD_EDITOR complete="+r.complete+" views="+r.views+" draws="+r.draws);
  EditorApplication.Exit(rc);
 }
}
#endif
