// Private guarded source material import; no original data in the repository.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
public static partial class SelectedArrayUnity {
 [Serializable] public class SharedAsset {
   public string path,blob,meta_blob,guid,sha256,meta_sha256;public long file_id;public bool reuse;
 }
 [Serializable] public class SharedNumber {public string name,kind;public float[] value;public int[] source_bits;}
 [Serializable] public class NumericRow {
   public int material_index,number_index;public string property_type,serialized_state;
   public int shader_flags;public int[] range_bits=new int[0];
   public int[] json_bits,legacy_bits,typed_bits,default_bits,serialized_bits;
 }
 [Serializable] public class ColorGpu {
   public bool schema_exact,saved_exact,all_pixels_equal,source_getter_unchanged;
   public int[] saved_bits,getter_bits,pixel_bits,constant_bits,control_a,control_b;
 }
 [Serializable] public class ColorPath {
   public ColorGpu gpu;
   public int[] original_vector,clone_color_vector,fresh_color_vector,vector_color,vector_vector,color32_prediction;
   public string clone_color_saved_state,fresh_color_saved_state,vector_saved_state;
   public int[] clone_color_saved_bits,fresh_color_saved_bits,vector_saved_bits;
 }
 [Serializable] public class SetterRow {
   // Unity inline serializable classes do not reliably encode null. Explicit cardinality.
   public List<ColorPath> color_paths=new List<ColorPath>();
   public int material_index,number_index;
   public bool original_unchanged;
   public int[] clone_initial,clone_after_set,fresh_after_set,original_after,clone_after_restore,
     clamp_bits=new int[0],linear_bits=new int[0],gamma_bits=new int[0];
 }
 [Serializable] public class SharedMaterial {
   public string path,guid,before_blob,before_sha,after_blob,after_sha,meta_blob,meta_sha,array_property;
   public long file_id;public bool instancing,selected;public int graph_count;public DrawSlot[] slots;public SharedNumber[] numbers;
 }
 [Serializable] public class SharedConfig {public string run_id,shader_sha,array_guid,gpu_shader_sha,route_tap_sha;public string[] gpu_names;public SharedRouteEntry[] route_tap_table;public SharedMaterial[] materials;public SharedAsset[] assets;}
 [Serializable] public class KeywordStep {
   public string operation;public int pass;
   public int before_count,after_count,added,removed;
 }
 [Serializable] public class KeywordRead {
   public int material_index;
   public bool second_pass_slots_exact,second_pass_keywords_exact;
   public List<KeywordStep> steps=new List<KeywordStep>();
 }
 [Serializable] public class SharedImage {
   public string sha;public int visible,nonfinite,white_rgb,magenta_rgb,black_rgb,other_rgb;
   public bool constant_visible_rgb;
 }
 [Serializable] public class SharedColorDraw {
   public int number_index;
   public bool clone_saved_a_exact,clone_saved_b_exact,clone_restored_exact,keywords_stable;
   public SharedImage[] a,b,restored;
 }
 [Serializable] public class SharedRouteEntry {public int mask,sites;public bool declaration;}
 [Serializable] public class SharedRouteBucket {public int mask,sites,pixels,hits;}
 [Serializable] public class SharedRouteView {
   public int red_tag_pixels,green_tag_pixels,common_tag_pixels,hit_pixels,endpoint_matches;
   public List<SharedRouteBucket> routes=new List<SharedRouteBucket>();
 }
 [Serializable] public class SharedAlphaView {
   public int native_hit_pixels,zero_witness_pixels,one_witness_pixels,positive_pixels,
     natural_valid_pixels,natural_changed_pixels,natural_rgb_changed_pixels,natural_all_changed_pixels,
     opaque_valid_pixels,opaque_rgb_changed_pixels,encoded_alpha_valid_pixels,encoded_alpha_changed_pixels;
 }
 [Serializable] public class SharedAlphaCausal {
   public bool native_exact,restored_exact,keywords_stable;
   public SharedImage[] restored;
   public SharedAlphaView[] views;
 }
 [Serializable] public class SharedRouteTap {
   public List<SharedAlphaCausal> alpha_causal=new List<SharedAlphaCausal>();
   public bool saved_exact,slots_exact,red_exact,green_exact,restored_exact,keywords_stable;
   public SharedImage[] normal;
   public SharedRouteView[] views;
 }
 [Serializable] public class SharedArrayDraw {
   public bool red_exact,green_exact,restored_exact,keywords_stable;
   public SharedImage[] red,green,restored;
 }
 [Serializable] public class SharedMaterialDraw {
   public int material_index;
   public bool selected_source_pair,clone_shader_exact,clone_saved_exact,clone_slots_exact,clone_keywords_initial_exact,clone_keywords_after_baseline_exact;
   public SharedImage[] baseline,repeat,direct;
   public List<SharedArrayDraw> array_controls=new List<SharedArrayDraw>();
   public List<SharedRouteTap> route_taps=new List<SharedRouteTap>();
   public List<SharedColorDraw> colors=new List<SharedColorDraw>();
 }
 [Serializable] public class SharedPhase {
   public string name;public int materials,material_ids,shader_ids,instancing_matches,array_pointer_expected,yaml_exact,meta_exact,
     serialized_slots_and_uv,texture2d_runtime_exact,declared_numbers,runtime_numbers_exact,keywords_stable;
   public List<NumericRow> numbers=new List<NumericRow>();
   public List<SetterRow> setter_rows=new List<SetterRow>();
   public List<SharedMaterialDraw> material_draws=new List<SharedMaterialDraw>();
   public List<KeywordRead> keyword_reads=new List<KeywordRead>();
 }
 [Serializable] public class SharedReceipt {
   public string run_id,phase="initial",failure_category="",checkpoint="initial";public int texture_identities,texture_files_exact,texture_metas_exact,attempted_setters,completed_setters;
   public bool native_array_identity,native_array_bytes_exact,native_array_sampler_exact;
   public int identity_checks;
   public string identity_checkpoint="";
   public bool identity_observed,identity_yaml_exact,identity_meta_exact,identity_keywords_exact,
     identity_material_exact,identity_shader_exact,identity_instancing_exact,identity_dirty_unchanged;

   public bool scene_rebound,default_material_created_after_calibration;
   public int default_liveness_checks;
   public bool getter_material_alive,getter_defaults_alive,getter_shader_same;
   public bool array_control_payloads_verified;
   public SharedImage[] draw_clear,draw_geometry_control;
   public List<SharedPhase> phases=new List<SharedPhase>();
 }
 static byte[] SharedRead(string priv,string blob,string sha){
   var data=File.ReadAllBytes(Path.Combine(priv,blob));Need(Sha(data)==sha);return data;
 }
 static void SharedImport(string path){AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);}
 static string SharedKeys(Material m){return String.Join(" ",m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal));}
 static int SharedBits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 static int[] SharedBits4(Vector4 v){return new[]{SharedBits(v.x),SharedBits(v.y),SharedBits(v.z),SharedBits(v.w)};}
 static int[] SharedBitsColor(Color v){return new[]{SharedBits(v.r),SharedBits(v.g),SharedBits(v.b),SharedBits(v.a)};}
 static int[] SharedTypedBits(Material m,SharedNumber n,string typ){
   if(n.kind=="float"&&(typ=="Float"||typ=="Range"))return new[]{SharedBits(m.GetFloat(n.name))};
   if(n.kind=="color"&&typ=="Vector")return SharedBits4(m.GetVector(n.name));
   if(n.kind=="color"&&typ=="Color")return SharedBitsColor(m.GetColor(n.name));
   return new int[0];
 }
 static void SharedSerializedBits(SerializedObject so,SharedNumber n,NumericRow r){
   r.serialized_bits=new int[0];r.serialized_state="missing";
   var a=so.FindProperty(n.kind=="float"?"m_SavedProperties.m_Floats":"m_SavedProperties.m_Colors");
   if(a==null||!a.isArray)return;
   int found=0;
   for(int i=0;i<a.arraySize;i++){
     var entry=a.GetArrayElementAtIndex(i);var key=entry.FindPropertyRelative("first");
     if(key==null||key.stringValue!=n.name)continue;
     found++;
     var v=entry.FindPropertyRelative("second");
     if(v==null){r.serialized_state="unsupported";continue;}
     if(n.kind=="float"&&v.propertyType==SerializedPropertyType.Float)r.serialized_bits=new[]{SharedBits(v.floatValue)};
     else if(n.kind=="color"&&v.propertyType==SerializedPropertyType.Color)r.serialized_bits=SharedBitsColor(v.colorValue);
     else if(n.kind=="color"&&v.propertyType==SerializedPropertyType.Vector4)r.serialized_bits=SharedBits4(v.vector4Value);
     else {r.serialized_state="unsupported";continue;}
     r.serialized_state="exact_entry";
   }
   if(found>1){r.serialized_state="duplicate";r.serialized_bits=new int[0];}
 }
 static NumericRow SharedObserveNumber(Material mat,Material defaults,SerializedObject so,SharedNumber num,int mi,int ni,SharedReceipt er=null){
   if(er!=null)er.checkpoint="numeric_input";
   var row=new NumericRow{material_index=mi,number_index=ni,json_bits=num.value.Select(SharedBits).ToArray(),
      property_type="undeclared",legacy_bits=new int[0],typed_bits=new int[0],default_bits=new int[0]};
   Need(num.source_bits.Length==(num.kind=="float"?1:4)&&row.json_bits.Length==num.source_bits.Length);
   if(er!=null)er.checkpoint="numeric_serialized";
   SharedSerializedBits(so,num,row);
   if(mat.HasProperty(num.name)){
     if(er!=null)er.checkpoint="numeric_property_index";
     int i=mat.shader.FindPropertyIndex(num.name);Need(i>=0);
     row.property_type=mat.shader.GetPropertyType(i).ToString();
     if(er!=null)er.checkpoint="numeric_flags";
     row.shader_flags=(int)mat.shader.GetPropertyFlags(i);
     if(er!=null)er.checkpoint="numeric_range";
     if(row.property_type=="Range"){var range=mat.shader.GetPropertyRangeLimits(i);row.range_bits=new[]{SharedBits(range.x),SharedBits(range.y)};}
     if(er!=null){
       er.checkpoint="numeric_getter_liveness";er.default_liveness_checks++;
       er.getter_material_alive=mat!=null;er.getter_defaults_alive=defaults!=null;
       er.getter_shader_same=mat!=null&&defaults!=null&&mat.shader==defaults.shader;
     }
     Need(mat!=null&&defaults!=null&&mat.shader==defaults.shader);
     if(er!=null)er.checkpoint="numeric_legacy_getter";
     row.legacy_bits=num.kind=="float"?new[]{SharedBits(mat.GetFloat(num.name))}:SharedBitsColor(mat.GetColor(num.name));
     if(er!=null)er.checkpoint="numeric_typed_getter";
     row.typed_bits=SharedTypedBits(mat,num,row.property_type);
     if(er!=null)er.checkpoint="numeric_default_getter";
     row.default_bits=SharedTypedBits(defaults,num,row.property_type);
   }
   return row;
 }
 static float SharedFloat(int bits){return BitConverter.ToSingle(BitConverter.GetBytes(bits),0);}
 static void SharedSetTyped(Material m,SharedNumber n,string typ,int[] bits){
   var v=bits.Select(SharedFloat).ToArray();
   if(typ=="Float"||typ=="Range")m.SetFloat(n.name,v[0]);
   else if(typ=="Vector")m.SetVector(n.name,new Vector4(v[0],v[1],v[2],v[3]));
   else if(typ=="Color")m.SetColor(n.name,new Color(v[0],v[1],v[2],v[3]));
   else Need(false);
 }
 // Guard the actual imported asset; check every component without short circuit.
 static void SharedIdentityGuard(SharedReceipt er,Material mat,Shader shader,SharedMaterial m,string dst,string expected,string keywords,bool dirty,string checkpoint,bool keywordObservationOnly=false){
   er.checkpoint=checkpoint;er.identity_checkpoint=checkpoint;er.identity_checks++;
   er.identity_yaml_exact=File.Exists(dst)&&Sha(File.ReadAllBytes(dst))==expected;
   er.identity_meta_exact=File.Exists(dst+".meta")&&Sha(File.ReadAllBytes(dst+".meta"))==m.meta_sha;
   er.identity_keywords_exact=SharedKeys(mat)==keywords;
   er.identity_material_exact=ObjectId(mat,m.guid,m.file_id);
   er.identity_shader_exact=mat.shader==shader;
   er.identity_instancing_exact=mat.enableInstancing==m.instancing;
   er.identity_dirty_unchanged=EditorUtility.IsDirty(mat)==dirty;
   er.identity_observed=true;
   // Dirty status is a diagnostic, not evidence of a changed serialized asset.
   Need(er.identity_yaml_exact&&er.identity_meta_exact&&(keywordObservationOnly||er.identity_keywords_exact)&&er.identity_material_exact&&
     er.identity_shader_exact&&er.identity_instancing_exact);
 }
 // The first slot-read pass is explicitly observational: preserve and count
 // any keyword transition, not an accepted identity repair. All other
 // identity checks still apply. The second pass must be idempotent.
 static void SharedKeywordStep(KeywordRead record,int pass,string operation,ref string previous,Material mat,
     SharedReceipt er,Shader shader,SharedMaterial m,string dst,string expected,bool dirty){
   string current=SharedKeys(mat);
   var a=new HashSet<string>(previous.Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries),StringComparer.Ordinal);
   var b=new HashSet<string>(current.Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries),StringComparer.Ordinal);
   record.steps.Add(new KeywordStep{operation=operation,pass=pass,before_count=a.Count,after_count=b.Count,
     added=b.Except(a).Count(),removed=a.Except(b).Count()});
   SharedIdentityGuard(er,mat,shader,m,dst,expected,previous,dirty,operation,pass==1);
   // A separate identity-guard query may itself trigger lazy reconciliation.
   // Require its result agrees with the just-sampled state.
   Need(er.identity_keywords_exact==(previous==current));
   previous=current;
 }
 static bool[] SharedReadSlots(KeywordRead record,int pass,ref string previous,Material mat,SharedReceipt er,
     Shader shader,SharedMaterial m,string dst,string expected,bool dirty,bool corrected,SharedPhase pr){
   var outcomes=new List<bool>();
   SharedKeywordStep(record,pass,"keyword_repeat_query",ref previous,mat,er,shader,m,dst,expected,dirty);
   foreach(var slot in m.slots){
     bool isArray=slot.cls==187;bool positive=slot.file_id!=0&&(!isArray||corrected);
     bool serialized=SerializedSlot(mat,slot,positive,out bool uv);
     SharedKeywordStep(record,pass,"keyword_serialized_slot",ref previous,mat,er,shader,m,dst,expected,dirty);
     bool declared=mat.HasProperty(slot.name);
     SharedKeywordStep(record,pass,"keyword_has_property",ref previous,mat,er,shader,m,dst,expected,dirty);
     Texture tex=declared?mat.GetTexture(slot.name):null;
     SharedKeywordStep(record,pass,"keyword_get_texture",ref previous,mat,er,shader,m,dst,expected,dirty);
     bool runtime=declared&&ObjectId(tex,slot.guid,slot.file_id);
     SharedKeywordStep(record,pass,"keyword_texture_identity",ref previous,mat,er,shader,m,dst,expected,dirty);
     outcomes.AddRange(new[]{serialized,uv,declared,runtime});
     if(pass==1){
       if(serialized&&uv)pr.serialized_slots_and_uv++;
       if(isArray&&declared&&serialized&&runtime==corrected)pr.array_pointer_expected++;
       if(slot.cls==28&&runtime&&serialized)pr.texture2d_runtime_exact++;
     }
   }
   return outcomes.ToArray();
 }
 static int[] SharedGpuRead(Material material,int pass,ref bool uniform){
   var old=RenderTexture.active;bool srgb=GL.sRGBWrite;
   var rt=new RenderTexture(2,2,0,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
   var read=new Texture2D(2,2,TextureFormat.RGBAFloat,false,true);
   try{
     Need(rt.Create()&&!rt.sRGB);GL.sRGBWrite=false;
     Graphics.Blit(Texture2D.blackTexture,rt,material,pass);
     RenderTexture.active=rt;read.ReadPixels(new Rect(0,0,2,2),0,0,false);
     var data=read.GetRawTextureData<float>();Need(data.Length==16);
     var bits=new int[4];for(int i=0;i<4;i++)bits[i]=SharedBits(data[i]);
     for(int i=4;i<16;i++)uniform &= SharedBits(data[i])==bits[i%4];
     return bits;
   }finally{RenderTexture.active=old;GL.sRGBWrite=srgb;rt.Release();
     UnityEngine.Object.DestroyImmediate(rt);UnityEngine.Object.DestroyImmediate(read);}
 }
 static ColorGpu SharedColorGpu(Material original,SharedNumber num,NumericRow row,Shader witness,string[] names){
   var q=new ColorGpu{all_pixels_equal=true};Material probe=null;
   try{
     int pass=Array.IndexOf(names,num.name)+1;Need(pass>0&&witness.passCount==names.Length+1);
     var source=original.shader;
     q.schema_exact=source.GetPropertyCount()==witness.GetPropertyCount();
     for(int i=0;i<source.GetPropertyCount();i++){
       string name=source.GetPropertyName(i);int j=witness.FindPropertyIndex(name);
       q.schema_exact &= j>=0&&source.GetPropertyType(i)==witness.GetPropertyType(j)&&source.GetPropertyFlags(i)==witness.GetPropertyFlags(j);
     }
     Need(q.schema_exact);
     probe=new Material(original);probe.shader=witness;
     var saved=new NumericRow();SharedSerializedBits(new SerializedObject(probe),num,saved);
     q.saved_bits=saved.serialized_bits;q.saved_exact=saved.serialized_state=="exact_entry"&&q.saved_bits.SequenceEqual(num.source_bits);
     q.getter_bits=SharedBitsColor(probe.GetColor(num.name));
     q.source_getter_unchanged=q.getter_bits.SequenceEqual(row.typed_bits);
     Need(q.saved_exact&&q.source_getter_unchanged);
     q.constant_bits=SharedGpuRead(probe,0,ref q.all_pixels_equal);
     q.pixel_bits=SharedGpuRead(probe,pass,ref q.all_pixels_equal);
     probe.SetColor(num.name,new Color(0,1,0,1));q.control_a=SharedGpuRead(probe,pass,ref q.all_pixels_equal);
     probe.SetColor(num.name,new Color(1,0,1,0));q.control_b=SharedGpuRead(probe,pass,ref q.all_pixels_equal);
     Need(ShaderErrors(witness)==0);
     return q;
   }finally{if(probe!=null)UnityEngine.Object.DestroyImmediate(probe);}
 }
 static SetterRow SharedSetterProbe(Material mat,Material defaults,SharedNumber num,NumericRow row,SharedReceipt er,Action<string> guard,Shader gpuShader,string[] gpuNames){
   er.attempted_setters++;er.checkpoint="setter_clone_create";
   var p=new SetterRow{material_index=row.material_index,number_index=row.number_index};
   Material clone=null,fresh=null;
   try{
     clone=new Material(mat);guard("identity_after_clone_create");
     er.checkpoint="setter_fresh_create";fresh=new Material(mat.shader);guard("identity_after_fresh_create");
     er.checkpoint="setter_clone_initial";
     p.clone_initial=SharedTypedBits(clone,num,row.property_type);
     er.checkpoint="setter_clone_write";
     SharedSetTyped(clone,num,row.property_type,num.source_bits);guard("identity_after_clone_write");
     er.checkpoint="setter_clone_read";
     p.clone_after_set=SharedTypedBits(clone,num,row.property_type);
     er.checkpoint="setter_fresh_write";
     SharedSetTyped(fresh,num,row.property_type,num.source_bits);guard("identity_after_fresh_write");
     er.checkpoint="setter_fresh_read";
     p.fresh_after_set=SharedTypedBits(fresh,num,row.property_type);
     if(row.property_type=="Color"){
       er.checkpoint="color_path_getters";
       var q=new ColorPath();
       q.original_vector=SharedBits4(mat.GetVector(num.name));
       q.clone_color_vector=SharedBits4(clone.GetVector(num.name));
       q.fresh_color_vector=SharedBits4(fresh.GetVector(num.name));
       var cloneSaved=new NumericRow();SharedSerializedBits(new SerializedObject(clone),num,cloneSaved);
       var freshSaved=new NumericRow();SharedSerializedBits(new SerializedObject(fresh),num,freshSaved);
       q.clone_color_saved_state=cloneSaved.serialized_state;q.clone_color_saved_bits=cloneSaved.serialized_bits;
       q.fresh_color_saved_state=freshSaved.serialized_state;q.fresh_color_saved_bits=freshSaved.serialized_bits;
       guard("identity_after_color_path_getters");
       er.checkpoint="color_path_vector_set";
       // The fresh Material is disposable; do not change the imported asset.
       var v=num.source_bits.Select(SharedFloat).ToArray();
       fresh.SetVector(num.name,new Vector4(v[0],v[1],v[2],v[3]));
       q.vector_color=SharedBitsColor(fresh.GetColor(num.name));
       q.vector_vector=SharedBits4(fresh.GetVector(num.name));
       var vectorSaved=new NumericRow();SharedSerializedBits(new SerializedObject(fresh),num,vectorSaved);
       q.vector_saved_state=vectorSaved.serialized_state;q.vector_saved_bits=vectorSaved.serialized_bits;
       q.color32_prediction=SharedBitsColor((Color)(Color32)new Color(v[0],v[1],v[2],v[3]));
       guard("identity_after_color_path_vector");
       er.checkpoint="color_gpu_witness";q.gpu=SharedColorGpu(mat,num,row,gpuShader,gpuNames);
       guard("identity_after_color_gpu");p.color_paths.Add(q);
     }
     er.checkpoint="setter_clone_restore";
     SharedSetTyped(clone,num,row.property_type,p.clone_initial);guard("identity_after_clone_restore");
     er.checkpoint="setter_clone_restore_read";
     p.clone_after_restore=SharedTypedBits(clone,num,row.property_type);
     er.checkpoint="setter_original_read";
     p.original_after=SharedTypedBits(mat,num,row.property_type);
     er.checkpoint="setter_original_observe";
     var original=SharedObserveNumber(mat,defaults,new SerializedObject(mat),num,row.material_index,row.number_index);
     er.checkpoint="setter_original_compare";
     p.original_unchanged=JsonUtility.ToJson(original)==JsonUtility.ToJson(row);
     er.checkpoint="setter_range_prediction";
     if(row.property_type=="Range"){
       p.clamp_bits=new[]{SharedBits(Mathf.Clamp(SharedFloat(num.source_bits[0]),SharedFloat(row.range_bits[0]),SharedFloat(row.range_bits[1])))};
     }
     er.checkpoint="setter_color_prediction";
     if(row.property_type=="Color"){
       var v=num.source_bits.Select(SharedFloat).ToArray();var color=new Color(v[0],v[1],v[2],v[3]);
       p.linear_bits=SharedBitsColor(color.linear);p.gamma_bits=SharedBitsColor(color.gamma);
     }
     guard("identity_after_original_observe");er.completed_setters++;return p;
   }finally{if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);if(fresh!=null)UnityEngine.Object.DestroyImmediate(fresh);}
 }
 // Same source Mesh on all diagnostic materials; only the selected
 // source pair is an authenticated original Mesh/Material association.
 sealed class SharedDrawContext : IDisposable {
   readonly GameObject go,cameraGO,lightGO;
   readonly Camera cam;readonly MeshRenderer rend;
   readonly Mesh mesh;readonly RenderTexture rt;readonly Texture2D read;
   readonly int oldPixelLights;readonly bool oldFog;readonly LightmapData[] oldMaps;readonly LightmapsMode oldMode;
   readonly Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,.7f,-1),new Vector3(0,2,1)};
   readonly float radius;
   byte[][] clear;
   public SharedDrawContext(Mesh sourceMesh,int size){
     Need(sourceMesh!=null&&size==128&&sourceMesh.subMeshCount>0);
     mesh=sourceMesh;radius=mesh.bounds.extents.magnitude;Need(radius>0&&!float.IsNaN(radius)&&!float.IsInfinity(radius));
     // Scene is already reset and persistent assets rebound by the caller.
     oldPixelLights=QualitySettings.pixelLightCount;oldFog=RenderSettings.fog;oldMaps=LightmapSettings.lightmaps;oldMode=LightmapSettings.lightmapsMode;
     QualitySettings.pixelLightCount=4;RenderSettings.fog=false;LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
     go=new GameObject("GT shared material diagnostic mesh");go.layer=30;go.transform.position=-mesh.bounds.center;
     go.AddComponent<MeshFilter>().sharedMesh=mesh;rend=go.AddComponent<MeshRenderer>();rend.shadowCastingMode=ShadowCastingMode.Off;rend.receiveShadows=false;rend.lightmapIndex=-1;
     cameraGO=new GameObject("GT shared material camera");cam=cameraGO.AddComponent<Camera>();cam.enabled=false;
     rt=new RenderTexture(size,size,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create()&&!rt.sRGB);
     read=new Texture2D(size,size,TextureFormat.RGBAFloat,false,true);
     cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);
     cam.orthographic=true;cam.aspect=1;cam.cullingMask=1<<30;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
     cam.orthographicSize=radius*1.25f;cam.nearClipPlane=Mathf.Max(.001f,radius*.01f);cam.farClipPlane=radius*10+1;
     lightGO=new GameObject("GT shared material sun");var light=lightGO.AddComponent<Light>();light.type=LightType.Directional;light.intensity=2;
     light.renderMode=LightRenderMode.ForcePixel;light.color=Color.white;light.cullingMask=1<<30;light.shadows=LightShadows.None;
     light.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=light;
   }
   byte[] CaptureRaw(Material m,int view){
     rend.enabled=m!=null;if(m!=null)rend.sharedMaterials=Enumerable.Repeat(m,mesh.subMeshCount).ToArray();
     cam.transform.position=views[view].normalized*(radius*3+1);cam.transform.LookAt(Vector3.zero,Vector3.up);
     cam.Render();Need(cam.actualRenderingPath==RenderingPath.Forward);
     var old=RenderTexture.active;
     try{
       RenderTexture.active=rt;read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
       var data=read.GetRawTextureData<byte>().ToArray();Need(data.Length==rt.width*rt.height*16);return data;
     }finally{RenderTexture.active=old;}
   }
   static SharedImage Measure(byte[] bytes,byte[] background){
     Need(bytes.Length==background.Length&&bytes.Length%16==0);
     var row=new SharedImage{sha=Sha(bytes),constant_visible_rgb=true};
     int[] first=null;
     for(int p=0;p<bytes.Length;p+=16){
       bool changed=false,bad=false;
       for(int k=0;k<16;k+=4){
         changed|=BitConverter.ToInt32(bytes,p+k)!=BitConverter.ToInt32(background,p+k);
         float v=BitConverter.ToSingle(bytes,p+k);bad|=float.IsNaN(v)||float.IsInfinity(v);
       }
       if(changed){
         row.visible++;
         float r=BitConverter.ToSingle(bytes,p),g=BitConverter.ToSingle(bytes,p+4),b=BitConverter.ToSingle(bytes,p+8);
         if(r==1f&&g==1f&&b==1f)row.white_rgb++;
         else if(r==1f&&g==0f&&b==1f)row.magenta_rgb++;
         else if(r==0f&&g==0f&&b==0f)row.black_rgb++;
         else row.other_rgb++;
         int[] rgb={BitConverter.ToInt32(bytes,p),BitConverter.ToInt32(bytes,p+4),BitConverter.ToInt32(bytes,p+8)};
         if(first==null)first=rgb;else row.constant_visible_rgb &= first.SequenceEqual(rgb);
       }
       if(bad)row.nonfinite++;
     }
     if(row.visible==0)row.constant_visible_rgb=false;
     return row;
   }
   public void Calibrate(SharedReceipt er){
     clear=new byte[3][];er.draw_clear=new SharedImage[3];
     for(int v=0;v<3;v++){clear[v]=CaptureRaw(null,v);er.draw_clear[v]=Measure(clear[v],clear[v]);}
     var dummyShader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/GTDrawControl.shader");
     Need(dummyShader!=null&&dummyShader.isSupported);var dummy=new Material(dummyShader);
     try{er.draw_geometry_control=CaptureViews(dummy);Need(er.draw_geometry_control.All(x=>x.visible>0&&x.nonfinite==0));}
     finally{rend.enabled=false;UnityEngine.Object.DestroyImmediate(dummy);}
   }
   public SharedImage[] CaptureViews(Material m){
     Need(clear!=null&&m!=null);var result=new SharedImage[3];
     try{
       for(int v=0;v<3;v++)result[v]=Measure(CaptureRaw(m,v),clear[v]);
       return result;
     }finally{rend.enabled=false;rend.sharedMaterials=new Material[0];}
   }
   public byte[][] CaptureRawViews(Material m){
     var result=new byte[3][];
     try{for(int v=0;v<3;v++)result[v]=CaptureRaw(m,v);return result;}
     finally{rend.enabled=false;rend.sharedMaterials=new Material[0];}
   }
   public SharedRouteView[] RouteEvidence(byte[][] redTag,byte[][] greenTag,byte[][] redSample,byte[][] greenSample,SharedRouteEntry[] table){
     var result=new SharedRouteView[3];
     var known=table.ToDictionary(t=>t.mask);
     for(int v=0;v<3;v++){
       var row=new SharedRouteView();result[v]=row;
       var buckets=new Dictionary<int,SharedRouteBucket>();
       for(int p=0;p<redTag[v].Length;p+=16){
         int rm,gm;bool rh,gh;
         bool r=RouteMarker(redTag[v],p,known,out rm,out rh),g=RouteMarker(greenTag[v],p,known,out gm,out gh);
         if(r)row.red_tag_pixels++;if(g)row.green_tag_pixels++;
         if(!r||!g||rm!=gm||rh!=gh)continue;
         row.common_tag_pixels++;
         if(!buckets.TryGetValue(rm,out SharedRouteBucket b)){b=new SharedRouteBucket{mask=rm,sites=known[rm].sites};buckets.Add(rm,b);}
         b.pixels++;if(!rh)continue;
         row.hit_pixels++;b.hits++;
         if(RoutePixel(redSample[v],p,1,0,0,1)&&RoutePixel(greenSample[v],p,0,1,0,1))row.endpoint_matches++;
       }
       row.routes=buckets.Values.OrderBy(b=>b.mask).ToList();
     }
     return result;
   }
   static bool AlphaFinite(byte[] data,int p){
     for(int k=0;k<16;k+=4){float x=BitConverter.ToSingle(data,p+k);if(float.IsNaN(x)||float.IsInfinity(x))return false;}
     return true;
   }
   static bool AlphaDifferent(byte[] a,byte[] b,int p,int bytes){
     for(int k=0;k<bytes;k+=4)if(BitConverter.ToInt32(a,p+k)!=BitConverter.ToInt32(b,p+k))return true;
     return false;
   }
   static bool AlphaEncoded(byte[] data,int p){
     return AlphaFinite(data,p)&&BitConverter.ToSingle(data,p+4)==0.375f&&BitConverter.ToSingle(data,p+8)==0.625f&&BitConverter.ToSingle(data,p+12)==1f;
   }
   public SharedAlphaView[] AlphaEvidence(byte[][] nativeTag,byte[][] redTag,byte[][] greenTag,
       byte[][][] capture,SharedRouteEntry[] table){
     Need(capture.Length==8);
     var known=table.ToDictionary(t=>t.mask);var result=new SharedAlphaView[3];
     for(int v=0;v<3;v++){
       var row=new SharedAlphaView();result[v]=row;
       for(int p=0;p<nativeTag[v].Length;p+=16){
         var a=capture[0][v];var b=capture[1][v];
         if(AlphaDifferent(a,b,p,16))row.natural_all_changed_pixels++;
         int nm,rm,gm;bool nh,rh,gh;
         if(!RouteMarker(nativeTag[v],p,known,out nm,out nh)||!nh||
            !RouteMarker(redTag[v],p,known,out rm,out rh)||!rh||
            !RouteMarker(greenTag[v],p,known,out gm,out gh)||!gh||nm!=rm||nm!=gm)continue;
         row.native_hit_pixels++;
         bool zero=RoutePixel(capture[2][v],p,0,0.375f,0.625f,1);
         bool one=RoutePixel(capture[3][v],p,1,0.375f,0.625f,1);
         if(zero)row.zero_witness_pixels++;if(one)row.one_witness_pixels++;
         if(!zero||!one)continue;
         row.positive_pixels++;
         if(AlphaFinite(a,p)&&AlphaFinite(b,p)){
           row.natural_valid_pixels++;
           if(AlphaDifferent(a,b,p,16))row.natural_changed_pixels++;
           if(AlphaDifferent(a,b,p,12))row.natural_rgb_changed_pixels++;
         }
         a=capture[4][v];b=capture[5][v];
         if(AlphaFinite(a,p)&&AlphaFinite(b,p)&&BitConverter.ToSingle(a,p+12)==1f&&BitConverter.ToSingle(b,p+12)==1f){
           row.opaque_valid_pixels++;if(AlphaDifferent(a,b,p,12))row.opaque_rgb_changed_pixels++;
         }
         a=capture[6][v];b=capture[7][v];
         if(AlphaEncoded(a,p)&&AlphaEncoded(b,p)){
           row.encoded_alpha_valid_pixels++;if(AlphaDifferent(a,b,p,4))row.encoded_alpha_changed_pixels++;
         }
       }
     }
     return result;
   }
   static bool RoutePixel(byte[] data,int p,float a,float b,float c,float d){
     return BitConverter.ToSingle(data,p)==a&&BitConverter.ToSingle(data,p+4)==b&&BitConverter.ToSingle(data,p+8)==c&&BitConverter.ToSingle(data,p+12)==d;
   }
   static bool RouteMarker(byte[] data,int p,Dictionary<int,SharedRouteEntry> known,out int mask,out bool hit){
     float x=BitConverter.ToSingle(data,p),y=BitConverter.ToSingle(data,p+4),h=BitConverter.ToSingle(data,p+8);
     mask=-1;hit=false;
     if(!(x>=1&&x<=32)||x!=(int)x||!(h==0||h==1)||BitConverter.ToSingle(data,p+12)!=1)return false;
     mask=(int)x-1;hit=h==1;
     return known.TryGetValue(mask,out SharedRouteEntry t)&&y==t.sites&&(!hit||t.sites>0);
   }
   public void Dispose(){
     rend.enabled=false;cam.targetTexture=null;RenderSettings.sun=null;
     QualitySettings.pixelLightCount=oldPixelLights;RenderSettings.fog=oldFog;LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
     rt.Release();UnityEngine.Object.DestroyImmediate(rt);UnityEngine.Object.DestroyImmediate(read);
     UnityEngine.Object.DestroyImmediate(go);UnityEngine.Object.DestroyImmediate(cameraGO);UnityEngine.Object.DestroyImmediate(lightGO);
   }
 }
 static bool SharedSavedExact(Material mat,SharedMaterial m,int changedIndex=-1,int[] changedBits=null){
   var so=new SerializedObject(mat);
   for(int i=0;i<m.numbers.Length;i++){
     var row=new NumericRow();SharedSerializedBits(so,m.numbers[i],row);
     if(row.serialized_state!="exact_entry"||!row.serialized_bits.SequenceEqual(i==changedIndex?changedBits:m.numbers[i].source_bits))return false;
   }
   return true;
 }
 static bool SharedCloneSlotsExact(Material original,Material clone,SharedMaterial m,bool corrected){
   foreach(var slot in m.slots){
     bool positive=slot.file_id!=0&&(slot.cls!=187||corrected);
     if(!SerializedSlot(clone,slot,positive,out bool uv)||!uv)return false;
     bool declared=original.HasProperty(slot.name);
     if(clone.HasProperty(slot.name)!=declared)return false;
     if(declared&&clone.GetTexture(slot.name)!=original.GetTexture(slot.name))return false;
   }
   return true;
 }
 static bool SharedArrayOverrideExact(Material original,Material clone,SharedMaterial m,Texture2DArray tex,Shader expectedShader=null){
   if(!SharedSavedExact(clone,m)||clone.shader!=(expectedShader==null?original.shader:expectedShader)||clone.enableInstancing!=original.enableInstancing)return false;
   var entries=new SerializedObject(clone).FindProperty("m_SavedProperties.m_TexEnvs");
   if(entries==null||!entries.isArray)return false;
   foreach(var slot in m.slots){
     if(slot.cls!=187){
       if(!SerializedSlot(clone,slot,slot.file_id!=0,out bool uv)||!uv)return false;
       bool declared=original.HasProperty(slot.name);
       if(clone.HasProperty(slot.name)!=declared||(declared&&clone.GetTexture(slot.name)!=original.GetTexture(slot.name)))return false;
       continue;
     }
     if(!clone.HasProperty(slot.name)||clone.GetTexture(slot.name)!=tex)return false;
     int count=0;
     for(int i=0;i<entries.arraySize;i++){
       var e=entries.GetArrayElementAtIndex(i);
       if(e.FindPropertyRelative("first").stringValue!=slot.name)continue;
       count++;
       var ptr=e.FindPropertyRelative("second.m_Texture");var scale=e.FindPropertyRelative("second.m_Scale");var offset=e.FindPropertyRelative("second.m_Offset");
       if(ptr==null||ptr.objectReferenceValue!=tex||scale==null||offset==null||!UV(scale.vector2Value,offset.vector2Value,slot.uv))return false;
     }
     if(count!=1)return false;
   }
   return true;
 }
 static SharedRouteTap SharedProbeRoute(SharedDrawContext context,Material original,SharedMaterial m,Shader shader,
     SharedRouteEntry[] table,Texture2DArray red,Texture2DArray green,SharedReceipt er){
   const string mode="_GTSharedArrayRouteMode";var row=new SharedRouteTap();Material clone=null;
   try{
     er.checkpoint="route_tap_clone";clone=new Material(original);clone.shader=shader;
     Need(clone.shader==shader&&clone.HasProperty(mode)&&clone.enableInstancing==original.enableInstancing);
     row.saved_exact=SharedSavedExact(clone,m);row.slots_exact=SharedCloneSlotsExact(original,clone,m,true);
     Need(row.saved_exact&&row.slots_exact);
     string keys=SharedKeys(original);bool stable=SharedKeys(clone)==keys;
     er.checkpoint="route_tap_normal";clone.SetFloat(mode,0);row.normal=context.CaptureViews(clone);stable &= SharedKeys(clone)==keys;
     var native=original.GetTexture(m.array_property) as Texture2DArray;Need(native!=null);
     er.checkpoint="route_tap_red";clone.SetTexture(m.array_property,red);
     row.red_exact=SharedArrayOverrideExact(original,clone,m,red,shader);Need(row.red_exact);
     clone.SetFloat(mode,1);var redTag=context.CaptureRawViews(clone);
     clone.SetFloat(mode,2);var redSample=context.CaptureRawViews(clone);stable &= SharedKeys(clone)==keys;
     er.checkpoint="route_tap_green";clone.SetTexture(m.array_property,green);
     row.green_exact=SharedArrayOverrideExact(original,clone,m,green,shader);Need(row.green_exact);
     clone.SetFloat(mode,1);var greenTag=context.CaptureRawViews(clone);
     clone.SetFloat(mode,2);var greenSample=context.CaptureRawViews(clone);stable &= SharedKeys(clone)==keys;
     er.checkpoint="route_tap_restore";clone.SetTexture(m.array_property,native);clone.SetFloat(mode,0);
     row.restored_exact=SharedSavedExact(clone,m)&&SharedCloneSlotsExact(original,clone,m,true);Need(row.restored_exact);
     row.keywords_stable=stable&&SharedKeys(clone)==keys;
     row.views=context.RouteEvidence(redTag,greenTag,redSample,greenSample,table);
     if(m.selected){
       // Keep the actual native texture, saved values, UV and keywords fixed.
       // Change only alpha at the executed sample return, not the resource.
       var causal=new SharedAlphaCausal();er.checkpoint="route_tap_alpha_intervention";
       causal.native_exact=SharedArrayOverrideExact(original,clone,m,native,shader);
       Need(causal.native_exact);clone.SetFloat(mode,1);
       var nativeTag=context.CaptureRawViews(clone);
       bool alphaKeys=SharedKeys(clone)==keys;
       var capture=new byte[8][][];
       for(int i=0;i<8;i++){
         clone.SetFloat(mode,i+3);capture[i]=context.CaptureRawViews(clone);
         causal.native_exact &= SharedArrayOverrideExact(original,clone,m,native,shader);
         alphaKeys &= SharedKeys(clone)==keys;
       }
       Need(causal.native_exact);
       causal.views=context.AlphaEvidence(nativeTag,redTag,greenTag,capture,table);
       er.checkpoint="route_tap_alpha_restore";clone.SetFloat(mode,0);
       causal.restored=context.CaptureViews(clone);
       causal.restored_exact=SharedSavedExact(clone,m)&&SharedCloneSlotsExact(original,clone,m,true);
       causal.keywords_stable=alphaKeys&&SharedKeys(clone)==keys;
       Need(causal.restored_exact);row.alpha_causal.Add(causal);
     }
     Need(ShaderErrors(shader)==0);return row;
   }finally{if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);}
 }
 static SharedMaterialDraw SharedDrawMaterial(SharedDrawContext context,Material original,SharedMaterial m,
     int mi,bool corrected,SharedPhase pr,SharedReceipt er,Action<string> guard,Texture2DArray red,Texture2DArray green,Shader routeShader,SharedRouteEntry[] routeTable){
   var row=new SharedMaterialDraw{material_index=mi,selected_source_pair=m.selected};Material clone=null;
   try{
     clone=new Material(original);row.clone_shader_exact=clone.shader==original.shader&&clone.enableInstancing==original.enableInstancing;
     row.clone_saved_exact=SharedSavedExact(clone,m);row.clone_slots_exact=SharedCloneSlotsExact(original,clone,m,corrected);
     row.clone_keywords_initial_exact=SharedKeys(clone)==SharedKeys(original);
     Need(row.clone_shader_exact&&row.clone_saved_exact&&row.clone_slots_exact&&row.clone_keywords_initial_exact);
     guard("identity_before_material_draw");string keys=SharedKeys(clone);
     er.checkpoint="material_draw_direct";row.direct=context.CaptureViews(original);guard("identity_after_direct_draw");
     er.checkpoint="material_draw_baseline";row.baseline=context.CaptureViews(clone);row.repeat=context.CaptureViews(clone);
     row.clone_keywords_after_baseline_exact=SharedKeys(clone)==keys;
     // No color intervention on the imported Material. All saved rows and
     // texture references on the clone must remain exact except the target.
     foreach(var number in pr.numbers.Where(n=>n.material_index==mi&&n.property_type=="Color"&&!n.typed_bits.SequenceEqual(m.numbers[n.number_index].source_bits))){
       int ni=number.number_index;var num=m.numbers[ni];var color=new SharedColorDraw{number_index=ni};
       int[] a={SharedBits(0),SharedBits(1),SharedBits(0),num.source_bits[3]};
       int[] b={SharedBits(1),SharedBits(0),SharedBits(1),num.source_bits[3]};
       er.checkpoint="material_draw_color_a";SharedSetTyped(clone,num,"Color",a);
       color.clone_saved_a_exact=SharedSavedExact(clone,m,ni,a)&&SharedCloneSlotsExact(original,clone,m,corrected);
       Need(color.clone_saved_a_exact);color.a=context.CaptureViews(clone);bool stable=SharedKeys(clone)==keys;
       er.checkpoint="material_draw_color_b";SharedSetTyped(clone,num,"Color",b);
       color.clone_saved_b_exact=SharedSavedExact(clone,m,ni,b)&&SharedCloneSlotsExact(original,clone,m,corrected);
       Need(color.clone_saved_b_exact);color.b=context.CaptureViews(clone);stable &= SharedKeys(clone)==keys;
       er.checkpoint="material_draw_color_restore";SharedSetTyped(clone,num,"Color",num.source_bits);
       color.clone_restored_exact=SharedSavedExact(clone,m)&&SharedCloneSlotsExact(original,clone,m,corrected);
       Need(color.clone_restored_exact);color.restored=context.CaptureViews(clone);color.keywords_stable=stable&&SharedKeys(clone)==keys;
       row.colors.Add(color);
     }
     if(corrected){
       var native=original.GetTexture(m.array_property) as Texture2DArray;Need(native!=null&&red!=null&&green!=null);
       var control=new SharedArrayDraw();
       er.checkpoint="material_draw_array_red";clone.SetTexture(m.array_property,red);
       control.red_exact=SharedArrayOverrideExact(original,clone,m,red);Need(control.red_exact);
       control.red=context.CaptureViews(clone);bool stable=SharedKeys(clone)==keys;
       er.checkpoint="material_draw_array_green";clone.SetTexture(m.array_property,green);
       control.green_exact=SharedArrayOverrideExact(original,clone,m,green);Need(control.green_exact);
       control.green=context.CaptureViews(clone);stable &= SharedKeys(clone)==keys;
       er.checkpoint="material_draw_array_restore";clone.SetTexture(m.array_property,native);
       control.restored_exact=SharedSavedExact(clone,m)&&SharedCloneSlotsExact(original,clone,m,true);Need(control.restored_exact);
       control.restored=context.CaptureViews(clone);control.keywords_stable=stable&&SharedKeys(clone)==keys;
       row.array_controls.Add(control);
       row.route_taps.Add(SharedProbeRoute(context,original,m,routeShader,routeTable,red,green,er));guard("identity_after_route_tap");
     }
     guard("identity_after_material_draw");return row;
   }finally{if(clone!=null)UnityEngine.Object.DestroyImmediate(clone);}
 }
 static void CaptureEngineRoutes(DrawInput cfg,DrawReceipt r,Mesh mesh,Material source,string priv){
   CaptureAddRoutes(cfg,r,mesh,source,priv);
   var x=JsonUtility.FromJson<SharedConfig>(File.ReadAllText(Path.Combine(priv,"shared-array-config.json")));
   Need(x.run_id==cfg.run_id&&x.array_guid==cfg.array_guid&&x.materials.Length==14&&x.materials.Sum(m=>m.graph_count)==631);
   string root=Directory.GetParent(Application.dataPath).FullName;
   var er=new SharedReceipt{run_id=cfg.run_id};
   var before=new Dictionary<string,byte[]>();var keys=new Dictionary<string,string>();Material defaults=null;SharedDrawContext drawContext=null;Texture2DArray red=null,green=null;
   try{
     // CaptureAddRoutes leaves an isolated scene. Reset it before creating
     // any transient diagnostic objects, then re-acquire persistent assets.
     er.checkpoint="material_draw_scene_reset";
     string sourcePath=AssetDatabase.GetAssetPath(source);
     Need(!String.IsNullOrEmpty(sourcePath));
     Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(source,out string sourceGuid,out long sourceId));
     Need(ObjectId(mesh,cfg.mesh_guid,cfg.mesh_id));
     EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     er.checkpoint="material_draw_scene_rebind";
     source=AssetDatabase.LoadAssetAtPath<Material>(sourcePath);
     mesh=AssetDatabase.LoadAssetAtPath<Mesh>(cfg.mesh_path);
     Need(ObjectId(source,sourceGuid,sourceId)&&ObjectId(mesh,cfg.mesh_guid,cfg.mesh_id));
     er.scene_rebound=true;
     er.phase="source_array";er.checkpoint="array_identity";
     var shader=source.shader;Need(shader!=null&&ObjectId(shader,cfg.shader_guid,4800000)&&shader.passCount==4&&ShaderErrors(shader)==0&&
       Sha(File.ReadAllBytes(AssetPath(root,cfg.shader_path)))==x.shader_sha);
     var array=source.GetTexture(cfg.selected_property) as Texture2DArray;
     er.native_array_identity=ObjectId(array,cfg.array_guid,18700000)&&array.width==1024&&array.height==1024&&array.depth==2&&array.mipmapCount==11;
     Need(er.native_array_identity);
     er.checkpoint="array_readback";Raw(array,Path.Combine(priv,"shared-array-readback.bytes"));
     er.native_array_bytes_exact=Sha(File.ReadAllBytes(Path.Combine(priv,"shared-array-readback.bytes")))==cfg.array_sha;
     er.native_array_sampler_exact=(int)array.filterMode==cfg.sampler[0]&&array.anisoLevel==cfg.sampler[1]&&
       (int)array.wrapModeU==cfg.sampler[2]&&(int)array.wrapModeV==cfg.sampler[3]&&(int)array.wrapModeW==cfg.sampler[4]&&FloatBits(array.mipMapBias,cfg.mip_bias);
     Need(er.native_array_bytes_exact&&er.native_array_sampler_exact);
     er.phase="texture_import";er.checkpoint="texture_stage";
     foreach(var t in x.assets){
       string dst=AssetPath(root,t.path);
       if(!t.reuse){
         Need(!File.Exists(dst)&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
         Directory.CreateDirectory(Path.GetDirectoryName(dst));
         File.WriteAllBytes(dst,SharedRead(priv,t.blob,t.sha256));File.WriteAllBytes(dst+".meta",SharedRead(priv,t.meta_blob,t.meta_sha256));
       }
     }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     foreach(var t in x.assets){
       var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(t.path);string dst=AssetPath(root,t.path);
       if(ObjectId(tex,t.guid,t.file_id))er.texture_identities++;
       if(Sha(File.ReadAllBytes(dst))==t.sha256)er.texture_files_exact++;
       if(Sha(File.ReadAllBytes(dst+".meta"))==t.meta_sha256)er.texture_metas_exact++;
     }
     Need(er.texture_identities==x.assets.Length&&er.texture_files_exact==x.assets.Length&&er.texture_metas_exact==x.assets.Length);
     er.checkpoint="color_gpu_import";
     const string gpuPath="Assets/GTDraw/Shared/ColorUniformWitness.shader";
     var gpuShader=AssetDatabase.LoadAssetAtPath<Shader>(gpuPath);
     Need(gpuShader!=null&&gpuShader.isSupported&&ShaderErrors(gpuShader)==0&&Sha(File.ReadAllBytes(AssetPath(root,gpuPath)))==x.gpu_shader_sha);
     er.phase="material_import";er.checkpoint="material_stage";
     foreach(var m in x.materials){
       Need(m.file_id==2100000&&m.slots.Length==6&&m.slots.Count(s=>s.cls==187)==1&&String.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
       string dst=AssetPath(root,m.path);Need(!File.Exists(dst));
       var raw=SharedRead(priv,m.before_blob,m.before_sha);var fixedRaw=SharedRead(priv,m.after_blob,m.after_sha);
       Need(raw.Length==fixedRaw.Length&&raw.Zip(fixedRaw,(a,b)=>a!=b?1:0).Sum()==1);
       before.Add(m.path,raw);Directory.CreateDirectory(Path.GetDirectoryName(dst));
       File.WriteAllBytes(dst,raw);File.WriteAllBytes(dst+".meta",SharedRead(priv,m.meta_blob,m.meta_sha));
     }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     er.checkpoint="material_draw_calibration";drawContext=new SharedDrawContext(mesh,cfg.size);drawContext.Calibrate(er);
     er.checkpoint="defaults_create";
     Need(shader!=null&&gpuShader!=null&&ObjectId(shader,cfg.shader_guid,4800000));
     defaults=new Material(shader){hideFlags=HideFlags.HideAndDontSave};
     Need(defaults!=null&&defaults.shader==shader);er.default_material_created_after_calibration=true;
     er.checkpoint="route_tap_import";const string routePath="Assets/GTDraw/Shared/ArrayRouteWitness.shader";
     var routeShader=AssetDatabase.LoadAssetAtPath<Shader>(routePath);
     Need(routeShader!=null&&routeShader.isSupported&&routeShader.passCount==4&&ShaderErrors(routeShader)==0&&
       Sha(File.ReadAllBytes(AssetPath(root,routePath)))==x.route_tap_sha&&x.route_tap_table.Length==16);
     er.checkpoint="material_draw_array_controls";red=ConstantBC3Mask(cfg,9,true);green=ConstantBC3Mask(cfg,10,true);
     red.hideFlags=green.hideFlags=HideFlags.HideAndDontSave;er.array_control_payloads_verified=true;
     foreach(string phase in new[]{"before","corrected","restored"}){
       er.phase=phase;bool corrected=phase=="corrected";
       var pr=new SharedPhase{name=phase};er.phases.Add(pr);
       var setterControls=new HashSet<string>();
       for(int mi=0;mi<x.materials.Length;mi++){
         er.checkpoint="material_phase_import";
         var m=x.materials[mi];string dst=AssetPath(root,m.path);string expected=corrected?m.after_sha:m.before_sha;
         if(phase!="before"){
           File.WriteAllBytes(dst,corrected?SharedRead(priv,m.after_blob,m.after_sha):before[m.path]);
           SharedImport(m.path);
         }
         var mat=AssetDatabase.LoadAssetAtPath<Material>(m.path);Need(mat!=null);pr.materials++;
         if(ObjectId(mat,m.guid,m.file_id))pr.material_ids++;
         if(mat.shader==shader)pr.shader_ids++;
         if(mat.enableInstancing==m.instancing)pr.instancing_matches++;
         if(Sha(File.ReadAllBytes(dst))==expected)pr.yaml_exact++;
         if(Sha(File.ReadAllBytes(dst+".meta"))==m.meta_sha)pr.meta_exact++;
         string k=SharedKeys(mat);if(phase=="before")keys.Add(m.path,k);
         bool dirty=EditorUtility.IsDirty(mat);
         Action<string> guard=step=>SharedIdentityGuard(er,mat,shader,m,dst,expected,k,dirty,step);
         guard("identity_after_import");
         if(keys[m.path]==k)pr.keywords_stable++;
         er.checkpoint="material_slots";
         var keywordRead=new KeywordRead{material_index=mi};pr.keyword_reads.Add(keywordRead);
         string observed=k;
         var first=SharedReadSlots(keywordRead,1,ref observed,mat,er,shader,m,dst,expected,dirty,corrected,pr);
         // Keep legacy pre-read cross-phase counts above; use an explicitly
         // separate stabilized baseline for the diagnostic setter only.
         string stabilized=observed;
         var second=SharedReadSlots(keywordRead,2,ref observed,mat,er,shader,m,dst,expected,dirty,corrected,pr);
         keywordRead.second_pass_slots_exact=first.SequenceEqual(second);
         keywordRead.second_pass_keywords_exact=observed==stabilized;
         Need(keywordRead.second_pass_slots_exact&&keywordRead.second_pass_keywords_exact);
         k=stabilized;guard("identity_after_slots");
         er.checkpoint="material_serialized_object";var so=new SerializedObject(mat);
         for(int ni=0;ni<m.numbers.Length;ni++){
           var num=m.numbers[ni];var row=SharedObserveNumber(mat,defaults,so,num,mi,ni,er);pr.numbers.Add(row);
           guard("identity_after_numeric_read");
           if(row.typed_bits.Length==num.source_bits.Length){
             bool mismatch=!row.typed_bits.SequenceEqual(num.source_bits);
             if(mismatch||setterControls.Add(row.property_type)){
               guard("identity_before_setter");
               pr.setter_rows.Add(SharedSetterProbe(mat,defaults,num,row,er,guard,gpuShader,x.gpu_names));
               guard("identity_after_setter_dispose");
             }
           }
           if(row.property_type!="undeclared"){
             pr.declared_numbers++;
             if(row.legacy_bits.SequenceEqual(row.json_bits))pr.runtime_numbers_exact++;
           }
         }
         pr.material_draws.Add(SharedDrawMaterial(drawContext,mat,m,mi,corrected,pr,er,guard,red,green,routeShader,x.route_tap_table));
         guard("material_post_probe_identity");
       }
     }
     er.checkpoint="shader_errors";Need(ShaderErrors(shader)==0);er.phase="complete";er.checkpoint="complete";
   }catch(Exception e){er.failure_category=e.GetType().Name;throw;}
   finally{
     // Private import project is discarded by CI; still restore each
     // original Material byte sequence even when a diagnostic fails.
     try{
     foreach(var m in x.materials){
       if(before.TryGetValue(m.path,out byte[] raw)){
         string dst=AssetPath(root,m.path);
         if(File.Exists(dst)&&Sha(File.ReadAllBytes(dst))!=m.before_sha){
           File.WriteAllBytes(dst,raw);SharedImport(m.path);
         }
       }
     }
     }finally{
       try{
         if(drawContext!=null)drawContext.Dispose();
         if(defaults!=null)UnityEngine.Object.DestroyImmediate(defaults);
         if(red!=null)UnityEngine.Object.DestroyImmediate(red);if(green!=null)UnityEngine.Object.DestroyImmediate(green);
       }finally{File.WriteAllText(Path.Combine(priv,"shared-array-editor.json"),JsonUtility.ToJson(er));}
     }
   }
 }
}
#endif
