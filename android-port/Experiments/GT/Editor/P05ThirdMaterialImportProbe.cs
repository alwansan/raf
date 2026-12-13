// Read-only imported original Material identity and saved property witness.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
 public static class P05ThirdMaterialImportProbe {
  [Serializable] sealed class FileSpec { public string path,sha256; }
  [Serializable] sealed class Scalar { public string name,bits; }
  [Serializable] sealed class IntValue { public string name; public int value; }
  [Serializable] sealed class Rgba { public string name; public float[] rgba; }
  [Serializable] sealed class Tex { public string name,guid; public long fileId; public float[] uv; }
  [Serializable] sealed class Mat { public string path,guid; public long fileId; public Scalar[] floats; public IntValue[] ints; public Rgba[] colors; public Tex[] textures; }
  [Serializable] sealed class Request { public string shaderPath,shaderGuid; public long shaderFileId; public Mat[] materials; public FileSpec[] files; }
  [Serializable] sealed class MaterialResult {
   public int ordinal,identityMatches,shaderMatches,floats,ints,colors,uv,boundTextures,nullTextures;
   public bool loaded,savedPropertyPopulationMatches,exception;
  }
  [Serializable] sealed class Receipt {
   public string unityVersion,requestSha256;
   public bool androidVulkanOnly,complete,shaderSupportedByEditor;
   public int preImportFilesMatched,shaderGuidMatches,shaderErrors;
   public List<MaterialResult> materials=new List<MaterialResult>();
  }
  static void Need(bool x){if(!x)throw new InvalidOperationException("P05MaterialImportGuard");}
  static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
  static bool Identity(UnityEngine.Object o,string guid,long fid){
   string g;long id;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out id)&&String.Equals(g,guid,StringComparison.OrdinalIgnoreCase)&&id==fid;
  }
  static bool Close(float a,float b,double rel,double abs){
   return !Single.IsNaN(a)&&!Single.IsInfinity(a)&&!Single.IsNaN(b)&&!Single.IsInfinity(b)&&Math.Abs((double)a-b)<=Math.Max(abs,rel*Math.Max(Math.Abs((double)a),Math.Abs((double)b)));
  }
  static Dictionary<string,SerializedProperty> Saved(SerializedObject obj,string field){
   var list=obj.FindProperty("m_SavedProperties."+field);Need(list!=null&&list.isArray);
   var map=new Dictionary<string,SerializedProperty>(StringComparer.Ordinal);
   for(int i=0;i<list.arraySize;i++){
    var p=list.GetArrayElementAtIndex(i);var key=p.FindPropertyRelative("first");var value=p.FindPropertyRelative("second");
    Need(key!=null&&value!=null&&key.propertyType==SerializedPropertyType.String&&!String.IsNullOrEmpty(key.stringValue)&&!map.ContainsKey(key.stringValue));map.Add(key.stringValue,value);
   }
   return map;
  }
  public static void Run(){
   string root=Directory.GetParent(Application.dataPath).FullName,output=Path.Combine(root,"ProbeResults");
   Directory.CreateDirectory(output);var r=new Receipt{unityVersion=Application.unityVersion};int rc=1;
   try{
    Need(r.unityVersion=="2021.3.45f2");
    byte[] raw=File.ReadAllBytes(Path.Combine(root,"GTMaterialRequests.json"));Need(raw.Length>0&&raw.Length<=1024*1024);
    r.requestSha256=Hash(raw);
    var req=JsonUtility.FromJson<Request>(System.Text.Encoding.UTF8.GetString(raw));Need(req!=null&&req.materials!=null&&req.materials.Length==1&&req.files!=null&&req.files.Length>=6&&req.files.Length<=512);
    foreach(var file in req.files){Need(file.path.StartsWith("Assets/")&&!file.path.Split('/').Contains(".."));if(Hash(File.ReadAllBytes(Path.Combine(root,file.path)))==file.sha256)r.preImportFilesMatched++;}
    // Unity has already scanned the staged project when this callback begins.
    // Hashing here records the observed on-disk state before explicit reimport.
    Need(r.preImportFilesMatched==req.files.Length);
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
    r.androidVulkanOnly=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.androidVulkanOnly);
    AssetDatabase.ImportAsset(req.shaderPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
    var sh=AssetDatabase.LoadAssetAtPath<Shader>(req.shaderPath);
    r.shaderGuidMatches=Identity(sh,req.shaderGuid,req.shaderFileId)?1:0;
    if(sh!=null){r.shaderErrors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");r.shaderSupportedByEditor=sh.isSupported;}
    else r.shaderErrors=1;
    for(int i=0;i<req.materials.Length;i++){
     var m=req.materials[i];var row=new MaterialResult{ordinal=i};r.materials.Add(row);
     try{
      Need(m.floats!=null&&m.ints!=null&&m.colors!=null&&m.textures!=null&&m.floats.Length<=4096&&m.ints.Length<=4096&&m.colors.Length<=4096&&m.textures.Length<=4096);
      AssetDatabase.ImportAsset(m.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
      var mat=AssetDatabase.LoadAllAssetsAtPath(m.path).OfType<Material>().SingleOrDefault(x=>Identity(x,m.guid,m.fileId));
      row.loaded=mat!=null;if(!row.loaded)continue;
      row.identityMatches=Identity(mat,m.guid,m.fileId)?1:0;
      row.shaderMatches=mat.shader==sh&&Identity(mat.shader,req.shaderGuid,req.shaderFileId)?1:0;
      var so=new SerializedObject(mat);so.Update();
      var fs=Saved(so,"m_Floats");var cs=Saved(so,"m_Colors");var ts=Saved(so,"m_TexEnvs");
      var iv=so.FindProperty("m_SavedProperties.m_Ints");
      var ivs=iv==null?new Dictionary<string,SerializedProperty>(StringComparer.Ordinal):Saved(so,"m_Ints");
      row.savedPropertyPopulationMatches=fs.Count==m.floats.Length&&cs.Count==m.colors.Length&&ts.Count==m.textures.Length&&ivs.Count==m.ints.Length;
      foreach(var x in m.ints){SerializedProperty p;if(ivs.TryGetValue(x.name,out p)&&p.propertyType==SerializedPropertyType.Integer&&p.intValue==x.value)row.ints++;}
      foreach(var x in m.floats){SerializedProperty p;if(fs.TryGetValue(x.name,out p)&&p.propertyType==SerializedPropertyType.Float&&BitConverter.ToUInt32(BitConverter.GetBytes(p.floatValue),0).ToString("x8")==x.bits)row.floats++;}
      foreach(var x in m.colors){SerializedProperty p;if(cs.TryGetValue(x.name,out p)&&p.propertyType==SerializedPropertyType.Color&&x.rgba.Length==4){Color c=p.colorValue;if(Close(c.r,x.rgba[0],2e-6,2e-5)&&Close(c.g,x.rgba[1],2e-6,2e-5)&&Close(c.b,x.rgba[2],2e-6,2e-5)&&Close(c.a,x.rgba[3],2e-6,2e-5))row.colors++;}}
      foreach(var x in m.textures){SerializedProperty p;if(!ts.TryGetValue(x.name,out p))continue;
       var t=p.FindPropertyRelative("m_Texture");var s=p.FindPropertyRelative("m_Scale");var o=p.FindPropertyRelative("m_Offset");
       if(t!=null&&t.propertyType==SerializedPropertyType.ObjectReference){
        var v=t.objectReferenceValue;
        if(x.fileId==0&&v==null&&t.objectReferenceInstanceIDValue==0)row.nullTextures++;
        if(x.fileId!=0&&v is Texture&&Identity(v,x.guid,x.fileId))row.boundTextures++;
       }
       if(s!=null&&o!=null&&x.uv.Length==4){Vector2 scale=s.vector2Value,offset=o.vector2Value;if(Close(scale.x,x.uv[0],1e-6,1e-6)&&Close(scale.y,x.uv[1],1e-6,1e-6)&&Close(offset.x,x.uv[2],1e-6,1e-6)&&Close(offset.y,x.uv[3],1e-6,1e-6))row.uv++;}
      }
     }catch(Exception){row.exception=true;}
    }
    r.complete=true;rc=0;
   }catch(Exception){}finally{
    File.WriteAllText(Path.Combine(output,"gt-material-import.json"),JsonUtility.ToJson(r,true));
    Debug.Log("GT_P05_THIRD_MATERIAL_IMPORT_EDITOR complete="+r.complete+" materials="+r.materials.Count+" shaderErrors="+r.shaderErrors);
    EditorApplication.Exit(rc);
   }
  }
 }
}
