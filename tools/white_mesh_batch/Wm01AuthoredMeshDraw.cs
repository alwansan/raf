// Source-free actual raster test of distinct loaded readable/unreadable Meshes.
// Never calls UploadMeshData, changes buffer targets, repacks or clones a mesh.
using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using UnityEngine;

public sealed partial class Wm01AndroidNativeRuntime {
 [Serializable] sealed class AuthoredDrawFrame {
   public string label,sha256;
   public int pixels,black,red,green,magenta,cyan,other;
   public string[] samples;
 }
 [Serializable] sealed class AuthoredDrawReceipt {
   public string status="INCONCLUSIVE",phase="entry",failure_category;
   public bool shader_supported,bindings_exact,restored,targets_released;
   public int width,height;
   public List<AuthoredDrawFrame> frames=new List<AuthoredDrawFrame>();
 }
 static string PixelHex(Color32 c){return c.r.ToString("x2")+c.g.ToString("x2")+c.b.ToString("x2")+c.a.ToString("x2");}
 static AuthoredDrawFrame CaptureAuthoredFrame(Camera cam,RenderTexture target,Texture2D cpu,string label,List<byte[]> captures){
   cam.Render();var previous=RenderTexture.active;
   try{
     RenderTexture.active=target;cpu.ReadPixels(new Rect(0,0,64,64),0,0,false);cpu.Apply(false,false);
     var pixels=cpu.GetPixels32();Need(pixels.Length==4096);
     var q=new AuthoredDrawFrame{label=label,pixels=pixels.Length};
     var raw=new byte[4*pixels.Length];
     for(int i=0;i<pixels.Length;i++){
       var c=pixels[i];int j=i*4;raw[j]=c.r;raw[j+1]=c.g;raw[j+2]=c.b;raw[j+3]=c.a;
       if(c.a!=255){q.other++;continue;}
       if(c.r==0&&c.g==0&&c.b==0)q.black++;
       else if(c.r==255&&c.g==0&&c.b==0)q.red++;
       else if(c.r==0&&c.g==255&&c.b==0)q.green++;
       else if(c.r==255&&c.g==0&&c.b==255)q.magenta++;
       else if(c.r==0&&c.g==255&&c.b==255)q.cyan++;
       else q.other++;
     }
     q.sha256=Hash(raw);captures.Add(raw);
     q.samples=new[]{PixelHex(pixels[8*64+16]),PixelHex(pixels[24*64+16]),PixelHex(pixels[24*64+48]),PixelHex(pixels[40*64+16]),PixelHex(pixels[40*64+48]),PixelHex(pixels[56*64+48])};
     return q;
   }finally{RenderTexture.active=previous;}
 }
 static AuthoredDrawReceipt DrawAuthoredLoadedMeshes(Mesh a,Mesh b,string privateRoot){
   var q=new AuthoredDrawReceipt{width=64,height=64};var captures=new List<byte[]>();
   GameObject root=null,cameraObject=null;Material mat=null;RenderTexture target=null;Texture2D cpu=null;Camera cam=null;MeshFilter filter=null;MeshRenderer renderer=null;
   try{
     q.phase="setup";
     Need(a!=null&&b!=null&&a!=b&&a.isReadable&&!b.isReadable);
     var shader=Resources.Load<Shader>("Wm01AuthoredMeshDraw");Need(shader!=null&&shader.isSupported);q.shader_supported=true;
     mat=new Material(shader);Need(mat.passCount==1);
     const int layer=30;
     Need(!UnityEngine.Object.FindObjectsOfType<Renderer>().Any(x=>x.gameObject.layer==layer));
     root=new GameObject("WM01 authored raster quad");root.layer=layer;
     filter=root.AddComponent<MeshFilter>();renderer=root.AddComponent<MeshRenderer>();renderer.sharedMaterial=mat;
     renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;renderer.receiveShadows=false;
     renderer.lightProbeUsage=UnityEngine.Rendering.LightProbeUsage.Off;renderer.reflectionProbeUsage=UnityEngine.Rendering.ReflectionProbeUsage.Off;
     cameraObject=new GameObject("WM01 authored raster camera");cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
     cam.transform.position=new Vector3(0,.5f,-3);cam.transform.rotation=Quaternion.identity;
     cam.orthographic=true;cam.orthographicSize=1;cam.aspect=1;cam.nearClipPlane=.1f;cam.farClipPlane=10;
     cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(0,0,0,1);cam.cullingMask=1<<layer;
     cam.allowHDR=false;cam.allowMSAA=false;cam.useOcclusionCulling=false;cam.renderingPath=RenderingPath.Forward;
     target=new RenderTexture(64,64,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear){antiAliasing=1,useMipMap=false,autoGenerateMips=false};
     Need(target.Create()&&target.IsCreated());cam.targetTexture=target;
     cpu=new Texture2D(64,64,TextureFormat.RGBA32,false,true);
     q.phase="capture";
     filter.sharedMesh=a;renderer.enabled=false;
     q.frames.Add(CaptureAuthoredFrame(cam,target,cpu,"empty0",captures));
     renderer.enabled=true;Need(filter.sharedMesh==a&&renderer.sharedMaterial==mat);
     q.frames.Add(CaptureAuthoredFrame(cam,target,cpu,"A",captures));
     filter.sharedMesh=b;Need(filter.sharedMesh==b&&renderer.sharedMaterial==mat&&!b.isReadable);
     q.frames.Add(CaptureAuthoredFrame(cam,target,cpu,"B",captures));
     filter.sharedMesh=a;Need(filter.sharedMesh==a&&renderer.sharedMaterial==mat&&a.isReadable);
     q.frames.Add(CaptureAuthoredFrame(cam,target,cpu,"A2",captures));
     q.bindings_exact=true;
     renderer.enabled=false;
     q.frames.Add(CaptureAuthoredFrame(cam,target,cpu,"empty1",captures));
     Need(filter.sharedMesh==a&&renderer.sharedMaterial==mat&&!renderer.enabled);
     q.restored=true;q.phase="release";
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{
     try{
       if(renderer!=null){renderer.enabled=false;renderer.sharedMaterial=null;}
       if(filter!=null)filter.sharedMesh=null;
       if(cam!=null)cam.targetTexture=null;
       if(target!=null){target.Release();Destroy(target);}
       if(cpu!=null)Destroy(cpu);if(mat!=null)Destroy(mat);
       if(root!=null)Destroy(root);if(cameraObject!=null)Destroy(cameraObject);
       q.targets_released=true;
     }catch(Exception e){if(String.IsNullOrEmpty(q.failure_category))q.failure_category=e.GetType().Name;}
   }
   if(q.frames.Count==5&&q.bindings_exact&&q.restored&&q.targets_released&&String.IsNullOrEmpty(q.failure_category)){
     try{
       var raw=captures.SelectMany(x=>x).ToArray();Need(raw.Length==5*64*64*4);
       var path=Path.Combine(privateRoot,"authored-raster.rgba");Need(!File.Exists(path)&&!File.Exists(path+".tmp"));
       File.WriteAllBytes(path+".tmp",raw);File.Move(path+".tmp",path);
       q.status="OBSERVED_AUTHORED_LOADED_MESH_DRAW_ATTEMPTS";q.phase="complete";
     }catch(Exception e){q.failure_category=e.GetType().Name;}
   }
   return q;
 }
}
