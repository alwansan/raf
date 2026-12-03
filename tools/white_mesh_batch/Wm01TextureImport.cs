using System;
using System.IO;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Original assets remain outside Assets until the guarded private method.
public static class Wm01TextureImport {
 [Serializable] public class Entry {
   public int index,class_id,width,height,depth,mips;
   public long file_id;
   public string path,guid,png_sha,meta_sha;
 }
 [Serializable] public class Config { public int schema; public string run_id; public Entry[] entries; }
 [Serializable] public class Row {
   public int index,width,height,depth,mips,format=-1;
   public bool identity_exact,class_exact,importer_exact,png_bytes_exact,meta_bytes_exact;
 }
 [Serializable] public class Receipt {
   public int schema=1;
   public string run_id,phase="start";
   public bool private_guard,android_target,vulkan_only;
   public Row[] rows=new Row[0];
 }
 static void Need(bool ok) { if(!ok) throw new InvalidOperationException("WM01 import gate"); }
 static string Arg(string k) {
   var args=Environment.GetCommandLineArgs(); int i=Array.IndexOf(args,k);
   return i>=0&&i+1<args.Length?args[i+1]:"";
 }
 static string Digest(string path) {
   using(var sha=SHA256.Create()) using(var f=File.OpenRead(path))
     return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant();
 }
 static bool Safe(string p) {
   if(String.IsNullOrEmpty(p)||!p.StartsWith("Assets/",StringComparison.Ordinal)
      ||p.IndexOf('\\')>=0||!p.EndsWith(".png",StringComparison.OrdinalIgnoreCase)) return false;
   foreach(string s in p.Split('/')) if(s==""||s=="."||s=="..") return false;
   return true;
 }
 public static void Run() {
   const string root="/github/workspace/wm01-unity-private";
   var r=new Receipt();int rc=2;
   try {
     r.run_id=Arg("-gtMipRunId");
     Need(r.run_id!=""&&File.Exists(Path.Combine(root,"editor-output-private"))
        &&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==r.run_id);
     r.private_guard=true;
     var c=JsonUtility.FromJson<Config>(File.ReadAllText(Path.Combine(root,"expected.json")));
     Need(c.schema==1&&c.run_id==r.run_id&&c.entries.Length==288);
     r.android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&
       BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android,BuildTarget.Android);
     Need(r.android_target);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
     PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     var apis=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
     r.vulkan_only=apis.Length==1&&apis[0]==GraphicsDeviceType.Vulkan;
     Need(r.vulkan_only);
     var project=Directory.GetParent(Application.dataPath).FullName;
     r.phase="import";
     AssetDatabase.StartAssetEditing();
     try {
       foreach(var e in c.entries) {
         Need(Safe(e.path));
         string src=Path.Combine(root,"input",e.path), dst=Path.Combine(project,e.path);
         Need(!File.Exists(dst)&&!File.Exists(dst+".meta")&&Digest(src)==e.png_sha&&Digest(src+".meta")==e.meta_sha);
         Directory.CreateDirectory(Path.GetDirectoryName(dst));
         File.Copy(src,dst,false);File.Copy(src+".meta",dst+".meta",false);
       }
     } finally { AssetDatabase.StopAssetEditing(); }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     r.phase="observe";r.rows=new Row[c.entries.Length];
     for(int i=0;i<c.entries.Length;i++) {
       var e=c.entries[i];Need(e.index==i);var row=new Row{index=i};r.rows[i]=row;
       string dst=Path.Combine(project,e.path);
       row.png_bytes_exact=Digest(dst)==e.png_sha;row.meta_bytes_exact=Digest(dst+".meta")==e.meta_sha;
       var t=AssetDatabase.LoadMainAssetAtPath(e.path);
       var importer=AssetImporter.GetAtPath(e.path) as TextureImporter;
       row.importer_exact=importer!=null&&((e.class_id==28&&(int)importer.textureShape==1)
           ||(e.class_id==187&&(int)importer.textureShape==4));
       if(t!=null) {
         string g;long id;
         row.identity_exact=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out g,out id)
            &&g==e.guid&&id==e.file_id&&AssetDatabase.GUIDToAssetPath(g)==e.path;
         if(e.class_id==28&&t is Texture2D x) {
           row.class_exact=true;row.width=x.width;row.height=x.height;row.depth=1;row.mips=x.mipmapCount;row.format=(int)x.format;
         } else if(e.class_id==187&&t is Texture2DArray y) {
           row.class_exact=true;row.width=y.width;row.height=y.height;row.depth=y.depth;row.mips=y.mipmapCount;row.format=(int)y.format;
         }
       }
     }
     r.phase="complete";rc=0;
   } catch(Exception) { rc=2; }
   finally {
     if(r.private_guard) File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));
     EditorApplication.Exit(rc);
   }
 }
}
