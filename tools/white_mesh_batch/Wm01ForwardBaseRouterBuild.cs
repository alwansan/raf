// Two isolated source-bound shadow-pass candidates; retention materials are authored.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor.Build;
using UnityEditor.Rendering;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
// Exact projected key allowlist. No shader body rewrite or guessed fallback.
public sealed class Wm01ForwardBaseRouterCensus : IPreprocessShaders {
 [Serializable] public sealed class Entry {public string stage,platform;public string[] keywords;public bool kept;}
 static Shader active;static List<Entry> rows=new List<Entry>();static HashSet<string> allowed;static HashSet<string> fixedNames;static string passName,passMode;
 public int callbackOrder {get{return Int32.MaxValue;}}
 static string Key(IEnumerable<string> names){return String.Join(" ",names.Where(n=>!fixedNames.Contains(n)).OrderBy(n=>n,StringComparer.Ordinal));}
 public static void Begin(Shader shader,string name,string mode,string[] fixedAxes,string[][] keys){
   if(active!=null||fixedAxes==null||keys==null)throw new InvalidOperationException("WM01 callback state");
   fixedNames=new HashSet<string>(fixedAxes,StringComparer.Ordinal);if(fixedNames.Count>1||fixedNames.Any(n=>n!="DIRECTIONAL")||(fixedNames.Count>0&&mode!="ForwardBase"))throw new InvalidOperationException("WM01 fixed axis");
   allowed=new HashSet<string>(keys.Select(Key),StringComparer.Ordinal);if(allowed.Count!=keys.Length)throw new InvalidOperationException("WM01 projected key collision");
   active=shader;passName=name;passMode=mode;rows.Clear();
 }
 public static Entry[] End(){active=null;allowed=null;fixedNames=null;var r=rows.ToArray();rows.Clear();return r;}
 public void OnProcessShader(Shader shader,ShaderSnippetData snippet,IList<ShaderCompilerData> data){
   if(active==null||shader!=active)return;
   if(snippet.passName!=passName||snippet.passType.ToString()!=passMode)throw new InvalidOperationException("WM01 unexpected snippet");
   for(int i=data.Count-1;i>=0;i--){
     var d=data[i];if(rows.Count>=16384)throw new InvalidOperationException("WM01 callback budget");
     var keys=d.shaderKeywordSet.GetShaderKeywords().Select(k=>k.name).OrderBy(k=>k,StringComparer.Ordinal).ToArray();
     bool kept=d.shaderCompilerPlatform.ToString()=="Vulkan"&&allowed.Contains(Key(keys));
     rows.Add(new Entry{stage=snippet.shaderType.ToString(),platform=d.shaderCompilerPlatform.ToString(),keywords=keys,kept=kept});
     if(!kept)data.RemoveAt(i);
   }
 }
}
public static class Wm01ForwardBaseRouterBuild {
 [Serializable] sealed class Variant {public string[] keywords;}
 [Serializable] sealed class Lane {public int ordinal,source_pass;public string name,sha256,mode,pass_name;public string[] fixed_names;public bool shadow,instanced;public Variant[] variants;}
 [Serializable] sealed class Input {public string run_id;public Lane[] lanes;}
 [Serializable] sealed class Keyword {public string name;public bool overridable;}
 [Serializable] sealed class PrivateMessage {public string message,details,platform;public int line;}
 [Serializable] sealed class Row {public int ordinal,requested,registered,rejected,compiler_errors,add_or_contains_false;public bool built;public string phase="entry",failure_category,bundle_sha256;public string[] registration_errors;public bool compiler_messages_truncated;public PrivateMessage[] compiler_messages,prebuild_messages;public Keyword[] keyword_space;public Wm01ForwardBaseRouterCensus.Entry[] compiler_rows;}
 [Serializable] sealed class Receipt {public string run_id,unity_version,input_sha256;public bool vulkan_only;public Row[] rows;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 keyword probe");}
 static string HashFile(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static PrivateMessage[] Messages(Shader shader,out int total,out bool truncated){
   var messages=shader==null?new PrivateMessage[0]:ShaderUtil.GetShaderMessages(shader).Where(m=>m.severity.ToString()=="Error").Select(m=>new PrivateMessage{message=m.message??"",details=m.messageDetails??"",platform=m.platform.ToString(),line=m.line}).ToArray();
   total=messages.Length;truncated=total>64||messages.Any(m=>m.message.Length>16384||m.details.Length>16384);
   return messages.Take(64).Select(m=>new PrivateMessage{message=m.message.Substring(0,Math.Min(m.message.Length,16384)),details=m.details.Substring(0,Math.Min(m.details.Length,16384)),platform=m.platform,line=m.line}).ToArray();
 }
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int n=Array.IndexOf(args,"-gtMipRunId");string run=n>=0&&n+1<args.Length?args[n+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var q=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try{
     Need(Application.isBatchMode&&q.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});q.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(q.vulkan_only);
     string packet=Path.Combine(root,"input.json");q.input_sha256=HashFile(packet);
     var input=JsonUtility.FromJson<Input>(File.ReadAllText(packet));Need(input!=null&&input.run_id==run&&input.lanes!=null&&input.lanes.Length==6);
     q.rows=new Row[6];
     for(int i=0;i<6;i++){
       var x=input.lanes[i];var r=new Row{ordinal=i,requested=x.variants.Length};q.rows[i]=r;Shader shader=null;
       try{
         Need(x.ordinal==i&&(i<4?(x.source_pass==(i%2==0?0:4)&&x.instanced&&r.requested==(i%2==0?80:40)&&x.mode=="ForwardBase"&&x.pass_name=="WM01_PASS_"+i):(x.source_pass==-1&&!x.instanced&&r.requested==1&&x.mode==(i==4?"calibration_dxc":"shared_dxc"))));
         string asset="Assets/KeywordProbe"+i+".shader", collection="Assets/KeywordProbe"+i+".shadervariants";
         r.phase="import";Need(!File.Exists(asset));File.Copy(Path.Combine(root,"probe"+i+".shader"),asset);Need(HashFile(asset)==x.sha256);
         AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
         shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);Need(shader!=null&&shader.name==x.name&&shader.passCount==1&&shader.GetPropertyCount()==27);
         r.keyword_space=shader.keywordSpace.keywords.Select(k=>new Keyword{name=k.name,overridable=k.isOverridable}).ToArray();
         var paths=new List<string>{asset};var addresses=new List<string>{"wm01_keyword_shader"};
         if(i<4){
         var errors=new List<string>();var svc=new ShaderVariantCollection();r.phase="register";
         var pass=(PassType)Enum.Parse(typeof(PassType),x.mode);
         foreach(var v in x.variants){
           Need(v.keywords!=null&&v.keywords.Distinct().Count()==v.keywords.Length);
           try {var sv=new ShaderVariantCollection.ShaderVariant(shader,pass,v.keywords);if(svc.Add(sv)&&svc.Contains(sv))r.registered++;else {r.rejected++;r.add_or_contains_false++;}}
           catch(ArgumentException e){r.rejected++;errors.Add(e.Message);}
         
         }
         r.registration_errors=errors.ToArray();Need(r.registered+r.rejected==r.requested);
         AssetDatabase.CreateAsset(svc,collection);
         paths.Add(collection);addresses.Add("wm01_keyword_variants");
         }
         if(x.instanced){string mpath="Assets/KeywordProbe"+i+".mat";var mat=new Material(shader){enableInstancing=true};Need(mat.enableInstancing);AssetDatabase.CreateAsset(mat,mpath);paths.Add(mpath);addresses.Add("wm01_keyword_material");}
         AssetDatabase.SaveAssets();
         int preCount;bool preTruncated;r.prebuild_messages=Messages(shader,out preCount,out preTruncated);
         r.phase="build";string dir=Path.Combine(root,"bundle"+i);Directory.CreateDirectory(dir);
         const string name="wm01-keyword-probe";
         AssetBundleManifest manifest;
         if(i<4)Wm01ForwardBaseRouterCensus.Begin(shader,x.pass_name,x.mode,x.fixed_names,x.variants.Select(v=>v.keywords).ToArray());
         try{manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=paths.ToArray(),addressableNames=addresses.ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);}
         finally{if(i<4)r.compiler_rows=Wm01ForwardBaseRouterCensus.End();}
         r.compiler_messages=Messages(shader,out r.compiler_errors,out r.compiler_messages_truncated);
         Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&r.compiler_errors==0&&!ShaderUtil.ShaderHasError(shader)&&HashFile(asset)==x.sha256);
         r.bundle_sha256=HashFile(Path.Combine(dir,name));r.built=true;r.phase="complete";
       }catch(Exception e){r.failure_category=e.GetType().Name;if(shader!=null)r.compiler_messages=Messages(shader,out r.compiler_errors,out r.compiler_messages_truncated); }
     }
     Need(HashFile(packet)==q.input_sha256);code=0;
   }catch(Exception){}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(q)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
