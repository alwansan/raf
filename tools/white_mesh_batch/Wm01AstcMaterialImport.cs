// Real Android-target Unity material import/reimport and bundle binding A/B/A.
// This intentionally keeps the original exported shader redirect fixed.
// No original game rendering claim. All payloads remain in guarded runner.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class Wm01AstcMaterialImport {
 [Serializable] public class FileRow {public string path,sha256;}
 [Serializable] public class AssetRow {public string path,guid,address;public long file_id;}
 [Serializable] public class Slot {public string name,guid;public long file_id;public float[] scale,offset;}
 [Serializable] public class Sampler {public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;}
 [Serializable] public class Native : AssetRow {public int width,height,mips,bytes;public string sha256;public Sampler sampler;}
 [Serializable] public class MaterialRow : AssetRow {public int case_index;public string a_sha256,b_sha256,shader_guid;public long shader_file_id;public string[] keywords;public Slot[] a_slots,b_slots;public Native normal;}
 [Serializable] public class Input {public string run_id;public FileRow[] files;public AssetRow[] textures;public MaterialRow[] materials;}
 [Serializable] public class Arm {public string name;public int materials_exact,slots_exact,shader_exact,keywords_exact,native_exact,texture_identities_exact,runtime_bump_exact,runtime_bump_exposed;public bool tracked_before,tracked_after,bundle_built;public string bundle_sha256;public long bundle_bytes;public string[] shader_names;}
 [Serializable] public class Receipt {public string run_id,input_sha256,unity_version,phase="entry",status="INCONCLUSIVE",failure_category;public bool android_target,private_guard,rollback_bytes_exact;public List<Arm> arms=new List<Arm>();}
 static void Need(bool v){if(!v)throw new InvalidOperationException("WM01 scene import contract");}
 static string Sha(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string Join(string root,string rel){Need(rel!=null&&rel.StartsWith("Assets/",StringComparison.Ordinal)&&!rel.Contains("\\")&&!rel.Split('/').Any(x=>x.Length==0||x=="."||x==".."));string p=Path.GetFullPath(Path.Combine(root,rel));Need(p.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.Ordinal));return p;}
 static bool Identity(UnityEngine.Object o,string guid,long id){
   if(o==null)return id==0&&guid==new string('0',32);
   string g;long n;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out n)&&g==guid&&n==id;
 }
 static bool Same(float x,float y){return BitConverter.ToInt32(BitConverter.GetBytes(x),0)==BitConverter.ToInt32(BitConverter.GetBytes(y),0);}
 static bool Vec(Vector2 v,float[] a){return a!=null&&a.Length==2&&Same(v.x,a[0])&&Same(v.y,a[1]);}
 static string[] Keywords(SerializedObject so) {
   var v=so.FindProperty("m_ValidKeywords");var n=so.FindProperty("m_InvalidKeywords");var old=so.FindProperty("m_ShaderKeywords");
   if(v!=null&&v.isArray){
     var r=new List<string>();foreach(var p in new[]{v,n})if(p!=null&&p.isArray)for(int i=0;i<p.arraySize;i++)r.Add(p.GetArrayElementAtIndex(i).stringValue);
     return r.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   }
   if(old!=null&&old.propertyType==SerializedPropertyType.String)return old.stringValue.Split((char[])null,StringSplitOptions.RemoveEmptyEntries).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   return null;
 }
 static int Slots(Material m,Slot[] slots) {
   var so=new SerializedObject(m);var a=so.FindProperty("m_SavedProperties.m_TexEnvs");
   if(a==null||!a.isArray||a.arraySize!=slots.Length)return 0;
   var expected=slots.ToDictionary(x=>x.name,StringComparer.Ordinal);var seen=new HashSet<string>(StringComparer.Ordinal);int matched=0;
   for(int i=0;i<a.arraySize;i++){
     var el=a.GetArrayElementAtIndex(i);var first=el.FindPropertyRelative("first");var second=el.FindPropertyRelative("second");
     if(first==null||second==null)continue;
     string name=first.stringValue;Slot s;if(!seen.Add(name)||!expected.TryGetValue(name,out s))continue;
     var t=second.FindPropertyRelative("m_Texture");var scale=second.FindPropertyRelative("m_Scale");var offset=second.FindPropertyRelative("m_Offset");
     if(t!=null&&scale!=null&&offset!=null&&Identity(t.objectReferenceValue,s.guid,s.file_id)&&Vec(scale.vector2Value,s.scale)&&Vec(offset.vector2Value,s.offset))matched++;
   }return matched;
 }

 static string Sha(byte[] data){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static bool NativeExact(Texture2D t,Native x){
   var s=x.sampler;
   return t!=null&&Identity(t,x.guid,x.file_id)&&t.isReadable&&t.width==x.width&&t.height==x.height&&t.mipmapCount==x.mips&&t.format==TextureFormat.ASTC_4x4&&t.graphicsFormat==GraphicsFormat.RGBA_ASTC4X4_UNorm&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)&&(int)t.filterMode==s.filter_mode&&t.anisoLevel==s.aniso&&Bits(t.mipMapBias)==s.mip_bias_bits&&(int)t.wrapModeU==s.wrap_u&&(int)t.wrapModeV==s.wrap_v&&(int)t.wrapModeW==s.wrap_w&&t.GetRawTextureData<byte>().Length==x.bytes&&Sha(t.GetRawTextureData<byte>().ToArray())==x.sha256;
 }
 static bool Tracked(Input p,string project,bool b){
   foreach(var x in p.files){var m=p.materials.SingleOrDefault(z=>z.path==x.path);string expected=m==null?x.sha256:b?m.b_sha256:m.a_sha256;string f=Join(project,x.path);if(!File.Exists(f)||Sha(f)!=expected)return false;}return true;
 }
 static void SetArm(Input p,string root,string project,bool b){
   foreach(var m in p.materials){string src=Path.Combine(root,"case"+m.case_index+(b?"-b.mat":"-a.mat"));Need(Sha(src)==(b?m.b_sha256:m.a_sha256));File.Copy(src,Join(project,m.path),true);}
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   foreach(var m in p.materials)AssetDatabase.ImportAsset(m.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
 }
 static void Observe(Input p,string root,string project,Arm r,bool b){
   Need(Tracked(p,project,b));r.tracked_before=true;var names=new List<string>();
   foreach(var x in p.textures){var t=AssetDatabase.LoadAssetAtPath<Texture2D>(x.path);Need(t!=null&&Identity(t,x.guid,x.file_id));r.texture_identities_exact++;}
   foreach(var x in p.materials){
     var m=AssetDatabase.LoadAssetAtPath<Material>(x.path);Need(m!=null&&Identity(m,x.guid,x.file_id));r.materials_exact++;
     var so=new SerializedObject(m);var shader=so.FindProperty("m_Shader");Need(m.shader!=null&&shader!=null&&shader.objectReferenceValue==m.shader&&Identity(m.shader,x.shader_guid,x.shader_file_id));r.shader_exact++;names.Add(m.shader.name);
     var keys=Keywords(so);Need(keys!=null&&keys.SequenceEqual(x.keywords));r.keywords_exact++;
     var slots=b?x.b_slots:x.a_slots;int count=Slots(m,slots);Need(count==slots.Length&&count==9);r.slots_exact+=count;
     var t=AssetDatabase.LoadAssetAtPath<Texture2D>(x.normal.path);Need(NativeExact(t,x.normal));r.native_exact++;
     var bump=slots.Single(v=>v.name=="_BumpMap");
     if(m.HasProperty("_BumpMap")){r.runtime_bump_exposed++;Need(Identity(m.GetTexture("_BumpMap"),bump.guid,bump.file_id));r.runtime_bump_exact++;}
   }
   r.shader_names=names.ToArray();
   var assets=p.materials.Cast<AssetRow>().Concat(p.textures).Concat(p.materials.Select(x=>(AssetRow)x.normal)).ToArray();
   Need(assets.Length==21&&assets.Select(x=>x.address).Distinct().Count()==21);
   string dir=Path.Combine(root,"bundles",r.name);Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
   const string bundle="wm01-materials";
   var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=assets.Select(x=>x.path).ToArray(),addressableNames=assets.Select(x=>x.address).ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
   string file=Path.Combine(dir,bundle);Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{bundle})&&manifest.GetAllDependencies(bundle).Length==0&&File.Exists(file));
   r.bundle_bytes=new FileInfo(file).Length;Need(r.bundle_bytes>0&&r.bundle_bytes<=256L*1024*1024);r.bundle_sha256=Sha(file);r.bundle_built=true;
   Need(Tracked(p,project,b));r.tracked_after=true;
 }
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));string root=Path.GetFullPath(Path.Combine(project,"../wm01-astc-material-private"));
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android};Input p=null;bool copied=false;int rc=2;
   try{
     Need(Application.isBatchMode&&r.android_target&&r.unity_version=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     string input=Path.Combine(root,"input.json");r.input_sha256=Sha(input);p=JsonUtility.FromJson<Input>(File.ReadAllText(input));
     Need(p!=null&&p.run_id==run&&p.materials.Length==4&&p.textures.Length==13&&p.files.Length==42&&p.files.Select(x=>x.path).Distinct().Count()==42);
     for(int k=0;k<4;k++)Need(p.materials[k].case_index==k&&p.materials[k].a_slots.Length==9&&p.materials[k].b_slots.Length==9);
     r.phase="private_copy";
     foreach(var x in p.files){string src=Join(Path.Combine(root,"payload"),x.path),dest=Join(project,x.path);Need(File.Exists(src)&&Sha(src)==x.sha256&&!File.Exists(dest));Directory.CreateDirectory(Path.GetDirectoryName(dest));File.Copy(src,dest,false);}
     copied=true;AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     foreach(var name in new[]{"A","B","A_rollback"}){
       bool b=name=="B";r.phase=name;SetArm(p,root,project,b);var arm=new Arm{name=name};r.arms.Add(arm);Observe(p,root,project,arm,b);
     }
     Need(r.arms.Count==3);r.phase="complete";r.status="OBSERVED";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{
     try{if(copied&&p!=null){SetArm(p,root,project,false);r.rollback_bytes_exact=Tracked(p,project,false);Need(r.rollback_bytes_exact);}}
     catch(Exception e){r.failure_category=e.GetType().Name;r.status="INCONCLUSIVE";rc=2;}
     try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
   }
 }
}
