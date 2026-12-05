// Actual Unity Android-target Editor import of a source-traced reduced scene.
// All original assets are private and copied only after the guarded method starts.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

public static class Wm01SampleSceneImport {
 [Serializable] public class AssetRef {public string path,guid;public long file_id;}
 [Serializable] public class FileRow {public string path,sha256;}
 [Serializable] public class Slot {public string name,guid;public long file_id;public float[] scale,offset;}
 [Serializable] public class MatRow : AssetRef {public int ordinal;public string a_sha256,b_sha256,shader_a_guid;public long shader_a_file_id;public string[] keywords;public Slot[] slots;}
 [Serializable] public class Trs {public float[] position,rotation,scale;}
 [Serializable] public class Packet {public string run_id,scene,scene_guid;public long renderer_id,filter_id;public int layer,case_index,vertex_count,index_count;public Trs[] chain;public double[] world;public AssetRef mesh,candidate;public MatRow[] materials;public AssetRef[] textures;public FileRow[] files;}
 [Serializable] public class Batch {public string run_id;public Packet[] cases;public FileRow[] files;}
 [Serializable] public class Arm {
   public int case_index;
   public string name;public bool scene_loaded,renderer_anchor_exact,filter_anchor_exact,scene_guid_exact,mesh_identity_exact,geometry_counts_exact,active_layer_exact,world_matrix_within_tolerance,tracked_asset_bytes_exact;
   public int hierarchy_depth,local_trs_vectors_exact,ordered_materials_exact,shader_references_exact,saved_keyword_rows_exact,texture_slot_rows_exact,texture_slot_rows_expected,physical_texture_targets_exact;
   public bool[] shader_slot_exact;public bool candidate_shader_error,candidate_shader_supported;
 }
 [Serializable] public class Receipt {public string run_id,unity_version,phase="entry",failure_category,input_sha256;public bool vulkan_only,private_stage_verified,rollback_bytes_exact,complete;public Arm[] arms;public int actual_child_code=2;}
 static void Need(bool v){if(!v)throw new InvalidOperationException("WM01 scene import contract");}
 static string Sha(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string Join(string root,string rel){Need(rel!=null&&rel.StartsWith("Assets/",StringComparison.Ordinal)&&!rel.Contains("\\")&&!rel.Split('/').Any(x=>x.Length==0||x=="."||x==".."));string p=Path.GetFullPath(Path.Combine(root,rel));Need(p.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.Ordinal));return p;}
 static bool Identity(UnityEngine.Object o,string guid,long id){
   if(o==null)return id==0&&guid==new string('0',32);
   string g;long n;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out n)&&g==guid&&n==id;
 }
 static bool Same(float x,float y){return BitConverter.ToInt32(BitConverter.GetBytes(x),0)==BitConverter.ToInt32(BitConverter.GetBytes(y),0);}
 static bool Vec(Vector2 v,float[] a){return a!=null&&a.Length==2&&Same(v.x,a[0])&&Same(v.y,a[1]);}
 static bool Vec(Vector3 v,float[] a){return a!=null&&a.Length==3&&Same(v.x,a[0])&&Same(v.y,a[1])&&Same(v.z,a[2]);}
 static bool Rot(Quaternion v,float[] a){return a!=null&&a.Length==4&&Same(v.x,a[0])&&Same(v.y,a[1])&&Same(v.z,a[2])&&Same(v.w,a[3]);}
 static string[] Keywords(SerializedObject so) {
   var v=so.FindProperty("m_ValidKeywords");var n=so.FindProperty("m_InvalidKeywords");var old=so.FindProperty("m_ShaderKeywords");
   if(v!=null&&v.isArray){
     var r=new List<string>();foreach(var p in new[]{v,n})if(p!=null&&p.isArray)for(int i=0;i<p.arraySize;i++)r.Add(p.GetArrayElementAtIndex(i).stringValue);
     return r.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   }
   if(old!=null&&old.propertyType==SerializedPropertyType.String)return old.stringValue.Split((char[])null,StringSplitOptions.RemoveEmptyEntries).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   return null;
 }
 static int Slots(Material m,MatRow row) {
   var so=new SerializedObject(m);var a=so.FindProperty("m_SavedProperties.m_TexEnvs");
   if(a==null||!a.isArray||a.arraySize!=row.slots.Length)return 0;
   var expected=row.slots.ToDictionary(x=>x.name,StringComparer.Ordinal);var seen=new HashSet<string>(StringComparer.Ordinal);int matched=0;
   for(int i=0;i<a.arraySize;i++){
     var el=a.GetArrayElementAtIndex(i);var first=el.FindPropertyRelative("first");var second=el.FindPropertyRelative("second");
     if(first==null||second==null)continue;
     string name=first.stringValue;Slot s;if(!seen.Add(name)||!expected.TryGetValue(name,out s))continue;
     var t=second.FindPropertyRelative("m_Texture");var scale=second.FindPropertyRelative("m_Scale");var offset=second.FindPropertyRelative("m_Offset");
     if(t!=null&&scale!=null&&offset!=null&&Identity(t.objectReferenceValue,s.guid,s.file_id)&&Vec(scale.vector2Value,s.scale)&&Vec(offset.vector2Value,s.offset))matched++;
   }return matched;
 }
 static bool Tracked(Packet q,string project,bool b){
   foreach(var x in q.files){
     string expected=x.sha256;var m=q.materials.FirstOrDefault(z=>z.path==x.path);if(m!=null)expected=b?m.b_sha256:m.a_sha256;
     string p=Join(project,x.path);if(!File.Exists(p)||Sha(p)!=expected)return false;
   }return true;
 }
 static void SetArm(Packet q,string project,string root,bool b){
   // Only the two previously proven material files are rewritten. Slot 0 is a control.
   foreach(var m in q.materials){
     string src=Path.Combine(root,"case"+q.case_index+"-"+(b?"b":"a")+m.ordinal+".mat");Need(Sha(src)==(b?m.b_sha256:m.a_sha256));
     File.Copy(src,Join(project,m.path),true);
   }
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   foreach(var m in q.materials)AssetDatabase.ImportAsset(m.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
 }
 static void Observe(Packet q,string project,Arm r,bool b){
   var s=EditorSceneManager.OpenScene(q.scene,OpenSceneMode.Single);
   r.scene_loaded=s.IsValid()&&s.isLoaded;Need(r.scene_loaded);
   var rr=s.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
   Need(rr.Length==1);var mr=rr[0];var mf=mr.GetComponent<MeshFilter>();Need(mf!=null&&s.GetRootGameObjects().Length==1);
   var rid=GlobalObjectId.GetGlobalObjectIdSlow(mr);var fid=GlobalObjectId.GetGlobalObjectIdSlow(mf);
   r.renderer_anchor_exact=unchecked((long)rid.targetObjectId)==q.renderer_id;r.filter_anchor_exact=unchecked((long)fid.targetObjectId)==q.filter_id;
   r.scene_guid_exact=rid.assetGUID.ToString()==q.scene_guid&&fid.assetGUID.ToString()==q.scene_guid&&AssetDatabase.AssetPathToGUID(q.scene)==q.scene_guid;
   var mesh=mf.sharedMesh;Need(mesh!=null);
   r.mesh_identity_exact=Identity(mesh,q.mesh.guid,q.mesh.file_id);
   r.geometry_counts_exact=mesh.vertexCount==q.vertex_count&&mesh.subMeshCount==1&&mesh.GetIndexCount(0)==q.index_count;
   r.active_layer_exact=mr.enabled&&mr.gameObject.activeInHierarchy&&mr.gameObject.layer==q.layer;
   Transform t=mr.transform;while(t!=null){int i=r.hierarchy_depth++;Need(i<256);if(i<q.chain.Length){var a=q.chain[i];if(Vec(t.localPosition,a.position))r.local_trs_vectors_exact++;if(Rot(t.localRotation,a.rotation))r.local_trs_vectors_exact++;if(Vec(t.localScale,a.scale))r.local_trs_vectors_exact++;}t=t.parent;}
   var world=mr.localToWorldMatrix;r.world_matrix_within_tolerance=q.world.Length==16;
   for(int i=0;i<16&&r.world_matrix_within_tolerance;i++){double x=world[i/4,i%4],y=q.world[i];r.world_matrix_within_tolerance=!(Double.IsNaN(x)||Double.IsInfinity(x))&&Math.Abs(x-y)<=Math.Max(1e-5,1e-6*Math.Max(Math.Abs(x),Math.Abs(y)));}
   var mats=mr.sharedMaterials;Need(mats.Length==1);r.shader_slot_exact=new bool[1];
   var candidate=AssetDatabase.LoadAssetAtPath<Shader>(q.candidate.path);Need(candidate!=null&&Identity(candidate,q.candidate.guid,q.candidate.file_id)&&candidate.GetPropertyCount()==27&&candidate.name=="Hidden/WM01/IntegratedOriginalRoutes");
   r.candidate_shader_error=ShaderUtil.ShaderHasError(candidate);r.candidate_shader_supported=candidate.isSupported;
   for(int i=0;i<1;i++){
     var m=mats[i];var row=q.materials[i];Need(row.ordinal==i&&m!=null);
     if(Identity(m,row.guid,row.file_id))r.ordered_materials_exact++;
     var expectedGuid=b?q.candidate.guid:row.shader_a_guid;long expectedId=b?q.candidate.file_id:row.shader_a_file_id;
     var so=new SerializedObject(m);var sp=so.FindProperty("m_Shader");
     r.shader_slot_exact[i]=sp!=null&&sp.objectReferenceValue==m.shader&&Identity(m.shader,expectedGuid,expectedId)&&(b?m.shader==candidate:m.shader!=candidate);
     if(r.shader_slot_exact[i])r.shader_references_exact++;
     var keys=Keywords(so);if(keys!=null&&keys.SequenceEqual(row.keywords))r.saved_keyword_rows_exact++;
     r.texture_slot_rows_expected+=row.slots.Length;r.texture_slot_rows_exact+=Slots(m,row);
   }
   foreach(var x in q.textures){
     var assets=AssetDatabase.LoadAllAssetsAtPath(x.path);
     if(assets.Count(v=>v is Texture2D&&Identity(v,x.guid,x.file_id))==1)r.physical_texture_targets_exact++;
   }
   r.tracked_asset_bytes_exact=Tracked(q,project,b);
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
 }
 static bool Admit(Arm a,Packet q){
   return a.scene_loaded&&a.renderer_anchor_exact&&a.filter_anchor_exact&&a.scene_guid_exact&&a.mesh_identity_exact&&a.geometry_counts_exact&&a.active_layer_exact&&a.hierarchy_depth==q.chain.Length&&a.world_matrix_within_tolerance&&a.ordered_materials_exact==1&&a.shader_references_exact==1&&a.saved_keyword_rows_exact==1&&a.texture_slot_rows_expected==q.materials[0].slots.Length&&a.texture_slot_rows_exact==a.texture_slot_rows_expected&&a.physical_texture_targets_exact==q.textures.Length&&a.tracked_asset_bytes_exact&&!a.candidate_shader_error;
 }
 public static void Run(){
   string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));string root=Path.GetFullPath(Path.Combine(project,"../wm01-scene-import-private"));
   string run="";var args=Environment.GetCommandLineArgs();int j=Array.IndexOf(args,"-gtMipRunId");if(j>=0&&j+1<args.Length)run=args[j+1];
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion};var arms=new List<Arm>();Packet q=null;Batch batch=null;bool wrote=false;int exit=2;
   try{
     Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});r.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkan_only);
     string input=Path.Combine(root,"input.json");r.input_sha256=Sha(input);batch=JsonUtility.FromJson<Batch>(File.ReadAllText(input));
     Need(batch!=null&&batch.run_id==run&&batch.cases.Length==4&&batch.files.Length>=20&&batch.files.Length<=128&&batch.files.Select(x=>x.path).Distinct().Count()==batch.files.Length);
     r.phase="stage_exact_export";string payload=Path.Combine(root,"payload");
     foreach(var x in batch.files){string src=Join(payload,x.path),dest=Join(project,x.path);Need(File.Exists(src)&&Sha(src)==x.sha256&&!File.Exists(dest));Directory.CreateDirectory(Path.GetDirectoryName(dest));File.Copy(src,dest,false);}
     wrote=true;q=batch.cases[0];q.files=batch.files;Need(Tracked(q,project,false));r.private_stage_verified=true;AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     for(int k=0;k<4;k++){
       q=batch.cases[k];q.files=batch.files;
       Need(q.run_id==run&&q.case_index==k&&q.chain.Length>=1&&q.chain.Length<=256&&q.materials.Length==1&&q.textures.Length>=1&&q.textures.Length<=8&&q.vertex_count>0&&q.index_count>0);
       Need(Tracked(q,project,false));
       for(int i=0;i<3;i++){
         bool b=i==1;string name=i==0?"A":b?"B":"A_rollback";var arm=new Arm{name=name,case_index=k};arms.Add(arm);r.phase=name;
         if(i>0)SetArm(q,project,root,b);
         Observe(q,project,arm,b);
         Need(Admit(arm,q));
       }
       Need(Tracked(q,project,false));
     }
     Need(arms.Count==12);r.complete=true;exit=0;r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   finally{
     try{if(wrote&&q!=null){EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);SetArm(q,project,root,false);r.rollback_bytes_exact=Tracked(q,project,false);Need(r.rollback_bytes_exact);}}
     catch(Exception e){r.failure_category=e.GetType().Name;exit=2;r.complete=false;}
     r.arms=arms.ToArray();r.actual_child_code=exit;File.WriteAllText(Path.Combine(root,"import.json"),JsonUtility.ToJson(r));EditorApplication.Exit(exit);
   }
 }
}
