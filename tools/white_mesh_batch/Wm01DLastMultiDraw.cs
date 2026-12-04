#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
public static class MipImportValidation {
 [Serializable] public class Blob { public string asset_path,blob,meta_blob,sha256,meta_sha256,guid; public long file_id; }
 [Serializable] public class Tex : Blob { public int index,width,height,mips,depth; public bool srgb; }
 [Serializable] public class Slot { public string name; public float[] uv; public bool is_null; public int texture_index; }
 [Serializable] public class MaterialSpec {
   public Blob material;public string[] saved_keywords,engine_properties;public string engine_name;
   public Slot[] slots;public int nonnull_slots;public bool target;
 }
 [Serializable] public class Submesh {public int first_byte,index_count,topology,base_vertex,first_vertex,vertex_count;}
 [Serializable] public class Spec {
   public string run_id,renderer_id,filter_id,owner_id,candidate_sha,vertex_sha,index_sha;
   public int source_layer,source_chain_depth,property_count,vertex_count,vertex_bytes,index_bytes,index_format,mesh_stride,nonnull_slots;
   public float[] source_world;public string[] saved_keywords;
   public Blob scene,mesh,shader;public Tex[] textures;public MaterialSpec[] materials;public Submesh[] submeshes;public int target_slot;
   public bool has_lod;public RankLodContract lod_contract;
 }
 [Serializable] public class Row {
   public string state;public int captures,shader_errors,api_nonnull_slots_exact;
   public bool lod_source_exact,lod_unchanged,quality_unchanged;public int ordered_materials_exact,engine_shaders_exact;public List<Vis> visibility=new List<Vis>();
   public bool scene_identity,renderer_identity,filter_identity,owner_identity,natural_active,world_exact,layer_exact,
     mesh_identity,mesh_bytes_exact,material_identity,shader_identity,shader_supported,keywords_exact,texture_shapes_exact,
     saved_slots_exact,saved_uv_exact,links_unassigned,component_restored,isolation_restored,disk_exact,forward_path;
 }
 [Serializable] public class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,failure_category;
   public bool private_guard,rollback_files_exact; public List<Row> rows=new List<Row>();
 }
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 original scene diagnostic gate");}
 static string Sha(byte[] b){using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static string Hash(string p){return Sha(File.ReadAllBytes(p));}
 static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);return i>=0&&i+1<a.Length?a[i+1]:"";}
 static bool Safe(string p){return !String.IsNullOrEmpty(p)&&p.StartsWith("Assets/",StringComparison.Ordinal)&&!p.Contains("\\")&&p.Split('/').All(x=>x!=""&&x!="."&&x!="..");}
 static bool Id(UnityEngine.Object o,Blob b){string g;long f;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out f)&&g==b.guid&&f==b.file_id;}
 static string SceneId(UnityEngine.Object o,string guid){
   if(o==null)return null;var id=GlobalObjectId.GetGlobalObjectIdSlow(o);
   return id.assetGUID.ToString()==guid&&id.targetPrefabId==0&&id.targetObjectId!=0?unchecked((long)id.targetObjectId).ToString(CultureInfo.InvariantCulture):null;
 }
 static bool World(Matrix4x4 m,float[] e){if(e==null||e.Length!=16)return false;
   for(int y=0;y<4;y++)for(int x=0;x<4;x++){float a=m[y,x],b=e[y*4+x];if(Single.IsNaN(a)||Single.IsInfinity(a)||Mathf.Abs(a-b)>Mathf.Max(.00002f,.000002f*Mathf.Max(Mathf.Abs(a),Mathf.Abs(b))))return false;}return true;
 }
 static IEnumerable<Blob> Blobs(Spec s){return new[]{s.scene,s.mesh,s.shader}.Concat(s.materials.Select(x=>x.material)).Concat(s.textures.Cast<Blob>());}
 static bool Disk(Spec s,string root,string shaderSha){
   return Blobs(s).All(b=>Safe(b.asset_path)&&Hash(Path.Combine(root,b.asset_path))==(b==s.shader?shaderSha:b.sha256)&&Hash(Path.Combine(root,b.asset_path)+".meta")==b.meta_sha256);
 }
 static void Copy(Blob b,string root,string priv){
   Need(Safe(b.asset_path)&&Path.GetFileName(b.blob)==b.blob&&Path.GetFileName(b.meta_blob)==b.meta_blob);
   string p=Path.Combine(root,b.asset_path),raw=Path.Combine(priv,b.blob),meta=Path.Combine(priv,b.meta_blob);
   Need(Hash(raw)==b.sha256&&Hash(meta)==b.meta_sha256);
   if(File.Exists(p)||File.Exists(p+".meta")){Need(File.Exists(p)&&File.Exists(p+".meta")&&Hash(p)==b.sha256&&Hash(p+".meta")==b.meta_sha256);return;}
   Directory.CreateDirectory(Path.GetDirectoryName(p));File.Copy(raw,p,false);File.Copy(meta,p+".meta",false);
 }
 static bool MeshExact(Mesh mesh,Spec s){
   if(mesh==null||mesh.vertexCount!=s.vertex_count||mesh.subMeshCount!=s.submeshes.Length||mesh.vertexBufferCount!=1||mesh.GetVertexBufferStride(0)!=s.mesh_stride||(int)mesh.indexFormat!=s.index_format)return false;
   for(int i=0;i<s.submeshes.Length;i++){
     var a=mesh.GetSubMesh(i);var b=s.submeshes[i];int width=mesh.indexFormat==IndexFormat.UInt16?2:4;
     if((long)a.indexStart*width!=b.first_byte||a.indexCount!=b.index_count||(int)a.topology!=b.topology||a.baseVertex!=b.base_vertex||a.firstVertex!=b.first_vertex||a.vertexCount!=b.vertex_count)return false;
   }
   using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
     var d=data[0];byte[] v=d.GetVertexData<byte>(0).ToArray();byte[] idx;
     if(mesh.indexFormat==IndexFormat.UInt16){var q=d.GetIndexData<ushort>().ToArray();idx=new byte[q.Length*2];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     else{var q=d.GetIndexData<uint>().ToArray();idx=new byte[q.Length*4];Buffer.BlockCopy(q,0,idx,0,idx.Length);}
     return v.Length==s.vertex_bytes&&Sha(v)==s.vertex_sha&&idx.Length==s.index_bytes&&Sha(idx)==s.index_sha;
   }
 }
 static bool UV(Vector2 a,Vector2 b,float[] x){return x!=null&&x.Length==4&&Mathf.Abs(a.x-x[0])<=1e-6f&&Mathf.Abs(a.y-x[1])<=1e-6f&&Mathf.Abs(b.x-x[2])<=1e-6f&&Mathf.Abs(b.y-x[3])<=1e-6f;}
 static bool TextureShape(Tex t){
   var x=AssetDatabase.LoadMainAssetAtPath(t.asset_path) as Texture2D;var i=AssetImporter.GetAtPath(t.asset_path) as TextureImporter;
   return Id(x,t)&&x.width==t.width&&x.height==t.height&&x.mipmapCount==t.mips&&i!=null&&(int)i.textureShape==1&&i.sRGBTexture==t.srgb;
 }
 static bool Slots(Material mat,MaterialSpec m,Spec s,Row row,bool requireApi){
   var a=new SerializedObject(mat).FindProperty("m_SavedProperties.m_TexEnvs");
   if(a==null||!a.isArray||a.arraySize!=m.slots.Length)return false;
   bool refs=true,uvs=true;int api=0;
   foreach(var slot in m.slots){
     int count=0;Texture tex=null;bool uv=false,ptr=false;
     for(int i=0;i<a.arraySize;i++){
       var e=a.GetArrayElementAtIndex(i);if(e.FindPropertyRelative("first").stringValue!=slot.name)continue;
       count++;var p=e.FindPropertyRelative("second.m_Texture").objectReferenceValue;
       tex=p as Texture;
       ptr=slot.is_null?p==null:slot.texture_index>=0&&slot.texture_index<s.textures.Length&&Id(tex,s.textures[slot.texture_index]);
       uv=UV(e.FindPropertyRelative("second.m_Scale").vector2Value,e.FindPropertyRelative("second.m_Offset").vector2Value,slot.uv);
     }
     refs&=count==1&&ptr;uvs&=count==1&&uv;
     if(!slot.is_null&&ptr&&mat.HasProperty(slot.name)&&mat.shader.FindPropertyIndex(slot.name)>=0
       &&mat.shader.GetPropertyType(mat.shader.FindPropertyIndex(slot.name))==ShaderPropertyType.Texture
       &&mat.GetTexture(slot.name)==tex&&UV(mat.GetTextureScale(slot.name),mat.GetTextureOffset(slot.name),slot.uv))api++;
   }
   row.saved_slots_exact&=refs;row.saved_uv_exact&=uvs;row.api_nonnull_slots_exact+=api;
   return refs&&uvs&&(!requireApi||api==m.nonnull_slots);
 }
 static bool Engine(Material m,MaterialSpec e){
   if(m==null||m.shader==null||m.shader.name!=e.engine_name||!m.shader.isSupported)return false;
   return Enumerable.Range(0,m.shader.GetPropertyCount()).Select(m.shader.GetPropertyName).SequenceEqual(e.engine_properties);
 }
 static bool Links(MeshRenderer r,MeshFilter f,Mesh mesh,Material mat,Shader sh,Spec s,Row row,bool candidate){
   var current=r.sharedMaterials;
   row.saved_slots_exact=true;row.saved_uv_exact=true;row.api_nonnull_slots_exact=0;row.ordered_materials_exact=0;row.engine_shaders_exact=0;
   if(current.Length!=3||f.sharedMesh!=mesh||current[s.target_slot]!=mat||mat==null||mat.shader!=sh)return false;
   bool pass=true;
   for(int i=0;i<3;i++){
     var e=s.materials[i];var m=current[i];
     bool id=Id(m,e.material);if(id)row.ordered_materials_exact++;
     bool shader=e.target?m!=null&&m.shader==sh:Engine(m,e);if(!e.target&&shader)row.engine_shaders_exact++;
     bool keywords=id&&m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(e.saved_keywords);
     pass&=id&&shader&&keywords&&Slots(m,e,s,row,!e.target||candidate);
   }
   return pass&&row.ordered_materials_exact==3&&row.engine_shaders_exact==2;
 }
 static void Capture(Camera cam,RenderTexture rt,string priv,Row row,int view,string label){
   cam.Render();var old=RenderTexture.active;RenderTexture.active=rt;
   var read=new Texture2D(rt.width,rt.height,TextureFormat.RGBAFloat,false,true);
   try{read.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
     using(var w=new BinaryWriter(new FileStream(Path.Combine(priv,row.state+"-"+view+"-"+label+".f32"),FileMode.CreateNew,FileAccess.Write)))
       foreach(var c in read.GetPixels()){w.Write(c.r);w.Write(c.g);w.Write(c.b);w.Write(c.a);}
   }finally{RenderTexture.active=old;UnityEngine.Object.DestroyImmediate(read);}row.captures++;
 }
 [Serializable] public class RankLodLevel {
   public int height_bits,fade_bits;public string[] member_ids;
 }
 [Serializable] public class RankLodContract {
   public int target_level,size_bits,fade_mode;public int[] reference_bits;
   public bool animate_cross_fading,enabled;public float[] world;public RankLodLevel[] levels;
 }
 [Serializable] public class RankLodView {
   public int view,estimated_level;public bool frustum_contains_candidates,target_level_allowed_by_quality,natural_group_enabled;
 }
 static bool RankCheckLod(LODGroup group,MeshRenderer rend,string guid,RankLodContract lc){
   if(group==null||group.enabled!=lc.enabled||!World(group.transform.localToWorldMatrix,lc.world)
      ||Bits(group.size)!=lc.size_bits||(int)group.fadeMode!=lc.fade_mode||group.animateCrossFading!=lc.animate_cross_fading)return false;
   var point=group.localReferencePoint;
   if(lc.reference_bits.Length!=3||Bits(point.x)!=lc.reference_bits[0]||Bits(point.y)!=lc.reference_bits[1]||Bits(point.z)!=lc.reference_bits[2])return false;
   var levels=group.GetLODs();if(levels.Length!=lc.levels.Length||lc.target_level<0||lc.target_level>=levels.Length)return false;
   for(int i=0;i<levels.Length;i++){
     var l=levels[i];var src=lc.levels[i];
     if(Bits(l.screenRelativeTransitionHeight)!=src.height_bits||Bits(l.fadeTransitionWidth)!=src.fade_bits||
       !l.renderers.Select(x=>SceneId(x,guid)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(src.member_ids)
       ||l.renderers.Contains(rend)!=(i==lc.target_level))return false;
   }
   return true;
 }
 static LODGroup RankFindLod(GameObject[] roots,MeshRenderer rend,string guid,RankLodContract lc){
   var group=roots.SelectMany(x=>x.GetComponentsInChildren<LODGroup>(true)).Single(x=>x.GetLODs().Any(l=>l.renderers.Contains(rend)));
   Need(RankCheckLod(group,rend,guid,lc));return group;
 }
 // Orthographic relative-height estimate using the observed group scale and
 // quality bias. The camera sweep is evidence of visible contribution, not
 // a readback of the engine's internal LOD selector.
 static float RankLodScale(LODGroup group){
   var s=group.transform.lossyScale;float v=group.size*Mathf.Max(Mathf.Abs(s.x),Mathf.Max(Mathf.Abs(s.y),Mathf.Abs(s.z)))*QualitySettings.lodBias;
   Need(v>0&&!Single.IsNaN(v)&&!Single.IsInfinity(v));return v;
 }
 static int RankEstimatedLevel(LOD[] levels,float relative){
   for(int i=0;i<levels.Length;i++)if(relative>=levels[i].screenRelativeTransitionHeight)return i;
   return -1;
 }
 static float RankBandHeight(LOD[] levels,int index){
   Need(index>=0&&index<levels.Length);
   float lo=levels[index].screenRelativeTransitionHeight;
   float hi=index==0?Mathf.Max(1.2f,lo+.2f):levels[index-1].screenRelativeTransitionHeight;
   float x=lo+(hi-lo)*.5f;Need(x>lo&&x<hi&&x>0);return x;
 }

 static int Bits(float x){return BitConverter.ToInt32(BitConverter.GetBytes(x),0);}
 [Serializable] public class Vis {public int view,estimated_level;public bool frustum_intersects,quality_allows_target,force_off,shadow_only,property_block,occlusion_culling_disabled;}
 static void Draw(Spec s,Receipt r,string state,string root,string priv,string shaderSha,bool candidate){
   var row=new Row{state=state};r.rows.Add(row);
   var blank=SceneManager.GetActiveScene();Need(blank.IsValid()&&blank.isLoaded&&String.IsNullOrEmpty(blank.path));
   var scene=EditorSceneManager.OpenScene(s.scene.asset_path,OpenSceneMode.Additive);
   Need(scene.IsValid()&&scene.isLoaded&&SceneManager.SetActiveScene(scene));
   try{
     row.scene_identity=AssetDatabase.AssetPathToGUID(scene.path)==s.scene.guid&&Disk(s,root,shaderSha);
     var roots=scene.GetRootGameObjects();
     var rend=roots.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).Single(x=>SceneId(x,s.scene.guid)==s.renderer_id);
     var mf=rend.GetComponent<MeshFilter>();
     row.renderer_identity=SceneId(rend,s.scene.guid)==s.renderer_id;row.filter_identity=SceneId(mf,s.scene.guid)==s.filter_id;
     row.owner_identity=mf!=null&&mf.gameObject==rend.gameObject&&SceneId(rend.gameObject,s.scene.guid)==s.owner_id;
     Need(row.scene_identity&&row.renderer_identity&&row.filter_identity&&row.owner_identity);
     row.natural_active=rend.enabled&&rend.gameObject.activeInHierarchy;
     row.world_exact=World(rend.transform.localToWorldMatrix,s.source_world);row.layer_exact=rend.gameObject.layer==s.source_layer;
     var mesh=mf.sharedMesh;var mat=rend.sharedMaterials.Length==3?rend.sharedMaterials[s.target_slot]:null;
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(s.shader.asset_path);
     row.mesh_identity=Id(mesh,s.mesh);row.mesh_bytes_exact=row.mesh_identity&&MeshExact(mesh,s);
     row.material_identity=Id(mat,s.materials[s.target_slot].material);row.shader_identity=Id(sh,s.shader)&&row.material_identity&&mat.shader==sh;
     row.shader_supported=row.shader_identity&&sh.isSupported&&sh.passCount==(candidate?4:1)&&(!candidate||sh.GetPropertyCount()==s.property_count);
     row.keywords_exact=row.material_identity&&mat.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(s.materials[s.target_slot].saved_keywords);
     row.texture_shapes_exact=s.textures.All(TextureShape);
     row.links_unassigned=row.shader_identity&&Links(rend,mf,mesh,mat,sh,s,row,candidate);
     Need(row.natural_active&&row.world_exact&&row.layer_exact&&row.mesh_identity&&row.mesh_bytes_exact&&row.material_identity&&row.shader_identity&&row.shader_supported&&row.keywords_exact&&row.texture_shapes_exact&&row.links_unassigned);
     var groups=roots.SelectMany(x=>x.GetComponentsInChildren<LODGroup>(true)).Where(x=>x.GetLODs().Any(l=>l.renderers.Contains(rend))).ToArray();
     Need(groups.Length==(s.has_lod?1:0));var lod=s.has_lod?groups[0]:null;
     Need(!s.has_lod||RankCheckLod(lod,rend,s.scene.guid,s.lod_contract));row.lod_source_exact=true;
     string lodJson=s.has_lod?EditorJsonUtility.ToJson(lod):null;float oldBias=QualitySettings.lodBias;int oldMaxLod=QualitySettings.maximumLODLevel;
     string oldR=EditorJsonUtility.ToJson(rend),oldF=EditorJsonUtility.ToJson(mf);var oldWorld=rend.transform.localToWorldMatrix;
     var restore=new List<Action>();var checks=new List<Func<bool>>();GameObject cameraObject=null,lightObject=null;RenderTexture rt=null;
     var oldSun=RenderSettings.sun;var oldFog=RenderSettings.fog;var oldLights=QualitySettings.pixelLightCount;
     var oldMaps=LightmapSettings.lightmaps;var oldMode=LightmapSettings.lightmapsMode;var oldAmbient=RenderSettings.ambientMode;var oldColor=RenderSettings.ambientLight;float oldReflection=RenderSettings.reflectionIntensity;
     try{
       foreach(var go in roots){
         foreach(var q in go.GetComponentsInChildren<Renderer>(true)){if(q==rend)continue;bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Light>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Terrain>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Canvas>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
         foreach(var q in go.GetComponentsInChildren<Projector>(true)){bool enabled=q.enabled;checks.Add(()=>q!=null&&q.enabled==enabled);if(enabled){restore.Add(()=>q.enabled=true);q.enabled=false;}}
       }
       int mask=unchecked(1<<s.source_layer);QualitySettings.pixelLightCount=1;RenderSettings.fog=false;
       LightmapSettings.lightmaps=new LightmapData[0];LightmapSettings.lightmapsMode=LightmapsMode.NonDirectional;
       RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.12f,.12f,.12f,1);RenderSettings.reflectionIntensity=0;
       lightObject=new GameObject("WM01 diagnostic light");var sun=lightObject.AddComponent<Light>();
       sun.type=LightType.Directional;sun.intensity=2;sun.renderMode=LightRenderMode.ForcePixel;sun.color=Color.white;sun.cullingMask=mask;sun.shadows=LightShadows.None;sun.transform.rotation=Quaternion.Euler(40,25,0);RenderSettings.sun=sun;
       cameraObject=new GameObject("WM01 diagnostic camera");var cam=cameraObject.AddComponent<Camera>();cam.enabled=false;
       rt=new RenderTexture(128,128,24,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);Need(rt.Create());
       cam.targetTexture=rt;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.173f,.217f,.389f,.67f);cam.orthographic=true;cam.aspect=1;cam.cullingMask=mask;cam.allowHDR=true;cam.allowMSAA=false;cam.renderingPath=RenderingPath.Forward;
       var bound=rend.bounds;float rad=bound.extents.magnitude;Need(rad>.001f&&!Single.IsNaN(rad)&&!Single.IsInfinity(rad)&&rad<1e5f);
       cam.orthographicSize=rad*1.25f;cam.nearClipPlane=Mathf.Max(.001f,rad*.01f);cam.farClipPlane=rad*10+1;
       Vector3[] dirs={new Vector3(1,1,-2),new Vector3(-2,1,1),new Vector3(-1,-1,2),new Vector3(2,-1,-1)};
       float[] sizes={rad*1.25f,rad*.65f};float scale=0;LOD[] levels=null;int target=-1;
       if(s.has_lod&&lod.enabled&&lod.gameObject.activeInHierarchy){
         levels=lod.GetLODs();target=s.lod_contract.target_level;scale=RankLodScale(lod);
         sizes[1]=scale/(2*RankBandHeight(levels,target));Need(sizes[1]>.0001f&&sizes[1]<1e7f);
       }
       cam.useOcclusionCulling=false;row.forward_path=true;
       for(int v=0;v<8;v++){
         cam.orthographicSize=sizes[v%2];cam.transform.position=bound.center+dirs[v/2].normalized*(rad*3+1);cam.transform.LookAt(bound.center,Vector3.up);
         var planes=GeometryUtility.CalculateFrustumPlanes(cam);
         row.visibility.Add(new Vis{view=v,estimated_level=levels==null?-2:RankEstimatedLevel(levels,scale/(2*cam.orthographicSize)),
           frustum_intersects=GeometryUtility.TestPlanesAABB(planes,rend.bounds),quality_allows_target=levels==null||oldMaxLod<=target,
           force_off=rend.forceRenderingOff,shadow_only=rend.shadowCastingMode==ShadowCastingMode.ShadowsOnly,property_block=rend.HasPropertyBlock(),occlusion_culling_disabled=!cam.useOcclusionCulling});
         Need(rend.enabled&&rend.gameObject.activeInHierarchy&&(!s.has_lod||RankCheckLod(lod,rend,s.scene.guid,s.lod_contract)));rend.enabled=false;Capture(cam,rt,priv,row,v,"clear");rend.enabled=true;
         Need(Links(rend,mf,mesh,mat,sh,s,row,candidate));Capture(cam,rt,priv,row,v,"source");
         row.links_unassigned&=Links(rend,mf,mesh,mat,sh,s,row,candidate);Capture(cam,rt,priv,row,v,"repeat");
         row.links_unassigned&=Links(rend,mf,mesh,mat,sh,s,row,candidate);row.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
       }
     }finally{
       rend.enabled=true;if(cameraObject!=null)UnityEngine.Object.DestroyImmediate(cameraObject);if(lightObject!=null)UnityEngine.Object.DestroyImmediate(lightObject);
       if(rt!=null){rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
       RenderSettings.sun=oldSun;RenderSettings.fog=oldFog;QualitySettings.pixelLightCount=oldLights;LightmapSettings.lightmaps=oldMaps;LightmapSettings.lightmapsMode=oldMode;
       RenderSettings.ambientMode=oldAmbient;RenderSettings.ambientLight=oldColor;RenderSettings.reflectionIntensity=oldReflection;
       for(int i=restore.Count-1;i>=0;i--)restore[i]();
       row.lod_unchanged=!s.has_lod||EditorJsonUtility.ToJson(lod)==lodJson&&RankCheckLod(lod,rend,s.scene.guid,s.lod_contract);
       row.quality_unchanged=Bits(QualitySettings.lodBias)==Bits(oldBias)&&QualitySettings.maximumLODLevel==oldMaxLod;
       row.isolation_restored=checks.All(q=>q());row.component_restored=EditorJsonUtility.ToJson(rend)==oldR&&EditorJsonUtility.ToJson(mf)==oldF&&rend.transform.localToWorldMatrix.Equals(oldWorld)&&Links(rend,mf,mesh,mat,sh,s,row,candidate);
       row.disk_exact=Disk(s,root,shaderSha);
     }
     row.shader_errors=rend.sharedMaterials.Select(x=>x.shader).Distinct().Sum(x=>ShaderUtil.GetShaderMessages(x).Count(y=>y.severity.ToString()=="Error"));
     Need(row.captures==24&&row.visibility.Count==8&&row.lod_source_exact&&row.lod_unchanged&&row.quality_unchanged&&row.links_unassigned&&row.forward_path&&row.isolation_restored&&row.component_restored&&row.disk_exact&&row.shader_errors==0);
   }finally{Need(SceneManager.SetActiveScene(blank));Need(EditorSceneManager.CloseScene(scene,true));}
 }
 static void ShaderWrite(Spec s,string root,byte[] data,string digest){
   Need(Sha(data)==digest);File.WriteAllBytes(Path.Combine(root,s.shader.asset_path),data);
   var opts=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
   AssetDatabase.ImportAsset(s.shader.asset_path,opts);foreach(var m in s.materials)AssetDatabase.ImportAsset(m.material.asset_path,opts);
   Need(Disk(s,root,digest));
 }
 [Serializable] public class Cases {public string run_id;public string[] folders;}
 public static void Run(){
   string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int code=2;
   try{
     Need(priv=="/github/workspace/gt-mip-import-private"&&run!=""&&File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
     Need(Application.isBatchMode&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&Application.unityVersion=="2021.3.45f2"&&QualitySettings.activeColorSpace==ColorSpace.Linear);
     var c=JsonUtility.FromJson<Cases>(File.ReadAllText(Path.Combine(priv,"cases.json")));
     Need(c.run_id==run&&c.folders.Length==1&&c.folders[0]=="multi"&&c.folders.Distinct().Count()==c.folders.Length);
     var blank=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Need(blank.IsValid()&&blank.isLoaded);
     string root=Directory.GetParent(Application.dataPath).FullName;
     var specs=new List<Spec>();var dirs=new List<string>();
     foreach(string name in c.folders){
       Need(name=="multi");string q=Path.Combine(priv,name);
       var s=JsonUtility.FromJson<Spec>(File.ReadAllText(Path.Combine(q,"scene.json")));
       Need(s.run_id==run&&s.materials.Length==3&&s.submeshes.Length==3&&s.target_slot>=0&&s.target_slot<3&&s.materials.Count(x=>x.target)==1&&s.materials[s.target_slot].target&&s.materials.All(m=>m.slots.Length>0&&m.slots.Length<=64&&m.slots.Count(x=>!x.is_null)==m.nonnull_slots)&&s.textures.Length>0&&s.materials.Sum(m=>m.nonnull_slots)==s.nonnull_slots);
       foreach(var b in Blobs(s))Copy(b,root,q);specs.Add(s);dirs.Add(q);
     }
     AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     Need(specs.All(s=>Disk(s,root,s.shader.sha256)));
     for(int i=0;i<specs.Count;i++){
       var s=specs[i];string q=dirs[i];var r=new Receipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,private_guard=true};
       try{
         var original=File.ReadAllBytes(Path.Combine(q,s.shader.blob));var restored=File.ReadAllBytes(Path.Combine(q,"candidate.shader"));
         Need(Sha(original)==s.shader.sha256&&Sha(restored)==s.candidate_sha&&s.candidate_sha!=s.shader.sha256);
         r.phase="draw_A";Draw(s,r,"A",root,q,s.shader.sha256,false);
         try{r.phase="draw_B";ShaderWrite(s,root,restored,s.candidate_sha);Draw(s,r,"B",root,q,s.candidate_sha,true);}
         finally{string last=r.phase;r.phase="rollback";ShaderWrite(s,root,original,s.shader.sha256);r.rollback_files_exact=specs.All(x=>Disk(x,root,x.shader.sha256));Need(r.rollback_files_exact);r.phase=last;}
         r.phase="draw_A2";Draw(s,r,"A2",root,q,s.shader.sha256,false);
         Need(specs.All(x=>Disk(x,root,x.shader.sha256)));r.phase="complete";r.status="OBSERVED";
       }catch(Exception e){r.failure_category=e.GetType().Name;}
       File.WriteAllText(Path.Combine(q,"receipt.json"),JsonUtility.ToJson(r,true)+"\n");
       // Preserve completed rows; no next case after an unproved cleanup.
       Need(r.status=="OBSERVED"&&r.rollback_files_exact);
     }
     code=0;
   }catch(Exception){}
   EditorApplication.Exit(code);
 }
}
#endif
