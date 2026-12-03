using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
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
 [Serializable] public class FileEntry { public string path,sha,meta_sha; }
 [Serializable] public class MatEntry {
   public int index; public long file_id,shader_file_id; public string path,guid,shader_path,shader_guid;
 }
 [Serializable] public class Slot { public int index,material_index,texture_index; public string name; public float[] uv; }
 [Serializable] public class Binding { public int schema; public string run_id; public FileEntry[] files; public MatEntry[] materials; public Slot[] slots; }
 [Serializable] public class SlotRow {
   public int index; public bool material_exact,unique_slot,uv_exact,null_reference,exact_reference,
     shader_exact,declared,api_exact,api_uv_exact;
 }
 [Serializable] public class Phase { public string name; public SlotRow[] rows; }
 [Serializable] public class BindingReceipt {
   public int schema=1; public string run_id; public bool original_files_unchanged,textures_removed;
   public Phase[] phases=new Phase[0];
 }
 static bool SafeMaterial(string p) {
   if(String.IsNullOrEmpty(p)||!p.StartsWith("Assets/",StringComparison.Ordinal)||p.IndexOf('\\')>=0
      ||!(p.EndsWith(".mat",StringComparison.OrdinalIgnoreCase)||p.EndsWith(".shader",StringComparison.OrdinalIgnoreCase)))return false;
   foreach(var s in p.Split('/'))if(s==""||s=="."||s=="..")return false;
   return true;
 }
 static bool Identity(UnityEngine.Object o,string g,long f) {
   string actual;long id;
   return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out actual,out id)&&actual==g&&id==f;
 }
 static bool UV(Vector2 s,Vector2 o,float[] v) {
   return v!=null&&v.Length==4&&Mathf.Abs(s.x-v[0])<=1e-6f&&Mathf.Abs(s.y-v[1])<=1e-6f
        &&Mathf.Abs(o.x-v[2])<=1e-6f&&Mathf.Abs(o.y-v[3])<=1e-6f;
 }
 static bool FilesExact(Binding b,string project) {
   foreach(var f in b.files) {
     string p=Path.Combine(project,f.path);
     if(!File.Exists(p)||!File.Exists(p+".meta")||Digest(p)!=f.sha||Digest(p+".meta")!=f.meta_sha)return false;
   }
   return true;
 }
 static void AddMaterials(Binding b,string root,string project) {
   AssetDatabase.StartAssetEditing();
   try {
     foreach(var f in b.files) {
       Need(SafeMaterial(f.path));
       string src=Path.Combine(root,"input",f.path),dst=Path.Combine(project,f.path);
       Need(!File.Exists(dst)&&!File.Exists(dst+".meta")&&Digest(src)==f.sha&&Digest(src+".meta")==f.meta_sha);
       Directory.CreateDirectory(Path.GetDirectoryName(dst));
       File.Copy(src,dst,false);File.Copy(src+".meta",dst+".meta",false);
     }
   }finally{AssetDatabase.StopAssetEditing();}
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
 }
 static Phase Observe(string name,Binding b,Config c) {
   var opt=ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport;
   foreach(var path in b.materials.Select(m=>m.path).Distinct())AssetDatabase.ImportAsset(path,opt);
   var mats=new Material[b.materials.Length];
   var saved=new SerializedObject[b.materials.Length];
   foreach(var e in b.materials) {
     Need(e.index>=0&&e.index<mats.Length);
     mats[e.index]=AssetDatabase.LoadAllAssetsAtPath(e.path).OfType<Material>().SingleOrDefault(m=>Identity(m,e.guid,e.file_id));
     if(mats[e.index]!=null)saved[e.index]=new SerializedObject(mats[e.index]);
   }
   var p=new Phase{name=name,rows=new SlotRow[b.slots.Length]};
   foreach(var s in b.slots) {
     var r=new SlotRow{index=s.index};p.rows[s.index]=r;
     var e=b.materials[s.material_index];var m=mats[s.material_index];var t=c.entries[s.texture_index];
     r.material_exact=Identity(m,e.guid,e.file_id);
     if(!r.material_exact)continue;
     var arr=saved[s.material_index].FindProperty("m_SavedProperties.m_TexEnvs");
     if(arr==null||!arr.isArray)continue;
     int matches=0;Texture target=null;
     for(int i=0;i<arr.arraySize;i++) {
       var item=arr.GetArrayElementAtIndex(i);var k=item.FindPropertyRelative("first");
       if(k==null||k.stringValue!=s.name)continue;
       matches++;
       var ptr=item.FindPropertyRelative("second.m_Texture");
       var scale=item.FindPropertyRelative("second.m_Scale");var offset=item.FindPropertyRelative("second.m_Offset");
       if(ptr==null||scale==null||offset==null)continue;
       var o=ptr.objectReferenceValue;target=o as Texture;
       r.null_reference=o==null;
       r.exact_reference=Identity(target,t.guid,t.file_id)&&
          (t.class_id==28?target is Texture2D:target is Texture2DArray);
       r.uv_exact=UV(scale.vector2Value,offset.vector2Value,s.uv);
     }
     r.unique_slot=matches==1;
     r.shader_exact=!String.IsNullOrEmpty(e.shader_path)&&Identity(m.shader,e.shader_guid,e.shader_file_id)
        &&AssetDatabase.GetAssetPath(m.shader)==e.shader_path;
     r.declared=r.shader_exact&&m.HasProperty(s.name)&&m.shader.FindPropertyIndex(s.name)>=0&&
        m.shader.GetPropertyType(m.shader.FindPropertyIndex(s.name))==ShaderPropertyType.Texture;
     if(r.declared&&name=="B"){
       r.api_exact=r.exact_reference&&m.GetTexture(s.name)==target;
       r.api_uv_exact=r.api_exact&&UV(m.GetTextureScale(s.name),m.GetTextureOffset(s.name),s.uv);
     }
   }
   return p;
 }
 static void RemoveTextures(Config c,string project) {
   AssetDatabase.StartAssetEditing();
   try {
     foreach(var e in c.entries) {
       Need(Safe(e.path));
       string path=Path.Combine(project,e.path);
       Need(Digest(path)==e.png_sha&&Digest(path+".meta")==e.meta_sha);
       File.Delete(path);File.Delete(path+".meta");
     }
   } finally {AssetDatabase.StopAssetEditing();}
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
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
   var r=new Receipt();var br=new BindingReceipt();var phases=new List<Phase>();int rc=2;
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
     var b=JsonUtility.FromJson<Binding>(File.ReadAllText(Path.Combine(root,"binding.json")));
     br.run_id=r.run_id;Need(b.schema==1&&b.run_id==r.run_id&&b.slots.Length==583);
     AddMaterials(b,root,project);Need(FilesExact(b,project));
     phases.Add(Observe("A",b,c));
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
     phases.Add(Observe("B",b,c));Need(FilesExact(b,project));
     RemoveTextures(c,project);
     br.textures_removed=c.entries.All(e=>!File.Exists(Path.Combine(project,e.path))&&
        !File.Exists(Path.Combine(project,e.path)+".meta")&&AssetDatabase.LoadMainAssetAtPath(e.path)==null);
     phases.Add(Observe("A2",b,c));
     br.original_files_unchanged=FilesExact(b,project);br.phases=phases.ToArray();
     r.phase="complete";rc=0;
   } catch(Exception) { rc=2; }
   finally {
     if(r.private_guard) {
       br.phases=phases.ToArray();
       File.WriteAllText(Path.Combine(root,"binding-receipt.json"),JsonUtility.ToJson(br,true));
       File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));
     }
     EditorApplication.Exit(rc);
   }
 }
}
