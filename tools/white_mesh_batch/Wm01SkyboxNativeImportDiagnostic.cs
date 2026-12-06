// Isolated Android-target import of the source-derived skybox candidate.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
public static class Wm01SkyboxNativeImportDiagnostic {
 [Serializable] class ColorRow { public string name; public float[] value; }
 [Serializable] class FloatRow { public string name; public float value; }
 [Serializable] class Input { public string run_id,shader_sha256; public ColorRow[] colors; public FloatRow[] floats; }
 [Serializable] class BuildRow {
   public string label,phase="entry",failure_category;
   public bool manifest_nonnull,exact_bundle_names,no_dependencies,file_exists,shader_has_error,completed;
   public int shader_errors,log_errors;public long bundle_bytes;public string[] compiler_error_classes,build_log_classes;
 }
 [Serializable] class Receipt {
   public BuildRow control,shader_only,shader_material;
   public bool independent_saved_asset_written;
   public string run_id,input_sha256,unity_version,status="INCONCLUSIVE",phase="entry",failure_category,bundle_sha256;
   public bool android_target,private_guard,vulkan_only,shader_imported,shader_zero_properties,material_shader_exact,material_reload_exact,assets_removed;
   public int shader_errors,colors_written,floats_written,reloaded_colors,reloaded_floats,exposed_saved_colors,exposed_saved_floats; public long bundle_bytes;
 }
 const string ShaderPath="Assets/wm01_skybox.shader", MaterialPath="Assets/wm01_skybox.mat", ShaderName="Hidden/WM01/SourceSkyboxCandidate";
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 skybox import");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static bool Same(float a,float b){return BitConverter.ToInt32(BitConverter.GetBytes(a),0)==BitConverter.ToInt32(BitConverter.GetBytes(b),0);}
 static bool Same(Color a,float[] b){return b!=null&&b.Length==4&&Same(a.r,b[0])&&Same(a.g,b[1])&&Same(a.b,b[2])&&Same(a.a,b[3]);}
 static SerializedProperty Array(SerializedObject s,string n){var a=s.FindProperty("m_SavedProperties."+n);Need(a!=null&&a.isArray);return a;}
 static void Write(Material m,Input p){
   var so=new SerializedObject(m);so.Update();
   var colors=Array(so,"m_Colors");colors.arraySize=p.colors.Length;
   for(int i=0;i<p.colors.Length;i++){var row=colors.GetArrayElementAtIndex(i);var v=p.colors[i];Need(v.value.Length==4&&v.value.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)));row.FindPropertyRelative("first").stringValue=v.name;row.FindPropertyRelative("second").colorValue=new Color(v.value[0],v.value[1],v.value[2],v.value[3]);}
   var floats=Array(so,"m_Floats");floats.arraySize=p.floats.Length;
   for(int i=0;i<p.floats.Length;i++){var row=floats.GetArrayElementAtIndex(i);var v=p.floats[i];Need(!Single.IsNaN(v.value)&&!Single.IsInfinity(v.value));row.FindPropertyRelative("first").stringValue=v.name;row.FindPropertyRelative("second").floatValue=v.value;}
   Array(so,"m_TexEnvs").arraySize=0;Array(so,"m_Ints").arraySize=0;
   so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(m);
 }
 static void Verify(Material m,Input p,Shader shader,Receipt r,bool reload){
   Need(m!=null&&m.shader==shader&&m.shaderKeywords.Length==0);
   var so=new SerializedObject(m);so.Update();var colors=Array(so,"m_Colors");var floats=Array(so,"m_Floats");
   Need(colors.arraySize==p.colors.Length&&floats.arraySize==p.floats.Length&&Array(so,"m_TexEnvs").arraySize==0&&Array(so,"m_Ints").arraySize==0);
   var seen=new HashSet<string>();
   for(int i=0;i<colors.arraySize;i++){var row=colors.GetArrayElementAtIndex(i);var n=row.FindPropertyRelative("first").stringValue;Need(seen.Add(n)&&Same(row.FindPropertyRelative("second").colorValue,p.colors.Single(x=>x.name==n).value));}
   seen.Clear();
   for(int i=0;i<floats.arraySize;i++){var row=floats.GetArrayElementAtIndex(i);var n=row.FindPropertyRelative("first").stringValue;Need(seen.Add(n)&&Same(row.FindPropertyRelative("second").floatValue,p.floats.Single(x=>x.name==n).value));}
   if(reload){r.reloaded_colors=colors.arraySize;r.reloaded_floats=floats.arraySize;r.material_reload_exact=true;r.exposed_saved_colors=p.colors.Count(x=>m.HasProperty(x.name));r.exposed_saved_floats=p.floats.Count(x=>m.HasProperty(x.name));}
   else{r.colors_written=colors.arraySize;r.floats_written=floats.arraySize;}
 }
 // Fixed categories only: no private paths, program text, property names or messages.
 static string Classify(string s){
   s=(s??"").ToLowerInvariant();
   if(s.Contains("overlapping")||s.Contains("overlap"))return "overlapping_registers";
   if(s.Contains("packoffset")||s.Contains("pack offset"))return "packoffset";
   if(s.Contains("register")&&(s.Contains("invalid")||s.Contains("conflict")||s.Contains("already")))return "register_conflict";
   if(s.Contains("redefinition")||s.Contains("redefined")||s.Contains("duplicate"))return "duplicate_declaration";
   if(s.Contains("undeclared identifier")||s.Contains("unrecognized identifier")||s.Contains("unknown identifier"))return "undeclared_identifier";
   if(s.Contains("semantic")||s.Contains("location"))return "semantic_or_location";
   if(s.Contains("spir-v")||s.Contains("spirv"))return "spirv";
   if(s.Contains("dxc")||s.Contains("dxil"))return "dxc";
   if(s.Contains("shader error")||s.Contains("shader compilation")||s.Contains("compile shader"))return "shader_compilation";
   if(s.Contains("assetbundle")||s.Contains("asset bundle"))return "asset_bundle";
   if(s.Contains("dependency"))return "dependency";
   if(s.Contains("failed"))return "generic_failure";
   return "other";
 }
 static BuildRow Build(string root,string dirName,string name,string[] paths,string[] addresses,Shader shader){
   var row=new BuildRow{label=dirName};var classes=new List<string>();int logErrors=0;
   Application.LogCallback handler=(condition,stack,type)=>{
     if(type==LogType.Error||type==LogType.Exception||type==LogType.Assert){
       logErrors++;if(classes.Count<128)classes.Add(Classify(condition));
     }
   };
   Application.logMessageReceived+=handler;
   try{
     row.phase="directory";string dir=Path.Combine(root,dirName);Need(!Directory.Exists(dir));Directory.CreateDirectory(dir);
     row.phase="build_call";
     var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths,addressableNames=addresses}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);
     row.manifest_nonnull=manifest!=null;
     string file=Path.Combine(dir,name);row.file_exists=File.Exists(file);
     if(manifest!=null){row.exact_bundle_names=manifest.GetAllAssetBundles().SequenceEqual(new[]{name});if(row.exact_bundle_names)row.no_dependencies=manifest.GetAllDependencies(name).Length==0;}
     if(row.file_exists)row.bundle_bytes=new FileInfo(file).Length;
     row.phase="manifest_check";Need(row.manifest_nonnull&&row.exact_bundle_names&&row.no_dependencies&&row.file_exists);
     row.phase="compiler_check";Need(!ShaderUtil.ShaderHasError(shader)&&ShaderUtil.GetShaderMessages(shader).All(m=>m.severity.ToString()!="Error"));
     row.phase="size_check";Need(row.bundle_bytes>0&&row.bundle_bytes<=16*1024*1024);
     row.completed=true;row.phase="complete";
   }catch(Exception e){row.failure_category=e.GetType().Name;}
   finally{
     Application.logMessageReceived-=handler;row.log_errors=logErrors;row.build_log_classes=classes.ToArray();
     try{
       var errors=ShaderUtil.GetShaderMessages(shader).Where(m=>m.severity.ToString()=="Error").ToArray();row.shader_errors=errors.Length;row.shader_has_error=ShaderUtil.ShaderHasError(shader);
       row.compiler_error_classes=errors.Take(64).Select(m=>Classify(m.message)).ToArray();
     }catch(Exception){row.compiler_error_classes=new[]{"diagnostic_unavailable"};}
   }
   return row;
 }
 static BuildRow Control(string root){
   const string asset="Assets/wm01_authored_control.shader",matPath="Assets/wm01_authored_control.mat";
   // Same zero Property table, DXC, Android target, material and bundle shape.
   const string body="Shader \"Hidden/WM01/AuthoredSkyboxImportControl\" { Properties {} SubShader { Tags { \"Queue\"=\"Background\" \"RenderType\"=\"Background\" } Pass { Cull Off ZWrite Off\nHLSLPROGRAM\n#pragma target 5.0\n#pragma only_renderers vulkan\n#pragma use_dxc vulkan\n#pragma vertex v\n#pragma fragment f\nstruct V { float4 p:SV_POSITION; };\nV v(float4 p:POSITION){V o;o.p=p;return o;}\nfloat4 f(V i):SV_Target{return float4(.25,.5,.75,1);}\nENDHLSL\n} } Fallback Off }";
   try{
     File.WriteAllText(asset,body);AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var sh=AssetDatabase.LoadAssetAtPath<Shader>(asset);Need(sh!=null&&sh.GetPropertyCount()==0&&!ShaderUtil.ShaderHasError(sh));
     var p=new Input{colors=Enumerable.Range(0,6).Select(i=>new ColorRow{name="_AuthoredColor"+i,value=new[]{.25f,.5f,.75f,1f}}).ToArray(),floats=Enumerable.Range(0,20).Select(i=>new FloatRow{name="_AuthoredFloat"+i,value=i/16f}).ToArray()};
     var mat=new Material(sh);AssetDatabase.CreateAsset(mat,matPath);Write(mat,p);Verify(mat,p,sh,new Receipt(),false);AssetDatabase.SaveAssets();
     return Build(root,"control-bundle","wm01-skybox-control",new[]{asset,matPath},new[]{"wm01_control_shader","wm01_control_material"},sh);
   }catch(Exception e){return new BuildRow{label="control-bundle",phase="control_import_or_material",failure_category=e.GetType().Name};}
   finally{AssetDatabase.DeleteAsset(matPath);AssetDatabase.DeleteAsset(asset);AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
 }
 public static void Run(){
   var project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));var root=Path.GetFullPath(Path.Combine(project,"../wm01-skybox-private"));
   var args=Environment.GetCommandLineArgs();int i=System.Array.IndexOf(args,"-gtMipRunId");var run=i>=0&&i+1<args.Length?args[i+1]:"";
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion,android_target=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android};int rc=2;
   try{
     Need(Application.isBatchMode&&r.android_target&&r.unity_version=="2021.3.45f2"&&run.Length>0&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);r.private_guard=true;
     var data=File.ReadAllBytes(Path.Combine(root,"input.json"));r.input_sha256=Hash(data);var p=JsonUtility.FromJson<Input>(System.Text.Encoding.UTF8.GetString(data));
     Need(p!=null&&p.run_id==run&&p.colors.Length==6&&p.floats.Length==20&&p.colors.Select(x=>x.name).Distinct().Count()==6&&p.floats.Select(x=>x.name).Distinct().Count()==20);
     PlayerSettings.colorSpace=ColorSpace.Linear;PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});r.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan})&&PlayerSettings.colorSpace==ColorSpace.Linear;Need(r.vulkan_only);
     EditorSettings.serializationMode=SerializationMode.ForceBinary;Need(EditorSettings.serializationMode==SerializationMode.ForceBinary);
     r.phase="authored_control";r.control=Control(root);Need(r.control.completed);
     r.phase="shader_import";var raw=File.ReadAllBytes(Path.Combine(root,"candidate.shader"));Need(raw.Length>0&&raw.Length<=4*1024*1024&&Hash(raw)==p.shader_sha256&&!File.Exists(ShaderPath)&&!File.Exists(MaterialPath));
     File.WriteAllBytes(ShaderPath,raw);AssetDatabase.ImportAsset(ShaderPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var shader=AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath);Need(shader!=null&&shader.name==ShaderName);r.shader_imported=true;
     r.shader_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");Need(r.shader_errors==0&&!ShaderUtil.ShaderHasError(shader));r.shader_zero_properties=shader.GetPropertyCount()==0;Need(r.shader_zero_properties);
     r.phase="material_write";var mat=new Material(shader);mat.name="wm01_source_skybox";AssetDatabase.CreateAsset(mat,MaterialPath);Write(mat,p);Verify(mat,p,shader,r,false);AssetDatabase.SaveAssets();
     r.phase="material_reload";File.Copy(Path.GetFullPath(MaterialPath),Path.Combine(root,"saved.mat"));Resources.UnloadAsset(mat);
     AssetDatabase.ImportAsset(MaterialPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);mat=AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);Verify(mat,p,shader,r,true);r.material_shader_exact=true;
     r.independent_saved_asset_written=File.Exists(Path.Combine(root,"saved.mat"));Need(r.independent_saved_asset_written);
     r.phase="shader_only_bundle";r.shader_only=Build(root,"shader-only-bundle","wm01-skybox-shader-only",new[]{ShaderPath},new[]{"wm01_skybox_shader"},shader);
     r.phase="shader_material_bundle";r.shader_material=Build(root,"bundle","wm01-skybox",new[]{ShaderPath,MaterialPath},new[]{"wm01_skybox_shader","wm01_skybox_material"},shader);
     r.shader_errors=r.shader_material.shader_errors;
     Need(r.shader_only.completed&&r.shader_material.completed);
     var b=File.ReadAllBytes(Path.Combine(root,"bundle","wm01-skybox"));r.bundle_bytes=b.Length;r.bundle_sha256=Hash(b);
     r.phase="cleanup";Need(AssetDatabase.DeleteAsset(MaterialPath)&&AssetDatabase.DeleteAsset(ShaderPath));AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);r.assets_removed=!File.Exists(MaterialPath)&&!File.Exists(ShaderPath)&&!File.Exists(MaterialPath+".meta")&&!File.Exists(ShaderPath+".meta");Need(r.assets_removed);
     r.phase="complete";r.status="OBSERVED";rc=0;
   }catch(Exception e){r.failure_category=e.GetType().Name;AssetDatabase.DeleteAsset(MaterialPath);AssetDatabase.DeleteAsset(ShaderPath);}
   try{File.WriteAllText(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r,true));}catch{rc=2;}EditorApplication.Exit(rc);
 }
}
