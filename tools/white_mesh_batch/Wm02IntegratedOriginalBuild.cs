// Authored integrated layout control. Exact projected allowlist per unique
// diagnostic pass name; a repeated PassType is never used as a pass identity.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
public sealed class Wm02IntegratedOriginalFilter : IPreprocessShaders {
 [Serializable] public sealed class Variant {public string[] keywords;}
 [Serializable] public sealed class Lane {public int ordinal;public string mode,pass_name;public string[] fixed_names;public Variant[] variants;}
 [Serializable] public sealed class Entry {public int ordinal;public string stage,platform;public string[] keywords;public bool kept;}
 sealed class Spec {public Lane lane;public HashSet<string> allowed,fixedNames;}
 static Shader active;static Dictionary<string,Spec> specs;static List<Entry> rows=new List<Entry>();
 public int callbackOrder {get{return Int32.MaxValue;}}
 static string Key(IEnumerable<string> names,HashSet<string> fixedNames){return String.Join(" ",names.Where(n=>!fixedNames.Contains(n)).OrderBy(n=>n,StringComparer.Ordinal));}
 public static void Begin(Shader shader,Lane[] lanes){
   if(active!=null||lanes==null||lanes.Length!=4)throw new InvalidOperationException("WM02 filter begin");
   specs=new Dictionary<string,Spec>(StringComparer.Ordinal);
   foreach(var l in lanes){
     if(l.ordinal<0||l.ordinal>=4||l.pass_name!="WM02_PASS_"+l.ordinal||l.fixed_names==null||l.variants==null)throw new InvalidOperationException("WM02 pass identity");
     var f=new HashSet<string>(l.fixed_names,StringComparer.Ordinal);
     if(f.Count>1||f.Count!=l.fixed_names.Length||f.Any(n=>String.IsNullOrEmpty(n)||!System.Text.RegularExpressions.Regex.IsMatch(n,@"^[A-Za-z_][A-Za-z_0-9]*$")))throw new InvalidOperationException("WM02 fixed axis");
     var a=new HashSet<string>(l.variants.Select(v=>Key(v.keywords,f)),StringComparer.Ordinal);
     if(a.Count!=l.variants.Length)throw new InvalidOperationException("WM01 key collision");
     specs.Add(l.pass_name,new Spec{lane=l,allowed=a,fixedNames=f});
   }
   active=shader;rows.Clear();
 }
 public static Entry[] End(){active=null;specs=null;var result=rows.ToArray();rows.Clear();return result;}
 public void OnProcessShader(Shader shader,ShaderSnippetData snippet,IList<ShaderCompilerData> data){
   if(active==null||shader!=active)return;
   Spec s;if(!specs.TryGetValue(snippet.passName,out s)||snippet.passType.ToString()!=s.lane.mode)throw new InvalidOperationException("WM01 unexpected pass");
   for(int i=data.Count-1;i>=0;i--){
     var d=data[i];if(rows.Count>=32768)throw new InvalidOperationException("WM01 callback budget");
     var k=d.shaderKeywordSet.GetShaderKeywords().Select(x=>x.name).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
     bool kept=d.shaderCompilerPlatform.ToString()=="Vulkan"&&s.allowed.Contains(Key(k,s.fixedNames));
     rows.Add(new Entry{ordinal=s.lane.ordinal,stage=snippet.shaderType.ToString(),platform=d.shaderCompilerPlatform.ToString(),keywords=k,kept=kept});
     if(!kept)data.RemoveAt(i);
   }
 }
}
public static class Wm02IntegratedOriginalBuild {
 [Serializable] sealed class Control {public int ordinal;public string name,sha256,compiler,kind;}
 [Serializable] sealed class ControlResult {public int ordinal,compiler_errors;public bool built;public string bundle_sha256;}
 [Serializable] sealed class Packet {public string run_id,name,sha256;public Wm02IntegratedOriginalFilter.Lane[] lanes;public Control[] controls;}
 [Serializable] sealed class Receipt {public string run_id,unity_version,input_sha256,phase="entry",failure_category,bundle_sha256;public bool vulkan_only,built;public int requested,registered,rejected,compiler_errors;public string[] registration_errors;public Wm02IntegratedOriginalFilter.Entry[] compiler_rows;public ControlResult[] controls;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 integrated domain");}
 static string HashFile(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm02-unity-private"));
   var r=new Receipt{run_id=run,unity_version=Application.unityVersion};Shader shader=null;int code=2;
   try{
     Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     File.WriteAllText(Path.Combine(root,"method-entered"),run+"\n");
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});r.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(r.vulkan_only);
     string input=Path.Combine(root,"input.json");r.input_sha256=HashFile(input);var q=JsonUtility.FromJson<Packet>(File.ReadAllText(input));
     Need(q!=null&&q.run_id==run&&q.lanes.Length==4&&q.controls!=null&&q.controls.Length==2&&q.lanes.Select(x=>x.variants.Length).SequenceEqual(new[]{8,13,8,2}));
     r.requested=q.lanes.Sum(x=>x.variants.Length);r.phase="import";const string asset="Assets/IntegratedOriginal.shader";File.Copy(Path.Combine(root,"candidate.shader"),asset);Need(HashFile(asset)==q.sha256);
     AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);Need(shader!=null&&shader.name==q.name&&shader.GetPropertyCount()==16);
     // The restricted source programs are retained through multi_compile and an instanced material, not SVC.
     const string material="Assets/IntegratedOriginal.mat";
     var mat=new Material(shader){enableInstancing=true};Need(mat.enableInstancing);AssetDatabase.CreateAsset(mat,material);AssetDatabase.SaveAssets();
     r.phase="build";string dir=Path.Combine(root,"bundle");Directory.CreateDirectory(dir);const string name="wm02-integrated-original";AssetBundleManifest manifest;
     Wm02IntegratedOriginalFilter.Begin(shader,q.lanes);
     try{manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=new[]{asset,material},addressableNames=new[]{"wm01_integrated_shader","wm01_integrated_material"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);}
     finally{r.compiler_rows=Wm02IntegratedOriginalFilter.End();}
     r.compiler_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&r.compiler_errors==0&&!ShaderUtil.ShaderHasError(shader)&&HashFile(asset)==q.sha256&&HashFile(input)==r.input_sha256);
     r.bundle_sha256=HashFile(Path.Combine(dir,name));r.built=true;r.phase="controls";
     r.controls=new ControlResult[2];
     for(int c=0;c<2;c++){
       var x=q.controls[c];var z=new ControlResult{ordinal=c};r.controls[c]=z;
       Need(x.ordinal==c&&x.compiler=="dxc"&&x.kind==(c%2==0?"calibration":"shared"));
       string path="Assets/IntegratedControl"+c+".shader";File.Copy(Path.Combine(root,"control"+c+".shader"),path);Need(HashFile(path)==x.sha256);
       AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);var sh=AssetDatabase.LoadAssetAtPath<Shader>(path);Need(sh!=null&&sh.name==x.name&&sh.passCount==1);
       string cd=Path.Combine(root,"controlbundle"+c);Directory.CreateDirectory(cd);const string cn="wm02-control";
       var m=BuildPipeline.BuildAssetBundles(cd,new[]{new AssetBundleBuild{assetBundleName=cn,assetNames=new[]{path},addressableNames=new[]{"wm01_control"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
       z.compiler_errors=ShaderUtil.GetShaderMessages(sh).Count(v=>v.severity.ToString()=="Error");
       Need(m!=null&&m.GetAllAssetBundles().SequenceEqual(new[]{cn})&&m.GetAllDependencies(cn).Length==0&&z.compiler_errors==0&&!ShaderUtil.ShaderHasError(sh)&&HashFile(path)==x.sha256);
       z.bundle_sha256=HashFile(Path.Combine(cd,cn));z.built=true;
     }
     Need(HashFile(input)==r.input_sha256);r.phase="complete";
   }catch(Exception e){r.failure_category=e.GetType().Name;if(shader!=null)r.compiler_errors=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");}
   // Always preserve the bounded private receipt for host-side gating.
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(r)+"\n");code=0;}catch{}
   EditorApplication.Exit(code);
 }
}
