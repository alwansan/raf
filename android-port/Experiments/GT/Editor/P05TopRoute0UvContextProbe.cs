#if UNITY_EDITOR
// One authenticated view: original, discard bypass, constant marker and value sentinel.
// The camera/light are authored controls, not an original game scene.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public static class MipImportValidation {
 [Serializable] sealed class FileSpec {public string path,sha256;}
 [Serializable] sealed class Request {
  public string meshPath,meshGuid,materialPath,materialGuid,shaderPath,shaderGuid,dummyPath,statePath,vertexMarkerPath,referenceMarkerPath,discardBypassPath,pinnedStatePath;
  public string[] forcedPaths,valuePaths,uniformPaths,contextPaths;
  public string bindingConfigSha;
  public long meshFileId,materialFileId,shaderFileId;
  public int vertexCount,indexCount,width,height;
  public FileSpec[] files;
 }
 [Serializable] sealed class BindingItem {
  public int ordinal,width,height,format,mips,rawBytes,usage,filterMode,aniso,biasBits,wrapU,wrapV,wrapW,floatBits;
  public string rawSha;public bool srgb,sourceReadable;public int[] uvBits,colorBits;
 }
 [Serializable] sealed class BindingConfig {
  public string runId,textureName,floatName,stName,colorName;public BindingItem[] items;
 }
 [Serializable] sealed class Receipt {
  public string unityVersion,requestSha256,phase="admission",failureType;
  public bool softwareVulkan,linear,identityMatches,meshShapeMatches,complete,nativeForwardBaseVerified,stateForwardBaseVerified,vertexMarkerForwardBaseVerified,referenceMarkerVerified,discardBypassForwardBaseVerified,pinnedStateForwardBaseVerified,forcedRoutesForwardBaseVerified,valueRoutesForwardBaseVerified;
  public int views,draws,checkpoint,currentDraw,textureBindings,materialBindings,explicitDraws,rendererDraws;
  public bool bindingInputExact,bindingReadabilityExact,bindingSamplerExact,sourceColorStorageExact,uniformRoutesVerified,floatTargetExact;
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
 static float F(int b)=>BitConverter.ToSingle(BitConverter.GetBytes(b),0);
 static int Bits(float v)=>BitConverter.ToInt32(BitConverter.GetBytes(v),0);
 static Texture2D MakeTexture(string root,BindingItem q){
  Need(q.ordinal>=0&&q.ordinal<3&&q.width==256&&q.height==256&&q.format==12&&q.mips==1&&q.rawBytes==65536&&q.uvBits.Length==4&&q.colorBits.Length==4);
  var raw=File.ReadAllBytes(Path.Combine(root,"GTPrivate/t"+q.ordinal+".raw"));
  Need(raw.Length==q.rawBytes&&Hash(raw)==q.rawSha);
  var t=new Texture2D(q.width,q.height,(TextureFormat)q.format,q.mips,!q.srgb);
  t.name="GT input "+q.ordinal;t.LoadRawTextureData(raw);
  t.filterMode=(FilterMode)q.filterMode;t.anisoLevel=q.aniso;t.mipMapBias=F(q.biasBits);t.wrapModeU=(TextureWrapMode)q.wrapU;t.wrapModeV=(TextureWrapMode)q.wrapV;t.wrapModeW=(TextureWrapMode)q.wrapW;
  Need(Hash(t.GetRawTextureData<byte>().ToArray())==q.rawSha);
  t.Apply(false,!q.sourceReadable);
  Need(t.isReadable==q.sourceReadable&&t.width==q.width&&t.height==q.height&&t.mipmapCount==q.mips&&(int)t.format==q.format&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==q.srgb);
  Need((int)t.filterMode==q.filterMode&&t.anisoLevel==q.aniso&&Bits(t.mipMapBias)==q.biasBits&&(int)t.wrapModeU==q.wrapU&&(int)t.wrapModeV==q.wrapV&&(int)t.wrapModeW==q.wrapW);
  return t;
 }
 static Material Bind(Material src,Texture2D t,BindingConfig q,BindingItem i){
  var m=new Material(src);Need(m.HasProperty(q.textureName)&&m.HasProperty(q.floatName)&&m.HasProperty(q.colorName));
  m.SetTexture(q.textureName,t);m.SetFloat(q.floatName,F(i.floatBits));m.SetTextureScale(q.textureName,new Vector2(F(i.uvBits[0]),F(i.uvBits[1])));m.SetTextureOffset(q.textureName,new Vector2(F(i.uvBits[2]),F(i.uvBits[3])));
  m.SetColor(q.colorName,new Color(F(i.colorBits[0]),F(i.colorBits[1]),F(i.colorBits[2]),F(i.colorBits[3])));
  var so=new SerializedObject(m);so.Update();var colors=so.FindProperty("m_SavedProperties.m_Colors");Need(colors!=null&&colors.isArray);int found=0;
  for(int k=0;k<colors.arraySize;k++){
   var pair=colors.GetArrayElementAtIndex(k);var key=pair.FindPropertyRelative("first")??pair.FindPropertyRelative("m_First");var value=pair.FindPropertyRelative("second")??pair.FindPropertyRelative("m_Second");
   Need(key!=null&&value!=null&&key.propertyType==SerializedPropertyType.String);
   if(key.stringValue!=q.colorName)continue;
   Need(value.propertyType==SerializedPropertyType.Color);var col=value.colorValue;
   Need(new[]{Bits(col.r),Bits(col.g),Bits(col.b),Bits(col.a)}.SequenceEqual(i.colorBits));found++;
  }
  Need(found==1);
  var scale=m.GetTextureScale(q.textureName);var off=m.GetTextureOffset(q.textureName);
  Need(m.GetTexture(q.textureName)==t&&Bits(m.GetFloat(q.floatName))==i.floatBits&&new[]{Bits(scale.x),Bits(scale.y),Bits(off.x),Bits(off.y)}.SequenceEqual(i.uvBits));
  return m;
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
 static bool SingleForwardBase(Shader sh,Material m){
  if(sh==null||m==null||m.shader!=sh||sh.subshaderCount<1||sh.passCount!=1||m.passCount!=1||sh.GetPassCountInSubshader(0)!=1)return false;
  var d=ShaderUtil.GetShaderData(sh);var active=d.ActiveSubshader;
  if(d.ActiveSubshaderIndex!=0||active==null||active.PassCount!=1)return false;
  var key=new ShaderTagId("LightMode");
  // Match the original three-pass check: exported tag values can be uppercase.
  bool Forward(ShaderTagId tag)=>String.Equals(tag.name,"ForwardBase",StringComparison.OrdinalIgnoreCase);
  return Forward(sh.FindPassTagValue(0,key))&&Forward(sh.FindPassTagValue(0,0,key))&&Forward(active.GetPass(0).FindTagValue(key));
 }
 static void Draw(Camera c,RenderTexture target,Texture2D read,string path,Receipt r){
  r.currentDraw=r.draws+1;Mark(r,90);c.Render();Mark(r,91);var old=RenderTexture.active;
  try{
   RenderTexture.active=target;Mark(r,911);read.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);Mark(r,912);read.Apply(false,false);Mark(r,913);
   var bytes=read.GetRawTextureData<byte>().ToArray();Need(bytes.Length==target.width*target.height*16);
   Mark(r,914);using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))f.Write(bytes,0,bytes.Length);
   r.draws++;Mark(r,92);
  }finally{RenderTexture.active=old;}
 }
 static void Direct(Camera c,RenderTexture target,Texture2D read,string path,Receipt r,Mesh mesh,Matrix4x4 matrix,Material material,int pass,MaterialPropertyBlock overrides=null){
  Need(pass>=0&&pass<material.passCount);
  var cmd=new CommandBuffer{name="GT isolated explicit pass"};
  cmd.DrawMesh(mesh,matrix,material,0,pass,overrides);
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
  var q=JsonUtility.FromJson<Request>(System.Text.Encoding.UTF8.GetString(raw));Need(q!=null&&q.width==192&&q.height==192&&q.files.Length==77&&q.contextPaths!=null&&q.contextPaths.Length==25&&q.uniformPaths!=null&&q.uniformPaths.Length==24&&q.forcedPaths!=null&&q.forcedPaths.Length==2&&q.valuePaths!=null&&q.valuePaths.Length==2);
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
  r.phase="binding";Mark(r,60);
  var input=File.ReadAllBytes(Path.Combine(root,"GTPrivate/input.json"));Need(input.Length<32768&&Hash(input)==q.bindingConfigSha);
  var binding=JsonUtility.FromJson<BindingConfig>(System.Text.Encoding.UTF8.GetString(input));
  var args=Environment.GetCommandLineArgs();int pos=Array.IndexOf(args,"-gtMipRunId");
  Need(pos>=0&&pos+1<args.Length&&binding.runId==args[pos+1]&&binding.items.Length==3&&binding.stName==binding.textureName+"_ST");
  Mark(r,601);
  var uniformShaders=q.contextPaths.Select(p=>AssetDatabase.LoadAssetAtPath<Shader>(p)).ToArray();
  Need(uniformShaders.All(sh=>sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh))&&uniformShaders.Distinct().Count()==25);
  Mark(r,602);
  var uniformMaterials=uniformShaders.Select(sh=>{var m=new Material(mat);m.shader=sh;return m;}).ToArray();
  Mark(r,603);
  // Compare imported subshader counts with the actual three-pass inputs.
  // Unity may include inactive fallback subshaders in this count.
  var originals=new[]{valueShaders[0]}.Concat(q.uniformPaths.Select(p=>AssetDatabase.LoadAssetAtPath<Shader>(p))).ToArray();
  Need(originals.Length==25&&originals.All(sh=>sh!=null&&sh.isSupported&&!ShaderUtil.ShaderHasError(sh)&&sh.passCount==3));
  Mark(r,605);
  Need(uniformShaders.Select((sh,i)=>sh.subshaderCount==originals[i].subshaderCount).All(x=>x));
  Mark(r,606);
  Need(uniformShaders.All(sh=>sh.passCount==1));
  Mark(r,607);
  Need(uniformShaders.All(sh=>sh.GetPassCountInSubshader(0)==1));
  Mark(r,604);
  r.uniformRoutesVerified=uniformMaterials.Select((m,i)=>SingleForwardBase(uniformShaders[i],m)).All(x=>x);
  Need(r.uniformRoutesVerified);
  var textures=new Texture2D[3];var bound=new Material[3,25];
  for(int i=0;i<3;i++){
   Mark(r,61);Need(binding.items[i].ordinal==i);textures[i]=MakeTexture(root,binding.items[i]);r.textureBindings++;
   Mark(r,62);var sources=uniformMaterials;
   for(int j=0;j<25;j++){bound[i,j]=Bind(sources[j],textures[i],binding,binding.items[i]);Need(SingleForwardBase(sources[j].shader,bound[i,j]));r.materialBindings++;}
  }
  r.bindingInputExact=r.textureBindings==3;r.bindingReadabilityExact=r.bindingInputExact;r.bindingSamplerExact=r.bindingInputExact;
  r.sourceColorStorageExact=r.materialBindings==75;
  Need(r.bindingInputExact&&r.sourceColorStorageExact);Mark(r,63);
  r.phase="scene";Mark(r,20);
  RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.45f,.45f,.45f);RenderSettings.fog=false;RenderSettings.skybox=null;
  var lightObj=new GameObject("GT authored directional");var light=lightObj.AddComponent<Light>();light.type=LightType.Directional;light.intensity=1;light.color=Color.white;light.shadows=LightShadows.None;
  lightObj.transform.rotation=Quaternion.Euler(42,-31,0);
  var camObj=new GameObject("GT authored camera");var c=camObj.AddComponent<Camera>();c.enabled=false;c.clearFlags=CameraClearFlags.SolidColor;c.backgroundColor=new Color(.013f,.037f,.081f,1);c.renderingPath=RenderingPath.Forward;c.allowHDR=false;c.allowMSAA=false;c.orthographic=true;
  var bounds=mesh.bounds;float radius=bounds.extents.magnitude;Need(!Single.IsNaN(radius)&&!Single.IsInfinity(radius)&&radius>0&&radius<1e5f);
  c.orthographicSize=radius*1.12f;c.nearClipPlane=Mathf.Max(.00001f,radius*.01f);c.farClipPlane=radius*10;c.aspect=1;
  var descriptor=new RenderTextureDescriptor(q.width,q.height,GraphicsFormat.R32G32B32A32_SFloat,24);
  descriptor.msaaSamples=1;descriptor.volumeDepth=1;descriptor.dimension=TextureDimension.Tex2D;descriptor.useMipMap=false;descriptor.autoGenerateMips=false;
  var target=new RenderTexture(descriptor);Need(target.Create()&&target.IsCreated());
  var read=new Texture2D(q.width,q.height,TextureFormat.RGBAFloat,false,true);
  r.floatTargetExact=target.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat&&!target.sRGB&&target.depth>=24&&target.width==q.width&&target.height==q.height&&target.antiAliasing==1&&!target.useMipMap&&read.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat;
  Need(r.floatTargetExact);c.targetTexture=target;
  var dirs=new[]{new Vector3(1,.7f,1),new Vector3(-1,.5f,-1),new Vector3(.2f,1,-.4f)};
  try{
   r.phase="draw";Mark(r,80);
   for(int i=0;i<2;i++){
    c.transform.position=bounds.center+dirs[0].normalized*radius*3;c.transform.LookAt(bounds.center);
    var backgrounds=new[]{new Color(.013f,.037f,.081f,1),new Color(.91f,.73f,.47f,0)};
    for(int b=0;b<backgrounds.Length;b++){
     c.backgroundColor=backgrounds[b];
     string p=Path.Combine(output,"view-"+i+"-bg"+b+"-");
     renderer.enabled=false;Draw(c,target,read,p+"clear.rgba",r);
     var matrix=go.transform.localToWorldMatrix;
     for(int k=0;k<3;k++)for(int j=0;j<25;j++){
      string path=p+"arm"+k+"-"+(j==0?"marker":"uniform"+(j-1).ToString("D2"))+".rgba";
      renderer.sharedMaterial=bound[k,j];
      if(i==0){
       renderer.enabled=false;Direct(c,target,read,path,r,mesh,matrix,bound[k,j],0);r.explicitDraws++;
      }else{
       Need(c.GetCommandBuffers(CameraEvent.BeforeForwardOpaque).Length==0&&renderer.sharedMaterial==bound[k,j]&&renderer.gameObject.activeInHierarchy);
       renderer.enabled=true;
       try{Draw(c,target,read,path,r);r.rendererDraws++;}finally{renderer.enabled=false;}
      }
     }
     // Level29 Mesh166: the first indexed quad occupies less than one
     // pixel at the whole-mesh scale. Keep the complete mesh, narrow the
     // frustum around the midpoint of vertices 0 and 2 from the source stream.
     var oldPosition=c.transform.position;
     var oldRotation=c.transform.rotation;
     float oldSize=c.orthographicSize, oldNear=c.nearClipPlane, oldFar=c.farClipPlane;
     var v0=new Vector3(30.674959f,30.100470f,15.321358f);
     var v1=new Vector3(30.069311f,30.134361f,16.020147f);
     var v2=new Vector3(30.015322f,29.210594f,16.018156f);
     var focus=(v0+v2)*.5f;
     Need(bounds.Contains(focus));
     var axis=Vector3.Cross(v1-v0,v2-v0).normalized;
     c.transform.position=focus+axis*2f;c.transform.LookAt(focus);
     c.orthographicSize=.75f;c.nearClipPlane=.1f;c.farClipPlane=4f;
     for(int k=0;k<3;k++)foreach(bool bypass in new[]{false,true}){
      // Hold mesh, texture and material constant. Compare identity ST
      // with two mip-zero BC3 texel centres from original Texture2D 251.
      int brown=Array.FindIndex(binding.items,b=>b.rawSha=="e67b1929c91fb654b6f168f6eb82fd78d83c555475f82d21071dbda57206133c");
      Need(brown>=0);
      var candidate=Bind(bypass?discardBypass:mat,textures[brown],binding,binding.items[brown]);
      var props=new MaterialPropertyBlock();
      var st=k==0?new Vector4(1,1,0,0):k==1?new Vector4(0,0,95.5f/256,2.5f/256):new Vector4(0,0,.5f/256,.5f/256);
      props.SetVector(binding.stName,st);
      Need(props.GetVector(binding.stName)==st);
      try{
       Need(ForwardBaseZero(bypass?discardShader:shader,candidate));
       var path=p+"arm"+k+(bypass?"-bypass.rgba":"-original.rgba");
       renderer.sharedMaterial=candidate;
       renderer.SetPropertyBlock(props);
       if(i==0){
        renderer.enabled=false;Direct(c,target,read,path,r,mesh,matrix,candidate,0,props);r.explicitDraws++;
       }else{
        Need(c.GetCommandBuffers(CameraEvent.BeforeForwardOpaque).Length==0);
        renderer.enabled=true;
        try{Draw(c,target,read,path,r);r.rendererDraws++;}finally{renderer.enabled=false;}
       }
      }finally{renderer.SetPropertyBlock(null);renderer.sharedMaterial=mat;UnityEngine.Object.DestroyImmediate(candidate);}
     }
     c.transform.SetPositionAndRotation(oldPosition,oldRotation);
     c.orthographicSize=oldSize;c.nearClipPlane=oldNear;c.farClipPlane=oldFar;
     renderer.sharedMaterial=mat;
    }
    r.views++;Mark(r,93);
   }
  }finally{
   c.targetTexture=null;target.Release();UnityEngine.Object.DestroyImmediate(target);UnityEngine.Object.DestroyImmediate(read);UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(state);UnityEngine.Object.DestroyImmediate(vertexMarker);UnityEngine.Object.DestroyImmediate(referenceMarker);UnityEngine.Object.DestroyImmediate(discardBypass);UnityEngine.Object.DestroyImmediate(pinned);foreach(var m in forced)UnityEngine.Object.DestroyImmediate(m);foreach(var m in valueMaterials)UnityEngine.Object.DestroyImmediate(m);
   foreach(var m in uniformMaterials)if(m!=null)UnityEngine.Object.DestroyImmediate(m);foreach(var m in bound)if(m!=null)UnityEngine.Object.DestroyImmediate(m);foreach(var t in textures)if(t!=null)UnityEngine.Object.DestroyImmediate(t);
   UnityEngine.Object.DestroyImmediate(go);UnityEngine.Object.DestroyImmediate(camObj);UnityEngine.Object.DestroyImmediate(lightObj);
  }
  Need(r.views==2&&r.draws==328&&r.explicitDraws==162&&r.rendererDraws==162&&r.textureBindings==3&&r.materialBindings==75&&r.uniformRoutesVerified&&r.sourceColorStorageExact&&r.floatTargetExact&&uniformShaders.All(sh=>!ShaderUtil.ShaderHasError(sh))&&!ShaderUtil.ShaderHasError(shader)&&!ShaderUtil.ShaderHasError(stateShader)&&!ShaderUtil.ShaderHasError(vertexShader)&&!ShaderUtil.ShaderHasError(referenceShader)&&!ShaderUtil.ShaderHasError(discardShader)&&!ShaderUtil.ShaderHasError(pinnedShader)&&forcedShaders.All(sh=>!ShaderUtil.ShaderHasError(sh))&&valueShaders.All(sh=>!ShaderUtil.ShaderHasError(sh)));
  r.phase="complete";r.complete=true;Mark(r,100);
 }
 public static void Run(){
  var r=new Receipt();string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");Directory.CreateDirectory(output);receiptPath=Path.Combine(output,"gt-mesh-draw.json");int rc=2;Mark(r,1);
  try{Execute(root,output,r);rc=0;}catch(Exception e){r.failureType=e.GetType().Name;}
  Save(r);
  Debug.Log("GT_P05_TOP_ROUTE0_UNIFORM_CONTEXT_EDITOR complete="+r.complete+" views="+r.views+" draws="+r.draws);
  EditorApplication.Exit(rc);
 }
}
#endif
